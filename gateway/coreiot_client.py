"""MQTT Gateway API client cho CoreIOT (ThingsBoard).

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

from __future__ import annotations

import itertools
import json
import socket
import logging
import threading
import time
from typing import Callable

import paho.mqtt.client as mqtt

from config import (
    COREIOT_HOST,
    COREIOT_PORT,
    GATEWAY_TOKEN,
)

CONNECT_TOPIC = "v1/gateway/connect"
TELEMETRY_TOPIC = "v1/gateway/telemetry"
RPC_TOPIC = "v1/gateway/rpc"
RPC_RESPONSE_TOPIC = "v1/gateway/rpc_response"
ATTRIBUTES_TOPIC = "v1/devices/me/attributes"
# CoreIOT (ThingsBoard) bắt buộc có request id ở cuối topic; gửi lên topic sai thì server ngắt kết nối.
ATTRIBUTES_REQUEST_TOPIC = "v1/devices/me/attributes/request/{}"
ATTRIBUTES_RESPONSE_TOPIC = "v1/devices/me/attributes/response/+"
ATTRIBUTES_RESPONSE_PREFIX = "v1/devices/me/attributes/response/"
_request_ids = itertools.count(1)

logger = logging.getLogger("coreiot")

GATEWAY_DEVICE = "Gateway-Home"

DEFAULT_DEVICE_TYPES = {
    "Wearable-W01": "Wearable",
    "Room-R01": "Room",
    "Camera-C01": "Camera",
    "Kitchen-K01": "Kitchen",
}

# Khóa telemetry theo thiết bị (tham khảo spec 2.3 Telemetry keys; handlers tự chốt giá trị)
TELEMETRY_KEYS = {
    "Wearable-W01": ["activity", "fall", "fall_conf", "battery", "sos"],
    "Room-R01": ["buzzer", "ok_pressed", "temp", "hum", "motion", "door"],
    "Camera-C01": ["cam_fall", "cam_lying_sec"],
    "Kitchen-K01": ["gas_raw", "stove_temp", "valve"],
}

_RpcResult = int | float | str | bool | dict | list | None
RpcCallback = Callable[[str, str, dict], _RpcResult]
SharedAttrCallback = Callable[[dict], None]


class CoreIotClient:
    """Client MQTT Gateway API của CoreIOT."""

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        token: str | None = None,
        client_id: str | None = None,
        keepalive: int = 60,
    ) -> None:
        self.host = host or COREIOT_HOST
        self.port = port or COREIOT_PORT
        self.token = token or GATEWAY_TOKEN
        # client_id riêng cho từng máy: hai máy cùng client_id sẽ đá nhau ra liên tục.
        self.client_id = client_id or f"gateway-home-{socket.gethostname()}"
        self.keepalive = keepalive

        self._client: mqtt.Client | None = None
        self._connected = False
        self._connected_devices: set[str] = set()

        self._rpc_callback: RpcCallback | None = None
        self._shared_attr_callback: SharedAttrCallback | None = None
        self._shared_attrs: dict = {}

        self._lock = threading.RLock()

    # ---------- vòng vida MQTT ----------

    def connect(self, clean_start: bool = True) -> None:
        """Kết nối MQTT, chạy lặp nền và đăng ký RPC + shared attribute của Gateway-Home."""
        client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=self.client_id,
        )
        client.username_pw_set(self.token)
        client.reconnect_delay_set(min_delay=1, max_delay=12)
        client.on_connect = self._on_connect
        client.on_message = self._on_message
        client.on_disconnect = self._on_disconnect

        self._client = client
        self._connected = False
        # connect_async + loop_start: không chặn và không ném lỗi khi chưa có mạng;
        # paho tự thử kết nối lại (1..12 s). Gateway vẫn chạy offline (web local, còi, lưu tạm).
        client.connect_async(self.host, self.port, keepalive=self.keepalive)
        client.loop_start()

    def disconnect(self) -> None:
        """Ngắt MQTT và dừng lặp nền."""
        client = self._client
        if client is None:
            return
        try:
            client.loop_stop()
            client.disconnect()
        finally:
            self._client = None
            self._connected = False

    def is_connected(self) -> bool:
        return self._connected and self._client is not None

    @staticmethod
    def _publish(client: mqtt.Client, topic: str, payload: str) -> None:
        result = client.publish(topic, payload, qos=1)
        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            raise RuntimeError(f"MQTT publish failed for {topic} (rc={result.rc})")

    def loop_forever(self) -> None:
        """Chặn luồng gọi để chạy MQTT (dùng khi không có vòng lặp riêng)."""
        if self._client is None:
            self.connect()
        self._client.loop_forever()

    # ---------- public API ----------

    def connect_device(self, device: str, device_type: str | None = None) -> None:
        """Gửi v1/gateway/connect cho thiết bị con trước telemetry đầu tiên."""
        client = self._client
        if client is None:
            raise RuntimeError("Chưa kết nối MQTT: hãy gọi connect() trước connect_device().")

        with self._lock:
            if device in self._connected_devices:
                return
            device_type = device_type or DEFAULT_DEVICE_TYPES.get(device, "generic")
            payload = {"device": device, "type": device_type}
            self._publish(client, CONNECT_TOPIC, json.dumps(payload, ensure_ascii=False))
            self._connected_devices.add(device)

    def send_telemetry(
        self,
        device: str,
        values: dict,
        ts: int | None = None,
        device_type: str | None = None,
    ) -> None:
        """Gửi telemetry lên v1/gateway/telemetry, tự connect thiết bị nếu cần."""
        client = self._client
        if client is None or not self._connected:
            # Ném lỗi để main.py lưu tạm vào SQLite rồi gửi bù (flush_pending) khi có mạng lại.
            raise ConnectionError("CoreIOT chua ket noi")

        with self._lock:
            need_connect = device not in self._connected_devices
        if need_connect:
            self.connect_device(device, device_type)

        payload = {device: [{"ts": ts or int(time.time() * 1000), "values": dict(values)}]}
        self._publish(client, TELEMETRY_TOPIC, json.dumps(payload, ensure_ascii=False))

    def on_rpc(self, callback: RpcCallback) -> None:
        """Đăng ký callback nhận lệnh RPC: callback(device, method, params) -> kết quả."""
        self._rpc_callback = callback

    def on_shared_attributes(self, callback: SharedAttrCallback) -> None:
        """Đăng ký callback khi shared attribute của Gateway-Home thay đổi."""
        self._shared_attr_callback = callback

    def get_shared_attributes(self, keys: list[str] | None = None) -> None:
        """Yêu cầu shared attribute của Gateway-Home (mặc định alert_wait_ok_sec, escalate_sec)."""
        client = self._client
        if client is None:
            return
        keys = keys or ["alert_wait_ok_sec", "escalate_sec"]
        # CoreIOT nhận sharedKeys là CHUỖI "a,b"; gửi mảng JSON thì server báo lỗi và ngắt kết nối.
        self._publish(
            client,
            ATTRIBUTES_REQUEST_TOPIC.format(next(_request_ids)),
            json.dumps({"sharedKeys": ",".join(keys)}, ensure_ascii=False),
        )

    @property
    def shared_attributes(self) -> dict:
        """Lần cập nhật shared attribute cuối cùng của Gateway-Home."""
        with self._lock:
            return dict(self._shared_attrs)

    # ---------- nội bộ callbacks ----------

    def _on_connect(self, client, userdata, flags, reason_code, properties) -> None:
        self._connected = reason_code == 0
        if not self._connected:
            logger.error(f"Ket noi MQTT bi tu choi: {reason_code} (kiem tra GATEWAY_TOKEN)")
            return
        logger.info(f"Da ket noi {self.host}:{self.port}")
        client.subscribe(RPC_TOPIC, qos=1)
        client.subscribe(ATTRIBUTES_TOPIC, qos=1)
        client.subscribe(ATTRIBUTES_RESPONSE_TOPIC, qos=1)
        self.get_shared_attributes()
        # Mỗi lần (kết nối lại), báo lại thiết bị con để CoreIOT đánh dấu Active.
        with self._lock:
            self._connected_devices.clear()
        for device, device_type in DEFAULT_DEVICE_TYPES.items():
            try:
                self.connect_device(device, device_type)
            except Exception as e:
                logger.warning(f"Khong bao ket noi duoc {device}: {e}")

    def _on_disconnect(self, client, userdata, flags, reason_code, properties) -> None:
        if self._connected:
            logger.warning(f"Mat ket noi MQTT ({reason_code}), dang thu lai...")
        self._connected = False

    def _on_message(self, client, userdata, msg: mqtt.MQTTMessage) -> None:
        topic = msg.topic
        try:
            payload = json.loads(msg.payload.decode("utf-8")) if msg.payload else {}
        except (json.JSONDecodeError, UnicodeDecodeError):
            return

        if topic == RPC_TOPIC:
            # Chạy RPC ở luồng riêng: lệnh chờ Bridge phản hồi tới vài giây,
            # không được chặn luồng mạng của paho (ping, attribute, RPC khác).
            threading.Thread(target=self._handle_rpc, args=(payload,), name="rpc", daemon=True).start()
        elif topic == ATTRIBUTES_TOPIC or topic.startswith(ATTRIBUTES_RESPONSE_PREFIX):
            self._handle_attributes(payload)

    def _handle_rpc(self, payload: dict) -> None:
        if not isinstance(payload, dict):
            return
        callback = self._rpc_callback
        if callback is None:
            return
        data = payload.get("data", payload)
        if not isinstance(data, dict):
            return
        device = payload.get("device", data.get("device"))
        method = data.get("method", payload.get("method"))
        params = data.get("params", payload.get("params", {}))
        req_id = data.get("id", payload.get("id"))
        if device is None or method is None:
            return
        try:
            result = callback(device, method, params)
        except Exception as e:
            result = {"ok": False, "error": str(e)}
        client = self._client
        if client is None or req_id is None:
            return
        # Định dạng phản hồi RPC của Gateway API: {"device", "id", "data"}.
        response = {"device": device, "id": req_id, "data": result}
        try:
            self._publish(client, RPC_RESPONSE_TOPIC, json.dumps(response, ensure_ascii=False))
        except Exception as e:
            logger.error(f"Khong gui duoc phan hoi RPC {req_id}: {e}")

    def _handle_attributes(self, payload: dict) -> None:
        callback = self._shared_attr_callback
        if not isinstance(payload, dict):
            return
        attrs = payload.get("shared", payload)
        if not isinstance(attrs, dict):
            return
        with self._lock:
            self._shared_attrs.update(attrs)
        if callback is not None:
            callback(attrs)


# ---------- instance mặc định + hàm tiện ích (theo gateway/README.md) ----------

_client: CoreIotClient | None = None


def _get_client() -> CoreIotClient:
    global _client
    if _client is None:
        _client = CoreIotClient()
    return _client


def connect() -> None:
    _get_client().connect()


def disconnect() -> None:
    _get_client().disconnect()


def is_connected() -> bool:
    return _get_client().is_connected()


def loop_forever() -> None:
    _get_client().loop_forever()


def connect_device(device: str, device_type: str | None = None) -> None:
    _get_client().connect_device(device, device_type)


def send_telemetry(
    device: str,
    values: dict,
    ts: int | None = None,
    device_type: str | None = None,
) -> None:
    _get_client().send_telemetry(device, values, ts, device_type)


def on_rpc(callback: RpcCallback) -> None:
    _get_client().on_rpc(callback)


def on_shared_attributes(callback: SharedAttrCallback) -> None:
    _get_client().on_shared_attributes(callback)


def get_shared_attributes(keys: list[str] | None = None) -> None:
    _get_client().get_shared_attributes(keys)
