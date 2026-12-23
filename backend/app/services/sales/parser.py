"""CSV & XLSX file parser and structural validator for sales uploads (Phase 3 / R13).

Enforces strict byte, column, worksheet, and row limits before unbounded memory
allocation, rejects binary/corrupt or unclosed-quote files with unknowable record
boundaries, preserves exact source row references, and keeps structural row-length
mismatches visible for inspection rather than silently skipping rows.
"""

from __future__ import annotations

import csv
from datetime import date, datetime
import hashlib
import io
import os
from typing import Any

import openpyxl
import pandas as pd


MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_ROW_COUNT = 100_000                  # 100,000 data records
MAX_COLUMN_COUNT = 200                   # 200 columns
MAX_WORKSHEET_COUNT = 25                 # 25 sheets max per workbook
MAX_CELL_LENGTH = 32_768                 # Cap pathological single-cell strings

_BINARY_MAGIC_PREFIXES = (
    b"%PDF",
    b"\x89PNG\r\n\x1a\n",
    b"\xff\xd8\xff",
    b"GIF87a",
    b"GIF89a",
    b"PK\x03\x04",
    b"MZ",
    b"\x7fELF",
)

_FORMULA_CHAR_PREFIXES = ("=", "@", "\t=", "\t+", "\t-")


class SalesParserError(Exception):
    """Base exception for sales file parsing failures."""


class EmptyFileError(SalesParserError):
    """Uploaded file has zero bytes or no data rows."""


class OversizedFileError(SalesParserError):
    """Uploaded file exceeds maximum allowed byte size."""


class RowLimitExceededError(SalesParserError):
    """Uploaded file exceeds maximum allowed row count."""


class UnsupportedFormatError(SalesParserError):
    """Uploaded file extension/format is not CSV or XLSX."""


class MalformedFileError(SalesParserError):
    """Uploaded file content cannot be parsed or has unknowable record boundaries."""


def sanitize_csv_formula_cell(value: Any) -> str:
    """Neutralize spreadsheet formula payloads on CSV/text export without altering negatives."""
    if value is None:
        return ""
    text = str(value)
    if not text:
        return text
    stripped = text.lstrip()
    if stripped.startswith(("=", "@")):
        return "'" + text
    if stripped.startswith(("+", "-")) and not _looks_numeric(stripped):
        return "'" + text
    if text[0] in ("\t", "\r"):
        return "'" + text
    return text


def _looks_numeric(text: str) -> bool:
    candidate = text.replace(",", "").replace("₹", "").replace("$", "").strip()
    try:
        float(candidate)
        return True
    except ValueError:
        return False


def is_formula_text(value: Any) -> bool:
    """Return True if value looks like an un-evaluated spreadsheet formula string."""
    if value is None or not isinstance(value, str):
        return False
    stripped = value.strip()
    if not stripped:
        return False
    if stripped.startswith(("=", "@")):
        return True
    if stripped.startswith(("+", "-")) and not _looks_numeric(stripped):
        if "(" in stripped or "|" in stripped or stripped.lower().startswith(("+cmd", "-cmd", "+sum", "-sum")):
            return True
    return False


def validate_file_metadata(filename: str, file_bytes: bytes) -> str:
    """Validate file extension and size, returning normalized format ('csv' or 'xlsx')."""
    if len(file_bytes) == 0:
        raise EmptyFileError("Uploaded file is empty (0 bytes).")

    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        raise OversizedFileError(
            f"File size ({len(file_bytes)} bytes) exceeds the 10 MB limit."
        )

    ext = os.path.splitext(filename or "")[1].lower()
    if ext in [".csv", ".txt"]:
        return "csv"
    if ext in [".xlsx", ".xls"]:
        return "xlsx"
    raise UnsupportedFormatError(
        f"Unsupported file format '{ext}'. Only CSV (.csv) and Excel (.xlsx) files are supported."
    )


