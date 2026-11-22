"""IoT Gateway: Bridge (USB serial) <-> CoreIOT (MQTT Gateway API).

Chạy:  python main.py
Cấu hình trong file .env (copy từ .env.example).
"""
import json
import os
import random
import time
from dotenv import load_dotenv
import paho.mqtt.client as mqtt

WEARABLE_DEVICE = "Wearable-W01"
ROOM_DEVICE = "ROOM-R01"
CAMERA_DEVICE = "Camera-C01"
KITCHEN_DEVICE = "Kitchen-K01"



def on_connect(client, userdata, flags, reason_code, properties) -> None:
    if reason_code.is_failure:
        print(f"Không thể kết nối MQTT: {reason_code}")
        return

    print("Đã kết nối MQTT thành công.")


def main() -> None:
    load_dotenv()
    port = os.getenv("SERIAL_PORT")
    host = os.getenv("COREIOT_HOST")
    mqtt_port = int(os.getenv("COREIOT_PORT", 1883))
    gateway_token = os.getenv("GATEWAY_TOKEN")

    if not gateway_token:
        print("Lỗi: Chưa cấu hình GATEWAY_TOKEN trong file .env")
        return

    print(f"Gateway khởi động: Bridge={port}, CoreIOT={host}:{mqtt_port}")
    print(f"Đang làm việc với thiết bị đơn: {WEARABLE_DEVICE}")

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2, 
        client_id="Gateway_HOME_Bridge"
    )

    client.username_pw_set(gateway_token)
    client.on_connect = on_connect

    client.connect(host, mqtt_port, 60)
    client.loop_start()

    try:
        while True:
            # Tạo dữ liệu telemetry giả lập cho thiết bị duy nhất
            telemetry_data = {
                WEARABLE_DEVICE: [
                    {
                        "activity": random.choice(["walk", "sit", "lie", "fall"]),
                        "fall": random.choice([0, 1]),
                        "sos": random.choice([0, 1]),
                        "fall_conf": round(random.uniform(0,1), 2),
                        "battery": random.randint(0, 100),
                    }
                ]
            }
            payload = json.dumps(telemetry_data)
            
            # Gửi telemetry thông qua Gateway API topic
            client.publish("v1/gateway/telemetry", payload)
            print(f"Đã gửi telemetry giả cho [{WEARABLE_DEVICE}]: {payload}")
            
            time.sleep(5)
            
    except KeyboardInterrupt:
        print("Đang dừng gateway và ngắt kết nối...")
        client.loop_stop()
        client.disconnect()
    # Việc cần làm (Người 3, xem sổ tay và bảng tính năng F07–F13):
    #  1. Read each JSON lines from Bridge (except lines begin with '#'), attach ts (ms)
    
    #  2. Mỗi loại thiết bị một handler: wearable, room, camera, kitchen (D)
    #  3. Đẩy lên CoreIOT: v1/gateway/connect, v1/gateway/telemetry
    #  4. Nhận RPC ở v1/gateway/rpc, chuyển thành lệnh JSON xuống Bridge
    #     (paho-mqtt 2.x: mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, ...))
    #  5. YOLO-pose trên webcam, snapshot, loa hỏi thăm, web giám sát local


if __name__ == "__main__":
    main()
