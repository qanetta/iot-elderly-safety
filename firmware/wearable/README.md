# Thiết bị đeo – Người 1

Yolo Node (ESP32-C3) + MPU6050 + pin LiPo + nút SOS. Phát hiện ngã bằng TinyML, gửi sự kiện qua BLE.
Mã điểm: **T03, T04, T05**. Tính năng: F01–F03.

## Cấu hình và nạp

```bash
cp include/config.example.h include/config.h   # rồi điền
pio run -e yolo_node -t upload                   # hoặc -e yolo_uno khi thử trên YoloUNO
pio device monitor -b 115200
```

## Thu dữ liệu cho Edge Impulse

1. Đặt `DATA_FORWARDER_MODE 1` trong `config.h`, nạp lại.
2. Đóng serial monitor, chạy `edge-impulse-data-forwarder`, chọn project và đặt tên trục `ax,ay,az`.
3. Gán nhãn: `walk`, `sit`, `lie`, `fall`.

## Model

Thư viện Arduino export từ Edge Impulse đặt trong `lib/`. Ghi phiên bản model và ngày export vào bảng dưới.

| Phiên bản | Ngày export | Độ chính xác test | Ghi chú |
| --- | --- | --- | --- |
| | | | |