def _decode_csv_bytes(file_bytes: bytes) -> str:
    """Decode CSV bytes safely while rejecting binary/corrupted payloads."""
    if b"\x00" in file_bytes:
        raise MalformedFileError(
            "Uploaded CSV contains binary NUL bytes and appears corrupted."
        )
    for magic in _BINARY_MAGIC_PREFIXES:
        if file_bytes.startswith(magic):
            raise MalformedFileError(
                "Uploaded CSV contains a non-text binary file header."
            )

    last_error: Exception | None = None
    for enc in ("utf-8-sig", "utf-8", "cp1252", "iso-8859-1", "latin-1"):
        try:
            text = file_bytes.decode(enc, errors="strict")
        except UnicodeDecodeError as exc:
            last_error = exc
            continue

        # Reject binary payloads that pass single-byte codecs with control bytes
        control_chars = sum(1 for ch in text[:8192] if ord(ch) < 32 and ch not in "\r\n\t")
        if control_chars > 0:
            raise MalformedFileError(
                f"Uploaded file contains invalid control bytes under {enc} decoding."
            )
        return text

    raise MalformedFileError(f"Could not decode CSV file: {last_error}")


def _scan_csv_record_lines(text: str) -> list[int]:
    """Scan CSV text following RFC-4180 quoting rules and return 1-based start line per record.

    Raises MalformedFileError if an unclosed quote leaves record boundaries unknowable,
    and RowLimitExceededError as soon as record count exceeds MAX_ROW_COUNT + 1.
    """
    record_start_lines: list[int] = []
    line_num = 1
    in_quotes = False
    at_field_start = True
    record_has_chars = False
    current_record_start_line = 1
    length = len(text)
    i = 0

    while i < length:
        ch = text[i]
        if not record_has_chars and ch not in ("\r", "\n"):
            current_record_start_line = line_num
            record_has_chars = True

        if in_quotes:
            if ch == '"':
                if i + 1 < length and text[i + 1] == '"':
                    i += 2
                    continue
                in_quotes = False
                at_field_start = False
            elif ch == "\r":
                line_num += 1
                if i + 1 < length and text[i + 1] == "\n":
                    i += 1
            elif ch == "\n":
                line_num += 1
            i += 1
            continue

        # Outside quotes
        if ch == '"' and at_field_start:
            in_quotes = True
            at_field_start = False
        elif ch == ",":
            at_field_start = True
        elif ch == "\r" or ch == "\n":
            if record_has_chars:
                record_start_lines.append(current_record_start_line)
                if len(record_start_lines) > MAX_ROW_COUNT + 1:
                    raise RowLimitExceededError(
                        f"File exceeds the {MAX_ROW_COUNT:,} row maximum."
                    )
                record_has_chars = False
            at_field_start = True
            line_num += 1
            if ch == "\r" and i + 1 < length and text[i + 1] == "\n":
                i += 1
        else:
            at_field_start = False
        i += 1

    if in_quotes:
        raise MalformedFileError(
            "Unknowable CSV record boundaries: unclosed quoted field reaches end of file."
        )

    if record_has_chars:
        record_start_lines.append(current_record_start_line)
        if len(record_start_lines) > MAX_ROW_COUNT + 1:
            raise RowLimitExceededError(
                f"File exceeds the {MAX_ROW_COUNT:,} row maximum."
            )

    return record_start_lines


def _stringify_cell(val: Any) -> str:
    """Normalize raw parsed CSV/Excel values to string cleanly without type loss."""
    if val is None:
        return ""
    if isinstance(val, datetime):
        if val.hour == 0 and val.minute == 0 and val.second == 0:
            return val.strftime("%Y-%m-%d")
        return val.isoformat(sep=" ")
    if isinstance(val, date):
        return val.strftime("%Y-%m-%d")
    text = str(val)
    if len(text) > MAX_CELL_LENGTH:
        raise MalformedFileError(
            f"Cell value length ({len(text)}) exceeds safe limit of {MAX_CELL_LENGTH} characters."
        )
    return text


