"""Tính tỷ lệ mất gói BLE (thiết bị đeo -> Bridge) từ log serial của Bridge.

Dùng cho chỉ số "Mất gói BLE ở 3 m và 8 m" (kế hoạch 01, mục 6; CV43).

Chuẩn bị:
  1. Ghi log Bridge CÓ GIỜ:
       pio device monitor -p COM3 -b 115200 -f time -f log2file
  2. Trên thiết bị đeo gõ  burst 500 100  (500 gói, cách 100 ms, không gửi lại)
     cho mỗi lượt đo; giữa hai lượt nghỉ ít nhất vài giây.

Chạy:
  python ble_loss.py logs\\device-monitor-xxxx.log
  python ble_loss.py logs\\device-monitor-xxxx.log --count 500 --labels 3m-1 3m-2 3m-3 8m-1 8m-2 8m-3 --csv ket_qua.csv

Cách tính:
  - Gom các dòng {"type":"wearable",...} liên tiếp cách nhau < --gap giây thành một lượt.
    Gói nhịp tim 10 s tách lẻ, không thành lượt (lượt phải có >= --min gói).
  - Gói gửi = seq_cuối - seq_đầu + 1 (hoặc --count nếu biết chắc số gói đã gửi).
  - Mất % = (gói gửi - số seq khác nhau nhận được) / gói gửi.
  - Đếm số lần "Mat ket noi thiet bi deo" trong khoảng thời gian của lượt.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
import sys
from datetime import datetime, timedelta

TIME_RE = re.compile(r"^(\d{2}):(\d{2}):(\d{2})\.(\d{3})\s*>\s?(.*)$")


def parse_lines(path: str):
    """Trả về list (thời_điểm_giây hoặc None, nội_dung_dòng)."""
    out = []
    day_offset = 0.0
    last_t = None
    with open(path, encoding="utf-8", errors="ignore") as f:
        for raw in f:
            raw = raw.rstrip("\r\n")
            m = TIME_RE.match(raw)
            if m:
                h, mi, s, ms, text = m.groups()
                t = int(h) * 3600 + int(mi) * 60 + int(s) + int(ms) / 1000 + day_offset
                if last_t is not None and t < last_t - 3600:  # qua nửa đêm
                    day_offset += 86400
                    t += 86400
                last_t = t
                out.append((t, text))
            else:
                out.append((None, raw))
    return out


def find_runs(lines, gap: float, min_packets: int):
    has_time = any(t is not None for t, _ in lines)
    if not has_time:
        sys.exit("Log khong co gio. Ghi lai bang: pio device monitor ... -f time -f log2file")

    packets = []      # (t, seq)
    disconnects = []  # t
    for t, text in lines:
        if t is None:
            continue
        if "Mat ket noi thiet bi deo" in text:
            disconnects.append(t)
            continue
        if '"type":"wearable"' not in text:
            continue
        try:
            obj = json.loads(text[text.index("{"):])
        except (ValueError, json.JSONDecodeError):
            continue
        packets.append((t, int(obj["seq"])))

    runs, cur = [], []
    for p in packets:
        if cur and (p[0] - cur[-1][0] > gap or p[1] < cur[-1][1]):  # nghỉ lâu hoặc thiết bị đeo khởi động lại
            runs.append(cur)
            cur = []
        cur.append(p)
    if cur:
        runs.append(cur)
    runs = [r for r in runs if len(r) >= min_packets]
    return runs, disconnects


def fmt_time(t: float) -> str:
    return (datetime(2000, 1, 1) + timedelta(seconds=t % 86400)).strftime("%H:%M:%S")


def main() -> None:
    ap = argparse.ArgumentParser(description="Ty le mat goi BLE tu log Bridge")
    ap.add_argument("log", help="file log cua Bridge (ghi bang -f time -f log2file)")
    ap.add_argument("--count", type=int, default=0, help="so goi moi luot da gui (vi du 500); 0 = tinh theo seq")
    ap.add_argument("--gap", type=float, default=3.0, help="giay nghi toi thieu giua hai luot (mac dinh 3)")
    ap.add_argument("--min", type=int, default=50, help="so goi toi thieu de tinh la mot luot (mac dinh 50)")
    ap.add_argument("--labels", nargs="*", default=[], help="ten tung luot theo thu tu, vi du 3m-1 3m-2 8m-1")
    ap.add_argument("--csv", help="ghi ket qua ra file CSV")
    args = ap.parse_args()

    runs, disconnects = find_runs(parse_lines(args.log), args.gap, args.min)
    if not runs:
        sys.exit("Khong tim thay luot burst nao (can >= %d goi lien tiep)." % args.min)

    rows = []
    for i, run in enumerate(runs):
        t0, t1 = run[0][0], run[-1][0]
        seqs = {s for _, s in run}
        span = max(seqs) - min(seqs) + 1
        sent = args.count if args.count > 0 else span
        received = len(seqs)
        lost = max(sent - received, 0)
        disc = sum(1 for d in disconnects if t0 <= d <= t1 + args.gap)
        rows.append({
            "luot": args.labels[i] if i < len(args.labels) else f"luot-{i + 1}",
            "bat_dau": fmt_time(t0),
            "thoi_gian_s": round(t1 - t0, 1),
            "seq": f"{min(seqs)}..{max(seqs)}",
            "goi_gui": sent,
            "goi_nhan": received,
            "goi_mat": lost,
            "mat_%": round(100.0 * lost / sent, 2),
            "ngat_ket_noi": disc,
        })

    headers = list(rows[0].keys())
    widths = {h: max(len(h), *(len(str(r[h])) for r in rows)) for h in headers}
    print("  ".join(h.ljust(widths[h]) for h in headers))
    for r in rows:
        print("  ".join(str(r[h]).ljust(widths[h]) for h in headers))

    # Gộp theo nhóm nhãn (phần trước dấu '-'), ví dụ 3m-1, 3m-2 -> 3m
    groups: dict[str, list[float]] = {}
    for r in rows:
        groups.setdefault(r["luot"].split("-")[0], []).append(r["mat_%"])
    print("\nTong hop (mat %):")
    for g, vals in groups.items():
        print(f"  {g}: trung binh {statistics.mean(vals):.2f}  min {min(vals):.2f}  max {max(vals):.2f}  ({len(vals)} luot)")

    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=headers)
            w.writeheader()
            w.writerows(rows)
        print(f"\nDa ghi {args.csv}")


if __name__ == "__main__":
    main()
