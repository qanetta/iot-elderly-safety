"""IoT Gateway: Bridge (USB serial) <-> CoreIOT (MQTT Gateway API).

Chạy:  python main.py
Cấu hình trong file .env (copy từ .env.example), đọc qua config.py.

main.py chỉ chứa luồng chạy THẬT. Code giả lập để ở tools/, thử nghiệm để ở experiments/.
"""
import sys
import threading
import time
import logging
from typing import Dict, Any

import config
from serial_bridge import read_packets, send_command as serial_send_command, complete_cmd_result
from coreiot_client import (
    connect,
    connect_device,
    send_telemetry,
    on_rpc,
    on_shared_attributes,
)
from handlers.room import handle_room_packet
from handlers.wearable import handle_wearable_packet
from handlers.camera import handle_camera_packet
from handlers.kitchen import handle_kitchen_packet
from storage import init_db, save_telemetry, save_event, flush_pending
from alert import alert_manager
from vision import vision_processor
from web import run_web, update_device_state, update_camera_frame

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("gateway")

DEVICE_TYPES = {
    "room": "Room",
    "wearable": "Wearable",
    "camera": "Camera",
    "kitchen": "Kitchen",
}

DEFAULT_NODE_IDS = {
    "room": "R01",
    "wearable": "W01",
    "camera": "C01",
    "kitchen": "K01",
}

db_initialized = False


def setup_coreiot() -> None:
    """Kết nối các thiết bị con lên CoreIOT Gateway."""
    for device_id, device_type in [
        ("Wearable-W01", "Wearable"),
        ("Room-R01", "Room"),
        ("Camera-C01", "Camera"),
        ("Kitchen-K01", "Kitchen"),
    ]:
        try:
            connect_device(device_id, device_type)
            logger.info(f"Connected {device_id} ({device_type}) to CoreIOT")
        except Exception as e:
            logger.error(f"Failed to connect {device_id}: {e}")


def handle_rpc(device: str, method: str, params: Any) -> Any:
    """Callback RPC từ CoreIOT -> chuyển xuống Bridge qua serial."""
    logger.info(f"RPC received: device={device}, method={method}, params={params}")
    try:
        result = serial_send_command(device, method, params)
        return result
    except Exception as e:
        logger.error(f"Failed to send RPC to Bridge: {e}")
        return {"status": "error", "message": str(e)}


def handle_shared_attributes(attrs: Dict[str, Any]) -> None:
    """Callback shared attribute từ CoreIOT (alert_wait_ok_sec, escalate_sec)."""
    logger.info(f"Shared attributes updated: {attrs}")
    if "alert_wait_ok_sec" in attrs:
        alert_manager.set_wait_ok_sec(attrs["alert_wait_ok_sec"])
    if "escalate_sec" in attrs:
        alert_manager.set_escalate_sec(attrs["escalate_sec"])


def process_packet(packet: Dict[str, Any]) -> None:
    """Xử lý một gói tin từ Bridge, chuyển telemetry lên CoreIOT."""
    global db_initialized
    if not db_initialized:
        init_db()
        db_initialized = True

    ptype = packet.get("type")
    if ptype == "cmd_result":
        # Phan hoi lenh tu Bridge: tra ket qua cho RPC dang cho, bo qua xu ly thuong.
        complete_cmd_result(packet)
        return
    if ptype not in DEVICE_TYPES:
        logger.debug(f"Unknown packet type: {ptype}")
        return

    device_type = DEVICE_TYPES[ptype]
    node_id = packet.get("node_id") or DEFAULT_NODE_IDS[ptype]
    device_id = f"{device_type}-{node_id}"
    ts = int(time.time() * 1000)

    try:
        if ptype == "room":
            telemetry = handle_room_packet(packet)
        elif ptype == "wearable":
            telemetry = handle_wearable_packet(packet)
        elif ptype == "camera":
            telemetry = handle_camera_packet(packet)
        elif ptype == "kitchen":
            telemetry = handle_kitchen_packet(packet)
        else:
            telemetry = {}

        if telemetry:
            try:
                send_telemetry(device_id, telemetry, ts=ts)
                update_device_state(device_id, {"ts": ts, "values": telemetry})
                logger.debug(f"Telemetry sent: {device_id} -> {telemetry}")
            except Exception as e:
                logger.error(f"Send failed, saving pending: {e}")
                save_telemetry(device_id, {"ts": ts, "values": telemetry})
                raise

            if ptype == "wearable" and telemetry.get("fall"):
                alert_manager.trigger_fall(device_id, telemetry.get("fall_conf", 0))
            elif ptype == "room" and telemetry.get("ok_pressed"):
                alert_manager.cancel()

    except Exception as e:
        logger.error(f"Error processing packet: {e}")
        save_event("error", f"Packet processing failed: {e}", packet)


def serial_loop() -> None:
    """Vòng lặp đọc serial từ Bridge."""
    logger.info("Starting serial reader loop")
    while True:
        try:
            for packet in read_packets():
                process_packet(packet)
        except Exception as e:
            logger.error(f"Serial error: {e}, retrying in 5s...")
            time.sleep(5)


def vision_loop() -> None:
    """Vòng lặp xử lý YOLO-pose từ webcam."""
    logger.info("Starting vision processor loop")
    vision_processor.run()


def alert_loop() -> None:
    """Vòng lặp máy trạng thái cảnh báo."""
    logger.info("Starting alert manager loop")
    alert_manager.run()


def flush_loop() -> None:
    """Vòng lặp gửi bù telemetry khi mất mạng."""
    while True:
        time.sleep(60)
        try:
            flush_pending(send_telemetry)
        except Exception as e:
            logger.error(f"Flush pending failed: {e}")


def main() -> None:
    logger.info(
        f"Gateway khoi dong: Bridge={config.SERIAL_PORT}, CoreIOT={config.COREIOT_HOST}:{config.COREIOT_PORT}"
    )

    # Khởi tạo DB sớm
    init_db()

    on_rpc(handle_rpc)
    vision_processor.on_result(update_camera_frame)  # khung hinh da lam mo cho trang Giam sat (T10)
    on_shared_attributes(handle_shared_attributes)

    # Register callbacks before the network loop can deliver messages.
    connect()

    setup_coreiot()

    threads = [
        threading.Thread(target=serial_loop, name="serial", daemon=True),
        threading.Thread(target=vision_loop, name="vision", daemon=True),
        threading.Thread(target=alert_loop, name="alert", daemon=True),
        threading.Thread(target=flush_loop, name="flush", daemon=True),
    ]

    for t in threads:
        t.start()

    logger.info("All background threads started, launching web server")
    run_web()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Gateway stopped by user")
    except Exception as e:
        logger.exception(f"Gateway crashed: {e}")
        sys.exit(1)