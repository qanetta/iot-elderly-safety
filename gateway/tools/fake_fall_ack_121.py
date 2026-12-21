"""Gửi fall=1 trong 121 giây, sau đó gửi ok_pressed=1 và tiếp tục telemetry bình thường."""
# python tools/fake_fall_ack_121.py

import argparse
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config
from coreiot_client import connect, connect_device, disconnect, is_connected, send_telemetry

DEVICES = {
    "wearable": ("Wearable-W01", "Wearable"),
    "room": ("Room-R01", "Room"),
    "camera": ("Camera-C01", "Camera"),
    "kitchen": ("Kitchen-K01", "Kitchen"),
}


def build_normal_values(device: str) -> dict:
    if device == "wearable":
        fall = random.choice([False, False, False, False, True])
        return {
            "activity": "fall" if fall else random.choice(["walk", "sit", "lie"]),
            "fall": int(fall),
            "sos": int(random.choice([False, False, False, True])),
            "fall_conf": round(random.uniform(0.7, 0.99), 2) if fall else 0.0,
            "battery": random.randint(10, 100),
        }
    if device == "room":
        return {
            "buzzer": random.randint(0, 1),
            "ok_pressed": 0,
            "temp": round(random.uniform(20.0, 35.0), 1),
            "hum": round(random.uniform(30.0, 80.0), 1),
            "motion": random.randint(0, 1),
            "door": random.randint(0, 1),
        }
    if device == "camera":
        lying_sec = round(random.uniform(0.0, 75.0), 1)
        cam_fall = int(lying_sec >= 60 and random.choice([True, False]))
        return {"cam_fall": cam_fall, "cam_lying_sec": lying_sec}
    if device == "kitchen":
        return {
            "gas_raw": random.randint(0, 4095),
            "stove_temp": round(random.uniform(20.0, 250.0), 1),
            "valve": random.randint(0, 1),
        }
    raise ValueError(f"Unsupported device: {device}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interval", type=float, default=1.0, help="Khoảng cách giữa các batch (giây)")
    parser.add_argument("--duration", type=float, default=155.0, help="Thời gian gửi fall=1 (giây)")
    parser.add_argument("--count", type=int, default=0, help="Số batch; 0 gửi đến Ctrl+C")
    args = parser.parse_args()
    if args.interval <= 0:
        parser.error("--interval must be greater than zero")
    if args.duration < 0:
        parser.error("--duration cannot be negative")
    if args.count < 0:
        parser.error("--count cannot be negative")
    return args


def wait_for_connection(timeout: float = 15.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if is_connected():
            return
        time.sleep(0.1)
    raise TimeoutError(f"MQTT did not connect to {config.COREIOT_HOST}:{config.COREIOT_PORT} within {timeout:g}s")


def main() -> None:
    args = parse_args()
    print(f"Connecting to CoreIOT: {config.COREIOT_HOST}:{config.COREIOT_PORT}")

    try:
        connect()
        wait_for_connection()
        for device_id, device_type in DEVICES.values():
            connect_device(device_id, device_type)
            print(f"Registered {device_id}")

        started_at = time.monotonic()
        ack_sent = False
        batch = 0
        while args.count == 0 or batch < args.count:
            elapsed = time.monotonic() - started_at
            in_fall_phase = elapsed < args.duration

            for key, (device_id, _) in DEVICES.items():
                values = build_normal_values(key)

                if key == "wearable":
                    if in_fall_phase:
                        values["activity"] = "fall"
                        values["fall"] = 1
                        values["fall_conf"] = round(random.uniform(0.8, 0.99), 2)
                    else:
                        values["fall"] = 0
                        values["activity"] = random.choice(["walk", "sit", "lie"])

                if key == "room" and elapsed >= args.duration:
                    if not ack_sent:
                        values["ok_pressed"] = 1
                        ack_sent = True
                    else:
                        values["ok_pressed"] = 0

                send_telemetry(device_id, values)
                print(f"[{batch}] t={elapsed:.1f}s {device_id}: {values}", flush=True)

            if not ack_sent:
                remaining = max(0.0, args.duration - elapsed)
                if batch % 10 == 0:
                    print(f"Fall phase: fall=1; ack sẽ gửi sau khoảng {remaining:.1f}s", flush=True)
            else:
                print("ACK: đã gửi ok_pressed=1", flush=True)

            batch += 1
            if args.count == 0 or batch < args.count:
                time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nStopped by user")
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
    finally:
        disconnect()


if __name__ == "__main__":
    main()
