"""Chạy thử trang Giám sát (T10) không cần Bridge, CoreIOT hay token.

Dữ liệu giả: thiết bị đeo và trạm gửi nhịp mỗi 2 s; sau --fall-after giây giả lập một lần ngã
để thấy banner đỏ, mức 1, mức 2. Lệnh còi trên trang trả "ok" giả (không có Bridge).

Chạy trong thư mục gateway:
    python tools/web_demo.py                    # mở http://localhost:5000
    python tools/web_demo.py --fall-after 20 --camera   # thêm webcam thật qua YOLO-pose
"""
import argparse
import logging
import random
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import serial_bridge  # noqa: E402
import storage  # noqa: E402
import web  # noqa: E402
from alert import alert_manager  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
log = logging.getLogger("web_demo")

buzzer = {"on": 0}


def fake_send_command(to, method, params, timeout=5.0):
    log.info(f"(gia) lenh {to}.{method}({params})")
    if method == "setBuzzer":
        buzzer["on"] = int(bool(params))
    return {"ok": True, "tries": 1, "fake": True}


def feed(fall_after: float) -> None:
    t0 = time.time()
    seq = 0
    fell = False
    while True:
        seq += 1
        falling = not fell and time.time() - t0 >= fall_after
        web.update_device_state("Wearable-W01", {"values": {
            "activity": "fall" if falling else random.choice(["walk", "sit", "sit", "lie"]),
            "fall": falling, "fall_conf": 0.93 if falling else 0.0,
            "battery": max(5, 87 - seq // 30), "sos": False,
        }})
        web.update_device_state("Room-R01", {"values": {"buzzer": buzzer["on"], "ok_pressed": 0}})
        if falling:
            fell = True
            log.info("(gia) nga -> bat canh bao va coi")
            alert_manager.trigger_fall("Wearable-W01", 0.93)
            buzzer["on"] = 1
        time.sleep(2)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--fall-after", type=float, default=15, help="giây trước khi giả lập ngã (mặc định 15)")
    ap.add_argument("--camera", action="store_true", help="chạy thêm webcam + YOLO-pose")
    args = ap.parse_args()

    storage.init_db()
    serial_bridge.send_command = fake_send_command  # trang gọi serial_bridge.send_command lúc bấm nút
    threading.Thread(target=alert_manager.run, daemon=True).start()
    threading.Thread(target=feed, args=(args.fall_after,), daemon=True).start()
    if args.camera:
        from vision import vision_processor
        vision_processor.on_result(web.update_camera_frame)
        import config
        vision_processor.target_fps = config.VISION_FPS
        vision_processor.frame_width, vision_processor.frame_height = config.CAMERA_WIDTH, config.CAMERA_HEIGHT
        threading.Thread(target=vision_processor.run, daemon=True).start()
    web.run_web()


if __name__ == "__main__":
    main()
