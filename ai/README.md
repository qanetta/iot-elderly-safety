# AI – Người 1 (TinyML)

```
ai/
├── data/        # dữ liệu – data/raw và data/processed
├── notebooks/   # notebook phân tích, đánh giá
├── scripts/     # script chuyển SisFall sang Edge Impulse, resample 200 Hz -> 50 Hz…
└── models/      # model đã export (nhỏ), kèm ghi chú phiên bản
```

## TinyML phát hiện ngã (T04, T05)

- Edge Impulse project: https://studio.edgeimpulse.com/studio/1196429 (`wearable-fall`, deploy v1)
- Lớp: `walk`, `sit`, `lie`, `fall`; 50 Hz; trục `ax,ay,az`.
- Chia tập test theo người (người dùng để test không có trong tập train).
- Dữ liệu công khai tham khảo: SisFall (Sucerquia et al., *Sensors*, 2017).

### Thu dữ liệu không dây (`--ap` / `--udp`) hoặc Serial & chuẩn bị SisFall

```powershell
# 1a. Thu không dây bằng pin qua Wi-Fi tự phát của ESP32 (WIFI_AP_MODE 1 -> nối Wi-Fi 'W01-COLLECT')
.\gateway\.venv\Scripts\python.exe ai\scripts\collect_serial.py --ap --label fall --sec 4 --count 10 --subject p1
.\gateway\.venv\Scripts\python.exe ai\scripts\collect_serial.py --ap --label walk --sec 15 --count 6 --subject p1

# 1b. Thu qua dây USB Serial (đóng Serial Monitor trước)
.\gateway\.venv\Scripts\python.exe ai\scripts\collect_serial.py --label fall --sec 4 --count 10 --subject p1
# (Nếu mạch đang ở DATA_FORWARDER_MODE=0, thêm cờ --send-stream)

# 2. (Tùy chọn) Chuyển đổi SisFall 200 Hz -> 50 Hz sang CSV Edge Impulse
.\gateway\.venv\Scripts\python.exe ai\scripts\prepare_sisfall.py --input ai\data\raw\SisFall_dataset --output ai\data\processed\sisfall
```

## YOLO-pose trên Gateway (T09)

Phần YOLO-pose (Người 3) nằm trong `gateway/vision/` và `gateway/experiments/`, không đặt ở `ai/`.
Trọng số tự tải về khi chạy, không commit (`*.pt` đã ignore).
