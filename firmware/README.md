# Firmware

Mỗi thư mục con là **một project PlatformIO riêng** (có `platformio.ini` riêng).

| Thư mục | Thiết bị | Board / env | Người phụ trách |
| --- | --- | --- | --- |
| `wearable/` | Thiết bị đeo | ESP32-C3 SuperMini (`supermini`), dự phòng YoloUNO #3 (`yolo_uno`) | Người 1 |
| `bridge/` | Bridge BLE + ESP-NOW -> USB serial | YoloUNO #1 (`yolo_uno`) | Người 2 |
| `room_node/` | Trạm báo động (còi, LED, nút "Tôi ổn", webserver) | YoloUNO #2 (`yolo_uno`) | Người 2 |
| `kitchen_node/` | Node bếp (phần mở rộng D) | YoloUNO #3 | Người 2 |
| `common/` | `protocol.h` dùng chung, không phải project | – | Cả nhóm |

## Biên dịch và nạp

```bash
cd firmware/bridge
pio run -e yolo_uno -t upload --upload-port COMx      # wearable: -e supermini
pio device monitor -p COMx -b 115200
```

Trước lần đầu: copy `include/config.example.h` thành `include/config.h` rồi điền.

## Lưu ý

- `common/protocol.h` được đưa vào qua `build_flags = -I ../common`. Sửa file này là sửa quy ước của cả nhóm.
- Đặt repo ở **đường dẫn không dấu, không khoảng trắng**. Toolchain ESP32 trên Windows dễ lỗi với đường dẫn có tiếng Việt hoặc dấu cách.
- Board không nhận cổng hoặc khởi động lại liên tục: giữ nút BOOT trong lúc cắm cáp.
- Mọi project ghim `platform = espressif32 @ 6.5.0` (Arduino core 2.x).
- Không ghi `upload_port` / `monitor_port` vào `platformio.ini`; chỉ định cổng trong lệnh.
- Struct gói tin lấy từ `common/protocol.h`, không định nghĩa lại trong từng node.
- File `boards/yolo_uno.json` lấy từ repo [YoloUNO_PlatformIO](https://github.com/nhanksd85/YoloUNO_PlatformIO).
