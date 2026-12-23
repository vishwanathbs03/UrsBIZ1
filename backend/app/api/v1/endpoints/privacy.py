"""Self-Serve Privacy Export & Withdrawal Request Endpoints (R37).

Scoped strictly to the authenticated user's active business via RBACService.
Excludes credentials, tokens, raw environment values, legacy NULL chat rows,
and other businesses' records. Automated purging of append-only financial/audit
logs is intentionally NOT performed; counsel review remains pending.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.middleware.auth_deps import get_current_user
from app.models.accounts_receivable import ARInvoice
from app.models.action_item import ActionItem
from app.models.cash_review import (
    CashBuyerLink,
    CashControlEvent,
    CashImportBatch,
    CashObligation,
    CashOpeningBalance,
    FollowUpOutcomeEvent,
    InvoiceReviewState,
    PaymentPromise,
    ReceiptAllocationEvent,
)
from app.models.chat import ChatSession
from app.models.sales import SalesUpload
from app.models.user import User
from app.services.finance.weekly_cash_review import paise_to_str
from app.services.rbac_service import ROLE_PERMISSIONS, Permission, RBACService
from app.utils.database import get_db

router = APIRouter(prefix="/privacy", tags=["privacy"])


class WithdrawalRequestIn(BaseModel):
    request_type: Literal[
        "data_access",
        "data_export",
        "correction",
        "data_withdrawal",
        "account_deletion",
        "support",
    ] = "data_withdrawal"
    reason: str = Field(..., min_length=5, max_length=500)


class ResolvePrivacyRequestIn(BaseModel):
    resolution_note: str = Field(..., min_length=5, max_length=400)
    action_taken: Literal[
        "export_provided",
        "correction_applied",
        "access_revoked",
        "deferred_retention",
        "support_answered",
        "no_action_needed",
        "manual_review_logged",
    ] = "manual_review_logged"
    outcome: Literal[
        "completed_manually",
        "partially_fulfilled_audit_retained",
        "retained_pending_counsel",
        "denied",
        "audit_retained_manual_only",
    ] = "audit_retained_manual_only"


PRIVACY_RETENTION_SUMMARY: list[dict[str, str]] = [
    {
        "category": "Business profile & memberships",
        "storage": "PostgreSQL (businesses, business_members)",
        "who_can_view": "Active members scoped to business; Owner/Admin manage members",
        "retention": "While business is active; provisional pending counsel review",
    },
    {
        "category": "Sales uploads & transactions",
        "storage": "PostgreSQL (sales_uploads, sales_transactions)",
        "who_can_view": "Active members with DATA_VIEW",
        "retention": "Retained for period reconciliation; statutory period pending counsel review",
    },
    {
        "category": "Cash review, obligations, invoices & allocation events",
        "storage": "PostgreSQL (cash_*, ar_*, receipt_allocation_events, follow_up_outcome_events)",
        "who_can_view": "Active members with DATA_VIEW; mutations/approvals require OWNER/ADMIN/MANAGER",
        "retention": "Append-only events retained for ledger integrity (no automated purge)",
    },
    {
        "category": "Cash corrections, buyer IDs and period history",
        "storage": "cash_control_events and cash_buyer_links",
        "who_can_view": "Buyer IDs and closed dates are business scoped. Review history requires financial request or approval rights.",
        "retention": "Retained for review pending policy. Comparison files are processed for the current request only.",
    },
    {
        "category": "Generated reports (PDF/CSV/XLSX) & report audit",
        "storage": "REPORTS_STORAGE_DIR/<business_id>/ + PostgreSQL (business_reports, business_report_audits)",
        "who_can_view": "Active members with REPORTS_DOWNLOAD; archive requires DATA_DELETE",
        "retention": "90-day metadata expiry field; soft-archive keeps audit log",
    },
    {
        "category": "Business-scoped chat sessions",
        "storage": "PostgreSQL (chat_sessions, chat_messages)",
        "who_can_view": "Owning user while active member of business (NULL legacy rows excluded)",
        "retention": "Retained until session deletion; automated purge pending policy",
    },
    {
        "category": "Privacy & support request logs",
        "storage": "PostgreSQL (action_items, task_scope='privacy_request')",
        "who_can_view": "Active members with DATA_VIEW; resolution requires BUSINESS_DELETE",
        "retention": "Append-only resolution note; original reason never erased",
    },
]


@router.get("/notice")
def get_privacy_notice_metadata() -> dict[str, Any]:
    """Return structured privacy notice, retention, visibility, and open policy items (no legal claim)."""
    return {
        "notice_version": "pilot-draft-2026-12",
        "legal_review_status": "PENDING_QUALIFIED_REVIEW",
        "retention_policy_status": "PROVISIONAL_PENDING_COUNSEL",
        "external_messaging_enabled": False,
        "automated_purge_enabled": False,
        "retention_inventory": PRIVACY_RETENTION_SUMMARY,
        "open_policy_decisions": [
            "Qualified legal counsel sign-off on privacy notice wording and jurisdiction terms",
            "Final statutory retention periods for tax/accounting ledgers vs export files",
            "Designated grievance officer name, email, and SLA response target",
            "Data-residency and sub-processor disclosure for optional external LLM providers",
            "Legacy unassigned (business_id=NULL) chat session retention/migration policy",
        ],
    }


@router.get("/export")
def export_active_business_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return a JSON export of the active business's records (secrets excluded)."""
    ctx = RBACService.resolve_active_business(user=current_user, db=db)
    RBACService.check_permission(ctx.role, Permission.REPORTS_DOWNLOAD)
    biz = ctx.business

    sales_uploads = list(
        db.scalars(
            select(SalesUpload)
            .where(SalesUpload.business_id == biz.id)
            .order_by(SalesUpload.id.asc())
        ).all()
    )
    openings = list(
        db.scalars(
            select(CashOpeningBalance)
            .where(CashOpeningBalance.business_id == biz.id)
            .order_by(CashOpeningBalance.id.asc())
        ).all()
    )
    obligations = list(
        db.scalars(
            select(CashObligation)
            .where(CashObligation.business_id == biz.id)
            .order_by(CashObligation.due_date.asc(), CashObligation.id.asc())
        ).all()
    )
    invoices = list(
        db.scalars(
            select(ARInvoice)
            .where(ARInvoice.business_id == biz.id)
            .order_by(ARInvoice.id.asc())
        ).all()
    )
    review_states = {
        rs.ar_invoice_id: rs
        for rs in db.scalars(
            select(InvoiceReviewState).where(InvoiceReviewState.business_id == biz.id)
        ).all()
    }
    promises = list(
        db.scalars(
            select(PaymentPromise)
            .where(PaymentPromise.business_id == biz.id)
            .order_by(PaymentPromise.id.asc())
        ).all()
    )
    alloc_events = list(
        db.scalars(
            select(ReceiptAllocationEvent)
            .where(ReceiptAllocationEvent.business_id == biz.id)
            .order_by(ReceiptAllocationEvent.id.asc())
        ).all()
    )
    outcome_events = list(
        db.scalars(
            select(FollowUpOutcomeEvent)
            .where(FollowUpOutcomeEvent.business_id == biz.id)
            .order_by(FollowUpOutcomeEvent.id.asc())
        ).all()
    )
    import_batches = list(
        db.scalars(
            select(CashImportBatch)
            .where(CashImportBatch.business_id == biz.id)
            .order_by(CashImportBatch.id.asc())
        ).all()
    )
    # Strictly business-scoped chat sessions (never include NULL or other business IDs).
    chat_sessions = list(
        db.scalars(
            select(ChatSession)
            .where(
                ChatSession.owner_id == current_user.id,
                ChatSession.business_id == biz.id,
            )
            .order_by(ChatSession.id.asc())
        ).all()
    )

    buyer_codes = dict(db.execute(select(CashBuyerLink.invoice_id, CashBuyerLink.buyer_code)
                                   .where(CashBuyerLink.business_id == biz.id)).all())
    can_review_history = (ctx.has_permission(Permission.FINANCIAL_REQUEST)
                          or ctx.has_permission(Permission.FINANCIAL_APPROVE))
    controls = db.scalars(select(CashControlEvent).where(
        CashControlEvent.business_id == biz.id).order_by(CashControlEvent.id)) if can_review_history else []
    inv_ref_by_id = {inv.id: inv.invoice_number for inv in invoices}
    return {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "legal_review_status": "PENDING_QUALIFIED_REVIEW",
        "retention_policy_status": "PROVISIONAL_PENDING_COUNSEL",
        "immutable_audit_note": (
            "Append-only financial allocation and audit logs are retained for ledger integrity "
            "even when a data withdrawal request is submitted. No secrets, passwords, tokens, "
            "or unassigned legacy chats are included."
        ),
        "business": {
            "id": biz.id,
            "legal_name": biz.legal_name,
            "industry": biz.industry,
            "established_year": biz.established_year,
            "employee_count": biz.employee_count,
            "annual_revenue": float(biz.annual_revenue or 0),
            "revenue_currency": biz.revenue_currency,
        },
        "sales_uploads": [
            {
                "id": u.id,
                "filename": u.filename,
                "row_count": getattr(u, "row_count", None),
                "status": getattr(u, "status", None),
                "created_at": u.created_at.isoformat() if u.created_at else None,
            }
            for u in sales_uploads
        ],
        "cash_control_history_included": can_review_history,
        "cash_control_history": [
            {
                "id": e.id, "action": e.action, "source_ref": e.source_ref, "request_id": e.request_id,
                "through_date": e.through_date.isoformat() if e.through_date else None,
                "before_inr": paise_to_str(e.before_paise) if e.before_paise is not None else None,
                "after_inr": paise_to_str(e.after_paise) if e.after_paise is not None else None,
                "created_at": e.created_at.isoformat(),
            }
            for e in controls
        ],
        "cash_opening_balances": [
            {
                "source_ref": o.source_ref,
                "as_of_local": o.as_of_local,
                "balance_inr": paise_to_str(int(o.balance_paise)),
                "status": o.status,
            }
            for o in openings
        ],
        "cash_obligations": [
            {
                "obligation_ref": o.obligation_ref,
                "category": o.category,
                "due_date": o.due_date.isoformat(),
                "amount_inr": paise_to_str(int(o.amount_paise)),
                "state": o.state,
            }
            for o in obligations
        ],
        "invoices": [
            {
                "invoice_ref": inv.invoice_number,
                "buyer_id": buyer_codes.get(inv.id),
                "due_date": inv.due_date.isoformat() if inv.due_date else None,
                "gross_inr": str(inv.gross_amount),
                "outstanding_inr": str(inv.outstanding_balance),
                "review_state": review_states[inv.id].review_state if inv.id in review_states else "OPEN",
            }
            for inv in invoices
        ],
        "payment_promises": [
            {
                "promise_ref": p.promise_ref,
                "invoice_ref": inv_ref_by_id.get(p.ar_invoice_id),
                "promised_date": p.promised_date.isoformat(),
                "promised_amount_inr": paise_to_str(int(p.promised_amount_paise)),
                "status": p.status,
            }
            for p in promises
        ],
        "receipt_allocation_events": [
            {
                "id": e.id,
                "event_type": e.event_type,
                "amount_inr": paise_to_str(int(e.amount_paise)),
                "already_in_opening_balance": bool(e.already_in_opening_balance),
                "event_date": e.event_date.isoformat(),
                "reason": e.reason,
            }
            for e in alloc_events
        ],
        "follow_up_outcome_events": [
            {
                "id": e.id,
                "invoice_ref": e.invoice_ref,
                "event_type": e.event_type,
                "amount_inr": paise_to_str(int(e.amount_paise)) if e.amount_paise is not None else None,
                "event_date": e.event_date.isoformat(),
            }
            for e in outcome_events
        ],
        "cash_import_batches": [
            {
                "batch_id": b.id,
                "kind": b.kind,
                "filename": b.filename,
                "status": b.status,
                "row_count": b.row_count,
                "computed_total_inr": paise_to_str(int(b.computed_total_paise)),
            }
            for b in import_batches
        ],
        "chat_sessions": [
            {
                "id": s.id,
                "title": s.title,
                "message_count": s.message_count,
                "updated_at": s.updated_at.isoformat() if s.updated_at else None,
            }
            for s in chat_sessions
        ],
    }


