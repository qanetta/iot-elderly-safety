"""Gửi telemetry giả cho Wearable-W01 (CV12).
Chạy: python tools/fake_telemetry.py
"""
import sys
import time
import random
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from coreiot_client import connect_device, send_telemetry
import config


def main() -> None:
    print(f"Connecting to CoreIOT: {config.COREIOT_HOST}:{config.COREIOT_PORT}")

    connect_device("Wearable-W01", "Wearable")
    print("Connected Wearable-W01")

    activities = ["walking", "running", "sitting", "standing", "lying"]
    fall_states = [False, False, False, False, True]

    try:
        seq = 0
        while True:
            activity = random.choice(activities)
            fall = random.choice(fall_states)
            fall_conf = round(random.uniform(0.7, 0.99), 2) if fall else 0.0
            battery = random.randint(20, 100)
            sos = random.choice([False, False, False, True])

            values = {
                "activity": activity,
                "fall": fall,
                "fall_conf": fall_conf,
                "battery": battery,
                "sos": sos,
            }

            send_telemetry("Wearable-W01", values)
            print(f"[{seq}] Sent: {values}")
            seq += 1
            time.sleep(5)

    except KeyboardInterrupt:
        print("\nStopped by user")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()