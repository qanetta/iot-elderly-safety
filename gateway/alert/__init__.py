"""Máy trạng thái cảnh báo cho các sự kiện ngã."""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass

from config import ALERT_WAIT_OK_SEC, ESCALATE_SEC
from storage import save_event

logger = logging.getLogger("alert")


@dataclass
class _ActiveAlert:
	started_at: float
	confidence: float
	stage: int = 0
	reason: str = "fall"  # "fall" (ngã) hoặc "sos" (bấm nút SOS)


class AlertManager:
	def __init__(self) -> None:
		self._wait_ok_sec = max(1, ALERT_WAIT_OK_SEC)
		self._escalate_sec = max(1, ESCALATE_SEC)
		self._alerts: dict[str, _ActiveAlert] = {}
		self._lock = threading.RLock()
		self._stage_cb = None  # callback(device_id, stage): 1 = mức 1, 2 = mức 2, 0 = đã đóng

	def on_stage(self, callback) -> None:
		"""Đăng ký hàm được gọi khi cảnh báo lên mức 1, mức 2 hoặc được đóng (mức 0).

		main.py dùng để gửi telemetry alert_stage lên CoreIOT; RuleChain đổi mức alarm theo giá trị này.
		"""
		self._stage_cb = callback

	def _notify_stage(self, device_id: str, stage: int) -> None:
		if self._stage_cb is None:
			return
		try:
			self._stage_cb(device_id, stage)
		except Exception as e:
			logger.error(f"Stage callback failed for {device_id}: {e}")

	def set_wait_ok_sec(self, seconds: int) -> None:
		with self._lock:
			self._wait_ok_sec = max(1, int(seconds))

	def set_escalate_sec(self, seconds: int) -> None:
		with self._lock:
			self._escalate_sec = max(1, int(seconds))

	def trigger_fall(self, device_id: str, confidence: float = 0.0, reason: str = "fall") -> bool:
		"""Mở cảnh báo cho device_id. Trả True nếu là cảnh báo MỚI (để Gateway bật còi trạm một lần)."""
		with self._lock:
			if device_id in self._alerts:
				self._alerts[device_id].confidence = max(
					self._alerts[device_id].confidence, float(confidence)
				)
				return False
			self._alerts[device_id] = _ActiveAlert(
				started_at=time.monotonic(), confidence=float(confidence), reason=reason
			)
		if reason == "sos":
			save_event("sos", f"SOS pressed on {device_id}", {"device": device_id})
		else:
			save_event("fall", f"Fall detected by {device_id}", {"device": device_id, "confidence": confidence})
		return True

	def trigger_sos(self, device_id: str) -> bool:
		"""Người dùng bấm SOS: xử lý như một cảnh báo ngã chắc chắn."""
		return self.trigger_fall(device_id, 1.0, reason="sos")

	def cancel(self, device_id: str | None = None) -> None:
		with self._lock:
			if device_id is None:
				cancelled = list(self._alerts)
				self._alerts.clear()
			else:
				cancelled = [device_id] if self._alerts.pop(device_id, None) is not None else []
		for cancelled_device in cancelled:
			save_event(
				"info",
				f"Alert acknowledged for {cancelled_device}",
				{"device": cancelled_device},
			)
			self._notify_stage(cancelled_device, 0)

	def active_alerts(self) -> list[dict]:
		"""Danh sách cảnh báo đang mở, cho trang Giám sát (T10)."""
		now = time.monotonic()
		with self._lock:
			return [
				{
					"device": device_id,
					"stage": alert.stage,
					"reason": alert.reason,
					"confidence": alert.confidence,
					"elapsed_sec": round(now - alert.started_at, 1),
					"wait_ok_sec": self._wait_ok_sec,
					"escalate_sec": self._escalate_sec,
				}
				for device_id, alert in self._alerts.items()
			]

	def run(self) -> None:
		while True:
			now = time.monotonic()
			events: list[tuple[str, int, float]] = []
			with self._lock:
				escalation_at = max(self._wait_ok_sec, self._escalate_sec)
				for device_id, alert in self._alerts.items():
					elapsed = now - alert.started_at
					if alert.stage < 1 and elapsed >= self._wait_ok_sec:
						alert.stage = 1
						events.append((device_id, 1, alert.confidence))
					if alert.stage < 2 and elapsed >= escalation_at:
						alert.stage = 2
						events.append((device_id, 2, alert.confidence))
			for device_id, stage, confidence in events:
				message = f"Alert level {stage} for {device_id}"
				logger.warning(message)
				save_event("alert", message, {"device": device_id, "stage": stage, "confidence": confidence})
				self._notify_stage(device_id, stage)
			time.sleep(0.25)


alert_manager = AlertManager()
