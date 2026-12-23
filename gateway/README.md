# IoT Gateway – Người 3

Chương trình Python chạy trên laptop: nhận dữ liệu từ Bridge qua USB serial, chạy YOLO-pose trên webcam,
phát loa hỏi thăm, web giám sát local, và đồng bộ với CoreIOT bằng Gateway MQTT API.
Mã điểm: **T08, T09, T10** (cùng T11–T13 trên CoreIOT) và **N02**.

## Cài đặt

```bash
cd gateway
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # rồi điền SERIAL_PORT, GATEWAY_TOKEN
```

## Chạy

```bash
python main.py
```

Đóng serial monitor của PlatformIO trước khi chạy, vì mỗi cổng serial chỉ một chương trình mở được.

## Tên thiết bị trên CoreIOT

`Gateway-Home` (thiết bị kiểu Gateway), `Wearable-W01`, `Room-R01`, `Camera-C01`, `Kitchen-K01` (D).

## Cấu trúc

```
gateway/
├── main.py              # điểm chạy Gateway THẬT: đọc cấu hình, khởi động các phần, vòng lặp chính
├── config.py            # đọc .env thành hằng số
├── serial_bridge.py     # đọc dòng JSON từ Bridge (bỏ dòng '#'), ghi lệnh JSON xuống Bridge
├── coreiot_client.py    # MQTT Gateway API: connect, telemetry, rpc, shared attribute
├── handlers/            # mỗi loại thiết bị một file: gói từ Bridge -> telemetry CoreIOT
│   ├── wearable.py
│   ├── room.py
│   ├── camera.py
│   └── kitchen.py
├── vision/              # YOLO-pose + luật ngã
├── alert/               # máy trạng thái cảnh báo (chờ 30 s, mức 1, mức 2), speaker.py (loa)
├── web/                 # Flask: trang Giám sát (T10), templates/, static/; web/events/ là trang Sự kiện (N06)
├── storage.py           # SQLite: lưu tạm khi mất mạng, nhật ký sự kiện
├── assets/audio/        # file âm thanh nhỏ cho loa hỏi thăm
├── tools/               # script phụ chạy riêng: fake_telemetry.py (CV12), gửi RPC thử...
├── experiments/         # thử nghiệm độc lập, mỗi thử nghiệm một thư mục có README (yolo_pose_test/ – CV13)
├── .env.example
└── requirements.txt
```

- `main.py` chỉ chứa luồng chạy thật. Code giả lập để ở `tools/`, thử nghiệm để ở `experiments/`.
- Mọi telemetry đi qua `coreiot_client.py`, đúng định dạng `{"<Thiết bị>": [{"ts": <ms>, "values": {...}}]}`;
  trước telemetry đầu tiên của một thiết bị phải gửi `v1/gateway/connect`.
- Web app không tải tài nguyên từ CDN. Snapshot, clip, log, file `.db` nằm trong thư mục đã ignore.

## Hàm giao tiếp giữa các phần

Dự kiến, Người 3 chốt và cập nhật bảng này trước khi người khác (ví dụ người làm N06) gọi.

| Module | Hàm | Ý nghĩa |
| --- | --- | --- |
| `serial_bridge` | `read_packets() -> Iterator[dict]` | Từng gói JSON từ Bridge (đã bỏ dòng `#`) |
| `serial_bridge` | `send_command(to, method, params)` | Ghi `{"to":..,"method":..,"params":..}` xuống Bridge |
| `coreiot_client` | `connect_device(device, device_type)` | `v1/gateway/connect` |
| `coreiot_client` | `send_telemetry(device, values, ts=None)` | `v1/gateway/telemetry`, tự gắn `ts` nếu thiếu |
| `coreiot_client` | `on_rpc(callback)` | `callback(device, method, params) -> result` |
| `coreiot_client` | `on_shared_attributes(callback)` | `callback(attrs)` khi `alert_wait_ok_sec`, `escalate_sec` đổi |
| `web` | `update_device_state(device, {"ts": ms, "values": {...}})` | Trạng thái mới nhất cho trang Giám sát (T10) |
| `web` | `update_camera_frame(result, frame)` | Callback của `vision_processor`: làm mờ mặt, nén JPEG cho `/video` |
| `web` | `run_web()` | Chạy Flask ở `WEB_PORT`; trang `/`, API `/api/state`, `/api/command`, `/api/ack`, luồng `/video` |
| `alert` | `alert_manager.active_alerts() -> list[dict]` | Cảnh báo đang mở (thiết bị, mức, số giây) cho trang Giám sát |

## Trang Giám sát (T10)

Mở `http://localhost:5000` (hoặc `http://<IP laptop>:5000` từ điện thoại cùng Wi-Fi) khi `main.py` đang chạy.
Trang tự cập nhật mỗi 2 s: banner trạng thái (bình thường / ngã / mức 1 / mức 2 / SOS / mất kết nối),
thiết bị (kết nối khi có gói trong 30 s gần nhất), camera đã làm mờ mặt, 15 sự kiện gần nhất,
nút Bật/Tắt còi trạm và nút "Đã kiểm tra, ông/bà ổn" (đóng cảnh báo, tắt còi).

Chạy thử không cần Bridge, CoreIOT: `python tools/web_demo.py` (giả lập ngã sau 15 s; thêm `--camera` để bật webcam).

## Cảnh báo và khi mất mạng

- **Ngã hoặc SOS** từ thiết bị đeo: Gateway mở cảnh báo (`alert_manager`) và gửi `setBuzzer true` xuống trạm `Room-R01` ngay, không chờ CoreIOT.
  RuleChain trên CoreIOT lo phần alarm, nâng mức 30 s / 2 phút và thông báo người thân; RuleChain không gửi lệnh còi.
- **"Tôi ổn"** trên trạm (`ok_pressed`) hoặc nút "Đã kiểm tra" trên trang Giám sát: đóng cảnh báo. Trạm tự tắt còi khi bấm nút; trang Giám sát gửi thêm `setBuzzer false`.
- **Mất Internet / CoreIOT**: `main.py` vẫn chạy, trang Giám sát, còi và cảnh báo tại nhà vẫn hoạt động; telemetry lưu vào SQLite
  và được gửi bù kèm đúng `ts` khi kết nối lại (kiểm tra mỗi 60 s). MQTT tự kết nối lại và báo lại các thiết bị con.
- **Nâng mức trên CoreIOT**: Gateway tự đếm `alert_wait_ok_sec` (mức 1) và `escalate_sec` (mức 2), gửi telemetry `alert_stage` 1, 2 của `Wearable-W01`;
  khi cảnh báo được đóng (nút "Tôi ổn" hoặc trang Giám sát) gửi `alert_stage` 0. Nút `AlertStageSwitch` trong `wearable-rule-chain`
  đổi alarm `FallAlert` sang MAJOR, CRITICAL hoặc xóa alarm; luật thông báo "Cảnh báo té ngã → điện thoại" gửi mỗi lần alarm tạo hoặc đổi mức.
- **Camera**: kết quả YOLO-pose gửi `cam_fall`, `cam_lying_sec` của `Camera-C01` khi đổi trạng thái và mỗi 10 s.
- **RPC từ dashboard** chạy ở luồng riêng, phản hồi `{"device", "id", "data": {"ok": ..}}` theo Gateway API.
