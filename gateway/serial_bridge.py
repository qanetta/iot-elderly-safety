"""Giao tiếp USB serial với Bridge (YoloUNO #1).

Người 3 (CV25).
- Đọc từng dòng: dòng bắt đầu bằng '#' là log, bỏ qua; còn lại là JSON, ví dụ
  {"type":"room","node_id":"R01","seq":42,"buzzer":0,"ok_pressed":0}
- Ghi lệnh xuống Bridge, mỗi lệnh một dòng JSON kết thúc bằng '\n', ví dụ
  {"to":"R01","method":"setBuzzer","params":true}

Hàm dự kiến (ghi lại trong gateway/README.md khi chốt):
    read_packets() -> Iterator[dict]
    send_command(to: str, method: str, params) -> None
"""
import serial
import json
import logging
import config
from typing import Iterator, Dict, Any

logger = logging.getLogger("serial_bridge")

_serial: serial.Serial | None = None


def _get_serial() -> serial.Serial:
    global _serial
    if _serial is None or not _serial.is_open:
        _serial = serial.Serial(config.SERIAL_PORT, config.SERIAL_BAUD, timeout=1)
        logger.info(f"Opened serial port {config.SERIAL_PORT} @ {config.SERIAL_BAUD}")
    return _serial


def read_packets() -> Iterator[Dict[str, Any]]:
    """Đọc từng gói JSON từ Bridge, bỏ qua dòng log (bắt đầu bằng '#')."""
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


def send_command(to: str, method: str, params: Any) -> None:
    """Ghi lệnh JSON xuống Bridge."""
    ser = _get_serial()
    cmd = {"to": to, "method": method, "params": params}
    line = json.dumps(cmd) + "\n"
    ser.write(line.encode("utf-8"))
    logger.info(f"Sent to Bridge: {cmd}")