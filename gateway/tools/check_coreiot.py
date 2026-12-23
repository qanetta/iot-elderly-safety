"""Kiểm tra kết nối CoreIOT từng bước để tìm bước nào làm server ngắt kết nối.

Đọc host, cổng, token từ gateway/.env (không in token). Chạy trong thư mục gateway:
    python tools/check_coreiot.py

Mỗi bước chờ 6 s; nếu bị ngắt ngay sau một bước thì bước đó là nguyên nhân.
"""
import json
import socket
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import paho.mqtt.client as mqtt  # noqa: E402

import config  # noqa: E402

state = {"connected": False, "drops": 0, "rc": None}


def on_connect(c, u, flags, rc, props):
    state["connected"] = rc == 0
    state["rc"] = str(rc)
    print(f"  -> CONNECT rc={rc}")


def on_disconnect(c, u, flags, rc, props):
    state["connected"] = False
    state["drops"] += 1
    print(f"  -> BI NGAT KET NOI rc={rc}")


def on_message(c, u, msg):
    print(f"  <- {msg.topic}: {msg.payload.decode(errors='ignore')[:200]}")


def wait(sec, label):
    before = state["drops"]
    time.sleep(sec)
    ok = state["drops"] == before and state["connected"]
    print(f"[{'OK ' if ok else 'LOI'}] {label}")
    return ok


def main():
    token = config.GATEWAY_TOKEN.strip()
    bad = token != config.GATEWAY_TOKEN or '"' in token or "'" in token
    print(f"Host {config.COREIOT_HOST}:{config.COREIOT_PORT}, token dai {len(token)} ky tu"
          + (" (CO DAU CACH hoac NGOAC KEP, xoa di!)" if bad else ""))
    if not token:
        sys.exit("Chua co GATEWAY_TOKEN trong .env")

    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"check-{socket.gethostname()}")
    c.username_pw_set(token)
    c.on_connect, c.on_disconnect, c.on_message = on_connect, on_disconnect, on_message
    c.reconnect_delay_set(1, 2)
    c.connect(config.COREIOT_HOST, config.COREIOT_PORT, keepalive=60)
    c.loop_start()

    if not wait(6, "1. Ket noi, khong gui gi"):
        print("=> Server ngat ngay ca khi chua gui gi: token sai, hoac thiet bi bi chan, hoac co may khac dang dung token nay.")
        return
    c.subscribe("v1/gateway/rpc", qos=1)
    c.subscribe("v1/devices/me/attributes", qos=1)
    c.subscribe("v1/devices/me/attributes/response/+", qos=1)
    if not wait(6, "2. Subscribe RPC + attribute"):
        return
    c.publish("v1/devices/me/attributes/request/1", json.dumps({"sharedKeys": "alert_wait_ok_sec,escalate_sec"}), qos=1)
    if not wait(6, "3. Hoi shared attribute cua Gateway-Home"):
        return
    c.publish("v1/gateway/connect", json.dumps({"device": "Room-R01", "type": "Room"}), qos=1)
    if not wait(6, "4. v1/gateway/connect cho Room-R01"):
        print("=> Bi ngat khi dung Gateway API: thiet bi cua token nay CHUA bat 'Is gateway' tren CoreIOT,"
              " hoac token khong phai cua Gateway-Home.")
        return
    c.publish("v1/gateway/telemetry", json.dumps({"Room-R01": [{"ts": int(time.time() * 1000), "values": {"buzzer": 0}}]}), qos=1)
    if not wait(6, "5. Gui telemetry thu cho Room-R01"):
        return
    print("=> Tat ca cac buoc deu giu duoc ket noi.")
    c.loop_stop()
    c.disconnect()


if __name__ == "__main__":
    main()
