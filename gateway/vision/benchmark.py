"""Công cụ test webcam/video và đo tốc độ CPU vs GPU cho YOLO-pose (T09, N04)."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys
import time

import cv2
import numpy as np
import torch

# Cho phép chạy trực tiếp từ thư mục gốc repo hoặc từ gateway/
GATEWAY_DIR = Path(__file__).resolve().parent.parent
if str(GATEWAY_DIR) not in sys.path:
    sys.path.insert(0, str(GATEWAY_DIR))

from vision.detector import FallDetector, draw_overlay  # noqa: E402
from vision.processor import open_camera, rotate_frame  # noqa: E402


def run_benchmark(model_path: str, frames: int, save_csv: Optional[str]) -> None:
    """Đo FPS trên CPU và GPU (nếu có CUDA) ở 2 độ phân giải 320 và 640."""
    from ultralytics import YOLO

    devices = ["cpu"]
    if torch.cuda.is_available():
        devices.append("0")

    dummy = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.rectangle(dummy, (260, 100), (380, 420), (200, 200, 200), -1)

    model = YOLO(model_path)
    rows: list[dict] = []

    print(f"Benchmark model={model_path}, frames={frames}, CUDA={torch.cuda.is_available()}")
    if torch.cuda.is_available():
        print(f"GPU: {torch.cuda.get_device_name(0)}")
    print("-" * 72)
    print(f"{'Device':<16} {'imgsz':>6} {'Avg(ms)':>10} {'Min(ms)':>10} {'Max(ms)':>10} {'FPS':>8}")
    print("-" * 72)

    for dev in devices:
        dev_label = "CPU" if dev == "cpu" else f"GPU:{torch.cuda.get_device_name(0)}"
        for imgsz in (320, 640):
            # Khởi động trước vài khung để ổn định bộ nhớ đệm
            for _ in range(5):
                model.predict(source=dummy, imgsz=imgsz, device=dev, verbose=False)
            if dev != "cpu":
                torch.cuda.synchronize()

            times_ms: list[float] = []
            for _ in range(frames):
                t0 = time.perf_counter()
                model.predict(source=dummy, imgsz=imgsz, device=dev, verbose=False)
                if dev != "cpu":
                    torch.cuda.synchronize()
                times_ms.append((time.perf_counter() - t0) * 1000.0)

            avg_ms = sum(times_ms) / len(times_ms)
            min_ms = min(times_ms)
            max_ms = max(times_ms)
            fps = 1000.0 / avg_ms if avg_ms > 0 else 0.0

            print(
                f"{dev_label[:16]:<16} {imgsz:>6} {avg_ms:>10.2f} {min_ms:>10.2f} {max_ms:>10.2f} {fps:>8.1f}"
            )
            rows.append(
                {
                    "model": model_path,
                    "device": dev_label,
                    "imgsz": imgsz,
                    "frames": frames,
                    "avg_ms": round(avg_ms, 2),
                    "min_ms": round(min_ms, 2),
                    "max_ms": round(max_ms, 2),
                    "fps": round(fps, 2),
                }
            )

    if save_csv:
        out_path = Path(save_csv)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"\nDa luu ket qua CSV tai: {out_path}")


def run_stream(
    mode: str,
    source: str,
    model_path: str,
    device: Optional[str],
    imgsz: int,
    blur_faces: bool,
    width: int,
    height: int,
    rotate: int,
) -> None:
    """Chạy thử trực tiếp trên webcam hoặc file video."""
    cap_src: int | str = int(source) if mode == "webcam" and source.isdigit() else source
    cap = open_camera(cap_src, width=width, height=height)

    actual_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    out_w, out_h = (actual_h, actual_w) if rotate in (90, 270) else (actual_w, actual_h)
    detector = FallDetector(model_path=model_path, device=device, imgsz=imgsz)
    vid_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    frame_idx = 0
    fall_frames = 0

    win_name = "YOLO-pose Fall Detection (T09)"
    cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
    # Co cửa sổ vừa màn hình laptop nếu khung dọc 1280px cao hơn màn hình
    if out_h > 850:
        scale = 850.0 / out_h
        cv2.resizeWindow(win_name, int(out_w * scale), 850)
    else:
        cv2.resizeWindow(win_name, out_w, out_h)

    print(
        f"Dang chay {mode} ({source}, {actual_w}x{actual_h}, rotate={rotate} -> {out_w}x{out_h}), nhan 'q' de thoat, 's' de chup anh..."
    )
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            frame = rotate_frame(frame, rotate)
            ts = (frame_idx / vid_fps) if mode == "video" else None
            res = detector.detect(frame, timestamp=ts)
            fall_frames += res["cam_fall"]
            frame_idx += 1

            if res["cam_fall"]:
                print(
                    f"[FALL] frame={frame_idx} lying={res['cam_lying_sec']}s angle={res['torso_angle']}"
                )

            vis = draw_overlay(frame, res, blur_faces=blur_faces)
            cv2.imshow(win_name, vis)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if key == ord("s"):
                snap_name = f"snapshot_{int(time.time())}.jpg"
                cv2.imwrite(snap_name, vis)
                print(f"Da luu anh: {snap_name}")
    finally:
        cap.release()
        cv2.destroyAllWindows()

    print(f"Tong ket: da xu ly {frame_idx} khung, so khung canh bao nga={fall_frames}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Test va benchmark YOLO-pose (T09, N04)")
    parser.add_argument("--mode", choices=["benchmark", "webcam", "video"], default="benchmark")
    parser.add_argument("--source", default="0", help="Chi so webcam hoac duong dan video")
    parser.add_argument("--model", default="yolov8n-pose.pt", help="Ten/duong dan model YOLO-pose")
    parser.add_argument("--device", default=None, help="'cpu' hoac '0' (CUDA)")
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--width", type=int, default=1280, help="Chieu rong khung hinh webcam (mac dinh 1280)")
    parser.add_argument("--height", type=int, default=720, help="Chieu cao khung hinh webcam (mac dinh 720)")
    parser.add_argument(
        "--rotate",
        type=int,
        choices=[0, 90, 180, 270],
        default=0,
        help="Xoay khung hinh theo chieu kim dong ho (90 hoac 270 khi dat camera doc)",
    )
    parser.add_argument("--frames", type=int, default=60)
    parser.add_argument("--blur-face", action="store_true")
    parser.add_argument("--save-csv", default=None, help="Luu bang benchmark ra file CSV")
    args = parser.parse_args()

    if args.mode == "benchmark":
        run_benchmark(args.model, args.frames, args.save_csv)
    else:
        run_stream(
            args.mode,
            args.source,
            args.model,
            args.device,
            args.imgsz,
            args.blur_face,
            args.width,
            args.height,
            args.rotate,
        )


if __name__ == "__main__":
    main()
