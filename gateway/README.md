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
