"""Web giám sát local trên Gateway (T10, Quang).

Trang "/" Giám sát: trạng thái từng thiết bị, cảnh báo đang mở, sự kiện gần nhất,
camera đã làm mờ mặt, nút điều khiển còi. Trang "/events" Sự kiện (N06) sẽ nằm trong web/events/.
File tĩnh để trong web/static/, KHÔNG tải từ CDN (chạy được khi mất Internet).

Hàm cho main.py:
    update_device_state(device_id, {"ts": <ms>, "values": {...}})   # mỗi gói từ Bridge
    update_camera_frame(result, frame)                               # callback của vision_processor
    run_web()                                                         # chặn, chạy Flask ở WEB_PORT
"""
from __future__ import annotations

import logging
import threading
import time
from typing import Any, Dict, Optional

from flask import Flask, Response, jsonify, render_template, request

import config

logger = logging.getLogger("web")

app = Flask(__name__, template_folder="templates", static_folder="static")

# Thiết bị quá ONLINE_SEC giây không gửi gói thì coi là mất kết nối (nhịp thiết bị đeo, trạm là 10 s).
ONLINE_SEC = 30
DEVICE_ORDER = ["Wearable-W01", "Room-R01", "Camera-C01", "Kitchen-K01"]
DEVICE_LABELS = {
    "Wearable-W01": "Thiết bị đeo",
    "Room-R01": "Trạm báo động",
    "Camera-C01": "Camera",
    "Kitchen-K01": "Bếp",
}
# Lệnh được phép gửi từ trang web (đi qua Bridge như RPC từ CoreIOT).
ALLOWED_COMMANDS = {"Room-R01": {"setBuzzer", "setLight"}}

CAMERA_FPS = max(1.0, getattr(config, "WEB_CAMERA_FPS", 15))  # số khung/giây gửi lên trình duyệt (.env WEB_CAMERA_FPS)
CAMERA_WIDTH = 640      # thu nhỏ trước khi nén JPEG
CAMERA_STALE_SEC = 5    # quá 5 s không có khung mới thì coi camera đã dừng

_state_lock = threading.Lock()
_devices: Dict[str, Dict[str, Any]] = {}

_frame_lock = threading.Lock()
_latest_jpeg: Optional[bytes] = None
_latest_jpeg_at = 0.0
_last_encode_at = 0.0
_last_cam_state_at = 0.0


# ---------------------------------------------------------------- hàm cho main.py

def update_device_state(device_id: str, payload: Dict[str, Any]) -> None:
    """Ghi trạng thái mới nhất của một thiết bị. payload = {"ts": <ms>, "values": {...}}."""
    now = time.time()
    with _state_lock:
        _devices[device_id] = {
            "ts": int(payload.get("ts") or now * 1000),
            "values": dict(payload.get("values") or {}),
            "seen": now,
        }


def update_camera_frame(result: Dict[str, Any], frame: Any) -> None:
    """Callback của vision_processor: vẽ khung xương, làm mờ mặt, nén JPEG cho luồng /video.

    Gọi ở luồng vision mỗi khung (VISION_FPS); chỉ nén tối đa CAMERA_FPS khung/giây.
    """
    global _latest_jpeg, _latest_jpeg_at, _last_encode_at, _last_cam_state_at
    now = time.time()

    if now - _last_cam_state_at >= 1.0:
        _last_cam_state_at = now
        update_device_state(
            "Camera-C01",
            {"values": {
                "cam_fall": int(result.get("cam_fall", 0)),
                "cam_lying_sec": round(float(result.get("cam_lying_sec", 0.0)), 1),
                "person": int(bool(result.get("person_detected", False))),
                "infer_ms": round(float(result.get("infer_ms", 0.0)), 1),
            }},
        )

    if now - _last_encode_at < 1.0 / CAMERA_FPS:
        return
    _last_encode_at = now
    try:
        import cv2
        from vision.detector import draw_overlay

        vis = draw_overlay(frame, result, blur_faces=True)
        h, w = vis.shape[:2]
        if w > CAMERA_WIDTH:
            vis = cv2.resize(vis, (CAMERA_WIDTH, int(h * CAMERA_WIDTH / w)), interpolation=cv2.INTER_AREA)
        ok, buf = cv2.imencode(".jpg", vis, [cv2.IMWRITE_JPEG_QUALITY, 70])
        if ok:
            with _frame_lock:
                _latest_jpeg = buf.tobytes()
                _latest_jpeg_at = now
    except Exception as e:  # không để lỗi vẽ hình làm dừng luồng vision
        logger.warning(f"Khong tao duoc khung hinh camera: {e}")


