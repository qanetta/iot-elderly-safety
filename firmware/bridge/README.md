# Bridge – Người 2

YoloUNO cắm USB vào laptop Gateway. Nhận BLE từ thiết bị đeo và ESP-NOW từ các node,
in mỗi gói thành một dòng JSON trên serial; nhận lệnh JSON từ Gateway và chuyển xuống node.
Mã điểm: **T06** (cùng T03 phía nhận).

## Cấu hình và nạp

```bash
cp include/config.example.h include/config.h   # rồi điền WIFI_CHANNEL
pio run -e yolo_uno -t upload
pio device monitor -b 115200
```

Khi khởi động, Bridge in ra MAC của nó: điền giá trị này vào `BRIDGE_MAC` của Node phòng.

## Định dạng trên serial (115200)

Gói lên Gateway, mỗi gói một dòng:

```json
{"type":"room","node_id":"R01","seq":42,"temp":29.5,"hum":70,"motion":1,"door":0,"buzzer":0,"ok_pressed":0}
```

Lệnh từ Gateway xuống:

```json
{"to":"R01","method":"setBuzzer","params":false}
```

Dòng bắt đầu bằng `#` là log gỡ lỗi, Gateway bỏ qua.
