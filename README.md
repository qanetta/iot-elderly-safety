# Hệ thống giám sát an toàn tại nhà cho người cao tuổi sống một mình

Bài tập lớn môn Internet of Things (IoT), HK261 – Trường ĐH Bách Khoa, ĐHQG-HCM.
Nền tảng: server **CoreIOT** và mạch **YoloUNO (ESP32-S3)**.

Hệ thống phát hiện người cao tuổi bị ngã bằng thiết bị đeo chạy TinyML, xác nhận bằng camera,
hỏi thăm bằng loa, và cảnh báo nhiều tầng tới điện thoại người thân qua CoreIOT.

## Kiến trúc

```
Thiết bị đeo (Yolo Node, TinyML) --BLE--┐
                                        ├--> Bridge (YoloUNO) --USB serial--> Gateway (laptop, Python) --MQTT--> CoreIOT --> Điện thoại
Node phòng (YoloUNO, cảm biến) --ESP-NOW┘                                      ├ YOLO-pose (webcam)
                                                                               ├ Web giám sát local
                                                                               └ Loa hỏi thăm
```

## Cấu trúc thư mục

```
iot-elderly-safety/
├── firmware/
│   ├── common/          # protocol.h: quy ước gói tin dùng chung
│   ├── wearable/        # Thiết bị đeo – Người 1
│   ├── bridge/          # Bridge BLE + ESP-NOW -> USB serial – Người 2
│   ├── room_node/       # Node phòng – Người 2
│   └── kitchen_node/    # Node bếp (phần mở rộng D)
├── gateway/             # IoT Gateway Python – Người 3
├── ai/                  # Dữ liệu, script, model TinyML – Người 1
├── coreiot/             # Export dashboard, RuleChain, device profile – Người 3
├── docs/
│   ├── evidence/        # Minh chứng theo từng mã T/N
│   └── images/          # Sơ đồ, hình cho báo cáo
└── README.md
```

## Bắt đầu nhanh

1. Cài VS Code, extension **PlatformIO IDE**, Git, Python 3.11 (xem `.vscode/extensions.json`).
2. Clone repo vào một **đường dẫn không dấu, không khoảng trắng**, ví dụ `D:\IoT\iot-elderly-safety`.
3. Mở file `iot-elderly-safety.code-workspace` bằng VS Code.
4. Firmware: trong mỗi thư mục `firmware/<tên>/include/`, copy `config.example.h` thành `config.h` rồi điền.
   Nạp: `cd firmware/bridge` rồi `pio run -e yolo_uno -t upload`.
5. Gateway: xem `gateway/README.md`.

`config.h` và `.env` chứa mật khẩu, token: **không bao giờ commit** (đã có trong `.gitignore`).

## Quy trình làm việc

Xem [CONTRIBUTING.md](CONTRIBUTING.md).

## Thành viên

| Vai | Họ tên | MSSV | GitHub |
| --- | --- | --- | --- |
| Người 1 – Thiết bị đeo & AI nhúng | | | |
| Người 2 – Mạng node & firmware | | | |
| Người 3 – Gateway & CoreIOT | | | |

Giảng viên hướng dẫn: TS. Lê Trọng Nhân.

## Ghi nhận

- Định nghĩa board `yolo_uno` lấy từ repo [YoloUNO_PlatformIO](https://github.com/nhanksd85/YoloUNO_PlatformIO).
- Phạm vi sử dụng công cụ AI được khai báo trong Phụ lục của báo cáo.
