"""Gửi RPC test đến CoreIOT để kiểm tra luồng RPC (Gateway -> Bridge).
Chạy: python tools/test_rpc.py
"""
import sys
import time
import json
import paho.mqtt.client as mqtt
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import config


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print("Connected to CoreIOT")
    else:
        print(f"Connection failed: {reason_code}")


def on_publish(client, userdata, mid, reason_code, properties):
    print(f"Published: mid={mid}, reason={reason_code}")


def main() -> None:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "test-rpc-sender")
    client.username_pw_set(config.GATEWAY_TOKEN)
    client.on_connect = on_connect
    client.on_publish = on_publish

    try:
        client.connect(config.COREIOT_HOST, config.COREIOT_PORT, 60)
    except Exception as e:
        print(f"Connection error: {e}")
        sys.exit(1)

    client.loop_start()
    time.sleep(1)

    # Test RPC to Room-R01
    rpc_payload = {
        "device": "Room-R01",
        "data": {
            "id": 1,
            "method": "setBuzzer",
            "params": True,
        },
    }
    topic = "v1/gateway/rpc"
    result = client.publish(topic, json.dumps(rpc_payload), qos=1)
    result.wait_for_publish()
    print(f"Sent RPC: {rpc_payload}")

    time.sleep(1)

    # Test RPC to Wearable-W01
    rpc_payload2 = {
        "device": "Wearable-W01",
        "data": {
            "id": 2,
            "method": "setSOS",
            "params": False,
        },
    }
    result2 = client.publish(topic, json.dumps(rpc_payload2), qos=1)
    result2.wait_for_publish()
    print(f"Sent RPC: {rpc_payload2}")

    time.sleep(1)
    client.loop_stop()
    client.disconnect()
    print("Done")


if __name__ == "__main__":
    main()