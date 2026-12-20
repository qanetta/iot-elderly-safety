"""Send fake telemetry directly to CoreIOT for gateway/dashboard testing."""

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


def build_values(device: str) -> dict:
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
            "ok_pressed": int(random.choice([False, False, False, True])),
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
    parser.add_argument(
        "--device",
        choices=[*DEVICES, "all"],
        default="all",
        help="Device telemetry to send (default: all)",
    )
    parser.add_argument("--interval", type=float, default=5.0, help="Seconds between telemetry batches")
    parser.add_argument("--count", type=int, default=0, help="Number of batches; 0 sends until Ctrl+C")
    args = parser.parse_args()
    if args.interval <= 0:
        parser.error("--interval must be greater than zero")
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
    selected_devices = list(DEVICES) if args.device == "all" else [args.device]
    print(f"Connecting to CoreIOT: {config.COREIOT_HOST}:{config.COREIOT_PORT}")

    try:
        connect()
        wait_for_connection()
        for key in selected_devices:
            device_id, device_type = DEVICES[key]
            connect_device(device_id, device_type)
            print(f"Registered {device_id}")

        batch = 0
        while args.count == 0 or batch < args.count:
            for key in selected_devices:
                device_id, _ = DEVICES[key]
                values = build_values(key)
                send_telemetry(device_id, values)
                print(f"[{batch}] {device_id}: {values}", flush=True)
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