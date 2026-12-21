"""Giao tiep USB serial voi Bridge (YoloUNO #1).

Nguoi 3 (CV25).
- Doc tung dong: dong bat dau bo '#' la log, bo qua; con lai la JSON, vi du
  {"type":"room","node_id":"R01","seq":42,"buzzer":0,"ok_pressed":0}
- Ghi lenh xuong Bridge, moi lenh mot dong JSON ket thuc bo '\n', vi du
  {"to":"R01","method":"setBuzzer","params":true}
- Bridge phan hoi moi lenh bo {"type":"cmd_result","to":..,"method":..,"ok":1|0};
  send_command cho doi phan hoi nay va tra ket qua thuc te.

Ham du kien (ghi lai trong gateway/README.md khi chot):
    read_packets() -> Iterator[dict]
    send_command(to: str, method: str, params, timeout: float = 5.0) -> dict
"""
import serial
import json
import logging
import threading
import config
from typing import Iterator, Dict, Any

logger = logging.getLogger("serial_bridge")

_serial: serial.Serial | None = None
_lock = threading.Lock()
# Chờ kết quả lệnh: key=(to, method) -> {"event": Event, "result": dict | None}
_pending: Dict[tuple[str, str], dict] = {}


def _get_serial() -> serial.Serial:
    global _serial
    if _serial is None or not _serial.is_open:
        _serial = serial.Serial(config.SERIAL_PORT, config.SERIAL_BAUD, timeout=1)
        logger.info(f"Opened serial port {config.SERIAL_PORT} @ {config.SERIAL_BAUD}")
    return _serial


def _to_short(to: str) -> str:
    """Chuyen ten thiet dung day du ("Room-R01") sang ten Bridge chiu nhan ("R01")."""
    if "-" in to:
        return to.split("-", 1)[1]
    return to


def read_packets() -> Iterator[Dict[str, Any]]:
    """Doc tung goi JSON tu Bridge, bo qua dong log (bat dau bo '#')."""
    ser = _get_serial()
    while True:
        try:
            line = ser.readline().decode("utf-8", errors="ignore").strip()
            if not line:
                continue
            if line.startswith("#"):
                logger.debug(f"Bridge log: {line}")
                continue
            packet = json.loads(line)
            yield packet
        except json.JSONDecodeError as e:
            logger.warning(f"Invalid JSON from Bridge: {e} | line: {line}")
        except serial.SerialException as e:
            logger.error(f"Serial error: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error reading serial: {e}")
            raise


def complete_cmd_result(packet: Dict[str, Any]) -> None:
    """Duoc goi boi vong lap chinh khi nhan goi cmd_result tu Bridge de tra ket qua
    cho lenh dang cho trong send_command. Chi mot luong doc serial (serial_loop)
    xu ly goi, nen khong bi mat du lieu bo hai luong doc cung cung."""
    to = packet.get("to")
    method = packet.get("method")
    ok = packet.get("ok", 0)
    if to is None or method is None:
        return
    with _lock:
        holder = _pending.pop((to, method), None)
    if holder is None:
        logger.debug(f"cmd_result khong co lenh cho rieng: {packet}")
        return
    extra = {k: v for k, v in packet.items() if k not in ("type", "to", "method", "ok")}
    holder["result"] = {"ok": bool(ok), **extra}
    holder["event"].set()


def send_command(to: str, method: str, params: Any, timeout: float = 5.0) -> dict:
    """Ghi lenh JSON xuong Bridge, cho doi cmd_result, tra ket qua thuc te.

    Tra ve {"ok": True/False, ...} (ok la True neu Bridge thuc hien thanh con, ok=1).
    Neu het thoi gian cho, tra ve {"ok": False, "error": "timeout"}.
    """
    short_to = _to_short(to)
    cmd = {"to": short_to, "method": method, "params": params}
    event = threading.Event()
    holder = {"event": event, "result": None}
    with _lock:
        _pending[(short_to, method)] = holder
        try:
            ser = _get_serial()
            line = json.dumps(cmd) + "\n"
            ser.write(line.encode("utf-8"))
        except Exception:
            _pending.pop((short_to, method), None)
            raise
    logger.info(f"Sent to Bridge: {cmd}")

    got = event.wait(timeout)
    with _lock:
        _pending.pop((short_to, method), None)
    if not got:
        logger.warning(f"Khong nhan cmd_result tu Bridge cho {short_to}.{method} trong {timeout}s")
        return {"ok": False, "error": "timeout"}
    result = holder["result"] or {"ok": False}
    logger.info(f"Bridge result {short_to}.{method}: ok={result.get('ok')}")
    return result