def run_web() -> None:
    """Chạy web giám sát, chặn luồng gọi (main.py gọi cuối cùng)."""
    logging.getLogger("werkzeug").setLevel(logging.WARNING)  # bỏ log mỗi lần trình duyệt hỏi /api/state
    logger.info(f"Web giam sat: http://localhost:{config.WEB_PORT}")
    app.run(host="0.0.0.0", port=config.WEB_PORT, threaded=True, debug=False, use_reloader=False)


# ---------------------------------------------------------------- dữ liệu cho trang

def _device_list() -> list[dict]:
    now = time.time()
    with _state_lock:
        snapshot = {k: dict(v) for k, v in _devices.items()}
    ids = DEVICE_ORDER + sorted(k for k in snapshot if k not in DEVICE_ORDER)
    out = []
    for dev_id in ids:
        st = snapshot.get(dev_id)
        if st is None and dev_id not in ("Wearable-W01", "Room-R01"):
            continue  # Camera, Bếp chỉ hiện khi đã có dữ liệu
        age = None if st is None else round(now - st["seen"], 1)
        out.append({
            "id": dev_id,
            "label": DEVICE_LABELS.get(dev_id, dev_id),
            "online": st is not None and age <= ONLINE_SEC,
            "age_sec": age,
            "ts": None if st is None else st["ts"],
            "values": {} if st is None else st["values"],
            "commands": sorted(ALLOWED_COMMANDS.get(dev_id, ())),
        })
    return out


def _active_alerts() -> list[dict]:
    try:
        from alert import alert_manager
        return alert_manager.active_alerts()
    except Exception as e:
        logger.debug(f"Khong doc duoc canh bao: {e}")
        return []


def _recent_events(limit: int = 15) -> list[dict]:
    try:
        from storage import get_events
        return get_events(limit=limit)
    except Exception as e:
        logger.debug(f"Khong doc duoc su kien: {e}")
        return []


def _send(device: str, method: str, params: Any) -> dict:
    from serial_bridge import send_command
    try:
        return send_command(device, method, params)
    except Exception as e:
        logger.error(f"Gui lenh {device}.{method} that bai: {e}")
        return {"ok": False, "error": str(e)}


# ---------------------------------------------------------------- route

@app.get("/")
def page_monitor():
    return render_template("monitor.html", web_port=config.WEB_PORT)


@app.get("/api/state")
def api_state():
    with _frame_lock:
        cam_age = None if _latest_jpeg is None else round(time.time() - _latest_jpeg_at, 1)
    return jsonify({
        "now": int(time.time() * 1000),
        "devices": _device_list(),
        "alerts": _active_alerts(),
        "events": _recent_events(),
        "camera": {"live": cam_age is not None and cam_age <= CAMERA_STALE_SEC, "age_sec": cam_age},
        "online_sec": ONLINE_SEC,
    })


@app.post("/api/command")
def api_command():
    body = request.get_json(silent=True) or {}
    device, method, params = body.get("device"), body.get("method"), body.get("params")
    if method not in ALLOWED_COMMANDS.get(device, set()):
        return jsonify({"ok": False, "error": "lenh khong duoc phep"}), 400
    result = _send(device, method, params)
    try:
        from storage import save_event
        save_event("web", f"Lenh tu trang Giam sat: {device}.{method}({params})", {"result": result})
    except Exception:
        pass
    return jsonify(result), (200 if result.get("ok") else 502)


@app.post("/api/ack")
def api_ack():
    """Người thân xác nhận đã kiểm tra: đóng mọi cảnh báo và tắt còi trạm."""
    try:
        from alert import alert_manager
        alert_manager.cancel()
    except Exception as e:
        logger.error(f"Khong dong duoc canh bao: {e}")
    result = _send("Room-R01", "setBuzzer", False)
    return jsonify({"ok": True, "buzzer": result})


@app.get("/video")
def video_feed():
    """Luồng MJPEG đã làm mờ mặt. 503 khi camera chưa chạy (trang tự hiện thông báo)."""
    with _frame_lock:
        if _latest_jpeg is None:
            return Response("camera chua chay", status=503)

    def gen():
        last_sent = 0.0
        while True:
            with _frame_lock:
                jpeg, at = _latest_jpeg, _latest_jpeg_at
            if jpeg is None or time.time() - at > CAMERA_STALE_SEC:
                break
            if at > last_sent:
                last_sent = at
                yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n"
            time.sleep(0.01)

    return Response(gen(), mimetype="multipart/x-mixed-replace; boundary=frame")
