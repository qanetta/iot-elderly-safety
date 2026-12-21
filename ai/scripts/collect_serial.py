"""Thu thập dữ liệu gia tốc 50 Hz qua Serial hoặc Wi-Fi UDP từ ESP32-C3 và lưu CSV chuẩn Edge Impulse (T05)."""

from __future__ import annotations

import argparse
from collections.abc import Callable
import csv
from pathlib import Path
import re
import socket
import sys
import time

import serial
from serial.tools import list_ports

VALID_LABELS = ("walk", "sit", "lie", "fall")
ACCEL_LINE_RE = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*$")


def resolve_serial_port(requested: str | None) -> str:
    """Tìm cổng COM của ESP32-C3 SuperMini hoặc báo danh sách cổng khả dụng."""
    if requested:
        return requested

    ports = list(list_ports.comports())
    if not ports:
        raise RuntimeError("Không tìm thấy cổng COM nào. Kiểm tra cáp USB-C truyền dữ liệu và tắt Serial Monitor.")

    # Ưu tiên cổng USB CDC gốc của Espressif (VID 0x303A)
    esp_ports = [p for p in ports if p.vid == 0x303A or "USB JTAG" in (p.description or "")]
    if len(esp_ports) == 1:
        return esp_ports[0].device
    if len(ports) == 1:
        return ports[0].device

    available = ", ".join(f"{p.device} ({p.description})" for p in ports)
    raise RuntimeError(f"Có nhiều cổng COM ({available}). Hãy truyền rõ --port COMx.")


def next_clip_index(label_dir: Path, label: str, subject: str) -> int:
    """Tìm số thứ tự tiếp theo để không ghi đè các file đã thu trước đó."""
    prefix = f"{label}.{subject}_"
    max_idx = 0
    for path in label_dir.glob(f"{prefix}*.csv"):
        stem_tail = path.stem[len(prefix) :]
        if stem_tail.isdigit():
            max_idx = max(max_idx, int(stem_tail))
    return max_idx + 1


def countdown(seconds: int) -> None:
    """Đếm ngược trước khi bắt đầu ghi một mẫu."""
    for rem in range(seconds, 0, -1):
        print(f"  Bắt đầu sau {rem} s...", flush=True)
        time.sleep(1.0)


def parse_accel_line(line: str) -> tuple[float, float, float] | None:
    """Trích xuất (ax, ay, az) từ một dòng text hợp lệ."""
    match = ACCEL_LINE_RE.match(line)
    if not match:
        return None
    return float(match.group(1)), float(match.group(2)), float(match.group(3))


def record_serial_clip(
    ser: serial.Serial,
    target_samples: int,
    sample_rate: int,
    auto_stream: bool,
) -> tuple[list[tuple[int, float, float, float]], float]:
    """Đọc đủ target_samples dòng ax,ay,az hợp lệ từ Serial."""
    ser.reset_input_buffer()
    stream_sent = False
    if auto_stream:
        ser.write(b"stream\n")
        ser.flush()
        stream_sent = True

    rows: list[tuple[int, float, float, float]] = []
    step_ms = 1000.0 / float(sample_rate)
    t_start: float | None = None
    last_warn = time.monotonic()

    try:
        while len(rows) < target_samples:
            raw = ser.readline()
            if not raw:
                if time.monotonic() - last_warn >= 3.0:
                    print("  [Cho du lieu] Chua nhan duoc dong ax,ay,az... (kiem tra DATA_FORWARDER_MODE=1 hoac day I2C)")
                    last_warn = time.monotonic()
                continue

            line = raw.decode("utf-8", errors="ignore").strip()
            if not line:
                continue
            if line.startswith("#"):
                if not stream_sent and ("BLE_INFER" in line or "[BLE]" in line or "help" in line):
                    ser.write(b"stream\n")
                    ser.flush()
                    stream_sent = True
                continue

            parsed = parse_accel_line(line)
            if parsed is None:
                continue

            if t_start is None:
                t_start = time.monotonic()
            ts_ms = int(round(len(rows) * step_ms))
            rows.append((ts_ms, *parsed))
    finally:
        if auto_stream:
            ser.write(b"stream\n")
            ser.flush()

    elapsed = max((time.monotonic() - (t_start or time.monotonic())), 1e-6)
    return rows, len(rows) / elapsed


def drain_socket_buffer(sock: socket.socket, is_udp: bool) -> None:
    """Xả toàn bộ gói/byte cũ còn đọng trong buffer trước khi bắt đầu thu mẫu mới."""
    sock.setblocking(False)
    try:
        while True:
            chunk = sock.recvfrom(4096)[0] if is_udp else sock.recv(4096)
            if not chunk:
                break
    except BlockingIOError:
        pass
    finally:
        sock.settimeout(1.0)


