"""Chuyển đổi và resample dữ liệu SisFall (200 Hz -> 50 Hz, đơn vị g) sang CSV chuẩn Edge Impulse (T05)."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly

# Ánh xạ mã bài tập SisFall sang 4 lớp của hệ thống (walk, sit, lie, fall)
SISFALL_CLASS_MAP: dict[str, str] = {
    # Các bài đi bộ, chạy chậm, lên xuống cầu thang
    "D01": "walk",
    "D02": "walk",
    "D03": "walk",
    "D04": "walk",
    # Các bài ngồi ghế, chuyển từ đứng sang ngồi
    "D07": "sit",
    "D08": "sit",
    "D11": "sit",
    "D12": "sit",
    "D15": "sit",
    "D16": "sit",
    # Các bài nằm hoặc chuyển sang nằm
    "D05": "lie",
    "D06": "lie",
    "D10": "lie",
    "D13": "lie",
    "D14": "lie",
    # Toàn bộ 15 kiểu té ngã F01..F15
    **{f"F{i:02d}": "fall" for i in range(1, 16)},
}

# Hệ số đổi từ LSB sang g theo tài liệu gốc SisFall (Sucerquia et al., Sensors 2017)
SENSOR_SPECS: dict[str, tuple[slice, float]] = {
    "adxl345": (slice(0, 3), (2.0 * 16.0) / 8192.0),   # 13-bit, ±16 g -> cột 0..2
    "mma8451": (slice(6, 9), (2.0 * 8.0) / 16384.0),   # 14-bit, ±8 g  -> cột 6..8
}


def load_sisfall_txt(path: Path, sensor: str) -> np.ndarray:
    """Đọc file SisFall .txt (200 Hz) và quy đổi 3 trục gia tốc sang đơn vị g."""
    col_slice, scale = SENSOR_SPECS[sensor]
    rows: list[list[float]] = []
    with path.open("r", encoding="utf-8", errors="ignore") as f:
        for raw in f:
            cleaned = raw.strip().rstrip(";")
            if not cleaned:
                continue
            parts = [p.strip() for p in cleaned.split(",")]
            if len(parts) < 9:
                continue
            vals = [float(x) * scale for x in parts[col_slice]]
            rows.append(vals)

    if not rows:
        raise ValueError(f"File rong hoac sai dinh dang: {path}")
    return np.asarray(rows, dtype=np.float64)


def resample_200_to_50(accel_g: np.ndarray) -> np.ndarray:
    """Giảm tần số từ 200 Hz xuống 50 Hz bằng lọc chống gập phổ + decimate 4 lần."""
    if len(accel_g) < 8:
        return accel_g
    return resample_poly(accel_g, up=1, down=4, axis=0)


def write_ei_csv(out_path: Path, accel_50hz: np.ndarray, rate_hz: int = 50) -> None:
    """Xuất CSV cột timestamp,ax,ay,az chuẩn Edge Impulse."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    step_ms = 1000.0 / float(rate_hz)
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "ax", "ay", "az"])
        for idx, (ax, ay, az) in enumerate(accel_50hz):
            writer.writerow([int(round(idx * step_ms)), f"{ax:.4f}", f"{ay:.4f}", f"{az:.4f}"])


def main() -> int:
    parser = argparse.ArgumentParser(description="Chuyen doi dataset SisFall (200Hz) -> CSV 50Hz cho Edge Impulse")
    parser.add_argument("--input", default="ai/data/raw/SisFall_dataset", help="Thu muc chua du lieu SisFall")
    parser.add_argument("--output", default="ai/data/processed/sisfall", help="Thu muc xuat CSV 50 Hz")
    parser.add_argument("--sensor", choices=tuple(SENSOR_SPECS), default="adxl345")
    args = parser.parse_args()

    in_dir = Path(args.input)
    out_dir = Path(args.output)
    if not in_dir.exists():
        print(f"Khong tim thay thu muc SisFall tai: {in_dir}")
        return 1

    counts: dict[str, int] = {cls: 0 for cls in ("walk", "sit", "lie", "fall")}
    skipped = 0

    for txt_path in sorted(in_dir.rglob("*.txt")):
        # Tên file SisFall có dạng <CODE>_<SUBJECT>_<TRIAL>.txt (vd: F01_SA01_R01.txt)
        code = txt_path.stem.split("_")[0].upper()
        label = SISFALL_CLASS_MAP.get(code)
        if label is None:
            skipped += 1
            continue

        raw_g = load_sisfall_txt(txt_path, args.sensor)
        down_g = resample_200_to_50(raw_g)
        out_file = out_dir / label / f"{label}.{txt_path.stem}.csv"
        write_ei_csv(out_file, down_g, rate_hz=50)
        counts[label] += 1

    print(f"Hoan tat chuyen doi SisFall (sensor={args.sensor}, 200Hz -> 50Hz) tai {out_dir}:")
    for cls, n in counts.items():
        print(f"  {cls}: {n} file")
    print(f"  Bo qua (khong thuoc 4 lop): {skipped} file")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
