import io
from fastapi import FastAPI, UploadFile, File, HTTPException, status
from pyzbar.pyzbar import decode
from PIL import Image
from typing import List, Dict, Union

# สร้าง FastAPI app
app = FastAPI(
    title="Integrated Slip QR Code Scanner & Decoder API",
    description="API สำหรับสแกนรูปภาพสลิป, อ่าน QR Code, และถอดรหัส TLV ในขั้นตอนเดียว"
)

# -------------------------------------------------------------
# 💡 ฟังก์ชันสำหรับถอดรหัส TLV (เหมือนเดิม)
# -------------------------------------------------------------


def decode_tlv(qr_data: str) -> List[Dict[str, Union[str, int]]]:
    """
    ถอดรหัสข้อมูล QR Code ในรูปแบบ Tag-Length-Value (TLV)
    """
    results = []
    index = 0
    while index < len(qr_data):
        # 1. อ่าน Tag ID (2 หลัก)
        if index + 2 > len(qr_data):
            break
        tag = qr_data[index:index + 2]
        index += 2

        # 2. อ่าน Length (2 หลัก)
        if index + 2 > len(qr_data):
            results.append(
                {"tag": tag, "error": f"Value for tag {tag} is incomplete (missing Length)"})
            break

        length_str = qr_data[index:index + 2]
        index += 2

        # 3. แปลง Length เป็นตัวเลข และอ่าน Value
        try:
            length = int(length_str)
        except ValueError:
            results.append({"tag": tag, "length_str": length_str,
                           "error": "Length is not a number. Stopping decode."})
            break

        value = qr_data[index:index + length]
        index += length

        # 4. ตรวจสอบความสมบูรณ์
        if len(value) != length:
            results.append({"tag": tag, "length": length, "value": value,
                           "error": f"Incomplete Value: expected {length} but got {len(value)} characters. Stopping decode."})
            # หยุดการ decode เพราะข้อมูลไม่ครบถ้วน
            break

        results.append({
            "tag": tag,
            "length": length,
            "value": value
        })

    return results

# -------------------------------------------------------------
# 🚀 ENDPOINT หลัก: สแกนและถอดรหัสในครั้งเดียว (ปรับปรุง 422)
# -------------------------------------------------------------


@app.post("/scan-and-decode-slip/", status_code=status.HTTP_200_OK)
async def scan_and_decode_slip(file: UploadFile = File(..., description="ไฟล์รูปภาพสลิปที่มี QR Code")):
    """
    Endpoint สำหรับรับไฟล์รูปภาพสลิป, สแกน QR Code, และถอดรหัส TLV
    """

    if not file.content_type.startswith("image/"):
        # 400 Bad Request: ถ้าไฟล์ที่อัปโหลดไม่ใช่รูปภาพ
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ไฟล์ที่อัปโหลดไม่ใช่ไฟล์รูปภาพ (MIME type ไม่ใช่ image/*)"
        )

    raw_qr_data = None

    try:
        # 1. สแกน QR Code
        contents = await file.read()
        image = Image.open(io.BytesIO(contents))
        decoded_objects = decode(image)

        if not decoded_objects:
            # 404 Not Found: ถ้าไม่พบ QR Code ในรูปภาพ
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="ไม่พบ QR Code ที่อ่านได้ในรูปภาพนี้"
            )

        # ดึงข้อมูลดิบ (raw data) ที่สแกนได้
        raw_qr_data = decoded_objects[0].data.decode('utf-8')

        # 2. ถอดรหัส TLV
        tlv_decoded = decode_tlv(raw_qr_data)

        # 3. ตรวจสอบความล้มเหลวในการถอดรหัส TLV ทั้งหมด (ใช้ 422)

        # ถ้าถอดรหัสไม่ได้เลย (List ว่าง) หรือพบ Error ในรายการแรกสุด แสดงว่าโครงสร้างหลักผิด
        is_structurally_invalid = (
            not tlv_decoded or
            ('error' in tlv_decoded[0] and tlv_decoded[0]
             ['error'].startswith("Length is not a number"))
        )

        if is_structurally_invalid:
            # 422 Unprocessable Entity: สแกนได้ข้อมูล แต่โครงสร้างข้อมูลนั้นไม่สามารถประมวลผลเป็น TLV ได้
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "status": "decoding_failed",
                    "message": "ข้อมูล QR Code ถูกอ่านได้แล้ว แต่ไม่สามารถถอดรหัสตามโครงสร้าง TLV ได้ (อาจไม่ใช่รูปแบบ TLV หรือเสียหายอย่างรุนแรง)",
                    "raw_qr_data": raw_qr_data
                }
            )

        # 4. กรณีที่ถอดรหัสได้บางส่วน (ใช้ 200 OK)
        has_error_in_tlv = any('error' in item for item in tlv_decoded)

        response = {
            "filename": file.filename,
            "status": "success",
            "raw_qr_data": raw_qr_data,
            "tlv_decoded_data": tlv_decoded
        }

        if has_error_in_tlv:
            # 200 OK: การสแกนสำเร็จ แต่มีปัญหาในการตีความบางส่วน
            response["status"] = "partial_decode"
            response["warning"] = "การถอดรหัส TLV ไม่สมบูรณ์ (พบข้อมูลขาดหายหรือรูปแบบไม่ถูกต้อง) โปรดตรวจสอบ 'error' ใน tlv_decoded_data"

        return response

    except HTTPException:
        # ส่งต่อ error 400/404/422 ที่เราสร้างขึ้น
        raise
    except Exception as e:
        # 500 Internal Server Error: สำหรับข้อผิดพลาดที่ไม่คาดคิด
        error_message = f"เกิดข้อผิดพลาดภายในเซิร์ฟเวอร์ขณะประมวลผล: {str(e)}"

        # หากสแกนได้ข้อมูลดิบมาแล้ว แต่มีปัญหาอื่นๆ (เช่น memory error)
        if raw_qr_data:
            return {
                "filename": file.filename,
                "status": "scan_successful_but_processing_failed",
                "raw_qr_data": raw_qr_data,
                "error": error_message
            }

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error_message
        )