def _build_dataframe_from_records(
    raw_headers: list[str],
    data_rows: list[list[str]],
    source_file_lines: list[int],
    *,
    structural_warnings: list[str] | None = None,
    file_hash: str = "",
    extra_formula_count: int = 0,
) -> pd.DataFrame:
    """Construct DataFrame preserving exact source rows, duplicates headers, and mismatches."""
    if not raw_headers or all(h == "" for h in raw_headers):
        raise MalformedFileError("Uploaded file header row is missing or completely blank.")
    if len(raw_headers) > MAX_COLUMN_COUNT:
        raise MalformedFileError(
            f"File contains {len(raw_headers)} columns, exceeding the {MAX_COLUMN_COUNT} column limit."
        )
    if len(data_rows) == 0:
        raise EmptyFileError("File contains headers only and zero data rows.")
    if len(data_rows) > MAX_ROW_COUNT:
        raise RowLimitExceededError(
            f"File contains {len(data_rows):,} rows, exceeding the {MAX_ROW_COUNT:,} row maximum."
        )

    warnings_list = list(structural_warnings or [])
    ambiguous_headers: list[str] = []
    seen_header_counts: dict[str, int] = {}
    unique_columns: list[str] = []

    for idx, header in enumerate(raw_headers):
        clean_h = header.strip()
        if not clean_h:
            clean_h = f"unnamed_col_{idx + 1}"
            warnings_list.append(f"Column #{idx + 1} has a blank header; labeled '{clean_h}'.")
            ambiguous_headers.append(clean_h)
        count = seen_header_counts.get(clean_h, 0) + 1
        seen_header_counts[clean_h] = count
        if count > 1:
            if clean_h not in ambiguous_headers:
                ambiguous_headers.append(clean_h)
            unique_columns.append(f"{clean_h} (col {idx + 1})")
        else:
            unique_columns.append(clean_h)

    if any(c > 1 for c in seen_header_counts.values()):
        dup_names = [h for h, c in seen_header_counts.items() if c > 1]
        warnings_list.append(
            f"Ambiguous duplicate header name(s) detected: {', '.join(dup_names)}. Verify mapping carefully."
        )

    expected_cols = len(raw_headers)
    structural_row_errors: dict[int, dict[str, Any]] = {}
    source_row_numbers: list[int] = []
    normalized_rows: list[list[str]] = []
    formula_cells_count = extra_formula_count

    for idx, row_vals in enumerate(data_rows):
        source_row = idx + 1  # 1-based data row number
        phys_line = source_file_lines[idx] if idx < len(source_file_lines) else source_row + 1
        source_row_numbers.append(source_row)

        if len(row_vals) != expected_cols:
            structural_row_errors[idx] = {
                "source_row": source_row,
                "source_file_line": phys_line,
                "expected_columns": expected_cols,
                "actual_columns": len(row_vals),
                "raw_fields": list(row_vals),
                "reason": (
                    f"Source row #{source_row} (file line {phys_line}) has {len(row_vals)} field(s) "
                    f"instead of the {expected_cols} expected header columns "
                    "(possible unquoted comma or extra/missing delimiter). Quarantine or repair before relying on totals."
                ),
            }

        aligned: list[str] = []
        for col_idx in range(expected_cols):
            val = _stringify_cell(row_vals[col_idx]) if col_idx < len(row_vals) else ""
            if is_formula_text(val):
                formula_cells_count += 1
            aligned.append(val)
        normalized_rows.append(aligned)

    df = pd.DataFrame(normalized_rows, columns=unique_columns, dtype=str)
    df.attrs["source_row_numbers"] = source_row_numbers
    df.attrs["source_file_lines"] = source_file_lines
    df.attrs["structural_row_errors"] = structural_row_errors
    df.attrs["raw_headers"] = raw_headers
    df.attrs["ambiguous_headers"] = ambiguous_headers
    df.attrs["structural_warnings"] = warnings_list
    df.attrs["formula_cells_count"] = formula_cells_count
    df.attrs["file_hash"] = file_hash
    return df


