# Gateway tools

Các script trong thư mục này chạy độc lập, không được import vào luồng thật trong `main.py`.

## Giả lập packet serial để test gateway

`fake_serial.py` phát JSON packet giả theo định dạng Bridge. Để chạy đồng thời simulator và gateway trên Windows, cần tạo một **cặp cổng COM ảo** bằng com0com hoặc công cụ tương đương. Hai đầu của cặp phải có tên khác nhau; không dùng chung một cổng COM vật lý cho cả hai chương trình.

Ví dụ cặp COM ảo là `COM10` và `COM11`:

1. Đặt `SERIAL_PORT=COM10` trong `gateway/.env`, rồi khởi động lại gateway bằng `python main.py` từ thư mục `gateway`.
2. Mở terminal thứ hai tại `gateway` và chạy simulator ghi vào đầu còn lại:

```powershell
python tools/fake_serial.py --port COM11 --type room --interval 2
```

Gateway sẽ đọc packet `room` từ `COM10`, chuyển qua handler và gửi telemetry cho `Room-R01`. Dừng simulator bằng `Ctrl+C`.

Để test wearable, dùng:

```powershell
python tools/fake_serial.py --port COM11 --type wearable --interval 2
```

Các tùy chọn khác:

```text
--port COM11       Cổng ở đầu simulator (mặc định COM99)
--baud 115200      Baud rate
--type room        Loại packet: room hoặc wearable
--interval 2       Khoảng cách giữa các packet, tính bằng giây
--count 10         Gửi đúng 10 packet rồi thoát; mặc định gửi đến Ctrl+C
```

Đảm bảo `GATEWAY_TOKEN` và cấu hình CoreIOT trong `.env` hợp lệ để telemetry đi tiếp lên server. Có thể kiểm tra kết quả ở dashboard CoreIOT hoặc trang local `http://127.0.0.1:5000`. Không mở Serial Monitor trên cổng gateway đang dùng.

## Các script khác

| File | Việc | Chạy từ thư mục `gateway` |
| --- | --- | --- |
| `fake_telemetry.py` | Gửi telemetry giả trực tiếp qua MQTT cho `Wearable-W01`; không test serial hoặc handler gateway | `python tools/fake_telemetry.py` |
| `test_rpc.py` | Gửi RPC test đến CoreIOT | `python tools/test_rpc.py` |
| `test_imports.py` | Kiểm tra import các package gateway | `python tools/test_imports.py` |