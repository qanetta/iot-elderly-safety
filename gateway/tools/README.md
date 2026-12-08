# tools/ – script phụ chạy riêng

Không import vào luồng chạy thật trong `main.py`.

| File | Việc | Chạy |
| --- | --- | --- |
| `fake_telemetry.py` | Gửi telemetry giả cho `Wearable-W01` (CV12) | `python tools/fake_telemetry.py` |
| `fake_serial.py` | Giả lập Bridge gửi JSON qua serial (test `serial_bridge`) | `python tools/fake_serial.py` |
| `test_rpc.py` | Gửi RPC test đến CoreIOT (test luồng RPC) | `python tools/test_rpc.py` |
| `test_imports.py` | Kiểm tra import tất cả module gateway | `python tools/test_imports.py` |