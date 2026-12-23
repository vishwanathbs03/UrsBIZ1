"""Read one bounded table of literal values for the staged cash importer."""

from __future__ import annotations

import csv
from datetime import date, datetime
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import ZipFile

from openpyxl import load_workbook

MAX_ROWS = 10_000
MAX_COLUMNS = 32


def _xlsx(data: bytes):
    with ZipFile(BytesIO(data)) as archive:
        members = archive.infolist()
        if len(members) > 512 or sum(m.file_size for m in members) > 32 * 1024**2:
            raise ValueError("Workbook is too large after decompression.")
        if any(m.filename.lower().endswith("vbaproject.bin") for m in members):
            raise ValueError("Export a macro-free workbook before uploading.")
    book = load_workbook(BytesIO(data), read_only=True, data_only=False, keep_links=False)
    try:
        if len(book.worksheets) != 1 or book.worksheets[0].sheet_state != "visible":
            raise ValueError("Upload a single visible sheet per cash import.")
        sheet = book.worksheets[0]
        if (sheet.max_column or 0) > MAX_COLUMNS or (sheet.max_row or 0) > MAX_ROWS + 1:
            raise ValueError("Cash uploads support 10,000 rows and 32 columns.")
        sheet.reset_dimensions()
        for line, cells in enumerate(sheet.iter_rows(), 1):
            row = []
            for cell in cells:
                if cell.data_type in {"f", "e"}:
                    raise ValueError(f"Row {line} contains a formula or error. Paste values only.")
                v = cell.value
                if isinstance(v, datetime) and v.time() == datetime.min.time():
                    v = v.date()
                row.append(v.isoformat() if isinstance(v, date) else str(v if v is not None else "").strip())
            yield row
    finally:
        book.close()


def read_cash_rows(filename: str, data: bytes) -> list[dict[str, str]]:
    kind = Path(filename).suffix.lower()
    if kind not in (".csv", ".xlsx"):
        raise ValueError("Upload a CSV or XLSX file.")
    try:
        lines = (_xlsx(data) if kind == ".xlsx" else
                 csv.reader(StringIO(data.decode("utf-8-sig"), newline=""), strict=True))
        headers: list[str] = []
        rows = []
        for n, values in enumerate(lines, 1):
            if n > MAX_ROWS + 1 or len(values) > MAX_COLUMNS:
                raise ValueError("Cash uploads support 10,000 rows and 32 columns.")
            fields = [v.strip() for v in values]
            if n == 1:
                headers = [v.lower() for v in fields]
                if not headers or "" in headers or len(set(headers)) != len(headers):
                    raise ValueError("Use one unique, non-empty header per column.")
            elif any(fields):
                if len(fields) > len(headers):
                    raise ValueError(f"Row {n} contains extra fields. Check quoting and column count.")
                rows.append(dict(zip(headers, fields + [""] * (len(headers) - len(fields)))))
        if not rows:
            raise ValueError("The file contains no data rows.")
        return rows
    except (UnicodeError, csv.Error) as exc:
        raise ValueError("Upload a valid UTF-8 CSV with quoted text fields.") from exc
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Unable to read the workbook. Export a plain XLSX file and retry.") from exc
