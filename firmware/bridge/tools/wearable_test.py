"""Đo thiết bị đeo W01 qua Bridge (USB serial): mất gói BLE và thời lượng pin (Bảng 4.1, CV43).

Script đọc thẳng cổng COM của Bridge (Bridge đã tự ACK gói BLE), nên:
  - ĐÓNG serial monitor và Gateway trước khi chạy (mỗi cổng COM chỉ một chương trình mở được).
  - Cần pyserial:  pip install pyserial   (đã có sẵn trong gateway/.venv)

1) Mất gói BLE ở 3 m / 8 m
   python wearable_test.py loss --port COM3 --dist 3 --count 500
   Rồi trên thiết bị đeo gõ:  burst 500 100   (500 gói cách 100 ms, KHÔNG gửi lại).
   Script ghi từng gói vào CSV, dừng khi seq_cuối - seq_đầu + 1 >= count (hoặc im lặng --idle giây),
   in và lưu tổng kết expected / received / lost / loss_rate_pct.
   Mặc định ghi: docs/evidence/T03/<ngày>_ble_loss_<dist>m.csv và <ngày>_ble_loss_tom_tat.csv

2) Thời lượng pin
   python wearable_test.py battery --port COM3
   Thiết bị đeo chạy firmware thật (nhịp 10 s, TinyML bật), RÚT cáp USB, chạy bằng pin từ 100 %.
   Ghi mỗi gói: timestamp, elapsed_min, seq, battery_pct, activity. Báo khi mất tín hiệu > 3 phút.
   Thiết bị đã tắt hẳn thì nhấn Ctrl+C: in tổng số giờ chạy và mốc pin < 20 % (ngưỡng T13).
   Mặc định ghi: docs/evidence/T03/<ngày>_wearable_battery_log.csv và ..._tom_tat.txt
   Để laptop chạy qua đêm: tắt chế độ ngủ (Sleep = Never) và cắm sạc laptop.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from datetime import datetime
from pathlib import Path

try:
    import serial  # pyserial
except ImportError:  # pragma: no cover
    sys.exit("Thieu pyserial: pip install pyserial (hoac kich hoat gateway/.venv)")

REPO_ROOT = Path(__file__).resolve().parents[3]
EVIDENCE_DIR = REPO_ROOT / "docs" / "evidence" / "T03"
TODAY = datetime.now().strftime("%Y%m%d")


def now_iso() -> str:
    return datetime.now().isoformat(timespec="milliseconds")


class BridgeReader:
    """Đọc từng dòng từ Bridge, tự mở lại cổng khi rút/cắm cáp."""

    def __init__(self, port: str, baud: int = 115200) -> None:
        self.port = port
        self.baud = baud
        self.ser = None

    def _open(self) -> None:
        while self.ser is None:
            try:
                self.ser = serial.Serial(self.port, self.baud, timeout=1)
                print(f"# Da mo {self.port} @ {self.baud}")
            except serial.SerialException as e:
                print(f"# Chua mo duoc {self.port} ({e}). Dong serial monitor/Gateway? Thu lai sau 3 s...")
                time.sleep(3)

    def readline(self) -> str | None:
        """Trả về một dòng (đã bỏ \\r\\n), hoặc None nếu 1 s không có gì."""
        self._open()
        try:
            raw = self.ser.readline()
        except serial.SerialException as e:
            print(f"# Mat cong {self.port}: {e}. Dang mo lai...")
            try:
                self.ser.close()
            except Exception:
                pass
            self.ser = None
            time.sleep(2)
            return None
        if not raw:
            return None
        return raw.decode("utf-8", errors="ignore").strip()

    def close(self) -> None:
        if self.ser is not None:
            self.ser.close()


def parse_wearable(line: str) -> dict | None:
    if '"type":"wearable"' not in line.replace(" ", ""):
        return None
    try:
        obj = json.loads(line[line.index("{"):])
    except (ValueError, json.JSONDecodeError):
        return None
    return obj if obj.get("type") == "wearable" else None


# ---------------------------------------------------------------- mất gói
def run_loss(args: argparse.Namespace) -> None:
    out = Path(args.out) if args.out else EVIDENCE_DIR / f"{TODAY}_ble_loss_{args.dist:g}m.csv"
    summary_path = Path(args.summary) if args.summary else EVIDENCE_DIR / f"{TODAY}_ble_loss_tom_tat.csv"
    out.parent.mkdir(parents=True, exist_ok=True)

    reader = BridgeReader(args.port)
    seqs: set[int] = set()
    first_seq = last_seq = None
    last_packet_t = None
    disconnects = 0
    started = time.time()

    print(f"# Do mat goi o {args.dist:g} m, muc tieu {args.count} goi. Gio tren thiet bi deo go: burst {args.count} 100")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["timestamp", "distance_m", "seq", "battery"])
        try:
            while True:
                line = reader.readline()
                now = time.time()
                if line is None:
                    if last_packet_t and now - last_packet_t > args.idle:
                        print(f"# Im lang {args.idle:g} s, dung do.")
                        break
                    continue
                if "Mat ket noi thiet bi deo" in line:
                    disconnects += 1
                    print("# " + line.lstrip("# "))
                    continue
                pkt = parse_wearable(line)
                if pkt is None:
                    continue
                seq = int(pkt["seq"])
                if first_seq is not None and seq < first_seq:
                    print(f"# Thiet bi deo khoi dong lai (seq {last_seq} -> {seq}): bat dau dem lai tu dau")
                    seqs.clear()
                    first_seq = None
                if first_seq is None:
                    first_seq = seq
                last_seq = max(last_seq or seq, seq)
                last_packet_t = now
                seqs.add(seq)
                w.writerow([now_iso(), f"{args.dist:g}", seq, pkt.get("battery", "")])
                span = last_seq - first_seq + 1
                if len(seqs) % 50 == 0:
                    print(f"#   da nhan {len(seqs)} goi, seq {first_seq}..{last_seq}")
                if span >= args.count:
                    break
        except KeyboardInterrupt:
            print("# Dung bang Ctrl+C")
        finally:
            reader.close()

    if first_seq is None:
        sys.exit("Khong nhan duoc goi wearable nao. Bridge da ket noi thiet bi deo chua?")

    expected = last_seq - first_seq + 1
    received = len(seqs)
    lost = expected - received
    rate = 100.0 * lost / expected
    row = {
        "ngay_gio": now_iso(),
        "distance_m": f"{args.dist:g}",
        "seq": f"{first_seq}..{last_seq}",
        "expected": expected,
        "received": received,
        "lost": lost,
        "loss_rate_pct": round(rate, 2),
        "ngat_ket_noi": disconnects,
        "thoi_gian_s": round(time.time() - started, 1),
        "file": out.name,
    }
    new_file = not summary_path.exists()
    with open(summary_path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row.keys()))
        if new_file:
            w.writeheader()
        w.writerow(row)

    print(f"\n=== {args.dist:g} m ===")
    print(f"expected={expected}  received={received}  lost={lost}  loss_rate_pct={rate:.2f}%  ngat_ket_noi={disconnects}")
    print(f"Muc tieu < 5 %: {'DAT' if rate < 5 else 'KHONG DAT'}")
    print(f"Chi tiet: {out}\nTong ket (cong don cac lan do): {summary_path}")


# ---------------------------------------------------------------- pin
def run_battery(args: argparse.Namespace) -> None:
    out = Path(args.out) if args.out else EVIDENCE_DIR / f"{TODAY}_wearable_battery_log.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    summary_path = out.with_name(out.stem + "_tom_tat.txt")

    reader = BridgeReader(args.port)
    start_t = last_t = None
    first_pct = last_pct = None
    low_t = None
    packets = 0
    silence_warned = False

    print("# Do thoi luong pin. Thiet bi deo chay bang pin (rut USB). Ctrl+C khi thiet bi da tat han.")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["timestamp", "elapsed_min", "seq", "battery_pct", "activity"])
        try:
            while True:
                line = reader.readline()
                now = time.time()
                if last_t and now - last_t > args.silence and not silence_warned:
                    silence_warned = True
                    mins = (now - last_t) / 60
                    print(f"# !!! Mat tin hieu {mins:.1f} phut (goi cuoi luc {datetime.fromtimestamp(last_t):%H:%M:%S}, "
                          f"pin {last_pct}%). Kiem tra LED tren SuperMini: tat han thi nhan Ctrl+C.")
                if line is None:
                    continue
                if "Mat ket noi thiet bi deo" in line:
                    print(f"# {datetime.now():%H:%M:%S} BLE mat ket noi (Bridge se tu noi lai)")
                    continue
                pkt = parse_wearable(line)
                if pkt is None:
                    continue
                if start_t is None:
                    start_t = now
                    first_pct = pkt.get("battery")
                last_t = now
                silence_warned = False
                pct = int(pkt.get("battery", -1))
                last_pct = pct
                packets += 1
                elapsed = (now - start_t) / 60
                w.writerow([now_iso(), f"{elapsed:.2f}", pkt["seq"], pct, pkt.get("activity", "")])
                f.flush()
                if low_t is None and 0 <= pct < 20:
                    low_t = now
                    print(f"# {datetime.now():%H:%M:%S} Pin xuong duoi 20 % sau {elapsed / 60:.2f} gio (nguong T13)")
                if packets % 30 == 0:  # khoảng 5 phút một lần
                    print(f"# {datetime.now():%H:%M:%S}  {elapsed:7.1f} phut  pin {pct:3d}%  seq {pkt['seq']}")
        except KeyboardInterrupt:
            print("\n# Dung bang Ctrl+C")
        finally:
            reader.close()

    if start_t is None:
        sys.exit("Khong nhan duoc goi wearable nao.")
    total_h = (last_t - start_t) / 3600
    lines = [
        f"Bat dau: {datetime.fromtimestamp(start_t):%Y-%m-%d %H:%M:%S} (pin {first_pct}%)",
        f"Goi cuoi: {datetime.fromtimestamp(last_t):%Y-%m-%d %H:%M:%S} (pin {last_pct}%)",
        f"So goi nhan: {packets}",
        f"total_hours = {total_h:.2f} gio  -> muc tieu >= 4 gio: {'DAT' if total_h >= 4 else 'KHONG DAT'}",
        (f"Pin < 20 % sau {(low_t - start_t) / 3600:.2f} gio" if low_t else "Pin chua xuong duoi 20 %"),
        f"File log: {out.name}",
    ]
    summary_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n" + "\n".join(lines))
    print(f"Tong ket: {summary_path}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Do thiet bi deo W01 qua Bridge")
    sub = ap.add_subparsers(dest="mode", required=True)

    a = sub.add_parser("loss", help="do ty le mat goi BLE")
    a.add_argument("--port", required=True, help="cong COM cua Bridge, vi du COM3")
    a.add_argument("--dist", type=float, required=True, help="khoang cach (m), vi du 3 hoac 8")
    a.add_argument("--count", type=int, default=500, help="so goi muc tieu (mac dinh 500)")
    a.add_argument("--idle", type=float, default=15, help="dung neu im lang qua so giay nay sau goi dau (mac dinh 15)")
    a.add_argument("--out", help="file CSV tung goi")
    a.add_argument("--summary", help="file CSV tong ket (cong don)")

    b = sub.add_parser("battery", help="do thoi luong pin")
    b.add_argument("--port", required=True, help="cong COM cua Bridge, vi du COM3")
    b.add_argument("--silence", type=float, default=180, help="canh bao mat tin hieu sau so giay nay (mac dinh 180)")
    b.add_argument("--out", help="file CSV log pin")

    args = ap.parse_args()
    run_loss(args) if args.mode == "loss" else run_battery(args)


if __name__ == "__main__":
    main()
