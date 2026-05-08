import io
import re
from datetime import datetime

import pandas as pd


def clean_thai_amount(value: str | None) -> float | None:
    """Convert Thai bank amount strings like '1,234.56' or '1,234.56 CR' to float."""
    if value is None:
        return None
    value = str(value).strip()
    if not value or value in ("-", "–", "—"):
        return None
    # Remove CR/DR suffix (credit/debit marker)
    value = re.sub(r"\s*(CR|DR|cr|dr)\s*$", "", value)
    # Remove thousands separators and whitespace
    value = value.replace(",", "").replace(" ", "")
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def parse_thai_date(value: str | None, formats: list[str]) -> str | None:
    """
    Parse a date string to ISO format 'YYYY-MM-DD'.
    Handles Thai Buddhist Era years (พ.ศ.) by subtracting 543 when year > 2400.
    """
    if value is None:
        return None
    value = str(value).strip()
    if not value:
        return None
    for fmt in formats:
        try:
            dt = datetime.strptime(value, fmt)
            # Buddhist Era conversion
            if dt.year > 2400:
                dt = dt.replace(year=dt.year - 543)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def clean_dataframe(df: pd.DataFrame, profile: dict) -> pd.DataFrame:
    """Apply amount and date cleaning; drop blank rows."""
    df = df.copy()

    date_col = "date"
    amount_cols = ["debit", "credit", "balance"]
    date_formats = profile.get("date_formats", ["%d/%m/%Y"])

    if date_col in df.columns:
        df[date_col] = df[date_col].apply(lambda v: parse_thai_date(v, date_formats))

    for col in amount_cols:
        if col in df.columns:
            df[col] = df[col].apply(clean_thai_amount)

    # Drop rows where all financial columns are None (blank spacer rows)
    financial_cols = [c for c in amount_cols if c in df.columns]
    if financial_cols:
        mask = df[financial_cols].isnull().all(axis=1)
        df = df[~mask]

    df = df.reset_index(drop=True)
    return df


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Serialize DataFrame to CSV bytes with UTF-8-BOM so Excel shows Thai correctly."""
    return df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")


def dataframe_to_excel_bytes(df: pd.DataFrame) -> bytes:
    """Serialize DataFrame to Excel bytes using openpyxl."""
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Statement")
    return buf.getvalue()
