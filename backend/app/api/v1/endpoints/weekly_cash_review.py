"""Weekly Cash Review, Staged Imports, Receipt Allocations, Holds & Outcomes API (R22-R30).

All routes resolve the active business through RBACService and enforce granular
permissions. External message sending is strictly disabled in pilot mode.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal, Optional

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Query, Request, Response, UploadFile, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from app.services.finance.cash_daily_brief import IST, daily_cash_brief
from app.services.finance.business_actions import business_actions
from app.services.finance.follow_up_centre import follow_up_centre
from app.services.finance.expense_plan import expense_plan
from app.services.finance.weekly_insights import weekly_insights
from app.services.finance.cash_inputs import input_day, input_paise
from sqlalchemy.orm import Session

from app.api.v1.endpoints.cash_trust import router as trust_router
from app.middleware.auth_deps import get_current_user
from app.models.accounts_receivable import ARInvoice, ARPaymentAllocation, CustomerPayment
from app.monitoring.metrics import (
    CASH_CONTROL_MISMATCHES, CASH_PREVIEWS, CASH_REJECTED_ROWS, CASH_REVIEWS,
)
from app.models.action_item import ActionItem
from app.models.cash_review import (
    CashBuyerLink,
    CashImportBatch,
    CashObligation,
    FollowUpOutcomeEvent,
    InvoiceReviewState,
    PaymentPromise,
    ReceiptAllocationEvent,
)
from app.models.collaboration import ApprovalEntityType, ApprovalRequest
from app.models.user import User
from app.services.finance.weekly_cash_review import (
    AllocationChangedError,
    CALCULATION_VERSION,
    CashReviewService,
    paise_to_str,
    to_paise,
)
from app.services.rbac_service import BusinessContext, Permission, RBACService, ROLE_PERMISSIONS
from app.utils.database import get_db


router = APIRouter(prefix="/finance", tags=["weekly-cash-review"])
MAX_CASH_IMPORT_BYTES = 10 * 1024 * 1024  # 10 MB safety cap


def _parse_iso_date(raw: str, field_name: str) -> date:
    try:
        return input_day(raw)
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid ISO date for '{field_name}'. Expected YYYY-MM-DD.",
        ) from exc


def _ctx(user: User, db: Session, perm: Permission) -> BusinessContext:
    ctx = RBACService.resolve_active_business(user=user, db=db)
    RBACService.check_permission(ctx.role, perm)
    return ctx


class CompareReceiptIn(BaseModel):
    as_of_local: Optional[str] = None
    horizon_days: int = Field(7, ge=1, le=14)
    invoice_ref: Optional[str] = None
    receipt_on: Optional[str] = None
    amount_inr: str = "0.00"


class ConfirmBatchIn(BaseModel):
    batch_id: int
    expected_version: int = 1


class AllocateReceiptIn(BaseModel):
    receipt_ref: str
    invoice_ref: str
    received_date: str
    receipt_amount_inr: str
    allocated_amount_inr: str
    already_in_opening_balance: bool = False
    reason: Optional[str] = None


class SplitLine(BaseModel):
    invoice_ref: str = Field(min_length=1, max_length=100)
    amount_inr: str = Field(min_length=1, max_length=24)


class SplitReceiptIn(BaseModel):
    receipt_ref: str = Field(min_length=1, max_length=100)
    received_date: date
    receipt_amount_inr: str = Field(min_length=1, max_length=24)
    already_in_opening_balance: bool = False
    lines: list[SplitLine] = Field(min_length=2, max_length=20)


class InvoiceReviewIn(BaseModel):
    invoice_ref: str = Field(min_length=1, max_length=100)
    state: str
    reason: str = Field(min_length=3, max_length=240)
    expected_version: int = Field(ge=1)


class ReversalPreviewIn(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    allocation_id: int = Field(gt=0)
    business_id: int = Field(gt=0)
    expected_allocated_inr: str = Field(min_length=1, max_length=48)


class ReverseAllocationIn(BaseModel):
    """Reverse one whole allocation. A requested partial amount must never be ignored."""
    expected_snapshot: str | None = Field(default=None, pattern="^[0-9a-f]{64}$")

    model_config = ConfigDict(extra="forbid")
    allocation_id: int = Field(gt=0, strict=True)
    reason: str
    reversal_date: Optional[str] = None
    business_id: int | None = Field(default=None, gt=0, strict=True)
    expected_allocated_inr: str | None = Field(
        default=None, min_length=1, max_length=48, description="Full amount displayed for review. Must match exactly."
    )


class RecordPromiseIn(BaseModel):
    promise_ref: str
    invoice_ref: str
    promised_date: str
    promised_amount_inr: str
    status: str = "OPEN"
    evidence_note: str = ""


class ProposeFollowUpIn(BaseModel):
    invoice_ref: str
    assignee_user_id: Optional[int] = None
    draft_message: str


class TransitionFollowUpIn(BaseModel):
    action: str  # approve | decline | cancel
    reason: str = ""


class CompleteCheckIn(BaseModel):
    invoice_ref: str
    note: str = ""
    event_date: Optional[str] = None


@router.get("/business-actions")
def get_business_actions(
    response: Response,
    business_id: int = Query(..., gt=0),
    page: Optional[int] = Query(None, ge=1, le=100000000),
    page_size: Optional[int] = Query(None, ge=1, le=50),
    tab: Literal["all", "today", "hold", "verify", "pending", "check", "done", "wait"] = "all",
    search: str = Query("", max_length=100, pattern=r"^[^\x00]*$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.DATA_VIEW)
    if ctx.business.id != business_id:
        raise HTTPException(409, detail="Active business changed. Refresh your workspace.")
    response.headers["Cache-Control"] = "private, no-store"
    if page is None and page_size is None and tab == "all" and not search:
        return business_actions(db, business_id)
    return business_actions(db, business_id, page=page or 1, page_size=page_size or 8,
                            tab=tab, search=search)


@router.get("/follow-ups/centre")
def get_follow_up_centre(
    response: Response,
    business_id: int = Query(..., gt=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.DATA_VIEW)
    if ctx.business.id != business_id:
        raise HTTPException(409, detail="Active business changed. Refresh your workspace.")
    response.headers["Cache-Control"] = "private, no-store"
    return follow_up_centre(db, business_id)


@router.get("/weekly-insights")
def get_weekly_insights(
    response: Response,
    business_id: int = Query(..., gt=0),
    language: Literal["en", "kn"] = "en",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.DATA_VIEW)
    if ctx.business.id != business_id:
        raise HTTPException(409, detail="Active business changed. Refresh your workspace.")
    response.headers["Cache-Control"] = "private, no-store"
    try:
        return weekly_insights(db, business_id, language=language)
    except ValueError as exc:
        raise HTTPException(409, detail="Check records and refresh the report.") from exc


@router.get("/expense-plan")
def get_expense_plan(
    response: Response,
    business_id: int = Query(..., gt=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.DATA_VIEW)
    if ctx.business.id != business_id:
        raise HTTPException(409, detail="Active business changed. Refresh your workspace.")
    response.headers["Cache-Control"] = "private, no-store"
    try:
        return expense_plan(db, business_id)
    except ValueError as exc:
        raise HTTPException(409, detail="Check the records and refresh the plan.") from exc


@router.get("/daily-brief")
def get_daily_cash_brief(
    response: Response,
    business_id: int = Query(..., gt=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.DATA_VIEW)
    if ctx.business.id != business_id:
        raise HTTPException(409, detail="Active business changed. Refresh your workspace.")
    response.headers["Cache-Control"] = "private, no-store"
    try:
        return daily_cash_brief(db, ctx.business.id)
    except ValueError as exc:
        raise HTTPException(409, detail="Check cash records and refresh the brief.") from exc


@router.get("/weekly-review")
def get_weekly_cash_review(
    response_headers: Response,
    as_of: Optional[str] = Query(None, description="Projection start date using current records, not a historical cutoff"),
    horizon_days: int = Query(7, ge=1, le=14),
    business_id: Optional[int] = Query(None, gt=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.DATA_VIEW)
    if business_id is not None and ctx.business.id != business_id:
        raise HTTPException(409, detail="Active business changed. Refresh your workspace.")
    response_headers.headers["Cache-Control"] = "private, no-store"
    svc = CashReviewService(db)
    try:
        response = svc.compute_weekly_review(
            business_id=ctx.business.id,
            as_of_local=as_of,
            horizon_days=horizon_days,
        )
        response["business_id"] = ctx.business.id
        CASH_REVIEWS.labels(status=response["status"]).inc()
        return response
    except ValueError as exc:
        raise HTTPException(422, detail=str(exc)) from exc


@router.post("/weekly-review/compare")
def compare_weekly_cash_scenario(
    body: CompareReceiptIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.SIMULATION_RUN)
    svc = CashReviewService(db)
    try:
        base = svc.compute_weekly_review(
            business_id=ctx.business.id,
            as_of_local=body.as_of_local,
            horizon_days=body.horizon_days,
        )
    except ValueError as exc:
        raise HTTPException(422, detail=str(exc)) from exc
    try:
        hyp = svc.compute_weekly_review(
            business_id=ctx.business.id,
            as_of_local=body.as_of_local,
            horizon_days=body.horizon_days,
            hypothetical_receipt={
                "invoice_ref": body.invoice_ref,
                "receipt_on": body.receipt_on,
                "amount_inr": body.amount_inr,
            },
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return {
        "calculation_version": CALCULATION_VERSION,
        "ledger_mutated": False,
        "base": base,
        "scenario": hyp,
    }


@router.get("/imports/summary")
def import_summary(
    business_id: int = Query(..., gt=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.DATA_VIEW)
    if ctx.business.id != business_id:
        raise HTTPException(409, detail="Active business changed. Refresh your workspace.")
    totals = db.execute(
        select(CashImportBatch.kind, func.count(CashImportBatch.id))
        .where(
            CashImportBatch.business_id == ctx.business.id,
            CashImportBatch.status.in_(("APPROVED_POSTED", "CONFIRMED")),
        )
        .group_by(CashImportBatch.kind)
    )
    return {"business_id": business_id, "imports": {kind: count for kind, count in totals}}


@router.post("/imports/preview")
async def preview_cash_import(
    kind: str = Form(...),
    control_total_inr: Optional[str] = Form(None),
    business_id: Optional[int] = Form(None),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.DATA_WRITE)
    if business_id is not None and ctx.business.id != business_id:
        raise HTTPException(409, detail="Active business changed. Refresh before uploading.")
    raw = await file.read(MAX_CASH_IMPORT_BYTES + 1)
    if len(raw) > MAX_CASH_IMPORT_BYTES:
        CASH_PREVIEWS.labels(outcome="oversize").inc()
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"Import file exceeds maximum allowed size ({MAX_CASH_IMPORT_BYTES // (1024 * 1024)} MB).",
        )
    svc = CashReviewService(db)
    try:
        batch = svc.preview_import(
            business_id=ctx.business.id,
            kind=kind,
            filename=file.filename or "cash_import.csv",
            file_bytes=raw,
            actor_user_id=current_user.id,
            control_total_inr=control_total_inr,
        )
        CASH_PREVIEWS.labels(outcome="issues" if batch.issues_json else "valid").inc()
        CASH_REJECTED_ROWS.inc(sum(1 for issue in batch.issues_json if issue.get("row", 0) > 0))
        if batch.control_total_paise is not None and batch.control_total_paise != batch.computed_total_paise:
            CASH_CONTROL_MISMATCHES.inc()
    except ValueError as exc:
        CASH_PREVIEWS.labels(outcome="invalid").inc()
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return {
        "batch_id": batch.id,
        "kind": batch.kind,
        "filename": batch.filename,
        "file_hash": batch.file_hash,
        "row_count": batch.row_count,
        "computed_total_inr": paise_to_str(batch.computed_total_paise),
        "control_total_inr": paise_to_str(batch.control_total_paise) if batch.control_total_paise is not None else None,
        "issues": batch.issues_json,
        "version": batch.version,
        "status": batch.status,
    }


@router.post("/imports/confirm")
def confirm_cash_import(
    body: ConfirmBatchIn,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.DATA_WRITE)
    svc = CashReviewService(db)
    try:
        batch = svc.confirm_import(
            business_id=ctx.business.id,
            batch_id=body.batch_id,
            expected_version=body.expected_version,
            approver_user_id=current_user.id,
            idempotency_key=idempotency_key,
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return {
        "batch_id": batch.id,
        "kind": batch.kind,
        "status": batch.status,
        "row_count": batch.row_count,
        "computed_total_inr": paise_to_str(batch.computed_total_paise),
        "version": batch.version,
    }


@router.post("/receipts/allocate")
def allocate_customer_receipt(
    body: AllocateReceiptIn,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.DATA_WRITE)
    svc = CashReviewService(db)
    try:
        return svc.allocate_receipt(
            business_id=ctx.business.id,
            receipt_ref=body.receipt_ref,
            invoice_ref=body.invoice_ref,
            received_date=_parse_iso_date(body.received_date, "received_date"),
            receipt_amount_paise=input_paise(body.receipt_amount_inr),
            allocated_amount_paise=input_paise(body.allocated_amount_inr),
            already_in_opening_balance=body.already_in_opening_balance,
            actor_user_id=current_user.id,
            idempotency_key=idempotency_key,
            reason=body.reason,
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc


@router.post("/receipts/split")
def split_receipt(
    body: SplitReceiptIn,
    key: str = Header(..., alias="Idempotency-Key", min_length=1, max_length=128),
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.DATA_WRITE)
    try:
        return CashReviewService(db).split_receipt(
            business_id=ctx.business.id, actor_user_id=current_user.id,
            receipt_ref=body.receipt_ref.strip(), received_date=body.received_date,
            total_paise=input_paise(body.receipt_amount_inr), request_key=key.strip(),
            already_in_opening_balance=body.already_in_opening_balance,
            lines=[(line.invoice_ref.strip(), input_paise(line.amount_inr)) for line in body.lines],
        )
    except LookupError as exc:
        raise HTTPException(404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, detail=str(exc)) from exc


@router.post("/invoices/review")
def update_invoice_review(
    body: InvoiceReviewIn, current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.FINANCIAL_APPROVE)
    try:
        return CashReviewService(db).update_invoice_review(
            business_id=ctx.business.id, actor_user_id=current_user.id,
            invoice_ref=body.invoice_ref.strip(), state=body.state,
            expected_version=body.expected_version, reason=body.reason,
        )
    except LookupError as exc:
        raise HTTPException(404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, detail=str(exc)) from exc


@router.post("/receipts/reversal-preview")
def preview_customer_reversal(
    body: ReversalPreviewIn,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.DATA_WRITE)
    if request.query_params:
        raise HTTPException(422, detail="Use the request body only. This is a read-only preview.")
    if body.business_id is not None and body.business_id != ctx.business.id:
        raise HTTPException(409, detail="Active business changed. Refresh and review the allocation.")
    svc = CashReviewService(db)
    try:
        return svc.reversal_preview(ctx.business.id, body.allocation_id, input_paise(body.expected_allocated_inr))
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AllocationChangedError as exc:
        raise HTTPException(409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc


@router.post("/receipts/reverse")
def reverse_customer_allocation(
    body: ReverseAllocationIn,
    request: Request,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.DATA_WRITE)
    if request.query_params:
        raise HTTPException(422, detail="Use the request body only. This action reverses a full allocation.")
    if body.business_id is not None and body.business_id != ctx.business.id:
        raise HTTPException(409, detail="Active business changed. Refresh and review the allocation.")
    svc = CashReviewService(db)
    try:
        return svc.reverse_allocation(
            business_id=ctx.business.id,
            allocation_id=body.allocation_id,
            expected_snapshot=body.expected_snapshot,
            expected_allocated_paise=(
                input_paise(body.expected_allocated_inr) if body.expected_allocated_inr is not None else None
            ),
            reason=body.reason,
            actor_user_id=current_user.id,
            reversal_date=_parse_iso_date(body.reversal_date, "reversal_date") if body.reversal_date else None,
            idempotency_key=idempotency_key,
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AllocationChangedError as exc:
        raise HTTPException(409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc


@router.post("/promises")
def record_payment_promise(
    body: RecordPromiseIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.DATA_WRITE)
    svc = CashReviewService(db)
    try:
        prom = svc.record_promise(
            business_id=ctx.business.id,
            promise_ref=body.promise_ref,
            invoice_ref=body.invoice_ref,
            promised_date=_parse_iso_date(body.promised_date, "promised_date"),
            promised_amount_paise=input_paise(body.promised_amount_inr),
            author_user_id=current_user.id,
            evidence_note=body.evidence_note,
            status=body.status,
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return {
        "promise_ref": prom.promise_ref,
        "invoice_ref": body.invoice_ref,
        "promised_date": prom.promised_date.isoformat(),
        "promised_inr": paise_to_str(prom.promised_amount_paise),
        "status": prom.status,
        "history": prom.history_json,
    }


@router.get("/holds")
def list_invoice_holds(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.DATA_VIEW)
    states = list(
        db.scalars(
            select(InvoiceReviewState).where(InvoiceReviewState.business_id == ctx.business.id)
        ).all()
    )
    promises = list(
        db.scalars(select(PaymentPromise).where(PaymentPromise.business_id == ctx.business.id)).all()
    )
    obligations = list(
        db.scalars(select(CashObligation).where(CashObligation.business_id == ctx.business.id)).all()
    )
    return {
        "review_states": [
            {
                "invoice_ref": s.invoice_ref,
                "buyer_alias": s.buyer_alias,
                "review_state": s.review_state,
                "hold_reason": s.hold_reason,
                "next_step": s.next_step,
                "version": s.version,
            }
            for s in states
        ],
        "promises": [
            {
                "promise_ref": p.promise_ref,
                "promised_date": p.promised_date.isoformat(),
                "promised_inr": paise_to_str(p.promised_amount_paise),
                "status": p.status,
            }
            for p in promises
        ],
        "obligations_count": len(obligations),
    }


@router.post("/follow-ups/propose")
def propose_follow_up(
    body: ProposeFollowUpIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.FINANCIAL_REQUEST)
    svc = CashReviewService(db)
    try:
        return svc.propose_follow_up_task(
            business_id=ctx.business.id,
            invoice_ref=body.invoice_ref,
            assignee_user_id=body.assignee_user_id,
            requester_user_id=current_user.id,
            draft_message=body.draft_message,
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc


@router.post("/follow-ups/{approval_id}/transition")
def transition_follow_up(
    approval_id: int,
    body: TransitionFollowUpIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.FINANCIAL_APPROVE)
    svc = CashReviewService(db)
    try:
        return svc.transition_follow_up_approval(
            business_id=ctx.business.id,
            approval_id=approval_id,
            action=body.action,
            actor_user_id=current_user.id,
            reason=body.reason,
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc


@router.post("/outcomes/check-completed")
def log_completed_check(
    body: CompleteCheckIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.DATA_WRITE)
    from app.models.accounts_receivable import ARInvoice

    inv = db.scalar(
        select(ARInvoice).where(
            ARInvoice.business_id == ctx.business.id,
            ARInvoice.invoice_number == body.invoice_ref,
        )
    )
    if not inv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice '{body.invoice_ref}' not found in active business.",
        )
    evt_date = _parse_iso_date(body.event_date, "event_date") if body.event_date else datetime.now(IST).date()
    db.add(
        FollowUpOutcomeEvent(
            business_id=ctx.business.id,
            ar_invoice_id=inv.id,
            invoice_ref=body.invoice_ref,
            event_type="CHECK_COMPLETED",
            amount_paise=0,
            event_date=evt_date,
            note=body.note or "Internal check completed (no cash received)",
            actor_user_id=current_user.id,
        )
    )
    db.commit()
    return {"recorded": True, "cash_collected_inr": "0.00", "invoice_ref": body.invoice_ref}


@router.get("/outcomes")
def get_cash_outcomes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.DATA_VIEW)
    svc = CashReviewService(db)
    return svc.get_outcomes_reconciliation(business_id=ctx.business.id)


@router.get("/invoices")
def list_cash_invoices(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.DATA_VIEW)
    invs = list(
        db.scalars(
            select(ARInvoice)
            .where(ARInvoice.business_id == ctx.business.id)
            .order_by(ARInvoice.due_date.asc(), ARInvoice.invoice_number.asc())
        ).all()
    )
    buyer_codes = dict(db.execute(select(CashBuyerLink.invoice_id, CashBuyerLink.buyer_code)
                                  .where(CashBuyerLink.business_id == ctx.business.id)).all())
    rev_map = {
        r.ar_invoice_id: r
        for r in db.scalars(
            select(InvoiceReviewState).where(InvoiceReviewState.business_id == ctx.business.id)
        ).all()
    }
    return {
        "can_review": Permission.FINANCIAL_APPROVE in ROLE_PERMISSIONS.get(ctx.role, set()),
        "can_allocate": Permission.DATA_WRITE in ROLE_PERMISSIONS.get(ctx.role, set()),
        "invoices": [
            {
                "id": inv.id,
                "invoice_ref": inv.invoice_number,
                "customer_name": inv.customer_name,
                "buyer_code": buyer_codes.get(inv.id),
                "gross_inr": paise_to_str(to_paise(inv.gross_amount)),
                "paid_inr": paise_to_str(to_paise(inv.amount_paid)),
                "outstanding_inr": paise_to_str(to_paise(inv.outstanding_balance)),
                "status": inv.status,
                "invoice_date": inv.invoice_date.isoformat(),
                "due_date": inv.due_date.isoformat(),
                "review_state": rev_map[inv.id].review_state if inv.id in rev_map else "OPEN",
                "hold_reason": rev_map[inv.id].hold_reason if inv.id in rev_map else None,
                "next_step": rev_map[inv.id].next_step if inv.id in rev_map else None,
                "review_version": rev_map[inv.id].version if inv.id in rev_map else 1,
            }
            for inv in invs
        ]
    }


@router.get("/obligations")
def list_cash_obligations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.DATA_VIEW)
    rows = list(
        db.scalars(
            select(CashObligation)
            .where(CashObligation.business_id == ctx.business.id)
            .order_by(CashObligation.due_date.asc(), CashObligation.obligation_ref.asc())
        ).all()
    )
    return {
        "obligations": [
            {
                "obligation_ref": o.obligation_ref,
                "description": o.description,
                "category": o.category,
                "due_date": o.due_date.isoformat(),
                "amount_inr": paise_to_str(int(o.amount_paise)),
                "state": o.state,
                "source_ref": o.source_ref,
            }
            for o in rows
        ]
    }


@router.get("/allocations")
def list_receipt_allocations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.DATA_VIEW)
    allocs = list(
        db.scalars(
            select(ARPaymentAllocation)
            .where(ARPaymentAllocation.business_id == ctx.business.id)
            .order_by(ARPaymentAllocation.id.desc())
        ).all()
    )
    pay_map = {
        p.id: p
        for p in db.scalars(
            select(CustomerPayment).where(CustomerPayment.business_id == ctx.business.id)
        ).all()
    }
    inv_map = {
        i.id: i
        for i in db.scalars(
            select(ARInvoice).where(ARInvoice.business_id == ctx.business.id)
        ).all()
    }
    events = list(
        db.scalars(
            select(ReceiptAllocationEvent)
            .where(ReceiptAllocationEvent.business_id == ctx.business.id)
            .order_by(ReceiptAllocationEvent.id.desc())
        ).all()
    )
    return {
        "allocations": [
            {
                "allocation_id": a.id,
                "receipt_ref": pay_map[a.payment_id].payment_reference if a.payment_id in pay_map else str(a.payment_id),
                "invoice_ref": inv_map[a.invoice_id].invoice_number if a.invoice_id in inv_map else str(a.invoice_id),
                "allocated_inr": paise_to_str(to_paise(a.allocated_amount)),
                "status": a.status,
                "allocated_at": a.allocated_at.isoformat() if a.allocated_at else None,
            }
            for a in allocs
        ],
        "payments": [
            {
                "receipt_ref": p.payment_reference,
                "payment_date": p.payment_date.isoformat(),
                "amount_inr": paise_to_str(to_paise(p.amount)),
                "unallocated_inr": paise_to_str(to_paise(p.unallocated_balance)),
                "status": p.status,
            }
            for p in pay_map.values()
        ],
        "events": [
            {
                "id": e.id,
                "event_type": e.event_type,
                "amount_inr": paise_to_str(int(e.amount_paise)),
                "already_in_opening_balance": bool(e.already_in_opening_balance),
                "event_date": e.event_date.isoformat(),
                "reason": e.reason,
            }
            for e in events
        ],
    }


@router.get("/imports")
def list_cash_imports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = _ctx(current_user, db, Permission.DATA_VIEW)
    batches = list(
        db.scalars(
            select(CashImportBatch)
            .where(CashImportBatch.business_id == ctx.business.id)
            .order_by(CashImportBatch.id.desc())
        ).all()
    )
    return {
        "batches": [
            {
                "batch_id": b.id,
                "kind": b.kind,
                "filename": b.filename,
                "file_hash": b.file_hash,
                "row_count": b.row_count,
                "computed_total_inr": paise_to_str(int(b.computed_total_paise)),
                "control_total_inr": paise_to_str(int(b.control_total_paise)) if b.control_total_paise is not None else None,
                "status": b.status,
                "version": b.version,
                "issues": b.issues_json or [],
                "created_at": b.created_at.isoformat() if b.created_at else None,
            }
            for b in batches
        ]
    }


@router.get("/follow-ups")
def list_cash_follow_ups(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    import json as _json

    ctx = _ctx(current_user, db, Permission.DATA_VIEW)
    approvals = list(
        db.scalars(
            select(ApprovalRequest)
            .where(
                ApprovalRequest.business_id == ctx.business.id,
                ApprovalRequest.entity_type == ApprovalEntityType.ACTION_ITEM.value,
            )
            .order_by(ApprovalRequest.id.desc())
        ).all()
    )
    out = []
    for a in approvals:
        meta: dict[str, Any] = {}
        try:
            if a.description:
                meta = _json.loads(a.description)
        except Exception:
            meta = {}
        task = db.get(ActionItem, int(a.entity_id)) if str(a.entity_id).isdigit() else None
        out.append(
            {
                "approval_id": a.id,
                "task_id": task.id if task else None,
                "title": a.title,
                "invoice_ref": meta.get("invoice_ref"),
                "draft_message": meta.get("draft_message", ""),
                "source_version": meta.get("source_version"),
                "outstanding_inr": paise_to_str(int(meta["outstanding_paise"])) if isinstance(meta.get("outstanding_paise"), int) else None,
                "status": a.status,
                "version": a.version,
                "decision_notes": a.decision_notes,
                "external_sending_enabled": False,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
        )
    return {"follow_ups": out, "user_role": ctx.role.value, "pilot_sending_disabled": True}


def _csv_safe(val: Any) -> str:
    s = "" if val is None else str(val)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        try:
            float(s.replace("₹", "").replace(",", "").strip())
            return s
        except ValueError:
            return f"'{s}"
    return s


def _row_ref_and_paise(row: dict[str, Any]) -> tuple[str, int]:
    ref = str(
        row.get("invoice_id")
        or row.get("invoice_ref")
        or row.get("obligation_ref")
        or row.get("source_ref")
        or row.get("receipt_id")
        or row.get("receipt_ref")
        or row.get("promise_id")
        or row.get("promise_ref")
        or ""
    ).strip()
    for pk in ("gross_paise", "amount_paise", "gross_amount_paise", "balance_paise", "outstanding_paise", "allocated_paise", "promised_paise"):
        if isinstance(row.get(pk), int):
            return ref, int(row[pk])
    for dk in ("gross_amount", "gross_inr", "amount_inr", "amount", "balance_inr", "outstanding_inr"):
        if row.get(dk) is not None:
            try:
                return ref, int(to_paise(str(row[dk])))
            except Exception:
                pass
    return ref, 0


@router.get("/weekly-review/handover")
def get_weekly_handover_diff(
    response: Response,
    business_id: Optional[int] = Query(None, gt=0),
    as_of_local: Optional[str] = Query(None),
    horizon_days: int = Query(7, ge=1, le=14),
    kind: Optional[str] = Query(None, description="Optional batch kind filter, e.g. OPEN_BILLS or OBLIGATIONS"),
    format: str = Query("json", pattern="^(json|csv)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """R36 Weekly Handover Diff Report comparing the two latest confirmed snapshots.

    Reconciles every summary total to compute_weekly_review() with AI disabled.
    Returns ``has_comparison: false`` when fewer than two confirmed batches of a
    compatible kind exist. Minimal buyer identifiers only; no auto-emailing.
    """
    import csv as _csv
    import io as _io
    from fastapi.responses import StreamingResponse

    ctx = _ctx(current_user, db, Permission.DATA_VIEW)
    if business_id is not None and business_id != ctx.business.id:
        raise HTTPException(409, detail="Active business changed. Refresh your workspace.")
    response.headers["Cache-Control"] = "private, no-store"
    svc = CashReviewService(db)
    try:
        payload = svc.compute_handover_report(
            business_id=ctx.business.id,
            as_of_local=as_of_local,
            horizon_days=horizon_days,
            kind=kind,
        )
    except ValueError as exc:
        raise HTTPException(422, detail=str(exc)) from exc
    review = payload["reconciled_dashboard_summary"]
    changed_entries = payload["changed_entries"]
    overdue_balances = payload["overdue_balances"]
    partial_receipts = payload["partial_receipts_and_reversals"]

    if format == "csv":
        buf = _io.StringIO()
        writer = _csv.writer(buf)
        writer.writerow(["section", "ref", "detail", "prior_inr", "latest_inr", "delta_inr"])
        writer.writerow(["SUMMARY", "opening", _csv_safe(review.get("opening_as_of") or review.get("as_of")), "", _csv_safe(review.get("opening")), ""])
        writer.writerow(["SUMMARY", "record_basis", "LATEST_RECORDED", "", "", ""])
        writer.writerow(["SUMMARY", "latest_receipt_date", _csv_safe(review.get("latest_receipt_date") or ""), "", "", ""])
        fg = review.get("first_gap")
        writer.writerow(["SUMMARY", "first_gap", _csv_safe(fg["day"] if fg else "none"), "", _csv_safe(fg["amount"] if fg else "0.00"), ""])
        pfg = payload.get("prior_first_gap")
        if pfg:
            writer.writerow(["SUMMARY", "prior_first_gap", _csv_safe(pfg["day"]), _csv_safe(pfg["amount"]), _csv_safe(fg["amount"] if fg else "0.00"), _csv_safe(payload.get("gap_delta_inr"))])
        writer.writerow(["SUMMARY", "active_holds", _csv_safe(",".join(payload.get("active_holds", []))), "", "", ""])
        writer.writerow(["SUMMARY", "exclusions_promises", _csv_safe(",".join(review.get("promises_excluded", []))), "", "", ""])
        for ri in payload.get("receipt_impact_comparison", []):
            writer.writerow(["RECEIPT_IMPACT", _csv_safe(ri["invoice_ref"]), "OPEN_BALANCE_BEFORE_AFTER", _csv_safe(ri["prior_open_inr"]), _csv_safe(ri["latest_open_inr"]), _csv_safe(ri["net_receipt_inr"])])
        for ch in changed_entries:
            writer.writerow(["DIFF", _csv_safe(ch["ref"]), _csv_safe(f"{ch.get('kind','')}:{ch['change_type']}"), _csv_safe(ch["prior_inr"]), _csv_safe(ch["latest_inr"]), _csv_safe(ch["delta_inr"])])
        for ov in overdue_balances:
            writer.writerow(["OVERDUE", _csv_safe(ov["invoice_ref"]), _csv_safe(ov["review_state"]), "", _csv_safe(ov["outstanding_inr"]), ""])
        for pr in partial_receipts:
            writer.writerow(["RECEIPT_EVENT", _csv_safe(pr["event_id"]), _csv_safe(pr["event_type"]), "", _csv_safe(pr["amount_inr"]), ""])
        data = buf.getvalue().encode("utf-8-sig")
        return StreamingResponse(
            _io.BytesIO(data),
            media_type="text/csv; charset=utf-8",
            headers={"Cache-Control": "private, no-store", "Content-Disposition": 'attachment; filename="weekly_handover_diff.csv"'},
        )
    return payload


router.include_router(trust_router)


class ReviewNote(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    business_id: int = Field(gt=0)
    version: int = Field(ge=0)
    reason: str = Field(min_length=5, max_length=240)


class ProposeCorrection(ReviewNote):
    action: Literal["propose"]
    allocation_id: int = Field(gt=0)
    original: str = Field(max_length=20)
    correction: str = Field(max_length=20)


class ReviewCorrection(ReviewNote):
    action: Literal["withdraw", "decline", "recommend"]
    request_id: int = Field(gt=0)


def _review_inbox(user, db, business_id):
    from app.services.finance.correction_inbox import CorrectionInbox
    ctx = _ctx(user, db, Permission.DATA_VIEW)
    if ctx.business.id != business_id:
        raise HTTPException(409, "Business changed. Refresh the workspace.")
    service = CorrectionInbox(db, ctx)
    if not (service.can_request or service.can_review):
        raise HTTPException(403, "Review access required.")
    return service


@router.get("/correction-inbox")
def correction_inbox(response: Response, business_id: int = Query(gt=0),
                     current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "private, no-store"
    return _review_inbox(current_user, db, business_id).overview_inbox()


@router.post("/correction-inbox")
def record_advisory_review(body: ProposeCorrection | ReviewCorrection, request: Request,
                           current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if request.query_params:
        raise HTTPException(422, "Only the request body is accepted.")
    svc = _review_inbox(current_user, db, body.business_id)
    try:
        return svc.write(body)
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(409, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
