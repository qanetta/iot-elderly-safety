# Trạm báo động (Room-R01) – Người 2

YoloUNO #2. Trước đây gọi là node phòng; thư mục giữ tên `room_node`, tên trên CoreIOT giữ `Room-R01`.
Còi kêu tại chỗ khi có cảnh báo, nút "Tôi ổn" để hủy cảnh báo đang chờ, gửi trạng thái qua ESP-NOW về Bridge,
webserver trong mạng LAN để xem trạng thái và tắt còi khi mất Internet.
Mã điểm: **T06, T07**. Cảm biến môi trường (F04) là phần mở rộng, chưa làm.

## Hành vi

- Nút "Tôi ổn": **tắt còi** và gửi `ok_pressed = 1` lên ngay.
- Còi chỉ **bật** khi nhận lệnh `setBuzzer` từ Gateway (qua Bridge). Lệnh `setLight` bật/tắt LED D13.
  LED sáng khi còi bật hoặc đèn bật.
- Mỗi lệnh nhận được: trả `AckPacket` ngay (Bridge chờ 300 ms), rồi gửi một gói trạng thái mới.
  Lệnh gửi lại có cùng `seq` trong vòng 2 s thì chỉ trả ACK, không làm lại.
- Mỗi `HEARTBEAT_MS` (10 s) gửi một gói trạng thái `RoomPacket` có `seq` tăng dần.
- Các trường `temp`, `hum`, `motion`, `door` của `RoomPacket` tạm gửi 0 (mở rộng F04).

## Cấu hình và nạp

```bash
cp include/config.example.h include/config.h   # điền Wi-Fi, BRIDGE_MAC
pio run -e yolo_uno -t upload --upload-port COMx
pio device monitor -p COMx -b 115200
```

`QUIET_MODE 1`: còi im, LED D13 sáng thay. Quay demo thì đặt `0`.

## Sơ đồ đấu nối

| Từ YoloUNO | Tới | Ghi chú |
| --- | --- | --- |
| 3.3 | VCC module buzzer MH-FMD | Không dùng 5 V: mức HIGH 3.3 V không tắt được còi |
| G (GND) | GND buzzer, một chân nút | Dùng thanh GND chung trên breadboard |
| D8 = GPIO17 | I/O buzzer | `OUTPUT`, LOW là kêu (`BUZZER_ACTIVE_LOW 1`); ghi HIGH trước khi `pinMode` |
| D9 = GPIO18 | Chân còn lại của nút "Tôi ổn" | `INPUT_PULLUP`, LOW là đang nhấn; chống dội 40 ms |
| D13 = GPIO48 | LED có sẵn trên board | Báo trạng thái còi |

- Nút cắm vắt qua rãnh giữa breadboard, dùng hai chân chéo nhau.
- Tránh chân khởi động của ESP32-S3: GPIO 0, 3, 45, 46.
- Còi bíp khoảng 1 s khi cắm điện/nhấn RST là bình thường (D8 chưa được điều khiển lúc khởi động).
  Muốn bỏ: gắn điện trở 10 kΩ từ I/O buzzer lên 3.3 V.

## Cấu trúc code

| File | Việc |
| --- | --- |
| `src/main.cpp` | Vòng lặp: xử lý lệnh, nút, nhịp 10 s, lệnh thử trên serial |
| `src/station_io.*` | Còi, LED, nút có chống dội |
| `src/espnow_link.*` | ESP-NOW tới Bridge: gửi `RoomPacket`/`AckPacket`, nhận `CommandPacket` |

Thử nhanh trên serial monitor của trạm: `1`/`0` bật/tắt còi, `s` gửi trạng thái ngay.
Chưa nối Wi-Fi router: CV11 (Wi-Fi cùng kênh) và CV22 (webserver) làm ở nhánh sau.

## Kiểm tra

| Thử | Kết quả mong đợi |
| --- | --- |
| Để yên 30 s | Bridge in dòng JSON `"type":"room"` mỗi 10 s, `seq` tăng đều |
| Nhấn nút | Bridge có dòng `"ok_pressed":1` |
| Gửi `{"to":"R01","method":"setBuzzer","params":true}` xuống Bridge | Còi kêu (hoặc LED sáng nếu `QUIET_MODE`), Bridge in `cmd_result` `"ok":1` rồi `"buzzer":1` |
| Rút điện trạm rồi gửi lệnh | Bridge in `cmd_result` `"ok":0,"tries":3,"err":"no_ack"` |
| Nhấn RST trạm | Bridge in `# R01 vua khoi dong lai`, `seq` đếm lại từ 1 |

## Minh chứng

- T06: log hai đầu có `seq` -> `docs/evidence/T06/`.
- T07: ảnh trang web trạm, video tắt còi khi mất Internet -> `docs/evidence/T07/`.
