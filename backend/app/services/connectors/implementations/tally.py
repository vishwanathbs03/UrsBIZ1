"""Tally Prime / ERP 9 Data Connector Implementation (Phase 6.27).

Specification and parser for Tally Prime and Tally.ERP 9 XML HTTP Server Gateway.
Maps Tally Sales Vouchers into canonical UrsBiz NormalizedTransaction entities.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
import urllib.parse

from app.services.connectors.base import (
    BaseDataConnector,
    ConfigFieldDefinition,
    ConnectorCapability,
    FetchResult,
    NormalizedTransaction,
    OperationalStatus,
    SyncDirection,
)


class TallyConnector(BaseDataConnector):
    """Connector for Tally Prime / ERP 9 via XML HTTP Gateway."""

    @property
    def connector_id(self) -> str:
        return "tally_prime"

    @property
    def name(self) -> str:
        return "Tally Prime / ERP 9"

    @property
    def provider(self) -> str:
        return "Tally Solutions"

    @property
    def version(self) -> str:
        return "1.0.0"

    @property
    def description(self) -> str:
        return "Connects to on-premise or cloud-hosted Tally Prime / ERP 9 XML Gateway to sync sales vouchers."

    @property
    def capabilities(self) -> list[ConnectorCapability]:
        return [
            ConnectorCapability.FETCH_TRANSACTIONS,
            ConnectorCapability.INCREMENTAL_SYNC,
            ConnectorCapability.SCHEMA_VALIDATION,
        ]

    @property
    def auth_method(self) -> str:
        return "BASIC_AUTH"

    @property
    def sync_direction(self) -> SyncDirection:
        return SyncDirection.INBOUND_ONLY

    @property
    def operational_status(self) -> OperationalStatus:
        return OperationalStatus.BETA

    @property
    def known_limitations(self) -> list[str]:
        return [
            "LIVE ACCESS DISABLED (Stub Adapter): No live Tally Prime XML export or polling runs in this build.",
            "Requires a future local UrsBiz sync agent or authenticated reverse-proxy bridge to Tally XML Gateway (port 9000).",
            "fetch_records returns an empty queue until a verified live bridge is configured and authorized.",
        ]

    def get_config_fields(self) -> list[ConfigFieldDefinition]:
        return [
            ConfigFieldDefinition(
                key="gateway_url",
                label="Tally Gateway URL",
                field_type="url",
                required=True,
                default_value="http://localhost:9000",
                description="HTTP URL of the Tally XML Gateway or secure reverse proxy.",
            ),
            ConfigFieldDefinition(
                key="company_name",
                label="Company Name in Tally",
                field_type="text",
                required=True,
                description="Exact company name as registered inside Tally (e.g. 'Sri Krishna Enterprises').",
            ),
            ConfigFieldDefinition(
                key="voucher_type",
                label="Voucher Type Filter",
                field_type="select",
                required=False,
                options=["Sales", "POS Invoice", "All Sales Vouchers"],
                default_value="Sales",
                description="Voucher type filter to import from the Tally daybook.",
            ),
            ConfigFieldDefinition(
                key="gateway_auth_token",
                label="Gateway Authentication Token / Password",
                field_type="password",
                required=False,
                is_secret=True,
                description="Optional HTTP Bearer or Basic Auth token if Tally Gateway is fronted by a reverse proxy.",
            ),
        ]

    def validate_configuration(
        self,
        config: dict[str, Any],
        credentials: dict[str, Any],
    ) -> tuple[bool, str | None]:
        url = config.get("gateway_url", "").strip()
        if not url:
            return False, "Missing required configuration field: 'gateway_url'."
        try:
            parsed = urllib.parse.urlparse(url)
            if not parsed.scheme or not parsed.netloc:
                return False, f"Invalid 'gateway_url' format: '{url}'."
        except Exception as e:
            return False, f"Invalid 'gateway_url': {e}"

        if not config.get("company_name", "").strip():
            return False, "Missing required configuration field: 'company_name'."

        return True, None

    def test_connection(
        self,
        config: dict[str, Any],
        credentials: dict[str, Any],
    ) -> tuple[bool, str | None]:
        ok, err = self.validate_configuration(config, credentials)
        if not ok:
            return False, err

        url = config.get("gateway_url", "").strip()
        # Live external Tally connections are intentionally disabled in this build (R21).
        if "localhost" in url or "127.0.0.1" in url:
            import socket
            parsed = urllib.parse.urlparse(url)
            port = parsed.port or 9000
            try:
                with socket.create_connection((parsed.hostname or "127.0.0.1", port), timeout=1.0):
                    return (
                        False,
                        f"Reachable port detected at {url}, but live Tally XML sync is disabled in this stub adapter. "
                        "Use CSV/XLSX upload with preview & mapping until the live bridge is enabled.",
                    )
            except (ConnectionRefusedError, OSError, TimeoutError):
                return (
                    False,
                    f"Disconnected: Cannot reach Tally XML Gateway at {url} (and live Tally XML sync is disabled in this stub adapter).",
                )
        return (
            False,
            "Unsupported in current build: live external Tally Gateway access is disabled (configuration validated only; no live reachability check performed).",
        )

    def fetch_records(
        self,
        config: dict[str, Any],
        credentials: dict[str, Any],
        sync_cursor: str | None = None,
        limit: int = 100,
    ) -> FetchResult:
        ok, err = self.test_connection(config, credentials)
        if not ok:
            raise ConnectionError(err)

        # Production fetch would submit Tally Export XML Envelope; return empty envelope when no live queue
        return FetchResult(records=[], next_cursor=sync_cursor, has_more=False, total_discovered=0)

    def map_record(self, raw_record: dict[str, Any]) -> NormalizedTransaction:
        # Tally voucher JSON representation:
        date_raw = str(raw_record.get("DATE", "")).strip()
        try:
            # Tally typically outputs YYYYMMDD e.g. 20261101
            if len(date_raw) == 8 and date_raw.isdigit():
                tx_date = datetime.strptime(date_raw, "%Y%m%d").replace(tzinfo=timezone.utc)
            else:
                tx_date = datetime.fromisoformat(date_raw.replace("Z", "+00:00"))
        except Exception as e:
            raise ValueError(f"Invalid Tally transaction date '{date_raw}': {e}") from e

        inv_id = str(raw_record.get("VOUCHERNUMBER", "")).strip() or None
        party_name = str(raw_record.get("PARTYLEDGERNAME", "")).strip() or None

        # Stock inventory entries
        product = str(raw_record.get("STOCKITEMNAME", "")).strip() or "General Sales"
        qty = float(raw_record.get("BILLEDQTY", 1.0))
        rate = float(raw_record.get("RATE", 0.0))
        amt = abs(float(raw_record.get("AMOUNT", qty * rate)))

        if amt <= 0 and rate > 0 and qty > 0:
            amt = qty * rate

        return NormalizedTransaction(
            transaction_date=tx_date,
            invoice_id=inv_id,
            customer_id=party_name,
            customer_name=party_name,
            product_id=None,
            product_name=product,
            quantity=max(qty, 1.0),
            unit_price=rate if rate > 0 else (amt / max(qty, 1.0)),
            total_amount=amt,
            raw_source_id=inv_id,
            line_item_id=str(raw_record.get("LINE_NO") or raw_record.get("ITEMINDEX") or ""),
        )