@router.post("/withdrawal-requests", status_code=status.HTTP_201_CREATED)
def submit_withdrawal_request(
    payload: WithdrawalRequestIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Record a manual-review privacy access, export, correction, withdrawal, deletion, or support request."""
    ctx = RBACService.resolve_active_business(user=current_user, db=db)
    if payload.request_type in ("data_withdrawal", "account_deletion"):
        RBACService.check_permission(ctx.role, Permission.BUSINESS_DELETE)
    else:
        RBACService.check_permission(ctx.role, Permission.DATA_VIEW)
    item = ActionItem(
        owner_id=current_user.id,
        business_id=ctx.business.id,
        task_scope="privacy_request",
        title=f"Privacy request: {payload.request_type}",
        description=payload.reason.strip(),
        category="Privacy Review",
        priority="High",
        is_completed=False,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {
        "request_id": item.id,
        "business_id": ctx.business.id,
        "request_type": payload.request_type,
        "reason": item.description,
        "status": "LOGGED_PENDING_MANUAL_REVIEW",
        "automated_purge_executed": False,
        "legal_review_pending": True,
        "immutable_audit_note": (
            "Logged for human operator and counsel review. Append-only audit logs and financial "
            "records are NOT automatically deleted."
        ),
        "created_at": item.created_at.isoformat() if item.created_at else None,
    }


@router.post("/withdrawal-requests/{request_id}/resolve")
def resolve_withdrawal_request(
    request_id: int,
    payload: ResolvePrivacyRequestIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Resolve a logged privacy/support request while preserving the original reason and audit record."""
    ctx = RBACService.resolve_active_business(user=current_user, db=db)
    RBACService.check_permission(ctx.role, Permission.BUSINESS_DELETE)
    item = db.scalar(
        select(ActionItem).where(
            ActionItem.id == request_id,
            ActionItem.business_id == ctx.business.id,
            ActionItem.task_scope == "privacy_request",
        )
    )
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Privacy request {request_id} not found for active business.",
        )
    now_iso = datetime.now(timezone.utc).isoformat()
    note_clean = payload.resolution_note.strip()
    action_taken = payload.action_taken
    outcome = payload.outcome
    audit_suffix = (
        f"\n[RESOLVED {now_iso} by user {current_user.id} | action={action_taken} | outcome={outcome}] {note_clean}"
    )
    if item.is_completed:
        existing_desc = item.description or ""
        ex_action, ex_outcome = _extract_action_outcome(existing_desc)
        return {
            "request_id": item.id,
            "business_id": ctx.business.id,
            "status": "RESOLVED_AUDIT_RETAINED",
            "already_resolved": True,
            "action_taken": ex_action,
            "outcome": ex_outcome,
            "automated_action_verified": False,
            "proof_scope": "MANUAL_OPERATOR_LOG_ONLY",
            "description": existing_desc,
            "automated_purge_executed": False,
            "legal_review_pending": True,
        }
    base_desc = (item.description or "").strip()
    combined = (base_desc + audit_suffix)[:1000]
    item.description = combined
    item.is_completed = True
    item.category = "Privacy Resolved"
    db.commit()
    db.refresh(item)
    return {
        "request_id": item.id,
        "business_id": ctx.business.id,
        "status": "RESOLVED_AUDIT_RETAINED",
        "already_resolved": False,
        "action_taken": action_taken,
        "outcome": outcome,
        "automated_action_verified": False,
        "proof_scope": "MANUAL_OPERATOR_LOG_ONLY",
        "resolution_note": note_clean,
        "resolved_at": now_iso,
        "resolved_by_user_id": current_user.id,
        "description": item.description,
        "automated_purge_executed": False,
        "legal_review_pending": True,
        "immutable_audit_note": (
            "Original request reason, operator action_taken, outcome, and resolution note are retained in history. "
            "Marking a request resolved is an administrative log only and does NOT by itself prove automated export, "
            "correction, withdrawal, or deletion."
        ),
    }


