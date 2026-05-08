import pandas as pd

BANK_PROFILES: dict[str, dict] = {
    "scb": {
        "name_th": "ธนาคารไทยพาณิชย์",
        "name_en": "SCB",
        "header_keywords": ["วันที่", "รายการ", "ถอน", "ฝาก", "คงเหลือ"],
        "date_col_index": 0,
        "description_col_index": 1,
        "debit_col_index": 2,
        "credit_col_index": 3,
        "balance_col_index": 4,
        "date_formats": ["%d/%m/%Y", "%d-%m-%Y", "%d %b %Y"],
    },
    "krungthai": {
        "name_th": "กรุงไทย",
        "name_en": "Krungthai",
        "header_keywords": ["วันที่", "คำอธิบาย", "เดบิต", "เครดิต", "ยอดคงเหลือ"],
        "date_col_index": 0,
        "description_col_index": 1,
        "debit_col_index": 2,
        "credit_col_index": 3,
        "balance_col_index": 4,
        "date_formats": ["%d/%m/%Y", "%d/%m/%y"],
    },
    "bbl": {
        "name_th": "กรุงเทพ",
        "name_en": "Bangkok Bank",
        "header_keywords": ["Date", "Description", "Debit", "Credit", "Balance"],
        "date_col_index": 0,
        "description_col_index": 1,
        "debit_col_index": 2,
        "credit_col_index": 3,
        "balance_col_index": 4,
        "date_formats": ["%d/%m/%Y", "%d %B %Y"],
    },
    "kasikorn": {
        "name_th": "กสิกรไทย",
        "name_en": "KBank",
        "header_keywords": ["วันที่ทำรายการ", "รายละเอียด", "จำนวนเงิน", "คงเหลือ"],
        "date_col_index": 0,
        "description_col_index": 1,
        "debit_col_index": 2,
        "credit_col_index": 3,
        "balance_col_index": 4,
        "date_formats": ["%d/%m/%Y"],
    },
    "ttb": {
        "name_th": "ทีทีบี",
        "name_en": "TTB",
        "header_keywords": ["วันที่", "รายการ", "เดบิต", "เครดิต", "คงเหลือ"],
        "date_col_index": 0,
        "description_col_index": 1,
        "debit_col_index": 2,
        "credit_col_index": 3,
        "balance_col_index": 4,
        "date_formats": ["%d/%m/%Y"],
    },
}

GENERIC_PROFILE: dict = {
    "name_th": "ทั่วไป",
    "name_en": "Generic",
    "header_keywords": [],
    "date_col_index": 0,
    "description_col_index": 1,
    "debit_col_index": 2,
    "credit_col_index": 3,
    "balance_col_index": 4,
    "date_formats": ["%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d/%m/%y"],
}

# Maps keywords found in PDF text → profile key
_DETECTION_KEYWORDS: list[tuple[str, str]] = [
    ("ไทยพาณิชย์", "scb"),
    ("SCB", "scb"),
    ("กรุงไทย", "krungthai"),
    ("Krungthai", "krungthai"),
    ("KTB", "krungthai"),
    ("กรุงเทพ", "bbl"),
    ("Bangkok Bank", "bbl"),
    ("BBL", "bbl"),
    ("กสิกร", "kasikorn"),
    ("KBank", "kasikorn"),
    ("KBANK", "kasikorn"),
    ("ทีทีบี", "ttb"),
    ("TTB", "ttb"),
    ("TMB", "ttb"),
]


def detect_bank(first_page_text: str) -> str:
    """Scan first-page text for bank-identifying keywords. Returns profile key or 'generic'."""
    for keyword, bank_key in _DETECTION_KEYWORDS:
        if keyword in first_page_text:
            return bank_key
    return "generic"


def get_profile(bank_key: str) -> dict:
    """Return bank profile dict; falls back to GENERIC_PROFILE."""
    return BANK_PROFILES.get(bank_key, GENERIC_PROFILE)


def normalize_columns(df: pd.DataFrame, profile: dict) -> pd.DataFrame:
    """
    Rename raw extracted columns to standard names using index mapping from profile.
    Unmapped columns are kept with their original names.
    """
    col_map = {
        profile.get("date_col_index"): "date",
        profile.get("description_col_index"): "description",
        profile.get("debit_col_index"): "debit",
        profile.get("credit_col_index"): "credit",
        profile.get("balance_col_index"): "balance",
    }
    cols = list(df.columns)
    new_cols = []
    for i, col in enumerate(cols):
        new_cols.append(col_map.get(i, col))
    df = df.copy()
    df.columns = new_cols
    return df
