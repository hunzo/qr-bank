# 1. ใช้ Base Image ที่มี Python และเหมาะสำหรับแอปพลิเคชัน
FROM python:3.10-slim

# 2. ตั้งค่า Environment Variable เพื่อให้แน่ใจว่า output ของ Python ถูกส่งไปยัง Terminal ทันที
ENV PYTHONUNBUFFERED 1

# 3. ติดตั้ง Dependencies ของระบบ (สำคัญมาก: ติดตั้ง libzbar0 ที่ pyzbar ต้องการ)
RUN apt-get update && \
  apt-get install -y libzbar0 && \
  rm -rf /var/lib/apt/lists/*

# 4. ตั้งค่า Work Directory ภายใน Container
WORKDIR /app

# 5. คัดลอกไฟล์ requirements.txt เข้ามาเพื่อติดตั้ง Python Dependencies
COPY requirements.txt .

# 6. ติดตั้ง Python Dependencies
RUN pip install --no-cache-dir -r requirements.txt

# 7. คัดลอกโค้ดแอปพลิเคชันทั้งหมดเข้ามา
COPY . .

# 8. เปิด Port 8000 (FastAPI default)
EXPOSE 8000

# 9. กำหนดคำสั่งเริ่มต้นสำหรับรันแอปพลิเคชันด้วย Uvicorn
# ใช้ 0.0.0.0 เพื่อให้ Container สามารถเข้าถึงได้จากภายนอก
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
