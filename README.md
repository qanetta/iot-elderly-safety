# Hệ thống giám sát an toàn tại nhà cho người cao tuổi sống một mình

Bài tập lớn môn Internet of Things (IoT), HK261 – Trường ĐH Bách Khoa, ĐHQG-HCM.
Nền tảng: server **CoreIOT** (ThingsBoard) và mạch **YoloUNO (ESP32-S3)**.

Thiết bị đeo chạy TinyML phát hiện ngã, camera YOLO-pose trên Gateway xác nhận, loa hỏi thăm,
trạm báo động kêu tại chỗ và cảnh báo nhiều tầng tới điện thoại người thân qua CoreIOT.

## Kiến trúc

```
Thiết bị đeo W01 (ESP32-C3 SuperMini + MPU6050, TinyML) --BLE------┐
                                                                    ├--> Bridge B01 (YoloUNO #1) --USB serial--> Gateway (laptop, Python) --MQTT Gateway API--> CoreIOT --> Điện thoại
Trạm báo động R01 (YoloUNO #2: còi, LED, nút "Tôi ổn") --ESP-NOW---┘                                             ├ YOLO-pose (webcam, C01)
        └ webserver trong mạng LAN                                                                               ├ Web app: Giám sát / Sự kiện
                                                                                                                 └ Loa hỏi thăm
```

Tên thiết bị trên CoreIOT: `Gateway-Home` (thiết bị kiểu Gateway), `Wearable-W01`, `Room-R01`, `Camera-C01`
(`Kitchen-K01` nếu làm phần mở rộng D). Bridge không lên CoreIOT.

## Cấu trúc thư mục

```
iot-elderly-safety/
├── firmware/
│   ├── common/          # protocol.h: quy ước gói tin dùng chung
│   ├── wearable/        # Thiết bị đeo (ESP32-C3 SuperMini) – Người 1
│   ├── bridge/          # Bridge BLE + ESP-NOW -> USB serial – Người 2
│   ├── room_node/       # Trạm báo động (giữ tên thư mục cũ) – Người 2
│   └── kitchen_node/    # Node bếp (phần mở rộng D)
├── gateway/             # IoT Gateway Python, web app – Người 3 (trang Sự kiện: gateway/web/events/)
├── ai/                  # Dữ liệu, script, model TinyML – Người 1
├── coreiot/             # Export dashboard, RuleChain, device profile – Người 3
├── docs/
│   ├── evidence/        # Minh chứng theo từng mã T/N
│   └── images/          # Sơ đồ, hình cho báo cáo
└── README.md
```

## Bắt đầu nhanh

1. Cài VS Code, extension **PlatformIO IDE**, Git, Python 3.11 (xem `.vscode/extensions.json`).
2. Clone repo vào một **đường dẫn không dấu, không khoảng trắng**, ví dụ `D:\iot-elderly-safety`.
3. Mở file `iot-elderly-safety.code-workspace` bằng VS Code.
4. Firmware (`espressif32 @ 6.5.0`, Arduino): trong mỗi thư mục `firmware/<tên>/include/`, copy `config.example.h`
   thành `config.h` rồi điền. Xem `firmware/README.md`.
5. Gateway: xem `gateway/README.md`.

`config.h` và `.env` chứa mật khẩu, token: **không bao giờ commit** (đã có trong `.gitignore`).

## Quy trình làm việc

Xem [CONTRIBUTING.md](CONTRIBUTING.md): nhánh `<khối>/<việc>`, PR vào `main`, merge commit, tag sau mỗi lần tích hợp.

## Thành viên

| Vai | Họ tên | MSSV | GitHub | Mã điểm |
| --- | --- | --- | --- | --- |
| Người 1 – Thiết bị đeo & AI nhúng | Nguyễn Trung Nguyên | | [@trnguyen1402-cse](https://github.com/trnguyen1402-cse) | T03, T04, T05, T09 |
| Người 2 – Bridge, trạm báo động (trưởng nhóm) | Trần Minh Quang | | [@qanetta](https://github.com/qanetta) | T06, T07, T10, N06, N02 |
| Người 3 – Gateway & CoreIOT | Nguyễn Hứa Minh Phát | | [@gsgsgsfgfssfg](https://github.com/gsgsgsfgfssfg) | T08, T11, T12, T13, T15 |

Nâng cao chính: N06 (trang Sự kiện), người phụ trách chốt sau.
Giảng viên hướng dẫn: TS. Lê Trọng Nhân.

## Ghi nhận

- Định nghĩa board `yolo_uno` lấy từ repo [YoloUNO_PlatformIO](https://github.com/nhanksd85/YoloUNO_PlatformIO).
- Phạm vi sử dụng công cụ AI được khai báo trong Phụ lục của báo cáo.
