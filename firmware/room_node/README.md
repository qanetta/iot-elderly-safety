# Node phòng – Người 2

YoloUNO + cảm biến nhiệt ẩm, PIR, công tắc cửa, còi, LED, nút "Tôi ổn". Gửi dữ liệu qua ESP-NOW về Bridge,
có webserver local để xem và tắt còi khi mất Internet.
Mã điểm: **T06, T07**. Tính năng: F04–F06.

## Cấu hình và nạp

```bash
cp include/config.example.h include/config.h   # điền Wi-Fi, BRIDGE_MAC
pio run -e yolo_uno -t upload
pio device monitor -b 115200
```

## Sơ đồ đấu nối

| Linh kiện | Cổng grove / chân | Ghi chú |
| --- | --- | --- |
| Cảm biến nhiệt ẩm | | I2C |
| PIR | | |
| Công tắc cửa | | |
| Còi | | |
| Nút "Tôi ổn" | | |
