import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from utils import clean_thai_amount, parse_thai_date, dataframe_to_csv_bytes
import pandas as pd


def test_clean_amount_basic():
    assert clean_thai_amount("1,234.56") == 1234.56


def test_clean_amount_cr_suffix():
    assert clean_thai_amount("500.00 CR") == 500.0


def test_clean_amount_dr_suffix():
    assert clean_thai_amount("200.00 DR") == 200.0


def test_clean_amount_none():
    assert clean_thai_amount(None) is None


def test_clean_amount_empty():
    assert clean_thai_amount("") is None


def test_clean_amount_dash():
    assert clean_thai_amount("-") is None


def test_parse_date_slash():
    assert parse_thai_date("01/06/2025", ["%d/%m/%Y"]) == "2025-06-01"


def test_parse_date_buddhist_era():
    # 2568 พ.ศ. = 2025 ค.ศ.
    assert parse_thai_date("01/06/2568", ["%d/%m/%Y"]) == "2025-06-01"


def test_parse_date_none():
    assert parse_thai_date(None, ["%d/%m/%Y"]) is None


def test_parse_date_invalid():
    assert parse_thai_date("not-a-date", ["%d/%m/%Y"]) is None


def test_parse_date_multiple_formats():
    result = parse_thai_date("01-06-2025", ["%d/%m/%Y", "%d-%m-%Y"])
    assert result == "2025-06-01"


def test_csv_bytes_utf8_bom():
    df = pd.DataFrame({"คอลัมน์": ["ค่า1", "ค่า2"]})
    data = dataframe_to_csv_bytes(df)
    # UTF-8-BOM starts with EF BB BF
    assert data[:3] == b"\xef\xbb\xbf"


def test_csv_bytes_contains_thai():
    df = pd.DataFrame({"description": ["โอนเงิน", "ชำระค่า"]})
    data = dataframe_to_csv_bytes(df)
    assert "โอนเงิน".encode("utf-8") in data
