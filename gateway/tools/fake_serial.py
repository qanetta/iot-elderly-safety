"""Send fake Bridge JSON packets through a serial port for gateway testing."""

import argparse
import json
import random
import sys
import time

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import serial


def build_packet(packet_type: str, seq: int) -> dict:
    if packet_type == "room":
        return {
            "type": "room",
            "node_id": "R01",
            "seq": seq,
            "temp": round(random.uniform(20, 30), 1),
            "hum": round(random.uniform(35, 75), 1),
            "motion": random.choice([0, 1]),
            "door": random.choice([0, 1]),
            "buzzer": random.choice([0, 1]),
            "ok_pressed": random.choice([0, 0, 0, 1]),
        }

    if packet_type == "kitchen":
        return {
            "type": "kitchen",
            "node_id": "K01",
            "seq": seq,
            "gas_raw": random.randint(0, 4095),
            "stove_temp": round(random.uniform(20, 250), 1),
            "valve": random.choice([0, 1]),
        }

    fall = random.choice([False, False, False, False, True])
    return {
        "type": "wearable",
        "node_id": "W01",
        "seq": seq,
        "activity": "fall" if fall else random.choice(["walk", "sit", "lie"]),
        "fall": fall,
        "fall_conf": round(random.uniform(0.7, 0.99), 2) if fall else 0.0,
        "battery": random.randint(20, 100),
        "sos": random.choice([False, False, False, True]),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default="COM99", help="Simulator end of the virtual serial pair")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--type", choices=["room", "wearable", "kitchen"], default="room")
    parser.add_argument("--interval", type=float, default=2.0, help="Seconds between packets")
    parser.add_argument("--count", type=int, default=0, help="Number of packets; 0 sends until Ctrl+C")
    args = parser.parse_args()
    if args.interval <= 0:
        parser.error("--interval must be greater than zero")
    if args.count < 0:
        parser.error("--count cannot be negative")
    return args


def main() -> None:
    args = parse_args()
    print(f"Opening {args.port} @ {args.baud}; type={args.type}")
    try:
        ser = serial.Serial(args.port, args.baud, timeout=1)
    except serial.SerialException as exc:
        print(f"Cannot open {args.port}: {exc}", file=sys.stderr)
        print("Use one end of a configured virtual serial pair, not the gateway's same COM port.", file=sys.stderr)
        sys.exit(1)

    seq = 0
    try:
        while args.count == 0 or seq < args.count:
            packet = build_packet(args.type, seq)
            line = json.dumps(packet, separators=(",", ":")) + "\n"
            ser.write(line.encode("utf-8"))
            print(f"TX: {line.strip()}", flush=True)
            seq += 1
            if args.count == 0 or seq < args.count:
                time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nStopped by user")
    finally:
        ser.close()


if __name__ == "__main__":
    main()