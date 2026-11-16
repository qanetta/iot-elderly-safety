"""IoT Gateway: Bridge (USB serial) <-> CoreIOT (MQTT Gateway API).

Chạy:  python main.py
Cấu hình trong file .env (copy từ .env.example), đọc qua config.py.

main.py chỉ chứa luồng chạy THẬT. Code giả lập để ở tools/, thử nghiệm để ở experiments/.
"""
import config


def main() -> None:
    print(f"Gateway khoi dong: Bridge={config.SERIAL_PORT}, CoreIOT={config.COREIOT_HOST}:{config.COREIOT_PORT}")

    # Việc cần làm (Người 3, xem gateway/README.md):
    #  1. coreiot_client: kết nối Gateway-Home, đăng ký RPC và shared attribute      CV25, F19
    #  2. serial_bridge: đọc dòng JSON từ Bridge (bỏ dòng '#'), gắn ts (ms)          CV25
    #  3. handlers/: chuyển gói theo loại thiết bị -> send_telemetry(...)             CV25
    #  4. RPC từ CoreIOT -> serial_bridge.send_command(...) xuống Bridge              CV25
    #  5. storage: lưu tạm khi mất mạng, nhật ký sự kiện
    #  6. vision/, alert/, web/: YOLO-pose, cảnh báo nhiều tầng, loa, web app         CV32–CV34


if __name__ == "__main__":
    main()