def read_sales_dataframe(file_bytes: bytes, file_format: str) -> pd.DataFrame:
    """Parse CSV or XLSX bytes into a validated DataFrame with strict structural tracking."""
    file_hash = hashlib.sha256(file_bytes).hexdigest()

    if file_format == "csv":
        text = _decode_csv_bytes(file_bytes)
        if not text.strip():
            raise EmptyFileError("Uploaded CSV file contains no data rows or headers.")

        record_lines = _scan_csv_record_lines(text)
        try:
            reader = csv.reader(io.StringIO(text, newline=""))
            parsed_records = [row for row in reader]
        except csv.Error as exc:
            raise MalformedFileError(f"Could not parse CSV record structure: {exc}") from exc

        # Align parsed non-empty records with scanned physical lines cleanly
        header_row: list[str] | None = None
        data_rows: list[list[str]] = []
        data_lines: list[int] = []

        non_empty_pairs: list[tuple[list[str], int]] = []
        line_idx = 0
        for row in parsed_records:
            if len(row) == 0:
                continue
            phys_line = record_lines[line_idx] if line_idx < len(record_lines) else line_idx + 1
            line_idx += 1
            non_empty_pairs.append((row, phys_line))

        if not non_empty_pairs:
            raise EmptyFileError("File contains no data rows or columns.")

        header_row = [str(c).strip() for c in non_empty_pairs[0][0]]
        for row, phys_line in non_empty_pairs[1:]:
            data_rows.append(row)
            data_lines.append(phys_line)

        return _build_dataframe_from_records(
            raw_headers=header_row,
            data_rows=data_rows,
            source_file_lines=data_lines,
            file_hash=file_hash,
        )

    if file_format == "xlsx":
        if len(file_bytes) >= 4 and not file_bytes.startswith(b"PK"):
            raise MalformedFileError("Uploaded XLSX file does not have a valid ZIP/OOXML signature.")

        warnings_list: list[str] = []
        wb = None
        wb_raw = None
        try:
            wb = openpyxl.load_workbook(
                io.BytesIO(file_bytes),
                read_only=True,
                data_only=True,
            )
            wb_raw = openpyxl.load_workbook(
                io.BytesIO(file_bytes),
                read_only=True,
                data_only=False,
            )
            sheet_names = list(wb.sheetnames or [])
            if not sheet_names:
                raise EmptyFileError("Workbook contains no worksheets.")
            if len(sheet_names) > MAX_WORKSHEET_COUNT:
                raise MalformedFileError(
                    f"Workbook has {len(sheet_names)} worksheets, exceeding limit of {MAX_WORKSHEET_COUNT}."
                )
            if len(sheet_names) > 1:
                warnings_list.append(
                    f"Workbook contains {len(sheet_names)} worksheets; reading first sheet '{sheet_names[0]}'."
                )

            ws = wb[sheet_names[0]]
            ws_raw = wb_raw[sheet_names[0]]
            if ws.max_column and ws.max_column > MAX_COLUMN_COUNT:
                raise MalformedFileError(
                    f"Worksheet has {ws.max_column} columns, exceeding limit of {MAX_COLUMN_COUNT}."
                )
            if ws.max_row and ws.max_row > MAX_ROW_COUNT + 1:
                raise RowLimitExceededError(
                    f"Worksheet reports {ws.max_row - 1:,} rows, exceeding the {MAX_ROW_COUNT:,} row maximum."
                )

            header_row: list[str] | None = None
            data_rows: list[list[str]] = []
            data_lines: list[int] = []
            cached_formula_count = 0

            val_iter = ws.iter_rows(values_only=True)
            raw_iter = ws_raw.iter_rows(values_only=True)
            for phys_row_idx, (row_tuple, raw_tuple) in enumerate(zip(val_iter, raw_iter), start=1):
                if row_tuple is None:
                    continue
                if len(row_tuple) > MAX_COLUMN_COUNT:
                    raise MalformedFileError(
                        f"Worksheet row {phys_row_idx} exceeds {MAX_COLUMN_COUNT} column limit."
                    )

                merged_cells = []
                for col_i, v_cell in enumerate(row_tuple):
                    r_cell = raw_tuple[col_i] if raw_tuple and col_i < len(raw_tuple) else None
                    if is_formula_text(r_cell):
                        if v_cell is None:
                            merged_cells.append(r_cell)
                        else:
                            cached_formula_count += 1
                            merged_cells.append(v_cell)
                    else:
                        merged_cells.append(v_cell)

                if all(cell is None or str(cell).strip() == "" for cell in merged_cells):
                    continue

                if header_row is None:
                    raw_cells = [str(c).strip() if c is not None else "" for c in merged_cells]
                    while raw_cells and raw_cells[-1] == "":
                        raw_cells.pop()
                    header_row = raw_cells
                else:
                    if len(data_rows) >= MAX_ROW_COUNT:
                        raise RowLimitExceededError(
                            f"Worksheet exceeds the {MAX_ROW_COUNT:,} row maximum."
                        )
                    vals = [_stringify_cell(c) for c in merged_cells[: len(header_row)]]
                    data_rows.append(vals)
                    data_lines.append(phys_row_idx)

            if header_row is None:
                raise EmptyFileError("Worksheet contains no header row or data.")

            return _build_dataframe_from_records(
                raw_headers=header_row,
                data_rows=data_rows,
                source_file_lines=data_lines,
                structural_warnings=warnings_list,
                file_hash=file_hash,
                extra_formula_count=cached_formula_count,
            )
        except SalesParserError:
            raise
        except Exception as exc:
            raise MalformedFileError(f"Could not parse Excel file: {exc}") from exc
        finally:
            for book in (wb, wb_raw):
                if book is not None:
                    try:
                        book.close()
                    except Exception:
                        pass

    raise UnsupportedFormatError(f"Unknown format {file_format}")


