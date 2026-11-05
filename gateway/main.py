"""IoT Gateway: Bridge (USB serial) <-> CoreIOT (MQTT Gateway API).

Chạy:  python main.py
Cấu hình trong file .env (copy từ .env.example).
"""
import os

from dotenv import load_dotenv


def main() -> None:
    load_dotenv()
    port = os.getenv("SERIAL_PORT")
    host = os.getenv("COREIOT_HOST")
    print(f"Gateway khoi dong: Bridge={port}, CoreIOT={host}")

    # Việc cần làm (Người 3, xem sổ tay và bảng tính năng F07–F13):
    #  1. Đọc từng dòng JSON từ Bridge (bỏ dòng bắt đầu bằng '#'), gắn ts (ms)
    #  2. Mỗi loại thiết bị một handler: wearable, room, camera, kitchen (D)
    #  3. Đẩy lên CoreIOT: v1/gateway/connect, v1/gateway/telemetry
    #  4. Nhận RPC ở v1/gateway/rpc, chuyển thành lệnh JSON xuống Bridge
    #     (paho-mqtt 2.x: mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, ...))
    #  5. YOLO-pose trên webcam, snapshot, loa hỏi thăm, web giám sát local


if __name__ == "__main__":
    main()
