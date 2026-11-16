"""Kết nối CoreIOT bằng ThingsBoard Gateway MQTT API.

Người 3 (CV25, F19/T15).
- paho-mqtt 2.x: mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, ...)
- v1/gateway/connect   : gửi trước telemetry đầu tiên của mỗi thiết bị con
- v1/gateway/telemetry : {"<Thiết bị>": [{"ts": <ms>, "values": {...}}]}
- v1/gateway/rpc       : nhận lệnh cho thiết bị con, trả kết quả
- v1/devices/me/attributes : shared attribute của Gateway-Home (alert_wait_ok_sec, escalate_sec)

Hàm dự kiến:
    connect_device(device: str, device_type: str) -> None
    send_telemetry(device: str, values: dict, ts: int | None = None) -> None
    on_rpc(callback)                # callback(device: str, method: str, params) -> result
    on_shared_attributes(callback)  # callback(attrs: dict)
"""
