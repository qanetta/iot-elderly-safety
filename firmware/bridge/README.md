# Bridge – Người 2

YoloUNO #1 cắm USB vào laptop Gateway, không nối dây gì khác. Nhận BLE từ thiết bị đeo và ESP-NOW từ trạm báo động,
in mỗi gói thành một dòng JSON trên serial; nhận lệnh JSON từ Gateway và chuyển xuống node.
Mã điểm: **T06** (cùng T03 phía nhận).

## Cấu hình và nạp

```bash
cp include/config.example.h include/config.h   # rồi điền WIFI_CHANNEL
pio run -e yolo_uno -t upload --upload-port COMx
pio device monitor -p COMx -b 115200
```

Khi khởi động, Bridge in ra MAC của nó: điền giá trị này vào `BRIDGE_MAC` của trạm báo động.
MAC của trạm báo động thì Bridge tự học từ gói đầu tiên nhận được.

## Định dạng trên serial (115200)

Gói lên Gateway, mỗi gói một dòng:

```json
{"type":"room","node_id":"R01","seq":42,"buzzer":0,"ok_pressed":0}
{"type":"wearable","node_id":"W01","seq":1532,"activity":"walk","fall":0,"fall_conf":0.03,"battery":87,"sos":0}
```

Lệnh từ Gateway xuống:

```json
{"to":"R01","method":"setBuzzer","params":false}
```

Dòng bắt đầu bằng `#` là log gỡ lỗi, Gateway bỏ qua.

Các khóa `temp`, `hum`, `motion`, `door` chỉ in khi làm mở rộng F04.
Lệnh `setBuzzer`: Bridge chờ `AckPacket` khoảng 300 ms, gửi lại tối đa 3 lần (CV24).
Đóng serial monitor trước khi chạy Gateway (mỗi cổng serial chỉ một chương trình mở được).
