"""Repository layer for ActionItem CRUD operations with business scoping."""

from __future__ import annotations

from sqlalchemy.orm import Session
from app.models.action_item import ActionItem

_UNSET = object()


class ActionItemRepository:
    """SQLAlchemy repository for ActionItem."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def list_by_owner(self, owner_id: int) -> list[ActionItem]:
        """Legacy helper: return all items owned by owner_id."""
        return (
            self._db.query(ActionItem)
            .filter(ActionItem.owner_id == owner_id)
            .order_by(ActionItem.id.desc())
            .all()
        )

    def list_by_business(self, business_id: int) -> list[ActionItem]:
        """List operational tasks explicitly linked to a single business (excludes privacy_request logs)."""
        return (
            self._db.query(ActionItem)
            .filter(
                ActionItem.business_id == business_id,
                ActionItem.task_scope != "privacy_request",
            )
            .order_by(ActionItem.id.desc())
            .all()
        )

    def list_unassigned_by_owner(self, owner_id: int) -> list[ActionItem]:
        """List private unassigned/legacy tasks owned exclusively by owner_id."""
        return (
            self._db.query(ActionItem)
            .filter(
                ActionItem.owner_id == owner_id,
                ActionItem.business_id.is_(None),
            )
            .order_by(ActionItem.id.desc())
            .all()
        )

    def get_by_id(self, owner_id: int, item_id: int) -> ActionItem | None:
        return (
            self._db.query(ActionItem)
            .filter(ActionItem.owner_id == owner_id, ActionItem.id == item_id)
            .first()
        )

    def get_raw(self, item_id: int) -> ActionItem | None:
        return (
            self._db.query(ActionItem)
            .filter(ActionItem.id == item_id)
            .first()
        )

    def get_by_business(self, business_id: int, item_id: int) -> ActionItem | None:
        return (
            self._db.query(ActionItem)
            .filter(ActionItem.business_id == business_id, ActionItem.id == item_id)
            .first()
        )

    def create(
        self,
        owner_id: int,
        title: str,
        description: str | None = None,
        category: str = "To Do",
        priority: str = "Medium",
        due_date: str | None = None,
        business_id: int | None = None,
        task_scope: str = "general",
        assigned_to_user_id: int | None = None,
    ) -> ActionItem:
        item = ActionItem(
            owner_id=owner_id,
            business_id=business_id,
            task_scope=task_scope,
            assigned_to_user_id=assigned_to_user_id,
            title=title,
            description=description,
            category=category,
            priority=priority,
            due_date=due_date,
            is_completed=(category == "Completed"),
        )
        self._db.add(item)
        self._db.commit()
        self._db.refresh(item)
        return item

    def update(
        self,
        item: ActionItem,
        title: str | None = None,
        description: str | None = None,
        category: str | None = None,
        priority: str | None = None,
        due_date: str | None = None,
        is_completed: bool | None = None,
        business_id: int | None | object = _UNSET,
        task_scope: str | None = None,
        assigned_to_user_id: int | None | object = _UNSET,
    ) -> ActionItem:
        if title is not None:
            item.title = title
        if description is not None:
            item.description = description
        if category is not None:
            item.category = category
            if category == "Completed":
                item.is_completed = True
        if priority is not None:
            item.priority = priority
        if due_date is not None:
            item.due_date = due_date
        if is_completed is not None:
            item.is_completed = is_completed
            if is_completed and item.category != "Completed":
                item.category = "Completed"
        if business_id is not _UNSET:
            item.business_id = business_id  # type: ignore[assignment]
        if task_scope is not None:
            item.task_scope = task_scope
        if assigned_to_user_id is not _UNSET:
            item.assigned_to_user_id = assigned_to_user_id  # type: ignore[assignment]

        self._db.commit()
        self._db.refresh(item)
        return item

    def delete(self, item: ActionItem) -> None:
        self._db.delete(item)
        self._db.commit()
