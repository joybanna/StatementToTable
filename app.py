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

st.markdown(
    """
<style>
    /* Hide Streamlit default top padding */
    .block-container { padding-top: 2rem; }

    /* Hero section */
    .hero { text-align: center; padding: 1.5rem 0 0.5rem; }
    .hero h1 { font-size: 2rem; font-weight: 700; margin-bottom: 0.25rem; }
    .hero p  { color: #6b7280; font-size: 0.95rem; margin: 0; }

    /* Step pills */
    .steps {
        display: flex;
        gap: 0.75rem;
        margin: 1.5rem 0;
        flex-wrap: wrap;
    }
    .step {
        flex: 1;
        min-width: 110px;
        background: #f0f4ff;
        border-radius: 10px;
        padding: 0.75rem 0.5rem;
        text-align: center;
        font-size: 0.82rem;
        color: #374151;
        line-height: 1.4;
    }
    .step span {
        display: block;
        font-size: 1.25rem;
        font-weight: 700;
        color: #1a56db;
        margin-bottom: 0.25rem;
    }

    /* Note bar */
    .note {
        background: #fffbeb;
        border-left: 3px solid #f59e0b;
        border-radius: 0 6px 6px 0;
        padding: 0.5rem 0.75rem;
        font-size: 0.8rem;
        color: #78350f;
        margin-bottom: 1.5rem;
    }

    /* Download buttons spacing */
    div[data-testid="stDownloadButton"] button {
        width: 100%;
        font-weight: 600;
    }
</style>
""",
    unsafe_allow_html=True,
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
    # ── Hero ────────────────────────────────────────────────
    st.markdown(
        """
<div class="hero">
    <h1>📄 Statement to Table</h1>
    <p>แปลง PDF Statement ธนาคารให้เป็นตาราง · รองรับภาษาไทย</p>
</div>
""",
        unsafe_allow_html=True,
    )

    # ── Steps ────────────────────────────────────────────────
    st.markdown(
        """
<div class="steps">
    <div class="step"><span>1</span>เลือกธนาคาร<br>Select bank</div>
    <div class="step"><span>2</span>อัพโหลด PDF<br>Upload PDF</div>
    <div class="step"><span>3</span>ตรวจสอบข้อมูล<br>Preview data</div>
    <div class="step"><span>4</span>ดาวน์โหลด<br>Download</div>
</div>
<div class="note">
    ⚠️ รองรับเฉพาะ PDF ที่มีข้อความ (ไม่ใช่ภาพสแกน) · Text-based PDFs only
</div>
""",
        unsafe_allow_html=True,
    )

    # ── Controls ─────────────────────────────────────────────
    col_bank, col_upload = st.columns([1, 2])
    with col_bank:
        bank_label = st.selectbox(
            "ธนาคาร / Bank",
            options=list(BANK_OPTIONS.keys()),
            index=0,
            label_visibility="visible",
        )
    with col_upload:
        uploaded = st.file_uploader(
            "อัพโหลด PDF / Upload PDF",
            type=["pdf"],
            label_visibility="visible",
        )

    bank_key = BANK_OPTIONS[bank_label]

    if uploaded is None:
        return

    pdf_bytes = uploaded.read()

    # ── Extraction ──────────────────────────────────────────
    with st.spinner("กำลังแปลงข้อมูล..."):
        records_list = _cached_extract(pdf_bytes, bank_key)

    if not records_list:
        st.error(
            "ไม่พบตารางในไฟล์นี้ — กรุณาตรวจสอบว่า PDF มีข้อความ (ไม่ใช่ภาพสแกน)\n\n"
            "No table found. Make sure the PDF is text-based, not a scanned image."
        )
        return

    df = pd.DataFrame(records_list[0])

    # ── Summary metrics ──────────────────────────────────────
    st.divider()
    c1, c2, c3 = st.columns(3)
    c1.metric("Rows", len(df))
    c2.metric("Columns", len(df.columns))
    if "date" in df.columns:
        valid = df["date"].dropna()
        if not valid.empty:
            c3.metric("Date range", f"{valid.iloc[0]} – {valid.iloc[-1]}")

    # ── Data preview ─────────────────────────────────────────
    st.dataframe(df, use_container_width=True, height=400)

    # ── Download ─────────────────────────────────────────────
    st.markdown("**ดาวน์โหลด / Download**")
    d1, d2, _ = st.columns([1, 1, 2])
    d1.download_button(
        "⬇ CSV",
        data=dataframe_to_csv_bytes(df),
        file_name="statement.csv",
        mime="text/csv",
        use_container_width=True,
    )
    d2.download_button(
        "⬇ Excel",
        data=dataframe_to_excel_bytes(df),
        file_name="statement.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

    # ── Debug (collapsed) ────────────────────────────────────
    with st.expander("Debug: raw text (page 1)", expanded=False):
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            st.text(pdf.pages[0].extract_text() if pdf.pages else "—")


if __name__ == "__main__":
    main()
