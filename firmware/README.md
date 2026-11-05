# Firmware

Mỗi thư mục con là **một project PlatformIO riêng** (có `platformio.ini` riêng).

| Thư mục | Thiết bị | Board / env | Người phụ trách |
| --- | --- | --- | --- |
| `wearable/` | Thiết bị đeo | Yolo Node ESP32-C3 (`yolo_node`), dự phòng YoloUNO (`yolo_uno`) | Người 1 |
| `bridge/` | Bridge BLE + ESP-NOW -> USB serial | YoloUNO (`yolo_uno`) | Người 2 |
| `room_node/` | Node phòng | YoloUNO (`yolo_uno`) | Người 2 |
| `kitchen_node/` | Node bếp (phần D) | YoloUNO | Người 2 |
| `common/` | `protocol.h` dùng chung, không phải project | – | Cả nhóm |

## Biên dịch và nạp

```bash
cd firmware/bridge
pio run -e yolo_uno -t upload
pio device monitor -b 115200
```

Trước lần đầu: copy `include/config.example.h` thành `include/config.h` rồi điền.

## Lưu ý

- `common/protocol.h` được đưa vào qua `build_flags = -I ../common`. Sửa file này là sửa quy ước của cả nhóm.
- Đặt repo ở **đường dẫn không dấu, không khoảng trắng**. Toolchain ESP32 trên Windows dễ lỗi với đường dẫn có tiếng Việt hoặc dấu cách.
- Board không nhận cổng hoặc khởi động lại liên tục: giữ nút BOOT trong lúc cắm cáp.
- Ghim cùng một phiên bản `platform = espressif32 @ x.y.z` cho mọi project khi nhóm đã chọn xong.
- File `boards/yolo_uno.json` lấy từ repo [YoloUNO_PlatformIO](https://github.com/nhanksd85/YoloUNO_PlatformIO).