def wait_for_udp_signal(sock: socket.socket) -> None:
    """Chờ gói UDP đầu tiên để xác nhận ESP32-C3 đã kết nối Wi-Fi và đang phát 50 Hz."""
    sock.settimeout(1.0)
    print("Dang cho tin hieu UDP dau tien tu ESP32-C3 (kiem tra Firewall cho phep Python neu Windows hoi)...")
    while True:
        try:
            data, addr = sock.recvfrom(1024)
        except TimeoutError:
            continue
        text = data.decode("utf-8", errors="ignore").strip()
        if text.startswith("#") or parse_accel_line(text.splitlines()[0]) is not None:
            print(f"[OK] Da nhan du lieu tu ESP32 ({addr[0]}:{addr[1]})! San sang thu.")
            return


def record_udp_clip(
    sock: socket.socket,
    target_samples: int,
    sample_rate: int,
) -> tuple[list[tuple[int, float, float, float]], float]:
    """Thu đủ target_samples dòng ax,ay,az qua Wi-Fi UDP."""
    drain_socket_buffer(sock, is_udp=True)
    rows: list[tuple[int, float, float, float]] = []
    step_ms = 1000.0 / float(sample_rate)
    t_start: float | None = None
    last_warn = time.monotonic()

    while len(rows) < target_samples:
        try:
            data, _ = sock.recvfrom(1024)
        except TimeoutError:
            if time.monotonic() - last_warn >= 3.0:
                print("  [Cho UDP] Chua thay goi moi... kiem tra pin / Wi-Fi / UDP_TARGET_HOST trong config.h")
                last_warn = time.monotonic()
            continue

        for line in data.decode("utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith("#"):
                if "[BAT]" in line:
                    print(f"  {line}")
                continue

            parsed = parse_accel_line(line)
            if parsed is None:
                continue

            if t_start is None:
                t_start = time.monotonic()
            ts_ms = int(round(len(rows) * step_ms))
            rows.append((ts_ms, *parsed))
            if len(rows) >= target_samples:
                break

    elapsed = max((time.monotonic() - (t_start or time.monotonic())), 1e-6)
    return rows, len(rows) / elapsed


def record_tcp_clip(
    sock: socket.socket,
    target_samples: int,
    sample_rate: int,
) -> tuple[list[tuple[int, float, float, float]], float]:
    """Thu đủ target_samples dòng ax,ay,az qua TCP khi ESP32-C3 tự phát Wi-Fi (SoftAP)."""
    drain_socket_buffer(sock, is_udp=False)
    rows: list[tuple[int, float, float, float]] = []
    step_ms = 1000.0 / float(sample_rate)
    t_start: float | None = None
    buf = ""
    last_warn = time.monotonic()

    while len(rows) < target_samples:
        try:
            chunk = sock.recv(2048)
        except TimeoutError:
            if time.monotonic() - last_warn >= 3.0:
                print("  [Cho TCP] Chua thay du lieu... kiem tra laptop dang noi Wi-Fi 'W01-COLLECT'")
                last_warn = time.monotonic()
            continue
        if not chunk:
            raise RuntimeError("Mat ket noi TCP toi ESP32-C3.")

        buf += chunk.decode("utf-8", errors="ignore")
        while "\n" in buf and len(rows) < target_samples:
            line, buf = buf.split("\n", 1)
            line = line.strip()
            if not line:
                continue
            if line.startswith("#"):
                if "[BAT]" in line:
                    print(f"  {line}")
                continue

            parsed = parse_accel_line(line)
            if parsed is None:
                continue

            if t_start is None:
                t_start = time.monotonic()
            ts_ms = int(round(len(rows) * step_ms))
            rows.append((ts_ms, *parsed))

    elapsed = max((time.monotonic() - (t_start or time.monotonic())), 1e-6)
    return rows, len(rows) / elapsed


def save_edge_impulse_csv(out_path: Path, rows: list[tuple[int, float, float, float]]) -> None:
    """Ghi CSV định dạng timestamp,ax,ay,az để upload trực tiếp lên Edge Impulse Studio."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "ax", "ay", "az"])
        for ts_ms, ax, ay, az in rows:
            writer.writerow([ts_ms, f"{ax:.4f}", f"{ay:.4f}", f"{az:.4f}"])


def run_collection_loop(
    label_dir: Path,
    label: str,
    subject: str,
    count: int,
    sec: float,
    countdown_sec: int,
    record_fn: Callable[[], tuple[list[tuple[int, float, float, float]], float]],
) -> None:
    """Vòng lặp thu lần lượt nhiều mẫu với đếm ngược và lưu file tự động tăng STT."""
    clip_idx = next_clip_index(label_dir, label, subject)
    for i in range(count):
        out_file = label_dir / f"{label}.{subject}_{clip_idx + i:03d}.csv"
        input(f"\n[{i + 1}/{count}] Nhan Enter de chuan bi thu -> {out_file.name}...")
        if countdown_sec > 0:
            countdown(countdown_sec)

        print(f"  >>> DANG GHI {out_file.name} ({sec:.1f} s)...", flush=True)
        rows, measured_hz = record_fn()
        save_edge_impulse_csv(out_file, rows)
        print(f"  [XONG] Da luu {len(rows)} mau (~{measured_hz:.1f} Hz) tai: {out_file}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Thu du lieu MPU6050 50 Hz qua Serial hoac Wi-Fi UDP -> CSV Edge Impulse")
    parser.add_argument("--label", required=True, choices=VALID_LABELS, help="Nhan hoat dong: walk | sit | lie | fall")
    parser.add_argument("--ap", action="store_true", help="Thu khong day qua Wi-Fi tu phat cua ESP32 (WIFI_AP_MODE=1, 192.168.4.1)")
    parser.add_argument("--ap-host", default="192.168.4.1", help="IP SoftAP cua ESP32 (mac dinh 192.168.4.1)")
    parser.add_argument("--udp", action="store_true", help="Thu khong day qua Wi-Fi UDP (khi WIFI_AP_MODE=0)")
    parser.add_argument("--udp-port", type=int, default=5555, help="Cong TCP/UDP (mac dinh 5555)")
    parser.add_argument("--port", default=None, help="Cong COM khi thu qua USB (bo trong de tu dong tim ESP32-C3)")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--rate", type=int, default=50, help="Tan so lay mau (mac dinh 50 Hz)")
    parser.add_argument("--sec", type=float, default=10.0, help="Thoi luong moi mau (giay)")
    parser.add_argument("--count", type=int, default=1, help="So lan thu lien tiep")
    parser.add_argument("--subject", default="p1", help="Ma nguoi thu (vd: p1, p2) de chia tap test theo nguoi")
    parser.add_argument("--countdown", type=int, default=3, help="So giay dem nguoc truoc moi lan thu")
    parser.add_argument("--out-dir", default="ai/data/raw", help="Thu muc luu CSV")
    parser.add_argument(
        "--send-stream",
        action="store_true",
        help="Tu dong gui lenh 'stream' neu thiet bi dang nap che do BLE_INFER (DATA_FORWARDER_MODE=0)",
    )
    args = parser.parse_args()

    target_samples = max(int(round(args.sec * args.rate)), 1)
    label_dir = Path(args.out_dir) / args.label
    label_dir.mkdir(parents=True, exist_ok=True)

    if args.ap:
        print(f"Che do thu KHONG DAY AP (TCP) | {args.ap_host}:{args.udp_port} | label={args.label} | {args.sec:.1f}s ({target_samples} mau @ {args.rate}Hz)")
        print("Dang ket noi toi ESP32-C3 (dam bao laptop da vao Wi-Fi 'W01-COLLECT')...")
        with socket.create_connection((args.ap_host, args.udp_port), timeout=5.0) as sock:
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            sock.settimeout(1.0)
            print(f"[OK] Da ket noi toi ESP32-C3 ({args.ap_host}:{args.udp_port})! San sang thu.")
            run_collection_loop(
                label_dir,
                args.label,
                args.subject,
                args.count,
                args.sec,
                args.countdown,
                lambda: record_tcp_clip(sock, target_samples, args.rate),
            )
        return 0

    if args.udp:
        print(f"Che do thu KHONG DAY UDP | cong={args.udp_port} | label={args.label} | {args.sec:.1f}s ({target_samples} mau @ {args.rate}Hz)")
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.bind(("0.0.0.0", args.udp_port))
            wait_for_udp_signal(sock)
            run_collection_loop(
                label_dir,
                args.label,
                args.subject,
                args.count,
                args.sec,
                args.countdown,
                lambda: record_udp_clip(sock, target_samples, args.rate),
            )
        return 0

    try:
        port = resolve_serial_port(args.port)
    except RuntimeError as exc:
        print(f"Loi: {exc}", file=sys.stderr)
        return 1

    print(f"Ket noi {port} @ {args.baud} baud | label={args.label} | {args.sec:.1f}s ({target_samples} mau @ {args.rate}Hz)")
    print("Luu y: Nho dong PlatformIO Serial Monitor truoc khi chay script nay.")

    with serial.Serial(port, args.baud, timeout=1.0) as ser:
        time.sleep(0.5)
        run_collection_loop(
            label_dir,
            args.label,
            args.subject,
            args.count,
            args.sec,
            args.countdown,
            lambda: record_serial_clip(ser, target_samples, args.rate, args.send_stream),
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
