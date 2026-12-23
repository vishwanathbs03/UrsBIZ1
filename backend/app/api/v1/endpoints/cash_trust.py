"""Review and reconciliation routes under the existing weekly cash permissions."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.middleware.auth_deps import get_current_user
from app.models.user import User
from app.services.finance.cash_trust import CashTrustService
from app.services.rbac_service import RBACService
from app.utils.database import get_db

router = APIRouter(prefix="/trust")


class Control(BaseModel):
    model_config = ConfigDict(extra="forbid")
    business_id: int = Field(gt=0)
    version: int = Field(ge=0)
    reason: str = Field(min_length=5, max_length=240)


class Correction(Control):
    opening_id: int = Field(gt=0)
    previous_inr: str = Field(max_length=24)
    amount_inr: str = Field(max_length=24)


class Decision(Control):
    action: Literal["APPROVED", "DECLINED", "WITHDRAWN"]


class Period(Control):
    through_date: date | None


def active(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return CashTrustService(db, RBACService.resolve_active_business(user=user, db=db))


def invoke(svc: CashTrustService, operation, **args):
    try:
        return operation(**args)
    except (PermissionError, LookupError, ValueError, RuntimeError, IntegrityError) as exc:
        svc.db.rollback()
        if isinstance(exc, IntegrityError):
            raise HTTPException(409, "This change could not be recorded. Refresh and review it.") from exc
        code = 403 if isinstance(exc, PermissionError) else 404 if isinstance(exc, LookupError) else (
            422 if isinstance(exc, ValueError) else 409)
        raise HTTPException(code, str(exc)) from exc
    except HTTPException:
        svc.db.rollback()
        raise


@router.get("")
def overview(business_id: int, svc: CashTrustService = Depends(active)):
    if svc.biz != business_id:
        raise HTTPException(409, "The active business changed. Reload the workspace.")
    return invoke(svc, svc.overview)


@router.post("/corrections")
def request_correction(body: Correction, svc: CashTrustService = Depends(active)):
    return invoke(svc, svc.request, **body.model_dump())


@router.post("/corrections/{request_id}/decision")
def decide(request_id: int, body: Decision, svc: CashTrustService = Depends(active)):
    return invoke(svc, svc.decide, request_id=request_id, **body.model_dump())


@router.post("/period")
def period(body: Period, svc: CashTrustService = Depends(active)):
    return invoke(svc, svc.period, **body.model_dump())


@router.post("/compare")
async def compare(business_id: int = Form(...), start: date = Form(...), end: date = Form(...),
                  file: UploadFile = File(...), svc: CashTrustService = Depends(active)):
    if svc.biz != business_id:
        raise HTTPException(409, "The active business changed. Reload the workspace.")
    limit = 5 * 1024 * 1024
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, "Select a receipt file up to 5 MB.")
    return invoke(svc, svc.compare, data=data, filename=file.filename or "", start=start, end=end)
