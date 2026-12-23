# Hệ thống giám sát an toàn tại nhà cho người cao tuổi sống một mình

Bài tập lớn môn Phát triển ứng dụng Internet of Things (IoT), HK261 – Trường ĐH Bách Khoa, ĐHQG-HCM.  
Nền tảng: server **CoreIOT** (ThingsBoard), mạch **YoloUNO (ESP32-S3)** và **ESP32-C3 SuperMini**.

Thiết bị đeo chạy **TinyML** phát hiện té ngã 4 lớp; dữ liệu truyền qua **BLE** tới Bridge kết hợp **ESP-NOW** với trạm báo động tại chỗ; **Gateway Python** chạy **YOLO-pose**, cung cấp trang web **Giám sát**, lưu tạm **SQLite** gửi bù khi mất mạng và đồng bộ lên **CoreIOT** để cảnh báo nhiều tầng tới điện thoại người thân.

> **Video demo toàn hệ thống:** [Xem trên Google Drive](https://drive.google.com/file/d/1xpOAhMNUAypRvQte5TfNJyuadSy46dZO/view?usp=drive_link)  
> Danh sách đầy đủ video minh chứng khác: [docs/evidence/links.md](docs/evidence/links.md)

## Kiến trúc hệ thống

```text
Thiết bị đeo W01 (ESP32-C3 SuperMini + MPU6050, TinyML, SOS) ──BLE──┐
                                                                    ├──> Bridge B01 (YoloUNO #1) ──USB serial──> Gateway (laptop, Python) ──MQTT Gateway API──> CoreIOT ──> Điện thoại
Trạm báo động R01 (YoloUNO #2: còi, LED, nút "Tôi ổn") ────ESP-NOW──┘                                             ├ YOLO-pose (webcam, Camera-C01)
        └ Webserver cục bộ trong mạng LAN (hoạt động offline)                                                     ├ Web Giám sát (http://localhost:5000)
                                                                                                                  └ SQLite (lưu tạm & gửi bù khi mất mạng)
```

Tên thiết bị trên CoreIOT: `Gateway-Home` (thiết bị kiểu Gateway), `Wearable-W01`, `Room-R01`, `Camera-C01` (`Kitchen-K01` nếu mở rộng node bếp). Bridge `B01` chỉ làm trung gian nên không tạo entity trên CoreIOT.

## Kết quả nổi bật (đã đo kiểm thực tế)

| Hạng mục | Kết quả | Minh chứng |
| --- | --- | --- |
| **TinyML phân loại 4 lớp (`walk`, `sit`, `lie`, `fall`)** | Validation **`98.3%`**, Model Testing (`int8`) **`100.00%`** | `docs/evidence/T05/` |
| **Tốc độ suy luận trên ESP32-C3** | **`~20.95 ms/lần`** (mục tiêu `< 50 ms`), RAM `8.5%`, Flash `47.5%` | `docs/evidence/T04/` |
| **Thử nghiệm phát hiện ngã thực tế (40 lần)** | Phát hiện **`20/20` (`100%`)**, báo nhầm **`1/20` (`5%`)**, F1 `97.56%` | `docs/evidence/T04/20261221_test_40_lan_thuc_te.log` |
| **Độ tin cậy BLE (`W01` → `Bridge`, 1 m)** | **`500/500`** gói duy nhất, mất gói **`0.0%`** (`0` lần ngắt kết nối) | `docs/evidence/T03/20261222_ble_loss_tom_tat.csv` |
| **Benchmark YOLO-pose (`yolov8n-pose.pt`, `imgsz=640`)** | CPU: **`27.81 FPS`** (`35.95 ms`) vs GPU `NVIDIA T600`: **`119.44 FPS`** (`8.37 ms`) | `docs/evidence/N04/benchmark_results.csv` |
| **Hoạt động khi mất Internet & gửi bù** | Web trạm tắt còi offline; Gateway lưu tạm SQLite và gửi bù đủ **`38`** bản ghi | `docs/evidence/T07/`, `docs/evidence/T08/` |
| **Cảnh báo nhiều tầng & Notification** | `FallAlert`: `Warning → Major (30 s) → Critical (2 phút)`, `BatteryAlert`, `InactivityAlarm` | `docs/evidence/T12/`, `docs/evidence/T13/` |

## Cấu trúc thư mục

```text
iot-elderly-safety/
├── firmware/
│   ├── common/          # protocol.h: quy ước gói tin dùng chung (BLE & ESP-NOW)
│   ├── wearable/        # Thiết bị đeo W01 (ESP32-C3 SuperMini + TinyML) – Người 1
│   ├── bridge/          # Bridge B01 (BLE + ESP-NOW <-> USB serial) – Người 2
│   ├── room_node/       # Trạm báo động R01 (còi, LED, nút "Tôi ổn", web LAN) – Người 2
│   └── kitchen_node/    # Khung mở rộng node bếp (chưa triển khai)
├── gateway/             # IoT Gateway Python, YOLO-pose, web Giám sát – Người 3 & Người 1/2
│   ├── vision/          # YOLO-pose, luật ngã, benchmark CPU/GPU – Người 1
│   ├── web/             # Trang Giám sát (T10); web/events/ là khung mở rộng (N06)
│   ├── alert/           # Máy trạng thái cảnh báo; speaker.py là khung mở rộng (N02)
│   ├── handlers/        # Chuyển đổi gói tin -> telemetry CoreIOT
│   └── tools/           # Script giả lập, kiểm tra kết nối CoreIOT
├── ai/                  # Script thu dữ liệu IMU (Serial/UDP/SoftAP), chuẩn bị SisFall – Người 1
├── coreiot/             # Export Dashboard, Device Profiles, RuleChains – Người 3
├── docs/
│   ├── evidence/        # Đầy đủ minh chứng T03–T15, N04 và links.md
│   └── images/          # Sơ đồ, hình cho báo cáo
└── README.md
```

## Bắt đầu nhanh

### Yêu cầu môi trường
- VS Code + extension **PlatformIO IDE**, Git, **Python 3.11**.
- Clone repo vào đường dẫn **không dấu, không khoảng trắng** (ví dụ `D:\iot-elderly-safety`).
- `config.h` và `.env` chứa mật khẩu, token: **không bao giờ commit** (đã có trong `.gitignore`).

### 1. Firmware (`espressif32 @ 6.5.0`, Arduino)
- **Thiết bị đeo (`firmware/wearable`):** *tắt công tắc pin trước khi cắm USB nạp code.*
  ```powershell
  cd firmware\wearable
  Copy-Item include\config.example.h include\config.h
  pio run -e esp32c3 -t upload
  ```
- **Bridge (`firmware/bridge`):**
  ```powershell
  cd firmware\bridge
  Copy-Item include\config.example.h include\config.h   # điền WIFI_CHANNEL khớp trạm
  pio run -e yolo_uno -t upload --upload-port COMx
  ```
- **Trạm báo động (`firmware/room_node`):**
  ```powershell
  cd firmware\room_node
  Copy-Item include\config.example.h include\config.h   # điền Wi-Fi, BRIDGE_MAC; QUIET_MODE 0 khi demo
  pio run -e yolo_uno -t upload --upload-port COMx
  ```

### 2. Gateway Python (`gateway/`)
> Đóng `pio device monitor` trước khi chạy Gateway để không bị chiếm cổng `COM`.

```powershell
cd gateway
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
Copy-Item .env.example .env   # điền SERIAL_PORT, GATEWAY_TOKEN, CAMERA_INDEX
python main.py
```
Mở trang Giám sát tại **`http://localhost:5000`**.

*(Nếu chạy YOLO-pose trên máy khác có GPU NVIDIA, cài lại PyTorch bản CUDA trong `.venv` bằng `--index-url https://download.pytorch.org/whl/cu121`; file `yolov8n-pose.pt` tự tải ở lần chạy đầu.)*

## Minh chứng

Toàn bộ ảnh, log, CSV đã được lưu theo từng mã điểm tại [docs/evidence/](docs/evidence/) (xem yêu cầu từng mã trong [docs/README.md](docs/README.md)), và các video nặng trên Google Drive được liệt kê tại [docs/evidence/links.md](docs/evidence/links.md).

## Thành viên

| Vai | Họ tên | MSSV | GitHub | Mã điểm |
| --- | --- | --- | --- | --- |
| Người 1 – Thiết bị đeo & AI nhúng | Nguyễn Trung Nguyên | `2412363` | [@trnguyen1402-cse](https://github.com/trnguyen1402-cse) | `T03, T04, T05, T09, N04` |
| Người 2 – Bridge, trạm báo động (trưởng nhóm) | Trần Minh Quang | `2412855` | [@qanetta](https://github.com/qanetta) | `T06, T07, T10` |
| Người 3 – Gateway & CoreIOT | Nguyễn Hứa Minh Phát | `2412587` | [@gsgsgsfgfssfg](https://github.com/gsgsgsfgfssfg) | `T08, T11, T12, T13, T15` |

- **Hạng mục nâng cao đã thực hiện:** `N04` (so sánh tốc độ YOLO-pose chạy CPU vs GPU).
- **Giảng viên hướng dẫn:** TS. Lê Trọng Nhân.

## Quy trình làm việc & Ghi nhận

- Quy trình nhánh/PR: xem [CONTRIBUTING.md](CONTRIBUTING.md) (`<khối>/<việc>`, PR vào `main`, tag `v1.0` khi chốt bản nộp).
- Định nghĩa board `yolo_uno` lấy từ repo [YoloUNO_PlatformIO](https://github.com/nhanksd85/YoloUNO_PlatformIO).
- Phạm vi sử dụng công cụ AI được khai báo trong Phụ lục của báo cáo.
