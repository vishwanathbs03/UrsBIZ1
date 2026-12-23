"""Action Board API Router — Sprint 16 + R11 Business Scoping & RBAC."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.middleware.auth_deps import get_current_user
from app.models.business import Business
from app.models.collaboration import BusinessMember, MemberStatus
from app.models.user import User
from app.repositories.action_item_repository import ActionItemRepository
from app.schemas.action_board import (
    ActionBoardResponse,
    ActionItemCreate,
    ActionItemOut,
    ActionItemUpdate,
)
from app.services.action_board_service import ActionBoardService
from app.services.rbac_service import BusinessContext, Permission, RBACService
from app.utils.database import get_db

router = APIRouter(prefix="/action-board", tags=["action-board"])


def _resolve_optional_board_context(
    current_user: User, db: Session
) -> BusinessContext | None:
    """Resolve active BusinessContext when user owns/belongs to a business.

    If ``active_business_id`` is explicitly set, strict RBAC membership validation
    runs (raising 404/403 if inaccessible or removed). If unset and the user has
    neither owned businesses nor active memberships, returns ``None`` so
    general personal tasks work pre-onboarding while financial tasks are blocked.
    """
    if current_user.active_business_id is not None:
        return RBACService.resolve_active_business(user=current_user, db=db)

    has_owned = (
        db.query(Business.id).filter(Business.owner_id == current_user.id).first()
        is not None
    )
    has_member = (
        db.query(BusinessMember.id)
        .filter(
            BusinessMember.user_id == current_user.id,
            BusinessMember.status == MemberStatus.ACTIVE.value,
        )
        .first()
        is not None
    )
    if has_owned or has_member:
        return RBACService.resolve_active_business(user=current_user, db=db)
    return None


def _assert_target_business_access(
    db: Session,
    current_user: User,
    target_business_id: int,
    required_permission: Permission,
) -> BusinessContext:
    biz = db.query(Business).filter(Business.id == target_business_id).first()
    if biz is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Business id={target_business_id} not found.",
        )
    role = RBACService.get_user_business_role(db, current_user.id, biz)
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: active membership in the target business is required.",
        )
    RBACService.check_permission(role, required_permission)
    return BusinessContext(business=biz, user=current_user, role=role)


def _validate_assignee_membership(
    db: Session, business_id: int | None, assignee_user_id: int | None
) -> None:
    if assignee_user_id is None:
        return
    if business_id is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Tasks without an active business cannot be assigned to team members.",
        )
    biz = db.query(Business).filter(Business.id == business_id).first()
    if biz is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Business id={business_id} not found.",
        )
    role = RBACService.get_user_business_role(db, assignee_user_id, biz)
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Assignee must be the business owner or an active member of this business.",
        )


@router.get(
    "",
    response_model=ActionBoardResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Action Board items and summary metrics scoped to active business",
)
def get_action_board(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActionBoardResponse:
    ctx = _resolve_optional_board_context(current_user, db)
    if ctx is not None:
        RBACService.check_permission(ctx.role, Permission.DATA_VIEW)
    service = ActionBoardService(ActionItemRepository(db))
    return service.get_board(
        current_user.id, business_id=ctx.business.id if ctx else None
    )


@router.get(
    "/unassigned",
    response_model=ActionBoardResponse,
    status_code=status.HTTP_200_OK,
    summary="List private unassigned legacy tasks owned by current user only",
)
def get_unassigned_action_board(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActionBoardResponse:
    service = ActionBoardService(ActionItemRepository(db))
    return service.get_unassigned_board(current_user.id)


@router.get(
    "/export",
    status_code=status.HTTP_200_OK,
    summary="Export active-business Action Board tasks as formula-safe CSV",
)
def export_action_board_csv(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    ctx = _resolve_optional_board_context(current_user, db)
    if ctx is not None:
        RBACService.check_permission(ctx.role, Permission.DATA_VIEW)
        RBACService.check_permission(ctx.role, Permission.REPORTS_DOWNLOAD)
    service = ActionBoardService(ActionItemRepository(db))
    csv_body = service.export_board_csv(
        current_user.id, business_id=ctx.business.id if ctx else None
    )
    return Response(
        content=csv_body,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="action_board.csv"'},
    )


@router.get(
    "/{item_id}",
    response_model=ActionItemOut,
    status_code=status.HTTP_200_OK,
    summary="Retrieve a single Action Board task enforcing active business and membership",
)
def get_action_task(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActionItemOut:
    ctx = _resolve_optional_board_context(current_user, db)
    repo = ActionItemRepository(db)
    raw = repo.get_raw(item_id)
    if raw is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action item not found")

    if raw.business_id is None:
        if raw.owner_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action item not found")
        if ctx is not None:
            # Ambiguous/unassigned owner records stay out of active-business detail scope
            # unless queried via /unassigned when active business is checked.
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action item not found in active business")
        return ActionBoardService._to_out(raw)

    _assert_target_business_access(db, current_user, raw.business_id, Permission.DATA_VIEW)
    if ctx is None or ctx.business.id != raw.business_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action item not found in active business")
    return ActionBoardService._to_out(raw)


@router.post(
    "",
    response_model=ActionItemOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new Action Board task",
)
def create_action_task(
    payload: ActionItemCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActionItemOut:
    ctx = _resolve_optional_board_context(current_user, db)
    if payload.business_id is not None:
        target_ctx = _assert_target_business_access(
            db, current_user, payload.business_id, Permission.DATA_WRITE
        )
        effective_biz_id: int | None = target_ctx.business.id
        task_owner_id = target_ctx.business.owner_id
    elif ctx is not None:
        RBACService.check_permission(ctx.role, Permission.DATA_WRITE)
        effective_biz_id = ctx.business.id
        task_owner_id = current_user.id
    else:
        effective_biz_id = None
        task_owner_id = current_user.id

    _validate_assignee_membership(db, effective_biz_id, payload.assigned_to_user_id)

    service = ActionBoardService(ActionItemRepository(db))
    try:
        return service.create_task(
            task_owner_id, payload, business_id=effective_biz_id
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc


@router.patch(
    "/{item_id}",
    response_model=ActionItemOut,
    status_code=status.HTTP_200_OK,
    summary="Update an existing Action Board task",
)
def update_action_task(
    item_id: int,
    payload: ActionItemUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActionItemOut:
    ctx = _resolve_optional_board_context(current_user, db)
    repo = ActionItemRepository(db)
    raw = repo.get_raw(item_id)
    if raw is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action item not found")

    if raw.business_id is not None:
        _assert_target_business_access(db, current_user, raw.business_id, Permission.DATA_WRITE)
        if ctx is None or ctx.business.id != raw.business_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action item not found in active business")
        active_biz_id: int | None = raw.business_id
    else:
        if raw.owner_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action item not found")
        active_biz_id = None

    if "business_id" in payload.model_fields_set and payload.business_id is not None:
        _assert_target_business_access(db, current_user, payload.business_id, Permission.DATA_WRITE)
        next_biz_id: int | None = payload.business_id
    else:
        next_biz_id = active_biz_id

    if "assigned_to_user_id" in payload.model_fields_set:
        _validate_assignee_membership(db, next_biz_id, payload.assigned_to_user_id)

    service = ActionBoardService(repo)
    try:
        updated = service.update_task(
            current_user.id, item_id, payload, business_id=active_biz_id
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action item not found")
    return updated


@router.delete(
    "/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an Action Board task",
)
def delete_action_task(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    ctx = _resolve_optional_board_context(current_user, db)
    repo = ActionItemRepository(db)
    raw = repo.get_raw(item_id)
    if raw is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action item not found")

    if raw.business_id is not None:
        _assert_target_business_access(db, current_user, raw.business_id, Permission.DATA_WRITE)
        if ctx is None or ctx.business.id != raw.business_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action item not found in active business")
        active_biz_id: int | None = raw.business_id
    else:
        if raw.owner_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action item not found")
        active_biz_id = None

    service = ActionBoardService(repo)
    success = service.delete_task(current_user.id, item_id, business_id=active_biz_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action item not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
