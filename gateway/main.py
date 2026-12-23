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
    is_connected,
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


STATION_ID = "Room-R01"


def _truthy(v: Any) -> bool:
    return v is True or v == 1 or v == "1" or v == "true"


def _station_buzzer(on: bool, reason: str) -> None:
    """Bật/tắt còi trạm qua Bridge ở luồng riêng.

    Không gọi send_command trong luồng serial: lệnh chờ gói cmd_result,
    mà gói đó lại do chính luồng serial đọc, gọi tại chỗ sẽ tự kẹt tới hết thời gian chờ.
    """
    def _run() -> None:
        try:
            result = serial_send_command(STATION_ID, "setBuzzer", on)
            logger.info(f"Coi tram {'BAT' if on else 'TAT'} ({reason}): {result}")
            if not result.get("ok"):
                save_event("error", f"Khong {'bat' if on else 'tat'} duoc coi tram ({reason})", result)
        except Exception as e:
            logger.error(f"Gui lenh coi tram that bai ({reason}): {e}")
            save_event("error", f"Gui lenh coi tram that bai ({reason})", {"error": str(e)})

    threading.Thread(target=_run, name="station-buzzer", daemon=True).start()


def _send_alert_stage(device_id: str, stage: int) -> None:
    """Gửi mức cảnh báo lên CoreIOT (alert_stage 0/1/2); RuleChain đổi mức hoặc xóa alarm FallAlert.

    Gọi từ luồng alert hoặc luồng web; mất mạng thì lưu tạm để gửi bù như telemetry khác.
    """
    ts = int(time.time() * 1000)
    values = {"alert_stage": int(stage)}
    try:
        send_telemetry(device_id, values, ts=ts)
        logger.info(f"alert_stage={stage} -> CoreIOT ({device_id})")
    except Exception as e:
        logger.warning(f"Chua gui duoc alert_stage len CoreIOT ({e}), luu tam")
        save_telemetry(device_id, {"ts": ts, "values": values})


_cam_last = {"cam_fall": None, "sent_at": 0.0}


def _on_camera_result(result: Dict[str, Any], frame: Any) -> None:
    """Mỗi khung camera: cập nhật trang Giám sát; gửi cam_fall lên CoreIOT khi đổi hoặc mỗi 10 s (T09)."""
    update_camera_frame(result, frame)
    cam_fall = int(result.get("cam_fall", 0))
    now = time.time()
    if cam_fall == _cam_last["cam_fall"] and now - _cam_last["sent_at"] < 10:
        return
    if cam_fall and not _cam_last["cam_fall"]:
        save_event("camera", "Camera phat hien nga", {"device": "Camera-C01", "cam_lying_sec": result.get("cam_lying_sec", 0)})
    _cam_last.update(cam_fall=cam_fall, sent_at=now)
    ts = int(now * 1000)
    values = {"cam_fall": cam_fall, "cam_lying_sec": round(float(result.get("cam_lying_sec", 0.0)), 1)}
    try:
        send_telemetry("Camera-C01", values, ts=ts)
    except Exception:
        save_telemetry("Camera-C01", {"ts": ts, "values": values})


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
    except Exception as e:
        logger.error(f"Error processing packet: {e}")
        save_event("error", f"Packet processing failed: {e}", packet)
        return
    if not telemetry:
        return

    # 1. Trang Giám sát local: luôn cập nhật, kể cả khi mất Internet.
    update_device_state(device_id, {"ts": ts, "values": telemetry})

    # 2. Cảnh báo tại nhà: chạy trước và độc lập với CoreIOT.
    try:
        if ptype == "wearable" and _truthy(telemetry.get("sos")):
            if alert_manager.trigger_sos(device_id):
                _station_buzzer(True, "SOS")
        elif ptype == "wearable" and _truthy(telemetry.get("fall")):
            if alert_manager.trigger_fall(device_id, telemetry.get("fall_conf", 0)):
                _station_buzzer(True, "nga")
        elif ptype == "room" and _truthy(telemetry.get("ok_pressed")):
            alert_manager.cancel()  # trạm tự tắt còi khi bấm nút, không cần gửi lệnh
    except Exception as e:
        logger.error(f"Alert handling failed: {e}")
        save_event("error", f"Alert handling failed: {e}", packet)

    # 3. CoreIOT: lỗi hay mất mạng thì lưu tạm, flush_loop gửi bù kèm đúng ts.
    try:
        send_telemetry(device_id, telemetry, ts=ts)
        logger.debug(f"Telemetry sent: {device_id} -> {telemetry}")
    except Exception as e:
        logger.warning(f"Chua gui duoc len CoreIOT ({e}), luu tam {device_id}")
        save_telemetry(device_id, {"ts": ts, "values": telemetry})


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
        if not is_connected():
            continue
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
    vision_processor.on_result(_on_camera_result)  # trang Giam sat (T10) + cam_fall len CoreIOT (T09)
    alert_manager.on_stage(_send_alert_stage)  # muc canh bao len CoreIOT, RuleChain doi muc alarm
    vision_processor.target_fps = config.VISION_FPS
    vision_processor.frame_width = config.CAMERA_WIDTH
    vision_processor.frame_height = config.CAMERA_HEIGHT
    on_shared_attributes(handle_shared_attributes)

    # Register callbacks before the network loop can deliver messages.
    # connect() không chặn: chưa có mạng thì Gateway vẫn chạy offline và tự kết nối lại;
    # thiết bị con được báo kết nối trong _on_connect của coreiot_client mỗi lần kết nối.
    connect()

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