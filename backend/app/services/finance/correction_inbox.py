"""Advisory decisions only. Never an authorization or input for a ledger posting."""
from datetime import datetime, timedelta, timezone
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from app.models.cash_review import CashControlEvent as Event
from app.services.finance.cash_trust import CashTrustService, exact_money
from app.services.finance.weekly_cash_review import paise_to_str

REQUEST = "ALLOCATION_PROPOSED"


class CorrectionInbox(CashTrustService):
    def _outstanding(self):
        done = select(Event.request_id).where(Event.business_id == self.biz, Event.request_id.is_not(None))
        return self._events().where(Event.action == REQUEST, Event.id.not_in(done))

    def _snapshot(self, allocation_id, original):
        view = self.cash.reversal_preview(self.biz, allocation_id, original)
        return str(allocation_id) + ":" + view["snapshot"], view

    def _state(self, row):
        allocation = int(row.source_ref.split(":")[0])
        created = row.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) >= created + timedelta(hours=24):
            return "Expired", {}
        try:
            key, view = self._snapshot(allocation, row.before_paise)
        except (LookupError, ValueError):
            return "Unavailable", {}
        return ("Pending", view) if key == row.source_ref else ("Changed", {})

    def overview_inbox(self):
        if not (self.can_request or self.can_review):
            raise PermissionError("Review access required.")
        # Read the version first. If another reviewer writes while these queries
        # run, the returned version is stale and the next submission must refresh.
        version = self._version()
        items = []
        for row in self.db.scalars(self._outstanding().limit(50)):
            state, view = self._state(row)
            items.append(dict(id=row.id, allocation_id=int(row.source_ref.split(":")[0]),
                              original=paise_to_str(row.before_paise),
                              correction=paise_to_str(row.before_paise-row.after_paise),
                              remaining=paise_to_str(row.after_paise), reason=row.reason,
                              receipt=view.get("receipt_ref"), invoice=view.get("invoice_ref"),
                              mine=self.actor == row.actor_id, state=state))
        actions = ("ALLOCATION_WITHDRAWN", "ALLOCATION_RECOMMENDED", "ALLOCATION_DECLINED")
        decisions = self._events().where(Event.action.in_(actions), Event.request_id.is_not(None)).limit(20)
        history = [
            dict(request_id=event.request_id, action=event.action,
                 correction=paise_to_str(event.before_paise - event.after_paise),
                 decided_at=event.created_at.replace(tzinfo=timezone.utc).isoformat()
                 if event.created_at.tzinfo is None else event.created_at.isoformat())
            for event in self.db.scalars(decisions)
        ]
        return dict(business_id=self.biz, version=version, items=items, history=history,
                    can_request=self.can_request, can_review=self.can_review)

    def write(self, data):
        with self.cash._sqlite_write_guard():
            try:
                note = self._start(data.business_id, data.version, data.reason)
                if not note.isprintable():
                    raise ValueError("Use a single line of text.")
                if data.action == "propose":
                    if not self.can_request:
                        raise PermissionError("Request access required.")
                    original, amount = exact_money(data.original), exact_money(data.correction)
                    if not 0 < amount <= original:
                        raise ValueError("Enter an amount within the full allocation.")
                    key, _ = self._snapshot(data.allocation_id, original)
                    prefix = str(data.allocation_id)+":%"
                    if self.db.scalar(self._outstanding().where(Event.source_ref.like(prefix)).limit(1)):
                        raise RuntimeError("There is already an open review for this allocation.")
                    count = self.db.scalar(select(func.count()).select_from(self._outstanding().subquery()))
                    if count >= 50:
                        raise RuntimeError("Resolve earlier reviews first.")
                    return self._save(REQUEST, note, source_ref=key, before_paise=original,
                                      after_paise=original-amount)
                row = self.db.scalar(self._outstanding().where(Event.id == data.request_id))
                if not row:
                    raise LookupError("Open request unavailable.")
                if data.action == "withdraw":
                    if self.actor != row.actor_id or not self.can_request:
                        raise PermissionError("Only the requester can withdraw.")
                    result = "ALLOCATION_WITHDRAWN"
                else:
                    if self.actor == row.actor_id or not self.can_review:
                        raise PermissionError("A different reviewer is required.")
                    if data.action == "recommend":
                        if not row.actor_id or self._state(row)[0] != "Pending":
                            raise RuntimeError("The proposal is no longer current.")
                        result = "ALLOCATION_RECOMMENDED"
                    elif data.action == "decline":
                        result = "ALLOCATION_DECLINED"
                    else:
                        raise ValueError("Unknown decision.")
                return self._save(result, note, request_id=row.id, source_ref=row.source_ref,
                                  before_paise=row.before_paise, after_paise=row.after_paise)
            except IntegrityError as exc:
                self.db.rollback()
                raise RuntimeError("Review changed. Reload the inbox.") from exc
