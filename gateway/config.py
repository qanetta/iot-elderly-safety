"""Đọc file .env thành hằng số dùng chung cho các module.

Người 3. Các module khác import từ đây, không gọi os.getenv trực tiếp.
"""
import os

from dotenv import load_dotenv

load_dotenv()

SERIAL_PORT = os.getenv("SERIAL_PORT", "COM5")
SERIAL_BAUD = int(os.getenv("SERIAL_BAUD", "115200"))

COREIOT_HOST = os.getenv("COREIOT_HOST", "app.coreiot.io")
COREIOT_PORT = int(os.getenv("COREIOT_PORT", "1883"))
GATEWAY_TOKEN = os.getenv("GATEWAY_TOKEN", "")

CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "0"))
# Tốc độ camera: số khung/giây chạy YOLO-pose, kích thước khung đọc từ webcam (nhỏ hơn thì nhanh hơn),
# số khung/giây gửi lên trang Giám sát.
VISION_FPS = float(os.getenv("VISION_FPS", "15"))
CAMERA_WIDTH = int(os.getenv("CAMERA_WIDTH", "1280"))
CAMERA_HEIGHT = int(os.getenv("CAMERA_HEIGHT", "720"))
WEB_CAMERA_FPS = float(os.getenv("WEB_CAMERA_FPS", "15"))

# Mặc định khi chưa nhận shared attribute của Gateway-Home (T15)
ALERT_WAIT_OK_SEC = int(os.getenv("ALERT_WAIT_OK_SEC", "30"))
ESCALATE_SEC = int(os.getenv("ESCALATE_SEC", "120"))

WEB_PORT = int(os.getenv("WEB_PORT", "5000"))
SNAPSHOT_DIR = os.getenv("SNAPSHOT_DIR", "snapshots")
CLIP_DIR = os.getenv("CLIP_DIR", "clips")
