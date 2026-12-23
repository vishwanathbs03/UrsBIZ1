"""Idempotency Service (Phase 5 Platform Resilience + R12 Hardening).

Guarantees at-most-once execution, request-payload conflict detection (409),
and transactional safety for mission-critical writes.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
import logging
from typing import Any, Optional
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import IdempotencyConflictError
from app.models.idempotency import IdempotencyRecord

logger = logging.getLogger("atlas.resilience.idempotency")


class IdempotencyService:
    """Manages operation locking, payload-conflict detection, and idempotent replay."""

    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def compute_request_hash(*parts: str | bytes | dict[str, Any]) -> str:
        """Compute deterministic SHA-256 hash across heterogeneous request elements."""
        hasher = hashlib.sha256()
        for p in parts:
            if isinstance(p, bytes):
                hasher.update(p)
            elif isinstance(p, dict):
                hasher.update(json.dumps(p, sort_keys=True).encode("utf-8"))
            elif isinstance(p, str):
                hasher.update(p.encode("utf-8"))
            else:
                hasher.update(str(p).encode("utf-8"))
            hasher.update(b"\x1f")
        return hasher.hexdigest()

    def acquire_lock(
        self,
        business_id: int,
        idempotency_key: str,
        operation_type: str,
        request_hash: str,
        ttl_seconds: int = 86400,
    ) -> tuple[bool, Optional[dict[str, Any]]]:
        """Check idempotency status and acquire processing lock.

        Raises:
            IdempotencyConflictError: If an active/completed key is reused with a
                different payload/operation hash, or if an operation is already
                in-flight concurrently.
        """
        now = datetime.now(timezone.utc)
        stmt = select(IdempotencyRecord).where(
            IdempotencyRecord.business_id == business_id,
            IdempotencyRecord.idempotency_key == idempotency_key,
        )
        record = self.db.scalars(stmt).first()

        if record is not None:
            exp = record.expires_at
            if exp is not None and exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)

            if exp and exp < now:
                logger.info(f"[idempotency] Key {idempotency_key} expired. Re-initializing lock.")
                record.status = "PROCESSING"
                record.request_hash = request_hash
                record.operation_type = operation_type
                record.created_at = now
                record.expires_at = now + timedelta(seconds=ttl_seconds)
                record.response_payload = None
                self.db.commit()
                return False, None

            # Enforce strict payload/operation equality for non-failed keys
            if record.status != "FAILED" and (
                record.request_hash != request_hash
                or record.operation_type != operation_type
            ):
                logger.warning(
                    f"[idempotency] Payload mismatch on key {idempotency_key} "
                    f"(expected op={record.operation_type}, got op={operation_type})."
                )
                raise IdempotencyConflictError(
                    safe_message="Idempotency-Key was already used with a different request payload or operation.",
                    hint="Supply a new Idempotency-Key for modified request payloads.",
                )

            if record.status == "COMPLETED":
                logger.info(f"[idempotency] Cache hit for key {idempotency_key}. Replaying payload.")
                payload = json.loads(record.response_payload) if record.response_payload else {}
                return True, payload

            elif record.status == "PROCESSING":
                rec_created = record.created_at
                if rec_created is not None and rec_created.tzinfo is None:
                    rec_created = rec_created.replace(tzinfo=timezone.utc)
                elapsed = (now - rec_created).total_seconds()
                if elapsed < 120.0:
                    logger.warning(
                        f"[idempotency] Concurrent lock conflict on key {idempotency_key} (in-flight {elapsed:.1f}s)."
                    )
                    raise IdempotencyConflictError(
                        safe_message="An identical operation is currently being processed. Please wait a moment."
                    )
                else:
                    logger.warning(f"[idempotency] Reclaiming orphaned lock on key {idempotency_key} ({elapsed:.1f}s).")
                    record.status = "PROCESSING"
                    record.request_hash = request_hash
                    record.operation_type = operation_type
                    record.created_at = now
                    record.expires_at = now + timedelta(seconds=ttl_seconds)
                    self.db.commit()
                    return False, None

            else:  # FAILED -> allow retry with clean payload update
                logger.info(f"[idempotency] Prior attempt failed for key {idempotency_key}. Retrying execution.")
                record.status = "PROCESSING"
                record.request_hash = request_hash
                record.operation_type = operation_type
                record.created_at = now
                record.expires_at = now + timedelta(seconds=ttl_seconds)
                self.db.commit()
                return False, None

        new_record = IdempotencyRecord(
            business_id=business_id,
            idempotency_key=idempotency_key,
            operation_type=operation_type,
            request_hash=request_hash,
            status="PROCESSING",
            created_at=now,
            expires_at=now + timedelta(seconds=ttl_seconds),
        )
        self.db.add(new_record)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise IdempotencyConflictError(
                safe_message="Concurrent duplicate request rejected while acquiring idempotency lock."
            ) from exc
        return False, None

    def record_success(
        self,
        business_id: int,
        idempotency_key: str,
        response_data: dict[str, Any] | BaseModel,
        commit: bool = True,
    ) -> None:
        """Mark operation completed and cache response JSON for deterministic replay."""
        stmt = select(IdempotencyRecord).where(
            IdempotencyRecord.business_id == business_id,
            IdempotencyRecord.idempotency_key == idempotency_key,
        )
        record = self.db.scalars(stmt).first()
        if record is not None:
            if hasattr(response_data, "model_dump"):
                payload_str = json.dumps(response_data.model_dump(), default=str)
            elif isinstance(response_data, dict):
                payload_str = json.dumps(response_data, default=str)
            else:
                payload_str = str(response_data)

            record.status = "COMPLETED"
            record.response_payload = payload_str
            if commit:
                self.db.commit()
            else:
                self.db.flush()

    def record_failure(
        self,
        business_id: int,
        idempotency_key: str,
        error_msg: str,
        commit: bool = True,
    ) -> None:
        """Mark operation failed so subsequent requests can re-attempt."""
        stmt = select(IdempotencyRecord).where(
            IdempotencyRecord.business_id == business_id,
            IdempotencyRecord.idempotency_key == idempotency_key,
        )
        record = self.db.scalars(stmt).first()
        if record is not None:
            record.status = "FAILED"
            if commit:
                self.db.commit()
            else:
                self.db.flush()
