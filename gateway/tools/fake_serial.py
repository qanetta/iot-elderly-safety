"""Giả lập Bridge gửi dữ liệu serial (cho test serial_bridge.read_packets).
Chạy: python tools/fake_serial.py
"""
import sys
import time
import json
import random
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import serial


FAKE_PORT = "COM99"  # dùng com0com hoặc socat để tạo cặp cổng ảo


def main() -> None:
    print(f"Opening fake serial port: {FAKE_PORT}")
    try:
        ser = serial.Serial(FAKE_PORT, 115200, timeout=1)
    except Exception as e:
        print(f"Cannot open {FAKE_PORT}: {e}")
        print("Tip: create virtual serial pair with com0com (Windows) or socat (Linux/Mac)")
        sys.exit(1)

    room_nodes = ["R01", "R02"]
    seq = 0

    try:
        while True:
            node = random.choice(room_nodes)
            packet = {
                "type": "room",
                "node_id": node,
                "seq": seq,
                "buzzer": random.choice([0, 1]),
                "ok_pressed": random.choice([0, 0, 0, 1]),
            }
            line = json.dumps(packet) + "\n"
            ser.write(line.encode())
            print(f"TX: {line.strip()}")
            seq += 1
            time.sleep(2)

            # Gửi log line (bắt đầu bằng #) để test filtering
            if random.random() < 0.3:
                log_line = f"# [LOG] Bridge heartbeat seq={seq}\n"
                ser.write(log_line.encode())
                print(f"TX: {log_line.strip()}")

    except KeyboardInterrupt:
        print("\nStopped by user")
    finally:
        ser.close()


if __name__ == "__main__":
    main()