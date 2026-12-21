"""SQLite: lưu tạm telemetry khi mất mạng (gửi bù kèm đúng ts) và nhật ký sự kiện.

Người 3. Trang Sự kiện (N06, gateway/web/events/) đọc nhật ký sự kiện từ đây.
File .db nằm ngoài repo (đã ignore *.db, *.sqlite).
"""
import sqlite3
import json
import time
import logging
from pathlib import Path
from typing import Callable, Any

logger = logging.getLogger("storage")

DB_PATH = Path("gateway_data.db")


def init_db() -> None:
    """Khởi tạo database và tạo bảng nếu chưa có."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS pending_telemetry (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device TEXT NOT NULL,
                payload TEXT NOT NULL,
                created_at REAL NOT NULL
            )
        """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                message TEXT NOT NULL,
                data TEXT,
                created_at REAL NOT NULL
            )
        """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_pending_device ON pending_telemetry(device)
        """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_events_type ON events(event_type)
        """
        )
        conn.commit()
    logger.info("Database initialized")


def save_telemetry(device: str, payload: dict) -> None:
    """Lưu telemetry vào hàng đợi chờ gửi."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO pending_telemetry (device, payload, created_at) VALUES (?, ?, ?)",
            (device, json.dumps(payload), time.time()),
        )
        conn.commit()


def save_event(event_type: str, message: str, data: Any = None) -> None:
    """Lưu sự kiện vào nhật ký."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO events (event_type, message, data, created_at) VALUES (?, ?, ?, ?)",
            (event_type, message, json.dumps(data) if data else None, time.time()),
        )
        conn.commit()


def flush_pending(send_fn: Callable[[str, dict], None]) -> int:
    """Gửi tất cả telemetry đang chờ, trả về số lượng đã gửi."""
    sent = 0
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT id, device, payload FROM pending_telemetry ORDER BY created_at"
        ).fetchall()
        for row_id, device, payload_json in rows:
            try:
                payload = json.loads(payload_json)
                if isinstance(payload, dict) and "values" in payload:
                    send_fn(device, payload["values"], ts=payload.get("ts"))
                else:
                    send_fn(device, payload)
                conn.execute("DELETE FROM pending_telemetry WHERE id = ?", (row_id,))
                sent += 1
            except Exception as e:
                logger.error(f"Failed to flush telemetry {row_id}: {e}")
                break
        conn.commit()
    if sent:
        logger.info(f"Flushed {sent} pending telemetry records")
    return sent


def get_events(event_type: str | None = None, limit: int = 100) -> list[dict]:
    """Lấy danh sách sự kiện để hiển thị trên web."""
    with sqlite3.connect(DB_PATH) as conn:
        if event_type:
            rows = conn.execute(
                "SELECT event_type, message, data, created_at FROM events WHERE event_type = ? ORDER BY created_at DESC LIMIT ?",
                (event_type, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT event_type, message, data, created_at FROM events ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
    return [
        {
            "event_type": r[0],
            "message": r[1],
            "data": json.loads(r[2]) if r[2] else None,
            "created_at": r[3],
        }
        for r in rows
    ]