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

Lệnh từ Gateway xuống (`id` không bắt buộc; có thì Bridge trả lại để Gateway trả lời RPC):

```json
{"to":"R01","method":"setBuzzer","params":false,"id":7}
```

Bridge gửi `CommandPacket` qua ESP-NOW, chờ `AckPacket` 300 ms, gửi lại tối đa 3 lần (cùng `seq`, trạm không thực hiện lại lệnh trùng),
rồi in **một dòng kết quả** cho mỗi lệnh:

```json
{"type":"cmd_result","to":"R01","method":"setBuzzer","params":false,"id":7,"ok":1,"tries":1}
{"type":"cmd_result","to":"R01","method":"setBuzzer","params":true,"ok":0,"tries":3,"err":"no_ack"}
```

| `err` | Ý nghĩa |
| --- | --- |
| `no_ack` | Gửi 3 lần không có ACK: trạm tắt, ngoài vùng phủ hoặc lệch kênh |
| `unknown_node` | Bridge chưa nhận gói nào từ node đó nên chưa biết MAC (bật trạm trước, chờ gói đầu tiên) |
| `bad_method`, `bad_to` | Sai tên lệnh (`setBuzzer`, `setLight`, `setValve`) hoặc sai `to` |
| `busy` | Đang có 4 lệnh chờ |

Sau lệnh thành công, trạm gửi ngay một gói `room` mới nên Gateway thấy `buzzer` đổi.
Gateway bỏ qua dòng bắt đầu bằng `#` và các `type` nó không xử lý.

Dòng bắt đầu bằng `#` là log gỡ lỗi, gồm cả báo mất gói theo `seq`:
`# R01 mat 2 goi (seq 41..42), tong mat 2/120`.

Các khóa `temp`, `hum`, `motion`, `door` chỉ in khi làm mở rộng F04.
Đóng serial monitor trước khi chạy Gateway (mỗi cổng serial chỉ một chương trình mở được).

## Cấu trúc code

| File | Việc |
| --- | --- |
| `src/main.cpp` | Vòng lặp: nhận gói ESP-NOW → in JSON; đọc dòng lệnh từ serial |
| `src/espnow_link.*` | ESP-NOW: hàng đợi nhận, học MAC node theo `node_id`, đếm mất gói |
| `src/commands.*` | Lệnh xuống node: hàng đợi 4 lệnh, chờ ACK, gửi lại, in `cmd_result` |
| `src/ble_link.*` | BLE client nhận `WearablePacket` từ thiết bị đeo W01, ghi `AckPacket`, in dòng `wearable` (CV31) |

Callback ESP-NOW chỉ copy gói vào hàng đợi; mọi việc in Serial làm trong `loop()`.
Code build được cả Arduino core 2.x (`espressif32 @ 6.5.0`) và 3.x (callback khác chữ ký, chọn bằng `ESP_IDF_VERSION`).

## Thử không cần Gateway

```bash
pio device monitor -p COMx -b 115200 --echo
```

Gõ (hoặc dán) rồi Enter: `{"to":"R01","method":"setBuzzer","params":true}` → LED D13 trên trạm sáng
(còi kêu nếu `QUIET_MODE 0`), Bridge in `cmd_result` với `"ok":1` rồi một dòng `room` có `"buzzer":1`.

## BLE từ thiết bị đeo (CV31)

Bridge là **BLE client** (NimBLE 1.4.2, cùng phiên bản với `firmware/wearable`), thiết bị đeo là server.
Bridge tự quét tìm thiết bị quảng bá `BLE_SERVICE_UUID` (tên `W01-Wearable`), kết nối, đăng ký notify;
mất kết nối thì tự tìm lại. UUID lấy từ `common/protocol.h`.

Mỗi `WearablePacket` nhận được: Bridge **ghi `AckPacket`** (`ack_seq` = `seq` của gói) rồi in một dòng:

```json
{"type":"wearable","node_id":"W01","seq":12,"activity":"fall","fall":1,"fall_conf":0.93,"battery":87,"sos":0}
```

Thiết bị đeo chưa nhận ACK sẽ gửi lại gói **cùng `seq`**: Bridge ACK lại nhưng **không in trùng**
(log `# [BLE] Goi lap seq=...`). Mất gói và khởi động lại được báo bằng dòng `#` như với trạm.

BLE và ESP-NOW chạy cùng lúc trên một radio (coexistence của ESP32-S3); quét BLE dùng cửa sổ 50/100 ms.

### Thử

| Thử | Bridge in |
| --- | --- |
| Bật thiết bị đeo (`DATA_FORWARDER_MODE 0`) | `# [BLE] Thay thiet bi deo ...`, `# [BLE] Da ket noi ...`; sau đó dòng `wearable` mỗi 10 s |
| Gõ `fall` trong monitor thiết bị đeo | Dòng `wearable` có `"activity":"fall","fall":1`; thiết bị đeo in `Nhan ACK hop le cho seq=...` |
| Gõ `sos` | Dòng có `"sos":1` |
| Tắt nguồn thiết bị đeo | `# [BLE] Mat ket noi thiet bi deo, se tim lai`; bật lại thì tự nối, `# W01 vua khoi dong lai` |
| Trạm báo động vẫn chạy | Dòng `room` mỗi 10 s xen kẽ, lệnh `setBuzzer` vẫn `"ok":1` |

### Đo mất gói BLE ở 3 m và 8 m (CV43)

Thiết bị đeo có lệnh `burst 500 100` (500 gói, cách 100 ms, không gửi lại). Ghi log Bridge có giờ:
`pio device monitor -p COM3 -b 115200 -f time -f log2file`, rồi phân tích:

```bash
python tools/ble_loss.py logs/device-monitor-XXXX.log --count 500 --labels 3m-1 3m-2 3m-3 8m-1 8m-2 8m-3 --csv ble_loss.csv
```

Script tự tách từng lượt đo, in số gói gửi/nhận/mất, % mất, số lần ngắt kết nối và trung bình/min/max theo mức.

Đo trực tiếp (không cần monitor), ghi CSV vào `docs/evidence/T03/`:

```bash
python tools/wearable_test.py loss --port COM3 --dist 3 --count 500    # rồi gõ "burst 500 100" trên thiết bị đeo
python tools/wearable_test.py battery --port COM3                       # đo thời lượng pin, Ctrl+C khi thiết bị tắt
```
