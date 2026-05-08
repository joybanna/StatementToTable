from __future__ import annotations

import io

import pandas as pd
import pdfplumber

from bank_profiles import detect_bank, get_profile, normalize_columns
from utils import clean_dataframe

DEFAULT_TABLE_SETTINGS: dict = {
    "vertical_strategy": "lines",
    "horizontal_strategy": "lines",
    "snap_tolerance": 3,
    "snap_x_tolerance": 3,
    "snap_y_tolerance": 3,
    "join_tolerance": 3,
    "join_x_tolerance": 3,
    "join_y_tolerance": 3,
    "edge_min_length": 3,
    "min_words_vertical": 3,
    "min_words_horizontal": 1,
    "keep_blank_chars": False,
    "text_tolerance": 3,
    "text_x_tolerance": 3,
    "text_y_tolerance": 3,
    "intersection_tolerance": 3,
    "intersection_x_tolerance": 3,
    "intersection_y_tolerance": 3,
}

TEXT_STRATEGY_SETTINGS: dict = {
    **DEFAULT_TABLE_SETTINGS,
    "vertical_strategy": "text",
    "horizontal_strategy": "text",
}


def extract_tables_from_pdf(
    pdf_bytes: bytes,
    bank_profile: str = "auto",
    page_range: tuple[int, int] | None = None,
    table_settings: dict | None = None,
) -> list[pd.DataFrame]:
    """
    Extract transaction tables from a PDF statement.

    Returns a list of cleaned DataFrames (one per detected table section).
    Most statements yield exactly one DataFrame.
    """
    settings = table_settings or DEFAULT_TABLE_SETTINGS

    # Detect bank from first-page text when auto
    detected_bank = bank_profile
    if bank_profile == "auto":
        first_text = _get_first_page_text(pdf_bytes)
        detected_bank = detect_bank(first_text)

    profile = get_profile(detected_bank)

    # Primary extraction path
    raw_pages = _extract_with_pdfplumber(pdf_bytes, page_range, settings)

    # If lines strategy found nothing, retry with text strategy
    if not any(raw_pages):
        raw_pages = _extract_with_pdfplumber(pdf_bytes, page_range, TEXT_STRATEGY_SETTINGS)

    # Fallback to PyMuPDF if pdfplumber still finds nothing
    if not any(raw_pages):
        raw_pages = _extract_with_pymupdf(pdf_bytes, page_range)

    if not any(raw_pages):
        return []

    df = stitch_multipage_table(raw_pages)
    if df.empty:
        return []

    df = normalize_columns(df, profile)
    df = clean_dataframe(df, profile)
    return [df]


def _get_first_page_text(pdf_bytes: bytes) -> str:
    """Extract plain text from the first page for bank detection."""
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        if not pdf.pages:
            return ""
        return pdf.pages[0].extract_text() or ""


def _page_indices(pdf_bytes: bytes, page_range: tuple[int, int] | None) -> range:
    """Return 0-based page indices to process."""
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        total = len(pdf.pages)
    if page_range is None:
        return range(total)
    start = max(0, page_range[0])
    end = min(total, page_range[1])
    return range(start, end)


def _extract_with_pdfplumber(
    pdf_bytes: bytes,
    page_range: tuple[int, int] | None,
    table_settings: dict,
) -> list[list[list[str | None]]]:
    """Extract raw table rows from each page using pdfplumber."""
    indices = _page_indices(pdf_bytes, page_range)
    result: list[list[list[str | None]]] = []
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for i in indices:
            page = pdf.pages[i]
            table = page.extract_table(table_settings=table_settings)
            result.append(table or [])
    return result


def _extract_with_pymupdf(
    pdf_bytes: bytes,
    page_range: tuple[int, int] | None,
) -> list[list[list[str | None]]]:
    """Fallback extraction using PyMuPDF's find_tables() algorithm."""
    try:
        import fitz  # PyMuPDF
    except ImportError:
        return []

    result: list[list[list[str | None]]] = []
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    total = doc.page_count
    if page_range is None:
        indices = range(total)
    else:
        indices = range(max(0, page_range[0]), min(total, page_range[1]))

    for i in indices:
        page = doc[i]
        tabs = page.find_tables()
        if not tabs or not tabs.tables:
            result.append([])
            continue
        # Use the first (usually largest) table on the page
        rows = tabs.tables[0].extract()
        result.append(rows or [])

    doc.close()
    return result


def stitch_multipage_table(
    raw_pages: list[list[list[str | None]]],
    header_row_index: int = 0,
) -> pd.DataFrame:
    """
    Combine per-page raw rows into one DataFrame.
    Pages 2+ often repeat the header — detect and drop duplicate headers.
    """
    all_rows: list[list[str | None]] = []
    header: list[str | None] | None = None

    for page_rows in raw_pages:
        if not page_rows:
            continue
        if header is None:
            # First page sets the header
            if len(page_rows) <= header_row_index:
                continue
            header = page_rows[header_row_index]
            all_rows.extend(page_rows[header_row_index + 1 :])
        else:
            # Subsequent pages: skip row if it matches the header
            for row in page_rows:
                if row == header:
                    continue
                all_rows.append(row)

    if header is None or not all_rows:
        return pd.DataFrame()

    # Build column names — fall back to positional names for None headers
    col_names = [
        (str(h) if h is not None else f"col_{i}") for i, h in enumerate(header)
    ]
    # Trim or pad rows to match header length
    n = len(col_names)
    padded = [
        (list(row[:n]) + [None] * max(0, n - len(row))) for row in all_rows
    ]
    return pd.DataFrame(padded, columns=col_names)
