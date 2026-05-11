import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import os
import time
from PIL import Image
import numpy as np
from datetime import datetime
import signal
import sys

# ตัวแปรเพื่อควบคุมการรันโปรแกรม
running = True

def signal_handler(sig, frame):
    """จัดการเมื่อกด Ctrl+C"""
    global running
    running = False
    print("\n\n🛑 กด Ctrl+C - กำลังปิดโปรแกรม...")
    print("จำนวนรอบที่ทำงาน:", run_count)
    sys.exit(0)

def fetch_and_process_radar():
    """ดึงและประมวลผลภาพเรดาร์"""
    page_url = "https://weather.bangkok.go.th/Radar/RadarNongkam.aspx"

def fetch_and_process_radar():
    """ดึงและประมวลผลภาพเรดาร์"""
    page_url = "https://weather.bangkok.go.th/Radar/RadarNongkam.aspx"

    # 1) โหลดหน้าเพจ
    resp = requests.get(page_url, timeout=20)
    resp.raise_for_status()

    # 2) หา src ของ tag <img>
    soup = BeautifulSoup(resp.text, "html.parser")
    radar_img = soup.find("img", {"id": "ContentPlaceHolder1_Image4"}) or soup.find("img")

    if not radar_img or not radar_img.get("src"):
        raise RuntimeError("ไม่พบ URL ตารางภาพเรดาร์")
    img_path = radar_img["src"]  # ex: "ImageHandlerNongkam.ashx?2026031714201620"
    image_url = urljoin(page_url, img_path)

    # 3) ดึงไฟล์ภาพพร้อม header (Referer ช่วยแก้ 403)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "Referer": page_url,
    }
    img_resp = requests.get(image_url, timeout=20, headers=headers)
    img_resp.raise_for_status()

    output_dir = r"C:\Users\KANIN\Desktop\ภาพเรดาห์"
    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%d%m%Y_%H%M")
    output_name = os.path.join(output_dir, f"radar_{timestamp}.jpg")  # หรือ .png ตาม Content-Type

    # แปลงไบต์เป็นภาพ PIL แล้ว crop ตัด 1/3 ด้านบน 1/3 ด้านล่าง 1/4 ด้านขวา และ 4/9 ด้านซ้ายทิ้ง
    from io import BytesIO
    img = Image.open(BytesIO(img_resp.content))
    width, height = img.size
    # ตัด 4/9 ซ้ายทิ้ง + 1/4 ขวาทิ้ง
    left = (4 * width) // 9
    right = width - (width // 4)  # ตำแหน่งขวาสุด เพื่อทิ้ง 1/4 ด้านขวา
    # ตัด 1/3 บน/ล่าง ทิ้ง
    top = height // 3
    bottom = (2 * height) // 3
    img_cropped = img.crop((left, top, right, bottom))

    # ตรวจหาสีเขียว, เหลือง และแดงในภาพ cropped
    img_rgb = img_cropped.convert("RGB")
    arr = np.array(img_rgb)
    R = arr[:, :, 0].astype(int)
    G = arr[:, :, 1].astype(int)
    B = arr[:, :, 2].astype(int)

    mask_green = (G > 160) & (G > R + 50) & (G > B + 50)
    mask_yellow = (R > 180) & (G > 120) & (B < 100) & (abs(R - G) < 100)
    mask_red = (R > 180) & (R > G + 80) & (R > B + 80)

    green_pixels = np.count_nonzero(mask_green)
    yellow_pixels = np.count_nonzero(mask_yellow)
    red_pixels = np.count_nonzero(mask_red)
    total_pixels = arr.shape[0] * arr.shape[1]

    percent_green = (green_pixels / total_pixels) * 100
    percent_yellow = (yellow_pixels / total_pixels) * 100
    percent_red = (red_pixels / total_pixels) * 100

    has_green = green_pixels > 0
    has_yellow = yellow_pixels > 0
    has_red = red_pixels > 0

    # บันทึกภาพ cropped ไว้
    img_cropped.save(output_name)

    print("="*50)
    print(f"[{datetime.now().strftime('%H:%M:%S')}] ดาวน์โหลดและ crop เสร็จ")
    print("บันทึกไฟล์ที่:", os.path.abspath(output_name))
    print("จาก:", image_url)
    print("Content-Type:", img_resp.headers.get("Content-Type"))
    print(f"พบกลุ่มฝน: {has_green} ({green_pixels} pixels, {percent_green:.2f}% ของภาพ)")
    print(f"พบกลุ่มฝนกลาง: {has_yellow} ({yellow_pixels} pixels, {percent_yellow:.2f}% ของภาพ)")
    print(f"พบกลุ่มฝนแรง: {has_red} ({red_pixels} pixels, {percent_red:.2f}% ของภาพ)")
    print("="*50)

# ลูปรันทุก 10 นาที
if __name__ == "__main__":
    # ตั้ง signal handler สำหรับ Ctrl+C
    signal.signal(signal.SIGINT, signal_handler)
    
    print("\n" + "="*60)
    print("🌧️  โปรแกรมสัญญาณเรดาร์สภาพอากาศ")
    print("="*60)
    print("เริ่มต้นโปรแกรม - จะรันทุก 10 นาที (600 วินาที)")
    print(f"เวลาเริ่มต้น: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    print("💡 วิธีหยุด: กด Ctrl+C")
    print("="*60 + "\n")
    
    run_count = 0
    
    while running:
        run_count += 1
        print(f"\n📍 รอบที่ {run_count}")
        try:
            fetch_and_process_radar()
        except Exception as e:
            print(f"[❌ ERROR] {datetime.now().strftime('%H:%M:%S')}: {str(e)}")
        
        if running:  # ตรวจสอบว่ายังทำงานอยู่ก่อนจะรอ
            next_run = datetime.now() + __import__('datetime').timedelta(minutes=10)
            print(f"⏳ รอ 10 นาที... จะทำงานต่อไปเวลา {next_run.strftime('%H:%M:%S')}")
            time.sleep(600)  # 600 วินาที = 10 นาที

