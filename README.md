# Statement to Table

แปลง PDF Statement ธนาคารเป็น CSV / Excel รองรับภาษาไทยและ PDF หลายหน้า

Convert Thai bank statement PDFs to CSV / Excel. Supports multi-page PDFs and Thai language.

## Supported Banks / ธนาคารที่รองรับ

| ธนาคาร | Bank | สถานะ |
|---|---|---|
| ไทยพาณิชย์ | SCB | ✅ |
| กรุงไทย | Krungthai | ✅ |
| กรุงเทพ | Bangkok Bank | ✅ |
| กสิกรไทย | KBank | ✅ |
| ทีทีบี | TTB | ✅ |
| อื่นๆ | Generic (auto) | ✅ |

## Local Setup / ติดตั้งใช้งาน

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

เปิด browser ที่ http://localhost:8501

## Usage / วิธีใช้

1. เลือกธนาคาร (หรือใช้ Auto-detect)
2. อัพโหลด PDF Statement
3. ตรวจสอบข้อมูลใน Preview
4. ดาวน์โหลด CSV หรือ Excel

## Adding a New Bank Profile / เพิ่มธนาคารใหม่

แก้ไข [bank_profiles.py](bank_profiles.py) — เพิ่ม entry ใน `BANK_PROFILES` dict และเพิ่ม keywords ใน `_DETECTION_KEYWORDS`

## Deploy to Streamlit Cloud

1. Push repo ขึ้น GitHub
2. ไปที่ [share.streamlit.io](https://share.streamlit.io)
3. New App → เลือก repo → Main file path: `app.py`
4. Deploy

## Known Limitations

- PDF ที่เป็นรูปภาพ (scanned image PDF) ไม่รองรับ — ต้องใช้ OCR เพิ่มเติม
- ตารางที่ไม่มีเส้นกรอบชัดเจนอาจต้องปรับ strategy เป็น text ใน sidebar debug
