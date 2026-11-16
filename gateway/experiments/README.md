# experiments/ – thử nghiệm độc lập

Mỗi thử nghiệm một thư mục có README riêng (mục tiêu, cách chạy, kết quả).
Không import thẳng từ `experiments/` vào code chính: khi ổn định thì chuyển sang `vision/`, `alert/`...
Không commit `*.pt`, video, `snapshots/`. Kết quả đo (CSV, ảnh) đưa vào `docs/evidence/<mã>/`.

| Thư mục | Việc | Mã |
| --- | --- | --- |
| `yolo_pose_test/` | Thử YOLO-pose trên webcam, đo FPS (CV13) | T09 |
