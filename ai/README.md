# AI – Người 1 (TinyML)

```
ai/
├── data/        # dữ liệu – data/raw và data/processed KHÔNG commit (để trên Drive chung)
├── notebooks/   # notebook phân tích, đánh giá
├── scripts/     # script chuyển SisFall sang Edge Impulse, resample 200 Hz -> 50 Hz…
└── models/      # model đã export (nhỏ), kèm ghi chú phiên bản
```

## TinyML phát hiện ngã (T04, T05)

- Edge Impulse project: <!-- dán link project -->
- Lớp: `walk`, `sit`, `lie`, `fall`; 50 Hz; trục `ax,ay,az`.
- Chia tập test theo người (người dùng để test không có trong tập train).
- Dữ liệu công khai tham khảo: SisFall (Sucerquia et al., *Sensors*, 2017).

## YOLO-pose trên Gateway (T09)

Phần YOLO-pose (Người 3) nằm trong `gateway/vision/` và `gateway/experiments/`, không đặt ở `ai/`.
Trọng số tự tải về khi chạy, không commit (`*.pt` đã ignore).
