import streamlit as st

from bank_profiles import BANK_PROFILES
from extractor import extract_tables_from_pdf
from utils import dataframe_to_csv_bytes, dataframe_to_excel_bytes

st.set_page_config(
    page_title="Statement to Table",
    page_icon="📊",
    layout="wide",
)

BANK_OPTIONS = {
    "อัตโนมัติ (Auto-detect)": "auto",
    "SCB ไทยพาณิชย์": "scb",
    "Krungthai กรุงไทย": "krungthai",
    "Bangkok Bank กรุงเทพ": "bbl",
    "KBank กสิกรไทย": "kasikorn",
    "TTB ทีทีบี": "ttb",
}


def render_sidebar() -> dict:
    st.sidebar.header("⚙️ ตั้งค่า / Settings")

    bank_label = st.sidebar.selectbox(
        "ธนาคาร / Bank",
        options=list(BANK_OPTIONS.keys()),
        index=0,
    )
    bank_key = BANK_OPTIONS[bank_label]

    use_page_range = st.sidebar.checkbox("เลือกช่วงหน้า / Custom page range", value=False)
    page_start = 0
    page_end = 9999
    if use_page_range:
        col1, col2 = st.sidebar.columns(2)
        page_start = col1.number_input("หน้าเริ่ม / Start", min_value=1, value=1, step=1) - 1
        page_end = col2.number_input("หน้าสิ้นสุด / End", min_value=1, value=10, step=1)

    show_debug = st.sidebar.checkbox("แสดงข้อมูล Debug / Show raw text", value=False)

    return {
        "bank": bank_key,
        "page_range": (int(page_start), int(page_end)) if use_page_range else None,
        "show_debug": show_debug,
    }


def render_upload_section() -> bytes | None:
    st.title("📊 Statement to Table")
    st.markdown("แปลง PDF Statement ธนาคารเป็น CSV / Excel — รองรับภาษาไทย")

    uploaded = st.file_uploader(
        "อัพโหลด PDF Statement / Upload PDF Statement",
        type=["pdf"],
        help="รองรับ PDF หลายหน้า ขนาดสูงสุด 200 MB",
    )
    if uploaded is None:
        return None
    return uploaded.read()


@st.cache_data(show_spinner=False)
def _cached_extract(
    pdf_bytes: bytes,
    bank: str,
    page_start: int | None,
    page_end: int | None,
) -> list:
    page_range = (page_start, page_end) if page_start is not None else None
    dfs = extract_tables_from_pdf(pdf_bytes, bank_profile=bank, page_range=page_range)
    # Cache-safe: convert to list of dicts
    return [df.to_dict(orient="records") for df in dfs]


def run_extraction(pdf_bytes: bytes, config: dict):
    bank = config["bank"]
    pr = config["page_range"]

    with st.spinner("กำลังแปลงข้อมูล... / Extracting..."):
        ps = pr[0] if pr else None
        pe = pr[1] if pr else None
        records_list = _cached_extract(pdf_bytes, bank, ps, pe)

    if not records_list:
        st.error("ไม่พบตารางในไฟล์นี้ / No table found in this PDF.")
        return None

    import pandas as pd

    return [pd.DataFrame(records) for records in records_list]


def render_preview(df, filename_stem: str) -> None:
    st.subheader("📋 ตัวอย่างข้อมูล / Data Preview")

    col1, col2, col3 = st.columns(3)
    col1.metric("จำนวนแถว / Rows", len(df))
    col2.metric("จำนวนคอลัมน์ / Columns", len(df.columns))

    if "date" in df.columns:
        valid_dates = df["date"].dropna()
        if not valid_dates.empty:
            col3.metric("ช่วงวันที่ / Date range", f"{valid_dates.iloc[0]} → {valid_dates.iloc[-1]}")

    # Financial summary
    if "debit" in df.columns or "credit" in df.columns:
        s1, s2, s3 = st.columns(3)
        if "debit" in df.columns:
            s1.metric("รวมรายจ่าย / Total debit", f"{df['debit'].sum():,.2f}")
        if "credit" in df.columns:
            s2.metric("รวมรายรับ / Total credit", f"{df['credit'].sum():,.2f}")
        if "balance" in df.columns:
            last_bal = df["balance"].dropna()
            if not last_bal.empty:
                s3.metric("ยอดสุดท้าย / Last balance", f"{last_bal.iloc[-1]:,.2f}")

    st.dataframe(df.head(50), use_container_width=True)

    # Column rename expander
    with st.expander("✏️ เปลี่ยนชื่อคอลัมน์ / Rename columns"):
        new_names = {}
        for col in df.columns:
            new_name = st.text_input(f"`{col}`", value=col, key=f"rename_{col}")
            new_names[col] = new_name
        if st.button("นำไปใช้ / Apply rename"):
            df = df.rename(columns=new_names)
            st.success("เปลี่ยนชื่อสำเร็จ / Columns renamed.")
            st.dataframe(df.head(20), use_container_width=True)

    return df


def render_download_buttons(df, filename_stem: str) -> None:
    st.subheader("⬇️ ดาวน์โหลด / Download")
    c1, c2 = st.columns(2)
    c1.download_button(
        label="📄 ดาวน์โหลด CSV",
        data=dataframe_to_csv_bytes(df),
        file_name=f"{filename_stem}.csv",
        mime="text/csv",
    )
    c2.download_button(
        label="📊 ดาวน์โหลด Excel",
        data=dataframe_to_excel_bytes(df),
        file_name=f"{filename_stem}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


def main() -> None:
    config = render_sidebar()
    pdf_bytes = render_upload_section()

    if pdf_bytes is None:
        st.info("กรุณาอัพโหลดไฟล์ PDF Statement เพื่อเริ่มต้น / Please upload a PDF statement to begin.")
        return

    st.divider()

    dfs = run_extraction(pdf_bytes, config)
    if dfs is None:
        return

    for i, df in enumerate(dfs):
        if len(dfs) > 1:
            st.markdown(f"### ตาราง {i + 1} / Table {i + 1}")

        filename_stem = f"statement_table_{i + 1}" if len(dfs) > 1 else "statement"
        df = render_preview(df, filename_stem) or df
        render_download_buttons(df, filename_stem)

    if config["show_debug"]:
        with st.expander("🔍 Debug: Raw PDF text (page 1)"):
            import io
            import pdfplumber
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                if pdf.pages:
                    st.text(pdf.pages[0].extract_text() or "(ไม่มีข้อความ / no text)")


if __name__ == "__main__":
    main()
