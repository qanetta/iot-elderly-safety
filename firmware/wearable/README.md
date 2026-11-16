# Thiết bị đeo (Wearable-W01) – Người 1

ESP32-C3 SuperMini + MPU6050 + pin LiPo khoảng 1000 mAh + TP4056 có bảo vệ + công tắc gạt + nút SOS,
lắp trên breadboard mini, đeo ở thắt lưng. Phát hiện ngã bằng TinyML, gửi sự kiện qua BLE tới Bridge.
Mã điểm: **T03, T04, T05**. Tính năng: F01–F03.

## Cấu hình và nạp

```bash
cp include/config.example.h include/config.h        # rồi điền
pio run -e supermini -t upload --upload-port COMx   # hoặc -e yolo_uno khi thử trên YoloUNO #3
pio device monitor -p COMx -b 115200
```

Nạp không được: giữ BOOT, bấm RESET, thả BOOT rồi nạp lại.
**Tắt công tắc pin trước khi cắm USB** vào SuperMini.

## Sơ đồ đấu nối (gợi ý, xác nhận trên board thật)

| Từ | Tới | Ghi chú |
| --- | --- | --- |
| GPIO6 / GPIO7 | SDA / SCL MPU6050 | `Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL)`; I2C scan thấy `0x68` |
| 3V3, GND | VCC, GND MPU6050 | |
| GPIO10 | Nút SOS, chân còn lại nối GND | `INPUT_PULLUP`, giữ `SOS_HOLD_MS` (2 s) mới tính |
| Pin LiPo | B+ / B− của TP4056 | Đo cực tính pin trước khi nối |
| OUT+ TP4056 | Công tắc gạt → chân 5V SuperMini | |
| OUT− TP4056 | GND SuperMini | |
| OUT+ → 100 kΩ → GPIO3 → 100 kΩ → GND | | Cầu chia áp đo % pin (`battery`) |

Tránh GPIO 2, 8, 9 (khởi động, LED, BOOT) và 18, 19 (USB).

## Thu dữ liệu cho Edge Impulse

1. Đặt `DATA_FORWARDER_MODE 1` trong `config.h`, nạp lại.
2. Đóng serial monitor, chạy `edge-impulse-data-forwarder`, chọn project và đặt tên trục `ax,ay,az`.
3. Gán nhãn: `walk`, `sit`, `lie`, `fall`. Ghi từng đợt thu vào `ai/data/README.md`.

## BLE

Tên, service, characteristic UUID lấy từ `firmware/common/protocol.h` (không ghi cứng trong code).
Gửi `WearablePacket` mỗi `HEARTBEAT_INTERVAL_MS` và ngay khi ngã hoặc SOS.

## Model

Thư viện Arduino export từ Edge Impulse đặt trong `lib/`. Ghi phiên bản model và ngày export vào bảng dưới.

| Phiên bản | Ngày export | Độ chính xác test | Ghi chú |
| --- | --- | --- | --- |
| | | | |

## Minh chứng

T03 (log BLE hai đầu), T04 (log suy luận, video ngã), T05 (ảnh Edge Impulse) → `docs/evidence/<mã>/`.
