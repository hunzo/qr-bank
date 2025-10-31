แน่นอนครับ\! นี่คือไฟล์ **`README.md`** ที่สมบูรณ์สำหรับโปรเจกต์ **FastAPI Slip QR Code Scanner and Decoder** ของคุณ โดยรวมวิธีการติดตั้ง Docker และการใช้งาน API ที่คุณสร้างไว้ทั้งหมดครับ

---

# 📄 QR Code Scanner & TLV Decoder (FastAPI)

## 🌟 ภาพรวม (Overview)

โปรเจกต์นี้คือ API ที่สร้างด้วย **FastAPI** และ **Python** สำหรับจัดการสลิปโอนเงิน โดยมีความสามารถหลักคือ:

1.  **สแกนรูปภาพสลิป** เพื่ออ่านข้อมูลดิบจาก **QR Code** (ใช้ `pyzbar`).
2.  **ถอดรหัส (Decode)** ข้อมูลดิบนั้นตามโครงสร้าง **Tag-Length-Value (TLV)** ที่ใช้ในมาตรฐาน Thai QR Code.
3.  ตรวจสอบสถานะการถอดรหัสและคืนค่า HTTP Status Code ที่เหมาะสม (200, 404, 422).

---

## 🚀 การติดตั้งและเริ่มต้นใช้งาน (Setup and Run)

เนื่องจากโปรเจกต์นี้ใช้ไลบรารีภายนอกของ Linux (`libzbar0`) จึงแนะนำให้รันผ่าน **Docker** เพื่อให้มั่นใจว่าสภาพแวดล้อมการทำงานจะถูกต้อง 100%

### 1\. ความต้องการเบื้องต้น

- **Docker**
- **Docker Compose** (ทางเลือก)

### 2\. การ Build และ Run Container

ตรวจสอบให้แน่ใจว่าไฟล์ `main.py`, `requirements.txt`, และ `Dockerfile` อยู่ในโฟลเดอร์เดียวกัน จากนั้นรันคำสั่งเหล่านี้:

1.  **Build Docker Image:**

    ```bash
    docker build -t qr-scanner .
    ```

2.  **Run Container:**

    ```bash
    docker run -d --rm --name qr-app -p 8000:8000 qr-scanner
    ```

    _API จะเปิดใช้งานที่พอร์ต `8000` ของเครื่องคุณ_

### 3\. การเข้าถึง API

คุณสามารถเข้าถึงหน้าเอกสาร API (Swagger UI) เพื่อทดสอบการใช้งานได้ที่:

➡️ **`http://localhost:8000/docs`**

---

## ⚙️ การใช้งาน API Endpoint

โปรเจกต์นี้มี Endpoint หลักเพียงตัวเดียวคือ `/scan-and-decode-slip/`

### 🔗 POST /scan-and-decode-slip/

| คำอธิบาย   | รับไฟล์รูปภาพสลิป (PNG, JPG) ที่มี QR Code |
| :--------- | :----------------------------------------- |
| **Method** | `POST`                                     |
| **Path**   | `/scan-and-decode-slip/`                   |
| **Type**   | `multipart/form-data` (File Upload)        |

#### ผลลัพธ์ (Response Status Codes)

|           Status Code           | สถานการณ์                                                                |
| :-----------------------------: | :----------------------------------------------------------------------- |
|          **`200 OK`**           | สแกนสำเร็จ และถอดรหัส TLV ได้สมบูรณ์ หรือได้บางส่วน (Partial Decode)     |
|      **`400 Bad Request`**      | ผู้ใช้ไม่ได้อัปโหลดไฟล์รูปภาพ                                            |
|       **`404 Not Found`**       | ไม่พบ QR Code ในรูปภาพที่อัปโหลด                                         |
| **`422 Unprocessable Entity`**  | สแกนได้ข้อมูลดิบ แต่โครงสร้างข้อมูล **ไม่สามารถถอดรหัส** เป็น TLV ได้เลย |
| **`500 Internal Server Error`** | ข้อผิดพลาดภายในเซิร์ฟเวอร์ที่ไม่คาดคิด                                   |

#### ตัวอย่าง Response Body (200 OK - Partial Decode)

```json
{
  "filename": "slip.png",
  "status": "partial_decode",
  "raw_qr_data": "0040000600000101030040219055255DJAQCUN2RWZMK5102TH9104BAA4",
  "tlv_decoded_data": [
    {
      "tag": "00",
      "length": 40,
      "value": "000600000101030040219055255DJAQCUN2RWZMK5102TH9104BAA4"
    }
  ],
  "warning": "การถอดรหัส TLV ไม่สมบูรณ์ (พบข้อมูลขาดหายหรือรูปแบบไม่ถูกต้อง) โปรดตรวจสอบ 'error' ใน tlv_decoded_data"
}
```

#### ตัวอย่าง Response Body (422 Unprocessable Entity)

```json
{
  "detail": {
    "status": "decoding_failed",
    "message": "ข้อมูล QR Code ถูกอ่านได้แล้ว แต่ไม่สามารถถอดรหัสตามโครงสร้าง TLV ได้ (อาจไม่ใช่รูปแบบ TLV หรือเสียหายอย่างรุนแรง)",
    "raw_qr_data": "Raw data that could not be decoded..."
  }
}
```

---

## ⚠️ ข้อควรระวัง (Disclaimer)

- API นี้ทำหน้าที่เพียงแค่ **อ่านและถอดรหัสโครงสร้างข้อมูล** ตามมาตรฐาน TLV เท่านั้น
- ข้อมูลภายใน Tag บางส่วน (เช่น Tag 02, 51, 62) อาจเป็นข้อมูลที่ **เข้ารหัสเฉพาะ (Proprietary)** ของธนาคาร ซึ่ง API นี้ไม่สามารถถอดรหัสออกมาเป็นยอดเงิน/รหัสอ้างอิงได้โดยตรง
- API **ไม่สามารถยืนยัน** ได้ว่าสลิปนั้นเป็นสลิป **ของจริง** หรือ **สลิปปลอม** วิธีที่ปลอดภัยที่สุดคือการตรวจสอบยอดเงินในบัญชีของคุณโดยตรง