def _extract_action_outcome(desc: str) -> tuple[str | None, str | None]:
    """Parse structured action/outcome tokens from an append-only privacy resolution marker."""
    import re

    marker = "\n[RESOLVED "
    if marker not in desc:
        return None, None
    resolved_part = desc.split(marker, 1)[1].split("]", 1)[0]
    m_act = re.search(r"action=([a-z_]+)", resolved_part)
    m_out = re.search(r"outcome=([a-z_]+)", resolved_part)
    return (
        m_act.group(1) if m_act else "manual_review_logged",
        m_out.group(1) if m_out else "audit_retained_manual_only",
    )


@router.get("/withdrawal-requests")
def list_withdrawal_requests(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ctx = RBACService.resolve_active_business(user=current_user, db=db)
    RBACService.check_permission(ctx.role, Permission.DATA_VIEW)
    items = list(
        db.scalars(
            select(ActionItem)
            .where(
                ActionItem.business_id == ctx.business.id,
                ActionItem.task_scope == "privacy_request",
            )
            .order_by(ActionItem.id.desc())
        ).all()
    )
    out = []
    for i in items:
        req_type = i.title.replace("Privacy request: ", "").strip() if i.title else "unknown"
        desc = i.description or ""
        marker = "\n[RESOLVED "
        if marker in desc:
            original_reason, resolved_part = desc.split(marker, 1)
            resolution_note = "[RESOLVED " + resolved_part
            action_taken, outcome = _extract_action_outcome(desc)
        else:
            original_reason = desc
            resolution_note = None
            action_taken, outcome = None, None
        out.append(
            {
                "request_id": i.id,
                "request_type": req_type,
                "title": i.title,
                "reason": original_reason.strip(),
                "resolution_note": resolution_note,
                "action_taken": action_taken,
                "outcome": outcome,
                "automated_action_verified": False,
                "proof_scope": "MANUAL_OPERATOR_LOG_ONLY",
                "status": "RESOLVED_AUDIT_RETAINED" if i.is_completed else "LOGGED_PENDING_MANUAL_REVIEW",
                "automated_purge_executed": False,
                "legal_review_pending": True,
                "created_at": i.created_at.isoformat() if i.created_at else None,
            }
        )
    return {
        "business_id": ctx.business.id,
        "requests": out,
        "role": ctx.role.value,
        "can_resolve": Permission.BUSINESS_DELETE in ROLE_PERMISSIONS.get(ctx.role, set()),
        "legal_review_status": "PENDING_QUALIFIED_REVIEW",
    }
