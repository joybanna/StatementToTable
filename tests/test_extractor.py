import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pandas as pd
from extractor import stitch_multipage_table
from bank_profiles import detect_bank, get_profile, normalize_columns


def test_stitch_single_page():
    raw = [
        [
            ["Date", "Description", "Debit", "Credit", "Balance"],
            ["01/06/2025", "Transfer", "500.00", None, "4500.00"],
            ["02/06/2025", "Salary", None, "10000.00", "14500.00"],
        ]
    ]
    df = stitch_multipage_table(raw)
    assert len(df) == 2
    assert list(df.columns) == ["Date", "Description", "Debit", "Credit", "Balance"]


def test_stitch_drops_duplicate_header():
    header = ["Date", "Description", "Debit", "Credit", "Balance"]
    raw = [
        [header, ["01/06/2025", "Transfer", "500.00", None, "4500.00"]],
        [header, ["02/06/2025", "Salary", None, "10000.00", "14500.00"]],
    ]
    df = stitch_multipage_table(raw)
    assert len(df) == 2


def test_stitch_empty_pages():
    raw = [[], [], []]
    df = stitch_multipage_table(raw)
    assert df.empty


def test_stitch_mixed_empty():
    raw = [
        [["วันที่", "รายการ", "ถอน", "ฝาก", "คงเหลือ"],
         ["01/06/2568", "โอนเงิน", "500.00", None, "4500.00"]],
        [],
        [["วันที่", "รายการ", "ถอน", "ฝาก", "คงเหลือ"],
         ["03/06/2568", "ชำระค่า", "200.00", None, "4300.00"]],
    ]
    df = stitch_multipage_table(raw)
    assert len(df) == 2


def test_detect_bank_scb():
    assert detect_bank("ธนาคารไทยพาณิชย์ จำกัด (มหาชน)") == "scb"


def test_detect_bank_ktb():
    assert detect_bank("ธนาคารกรุงไทย KTB") == "krungthai"


def test_detect_bank_generic():
    assert detect_bank("Some unknown bank statement") == "generic"


def test_normalize_columns():
    profile = get_profile("scb")
    df = pd.DataFrame([["01/06/2568", "Transfer", "500", None, "4500"]],
                      columns=["c0", "c1", "c2", "c3", "c4"])
    result = normalize_columns(df, profile)
    assert "date" in result.columns
    assert "description" in result.columns
    assert "debit" in result.columns
