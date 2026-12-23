"""Action Board Service layer with strict business scoping and formula-safe CSV export."""

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from app.models.action_item import ActionItem
from app.repositories.action_item_repository import ActionItemRepository, _UNSET
from app.schemas.action_board import (
    ActionBoardResponse,
    ActionBoardSummary,
    ActionItemCreate,
    ActionItemOut,
    ActionItemUpdate,
)


def _csv_safe(val: object) -> str:
    s = "" if val is None else str(val)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s


class ActionBoardService:
    """Service layer managing Action Board CRUD and summary calculations."""

    def __init__(self, repo: ActionItemRepository) -> None:
        self._repo = repo

    @staticmethod
    def _to_out(item: ActionItem) -> ActionItemOut:
        return ActionItemOut(
            id=item.id,
            owner_id=item.owner_id,
            business_id=getattr(item, "business_id", None),
            task_scope=getattr(item, "task_scope", "general") or "general",
            assigned_to_user_id=getattr(item, "assigned_to_user_id", None),
            title=item.title,
            description=item.description,
            category=item.category,
            priority=item.priority,
            due_date=item.due_date,
            is_completed=item.is_completed,
        )

    @staticmethod
    def _build_board(items: list[ActionItem]) -> ActionBoardResponse:
        total = len(items)
        completed = sum(1 for i in items if i.is_completed or i.category == "Completed")
        pending = total - completed
        progress = round((completed / total * 100)) if total > 0 else 0

        summary = ActionBoardSummary(
            total_tasks=total,
            pending_tasks=pending,
            completed_tasks=completed,
            progress_pct=progress,
        )
        now_iso = datetime.now(tz=timezone.utc).isoformat()
        return ActionBoardResponse(
            generated_at=now_iso,
            summary=summary,
            items=[ActionBoardService._to_out(i) for i in items],
        )

    def get_board(self, owner_id: int, business_id: int | None = None) -> ActionBoardResponse:
        if business_id is not None:
            items = self._repo.list_by_business(business_id)
        else:
            items = self._repo.list_unassigned_by_owner(owner_id)
        return self._build_board(items)

    def get_unassigned_board(self, owner_id: int) -> ActionBoardResponse:
        return self._build_board(self._repo.list_unassigned_by_owner(owner_id))

    def create_task(
        self,
        owner_id: int,
        payload: ActionItemCreate,
        business_id: int | None = None,
    ) -> ActionItemOut:
        resolved_business_id = (
            payload.business_id if payload.business_id is not None else business_id
        )
        if payload.task_scope == "financial" and resolved_business_id is None:
            raise ValueError("Financial tasks require an explicit active business link.")

        item = self._repo.create(
            owner_id=owner_id,
            business_id=resolved_business_id,
            task_scope=payload.task_scope,
            assigned_to_user_id=payload.assigned_to_user_id,
            title=payload.title,
            description=payload.description,
            category=payload.category,
            priority=payload.priority,
            due_date=payload.due_date,
        )
        return self._to_out(item)

    def get_task(
        self,
        owner_id: int,
        item_id: int,
        business_id: int | None = None,
    ) -> ActionItemOut | None:
        item = self._fetch_scoped(owner_id=owner_id, item_id=item_id, business_id=business_id)
        return self._to_out(item) if item is not None else None

    def update_task(
        self,
        owner_id: int,
        item_id: int,
        payload: ActionItemUpdate,
        business_id: int | None = None,
    ) -> ActionItemOut | None:
        item = self._fetch_scoped(owner_id=owner_id, item_id=item_id, business_id=business_id)
        if item is None:
            return None

        fields_set = payload.model_fields_set
        target_scope = payload.task_scope if payload.task_scope is not None else item.task_scope
        target_biz = (
            payload.business_id
            if "business_id" in fields_set
            else item.business_id
        )
        if target_scope == "financial" and target_biz is None:
            raise ValueError("Financial tasks require an explicit active business link.")

        updated = self._repo.update(
            item,
            title=payload.title,
            description=payload.description,
            category=payload.category,
            priority=payload.priority,
            due_date=payload.due_date,
            is_completed=payload.is_completed,
            business_id=payload.business_id if "business_id" in fields_set else _UNSET,
            task_scope=payload.task_scope,
            assigned_to_user_id=(
                payload.assigned_to_user_id
                if "assigned_to_user_id" in fields_set
                else _UNSET
            ),
        )
        return self._to_out(updated)

    def delete_task(
        self,
        owner_id: int,
        item_id: int,
        business_id: int | None = None,
    ) -> bool:
        item = self._fetch_scoped(owner_id=owner_id, item_id=item_id, business_id=business_id)
        if item is None:
            return False
        self._repo.delete(item)
        return True

    def export_board_csv(
        self, owner_id: int, business_id: int | None = None
    ) -> str:
        board = self.get_board(owner_id=owner_id, business_id=business_id)
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            "id",
            "business_id",
            "task_scope",
            "assigned_to_user_id",
            "title",
            "category",
            "priority",
            "due_date",
            "is_completed",
        ])
        for it in board.items:
            writer.writerow([
                it.id,
                it.business_id if it.business_id is not None else "",
                _csv_safe(it.task_scope),
                it.assigned_to_user_id if it.assigned_to_user_id is not None else "",
                _csv_safe(it.title),
                _csv_safe(it.category),
                _csv_safe(it.priority),
                _csv_safe(it.due_date),
                "true" if it.is_completed else "false",
            ])
        return buf.getvalue()

    def _fetch_scoped(
        self, *, owner_id: int, item_id: int, business_id: int | None
    ) -> ActionItem | None:
        item = self._repo.get_raw(item_id)
        if item is None:
            return None
        if item.business_id is None:
            return item if item.owner_id == owner_id else None
        if business_id is not None and item.business_id == business_id:
            return item
        return None
