"""YOLO-pose trên webcam và luật xác định ngã (CV32, T09).
    vision.detect(frame) -> {"cam_fall", "cam_lying_sec", "keypoints", ...}
"""

from __future__ import annotations

from typing import Optional

import numpy as np

from .detector import FallDetector, blur_face, draw_overlay
from .fall_rules import FallRuleConfig, FallRuleEngine
from .processor import VisionProcessor, vision_processor

_default_detector: Optional[FallDetector] = None


def _get_detector() -> FallDetector:
    global _default_detector
    if _default_detector is None:
        _default_detector = FallDetector()
    return _default_detector


def detect(frame: np.ndarray, timestamp: Optional[float] = None) -> dict:
    """Hàm chuẩn để Gateway và trang Giám sát gọi cho từng khung hình."""
    return _get_detector().detect(frame, timestamp=timestamp)


def reset() -> None:
    """Xóa trạng thái theo dõi ngã của bộ phát hiện mặc định."""
    if _default_detector is not None:
        _default_detector.reset()


__all__ = [
    "FallDetector",
    "FallRuleConfig",
    "FallRuleEngine",
    "VisionProcessor",
    "blur_face",
    "detect",
    "draw_overlay",
    "reset",
    "vision_processor",
]
