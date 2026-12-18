"""Vòng lặp đọc webcam chạy nền cho Gateway (tương thích vision_processor trong main.py)."""

from __future__ import annotations

import logging
import sys
import threading
import time
from typing import Callable, Optional

import cv2
import numpy as np

from .detector import FallDetector

logger = logging.getLogger("vision")

VALID_ROTATIONS = (0, 90, 180, 270)


def rotate_frame(frame: np.ndarray, rotate_deg: int) -> np.ndarray:
    """Xoay khung hình theo chiều kim đồng hồ (0, 90, 180, 270 độ)."""
    if rotate_deg == 0:
        return frame
    if rotate_deg == 90:
        return cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
    if rotate_deg == 180:
        return cv2.rotate(frame, cv2.ROTATE_180)
    if rotate_deg == 270:
        return cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
    raise ValueError(f"Gia tri rotate khong hop le: {rotate_deg} (chon 0, 90, 180, 270)")


def open_camera(
    source: int | str,
    width: int = 1280,
    height: int = 720,
) -> cv2.VideoCapture:
    """Mở webcam/video ổn định trên Windows (ưu tiên DSHOW + MJPG, tự hạ 640x480 nếu kẹt)."""
    if not isinstance(source, int):
        cap = cv2.VideoCapture(source)
        if not cap.isOpened():
            raise RuntimeError(f"Khong mo duoc nguon video: {source}")
        return cap

    is_win = sys.platform.startswith("win")
    backends = [cv2.CAP_DSHOW, cv2.CAP_ANY] if is_win else [cv2.CAP_ANY]
    sizes = [(width, height)]
    if (width, height) != (640, 480):
        sizes.append((640, 480))

    for req_w, req_h in sizes:
        for backend in backends:
            cap = cv2.VideoCapture(source, backend)
            if not cap.isOpened():
                cap.release()
                continue
            if is_win:
                cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
            if req_w > 0:
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, req_w)
            if req_h > 0:
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, req_h)

            # Đọc thử tối đa 5 khung đầu để chắc chắn backend không treo grabFrame
            got_frame = False
            for _ in range(5):
                ok, frm = cap.read()
                if ok and frm is not None and frm.size > 0:
                    got_frame = True
                    break
                time.sleep(0.05)

            if got_frame:
                return cap
            cap.release()

    raise RuntimeError(f"Khong doc duoc khung hinh tu camera index={source}")


def _default_camera_index() -> int:
    try:
        import config  # type: ignore

        return int(getattr(config, "CAMERA_INDEX", 0))
    except ImportError:
        return 0


class VisionProcessor:
    """Quản lý luồng webcam -> FallDetector và trả kết quả qua callback."""

    def __init__(
        self,
        source: Optional[int | str] = None,
        detector: Optional[FallDetector] = None,
        target_fps: float = 10.0,
        frame_width: int = 1280,
        frame_height: int = 720,
        rotate: int = 0,
    ) -> None:
        if rotate not in VALID_ROTATIONS:
            raise ValueError(f"Gia tri rotate khong hop le: {rotate}")
        self.source = _default_camera_index() if source is None else source
        self.detector = detector or FallDetector()
        self.target_fps = target_fps
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.rotate = rotate
        self._stop_event = threading.Event()
        self._on_result: Optional[Callable[[dict, object], None]] = None
        self._lock = threading.Lock()
        self._last_result: dict = {
            "cam_fall": 0,
            "cam_lying_sec": 0.0,
            "keypoints": [],
        }

    def on_result(self, callback: Callable[[dict, object], None]) -> None:
        """Đăng ký hàm nhận kết quả mỗi khung hình: callback(result, frame)."""
        self._on_result = callback

    def get_latest_result(self) -> dict:
        with self._lock:
            return dict(self._last_result)

    def stop(self) -> None:
        self._stop_event.set()

    def run(self) -> None:
        """Đọc webcam liên tục đến khi gọi stop()."""
        self._stop_event.clear()
        try:
            cap = open_camera(self.source, width=self.frame_width, height=self.frame_height)
        except RuntimeError as exc:
            logger.error("%s", exc)
            return

        actual_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        period = 1.0 / max(self.target_fps, 1.0)
        logger.info(
            "VisionProcessor bat dau (source=%s, %dx%d, target_fps=%.1f)",
            self.source,
            actual_w,
            actual_h,
            self.target_fps,
        )

        try:
            while not self._stop_event.is_set():
                t0 = time.monotonic()
                ok, frame = cap.read()
                if not ok:
                    logger.warning("Khong doc duoc khung hinh tu camera")
                    time.sleep(0.5)
                    continue

                frame = rotate_frame(frame, self.rotate)
                result = self.detector.detect(frame)
                with self._lock:
                    self._last_result = result

                if self._on_result is not None:
                    self._on_result(result, frame)

                elapsed = time.monotonic() - t0
                if elapsed < period:
                    time.sleep(period - elapsed)
        finally:
            cap.release()
            logger.info("VisionProcessor da dung")


vision_processor = VisionProcessor()
