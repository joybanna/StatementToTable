import io

import pandas as pd
import pdfplumber
import streamlit as st

from extractor import extract_tables_from_pdf
from utils import dataframe_to_csv_bytes, dataframe_to_excel_bytes

st.set_page_config(
    page_title="Statement to Table",
    page_icon="📄",
    layout="centered",
)

BANK_OPTIONS = {
    "Auto-detect": "auto",
    "SCB ไทยพาณิชย์": "scb",
    "Krungthai กรุงไทย": "krungthai",
    "Bangkok Bank กรุงเทพ": "bbl",
    "KBank กสิกรไทย": "kasikorn",
    "TTB ทีทีบี": "ttb",
}


@st.cache_data(show_spinner=False)
def _cached_extract(pdf_bytes: bytes, bank: str) -> list:
    dfs = extract_tables_from_pdf(pdf_bytes, bank_profile=bank)
    return [df.to_dict(orient="records") for df in dfs]


def main() -> None:
    # ── Header ──────────────────────────────────────────────
    st.title("Statement to Table")
    st.caption("แปลง PDF Statement ธนาคารให้เป็นตาราง · รองรับภาษาไทย")

    st.divider()

    # ── How to use ──────────────────────────────────────────
    with st.expander("วิธีใช้งาน / How to use", expanded=True):
        st.markdown(
            """
**ขั้นตอน / Steps**

1. **เลือกธนาคาร** — ถ้าไม่แน่ใจให้ใช้ Auto-detect
   *Select your bank — use Auto-detect if unsure*

2. **อัพโหลดไฟล์ PDF** — Statement จากธนาคาร (หลายหน้าได้)
   *Upload your bank statement PDF — multi-page supported*

3. **ตรวจสอบข้อมูล** — ดูตัวอย่างข้อมูลที่แปลงได้
   *Check the preview table*

4. **ดาวน์โหลด** — เลือก CSV หรือ Excel
   *Download as CSV or Excel*

---
> **หมายเหตุ:** รองรับเฉพาะ PDF ที่มีข้อความ (ไม่ใช่ภาพสแกน)
> *Note: Text-based PDFs only — scanned images are not supported*
"""
        )

    st.divider()

    # ── Settings ────────────────────────────────────────────
    bank_label = st.selectbox("ธนาคาร / Bank", options=list(BANK_OPTIONS.keys()), index=0)
    bank_key = BANK_OPTIONS[bank_label]

    uploaded = st.file_uploader("อัพโหลด PDF / Upload PDF", type=["pdf"])

    if uploaded is None:
        return

    pdf_bytes = uploaded.read()

    # ── Extraction ──────────────────────────────────────────
    with st.spinner("กำลังแปลงข้อมูล..."):
        records_list = _cached_extract(pdf_bytes, bank_key)

    if not records_list:
        st.error("ไม่พบตารางในไฟล์นี้ กรุณาตรวจสอบว่า PDF มีข้อความ (ไม่ใช่ภาพสแกน)")
        st.caption("No table found. Make sure the PDF is text-based, not a scanned image.")
        return

    df = pd.DataFrame(records_list[0])

    # ── Summary ─────────────────────────────────────────────
    st.divider()

    c1, c2, c3 = st.columns(3)
    c1.metric("แถว / Rows", len(df))
    c2.metric("คอลัมน์ / Columns", len(df.columns))
    if "date" in df.columns:
        valid = df["date"].dropna()
        if not valid.empty:
            c3.metric("ช่วงวันที่", f"{valid.iloc[0]} – {valid.iloc[-1]}")

    # ── Preview ─────────────────────────────────────────────
    st.dataframe(df, use_container_width=True, height=400)

    # ── Download ─────────────────────────────────────────────
    st.divider()
    st.markdown("**ดาวน์โหลด / Download**")

    d1, d2 = st.columns(2)
    d1.download_button(
        "CSV",
        data=dataframe_to_csv_bytes(df),
        file_name="statement.csv",
        mime="text/csv",
        use_container_width=True,
    )
    d2.download_button(
        "Excel",
        data=dataframe_to_excel_bytes(df),
        file_name="statement.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

    # ── Debug ────────────────────────────────────────────────
    with st.expander("Debug: raw text (page 1)"):
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            st.text(pdf.pages[0].extract_text() if pdf.pages else "—")


if __name__ == "__main__":
    main()