def generate_file_preview(
    filename: str, file_bytes: bytes
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Parse file and produce preview metadata with sample rows and structural findings."""
    file_format = validate_file_metadata(filename, file_bytes)
    df = read_sales_dataframe(file_bytes, file_format)

    headers = list(df.columns)
    sample_count = min(10, len(df))
    sample_df = df.head(sample_count).fillna("")
    sample_rows = sample_df.to_dict(orient="records")

    structural_errors: dict[int, dict[str, Any]] = df.attrs.get("structural_row_errors", {})
    source_rows: list[int] = df.attrs.get("source_row_numbers", list(range(1, len(df) + 1)))
    structural_warnings = list(df.attrs.get("structural_warnings", []))
    malformed_rows = [structural_errors[idx] for idx in sorted(structural_errors.keys())]
    for err in malformed_rows:
        structural_warnings.append(err["reason"])

    if df.attrs.get("formula_cells_count", 0) > 0:
        structural_warnings.append(
            f"Detected {df.attrs['formula_cells_count']} spreadsheet formula cell(s); formulas are never executed during import."
        )

    preview_meta = {
        "filename": filename,
        "file_format": file_format,
        "file_size_bytes": len(file_bytes),
        "total_rows_estimate": len(df),
        "detected_headers": headers,
        "sample_rows": sample_rows,
        "file_hash": df.attrs.get("file_hash", ""),
        "source_row_numbers": source_rows[:sample_count],
        "malformed_rows": malformed_rows[:50],
        "structural_warnings": structural_warnings,
        "ambiguous_headers": list(df.attrs.get("ambiguous_headers", [])),
    }
    return df, preview_meta
