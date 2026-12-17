# Vision – YOLO-pose phát hiện ngã (T09, F08, N04)

Module xử lý camera trên IoT Gateway dùng `yolov8n-pose.pt` và luật hình học trên khớp xương COCO 17 điểm.

## Cấu trúc

- `fall_rules.py`: `FallRuleConfig`, `FallRuleEngine` — tính góc thân người, độ tụt chiều cao nhanh và thời gian nằm bất động (`cam_lying_sec`).
- `detector.py`: `FallDetector`, `blur_face`, `draw_overlay`.
- `processor.py`: `VisionProcessor`, `vision_processor` (vòng lặp đọc webcam chạy nền).
- `__init__.py`: `detect(frame)`
- `benchmark.py`: công cụ test webcam/video và đo FPS CPU vs GPU (`N04`).

## Giao diện hàm `vision.detect(frame)`

```python
import vision

res = vision.detect(frame)
# {
#   "cam_fall": 0 | 1,          # 1 khi ngã nhanh + nằm, hoặc nằm bất động >= 60 s
#   "cam_lying_sec": float,     # số giây đang nằm bất động
#   "keypoints": [[x, y, conf], ...],
#   "bbox": [x1, y1, x2, y2] | None,
#   "person_detected": bool,
#   "torso_angle": float | None,
#   "is_lying": bool,
#   "infer_ms": float,
#   "device": "0" | "cpu",
# }
```

## Chạy thử và benchmark

Chạy từ thư mục gốc repo bằng `gateway\.venv`:

```powershell
# 1. Benchmark CPU vs GPU (60 khung ở 320 và 640 px), kết quả được lưu vào minh chứng T09
.\gateway\.venv\Scripts\python.exe gateway\vision\benchmark.py --mode benchmark --frames 60 --save-csv docs\evidence\T09\benchmark_results.csv

# 2. Chạy thử trực tiếp bằng webcam (mặc định mở 1280x720; thêm --rotate 90 hoặc 270 nếu đặt camera dọc)
.\gateway\.venv\Scripts\python.exe gateway\vision\benchmark.py --mode webcam --source 0 --blur-face
.\gateway\.venv\Scripts\python.exe gateway\vision\benchmark.py --mode webcam --source 1 --rotate 90 --blur-face

# 3. Chạy thử trên video có sẵn (ví dụ UR Fall)
.\gateway\.venv\Scripts\python.exe gateway\vision\benchmark.py --mode video --source D:\Document\IOT\datasets\ur_fall.mp4
```

## Minh chứng đã lưu (`T09`, `N04`)

- Bảng đo tốc độ CPU vs GPU (`N04`, `T09`): `docs/evidence/T09/benchmark_results.csv`, `docs/evidence/N04/benchmark_results.csv` và ảnh chụp `20261217_benchmark_cpu_vs_gpu.png`.
- 4 ảnh khung hình YOLO-pose phát hiện ngã (đã làm mờ mặt `--blur-face`, kèm log `[FALL]` và Task Manager GPU) trong `docs/evidence/T09/`:
  - `20261217_fall_te_doc.jpg`: té/nằm dọc hướng camera bất động `>= 60 s` (`F08`).
  - `20261217_fall_te_sap.jpg`: té sấp.
  - `20261217_fall_te_ngang_trai.jpg`: té ngang trái.
  - `20261217_fall_te_ngang_phai.jpg`: té ngang phải.
- 5 video thử nghiệm đầy đủ trên Google Drive: xem link trong `docs/evidence/links.md`.
