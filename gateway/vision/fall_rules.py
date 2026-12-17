"""Luật xác định té ngã và nằm bất động từ khớp xương YOLO-pose"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import math
import time
from typing import Deque, Optional, Sequence

# Chỉ số keypoint chuẩn COCO 17 điểm từ YOLOv8-pose
IDX_LEFT_SHOULDER = 5
IDX_RIGHT_SHOULDER = 6
IDX_LEFT_HIP = 11
IDX_RIGHT_HIP = 12

@dataclass
class FallRuleConfig:
    """Các ngưỡng điều chỉnh cho luật phát hiện té ngã."""

    keypoint_conf_min: float = 0.30
    torso_angle_lying_deg: float = 55.0   # Góc thân người so với phương thẳng đứng (>= 55° là nằm/ngã)
    torso_angle_upright_deg: float = 45.0 # Ngưỡng thoát trạng thái nằm (tránh rung 1-2 khung hình)
    bbox_ratio_lying: float = 1.20        # Tỷ lệ rộng/cao bbox khi kết hợp góc nghiêng >= 45°
    bbox_ratio_strong_lying: float = 1.30 # Bắt cả trường hợp ngã thẳng hướng camera (góc 2D nhỏ nhưng bbox bè)
    bbox_ratio_upright: float = 1.10
    lying_exit_grace_sec: float = 0.40    # Phải hết nằm liên tục >= 0.4 s mới reset bộ đếm nằm
    drop_window_sec: float = 1.5          # Cửa sổ xét tụt độ cao nhanh (giây)
    drop_norm_threshold: float = 0.16     # Ngưỡng tụt độ cao (Vai hoặc Hông) theo chiều cao khung
    fall_confirm_sec: float = 1.0         # Thời gian nằm sau cú tụt nhanh để xác nhận ngã
    lying_alert_sec: float = 60.0         # Nằm bất động quá 60 s -> báo ngã (F08)
    motion_norm_threshold: float = 0.025  # Ngưỡng dịch chuyển giữa 2 khung để coi là bất động
    stand_recover_sec: float = 1.0        # Đứng thẳng lại >= 1 s thì xóa trạng thái ngã


class FallRuleEngine:
    """Bộ theo dõi trạng thái ngã theo chuỗi thời gian cho một người chính."""

    def __init__(self, config: Optional[FallRuleConfig] = None) -> None:
        self.config = config or FallRuleConfig()
        self._hip_y_history: Deque[tuple[float, float]] = deque()
        self._shoulder_y_history: Deque[tuple[float, float]] = deque()
        self._last_rapid_drop_ts: Optional[float] = None
        self._lying_since: Optional[float] = None
        self._still_since: Optional[float] = None
        self._upright_since: Optional[float] = None
        self._smooth_pos: Optional[tuple[float, float]] = None
        self._fall_active: bool = False
        self._last_lying_sec: float = 0.0

    def reset(self) -> None:
        """Đưa trạng thái theo dõi về ban đầu."""
        self._hip_y_history.clear()
        self._shoulder_y_history.clear()
        self._last_rapid_drop_ts = None
        self._lying_since = None
        self._still_since = None
        self._upright_since = None
        self._smooth_pos = None
        self._fall_active = False
        self._last_lying_sec = 0.0

    def _valid_point(
        self, keypoints: Sequence[Sequence[float]], idx: int
    ) -> Optional[tuple[float, float]]:
        if idx >= len(keypoints):
            return None
        pt = keypoints[idx]
        if len(pt) < 3 or pt[2] < self.config.keypoint_conf_min:
            return None
        return float(pt[0]), float(pt[1])

    def _midpoint(
        self,
        p1: Optional[tuple[float, float]],
        p2: Optional[tuple[float, float]],
    ) -> Optional[tuple[float, float]]:
        if p1 is not None and p2 is not None:
            return (p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5
        return p1 or p2

    def update(
        self,
        keypoints: Sequence[Sequence[float]],
        bbox: Optional[Sequence[float]],
        frame_h: int,
        timestamp: Optional[float] = None,
    ) -> dict:
        """Cập nhật trạng thái ngã từ keypoints + bbox của một khung hình."""
        ts = time.monotonic() if timestamp is None else float(timestamp)
        h_safe = float(max(int(frame_h), 1))
        cfg = self.config

        # Không phát hiện người trong khung hình -> giữ nguyên cờ hiện tại, tránh chập chờn
        if not keypoints and bbox is None:
            return {
                "cam_fall": int(self._fall_active),
                "cam_lying_sec": round(self._last_lying_sec, 2),
                "is_lying": False,
                "torso_angle": None,
            }

        mid_shoulder = self._midpoint(
            self._valid_point(keypoints, IDX_LEFT_SHOULDER),
            self._valid_point(keypoints, IDX_RIGHT_SHOULDER),
        )
        mid_hip = self._midpoint(
            self._valid_point(keypoints, IDX_LEFT_HIP),
            self._valid_point(keypoints, IDX_RIGHT_HIP),
        )

        # Góc thân người so với phương thẳng đứng (0° = đứng thẳng, 90° = nằm ngang)
        torso_angle: Optional[float] = None
        if mid_shoulder is not None and mid_hip is not None:
            dx = abs(mid_shoulder[0] - mid_hip[0])
            dy = abs(mid_shoulder[1] - mid_hip[1])
            torso_angle = math.degrees(math.atan2(dx, dy))

        bbox_ratio: Optional[float] = None
        bbox_center: Optional[tuple[float, float]] = None
        if bbox is not None and len(bbox) >= 4:
            bw = max(float(bbox[2]) - float(bbox[0]), 0.0)
            bh = max(float(bbox[3]) - float(bbox[1]), 1.0)
            bbox_ratio = bw / bh
            bbox_center = (
                (float(bbox[0]) + float(bbox[2])) * 0.5,
                (float(bbox[1]) + float(bbox[3])) * 0.5,
            )

        if torso_angle is not None:
            raw_lying = (
                torso_angle >= cfg.torso_angle_lying_deg
                or (
                    bbox_ratio is not None
                    and bbox_ratio >= cfg.bbox_ratio_lying
                    and torso_angle >= cfg.torso_angle_upright_deg
                )
                or (bbox_ratio is not None and bbox_ratio >= cfg.bbox_ratio_strong_lying)
            )
            clearly_upright = (torso_angle < cfg.torso_angle_upright_deg) and (
                bbox_ratio is None or bbox_ratio < cfg.bbox_ratio_upright
            )
        else:
            raw_lying = bbox_ratio is not None and bbox_ratio >= cfg.bbox_ratio_lying
            clearly_upright = bbox_ratio is not None and bbox_ratio < cfg.bbox_ratio_upright

        # Theo dõi độ tụt của cả Vai lẫn Hông trong cửa sổ drop_window_sec
        cutoff = ts - cfg.drop_window_sec
        max_drop = 0.0
        if mid_shoulder is not None:
            sy_norm = mid_shoulder[1] / h_safe
            self._shoulder_y_history.append((ts, sy_norm))
            while self._shoulder_y_history and self._shoulder_y_history[0][0] < cutoff:
                self._shoulder_y_history.popleft()
            if len(self._shoulder_y_history) >= 2:
                max_drop = max(max_drop, sy_norm - min(item[1] for item in self._shoulder_y_history))

        hip_or_center = mid_hip or bbox_center
        if hip_or_center is not None:
            hy_norm = hip_or_center[1] / h_safe
            self._hip_y_history.append((ts, hy_norm))
            while self._hip_y_history and self._hip_y_history[0][0] < cutoff:
                self._hip_y_history.popleft()
            if len(self._hip_y_history) >= 2:
                max_drop = max(max_drop, hy_norm - min(item[1] for item in self._hip_y_history))

        if max_drop >= cfg.drop_norm_threshold:
            self._last_rapid_drop_ts = ts

        anchor = mid_hip or mid_shoulder or bbox_center
        pos_norm = (anchor[0] / h_safe, anchor[1] / h_safe) if anchor is not None else None

        # Chống rung 1-2 khung hình khi đang nằm (chỉ thoát khi đứng lại rõ >= lying_exit_grace_sec)
        if raw_lying:
            self._upright_since = None
            is_lying = True
        elif self._lying_since is not None:
            if clearly_upright:
                if self._upright_since is None:
                    self._upright_since = ts
                is_lying = (ts - self._upright_since) < cfg.lying_exit_grace_sec
            else:
                self._upright_since = None
                is_lying = True
        else:
            is_lying = False
            if self._upright_since is None:
                self._upright_since = ts

        lying_sec = 0.0
        if is_lying:
            if self._lying_since is None:
                self._lying_since = ts

            # Làm mượt vị trí bằng EMA để nhiễu keypoint nhỏ không reset bộ đếm bất động
            if pos_norm is not None:
                if self._smooth_pos is None:
                    self._smooth_pos = pos_norm
                    disp = 0.0
                else:
                    new_smooth = (
                        0.35 * pos_norm[0] + 0.65 * self._smooth_pos[0],
                        0.35 * pos_norm[1] + 0.65 * self._smooth_pos[1],
                    )
                    disp = math.hypot(
                        new_smooth[0] - self._smooth_pos[0],
                        new_smooth[1] - self._smooth_pos[1],
                    )
                    self._smooth_pos = new_smooth
            else:
                disp = 0.0

            if disp <= cfg.motion_norm_threshold:
                if self._still_since is None:
                    self._still_since = ts
                lying_sec = max(ts - self._still_since, 0.0)
            else:
                self._still_since = ts
                lying_sec = 0.0

            # Nhánh 1: Tụt độ cao nhanh rồi nằm giữ nguyên >= fall_confirm_sec (chỉ chốt khi đang thật sự nằm)
            rapid_recent = (
                self._last_rapid_drop_ts is not None
                and (ts - self._last_rapid_drop_ts)
                <= (cfg.drop_window_sec + cfg.fall_confirm_sec)
            )
            if raw_lying and rapid_recent and (ts - self._lying_since) >= cfg.fall_confirm_sec:
                self._fall_active = True

            # Nhánh 2: Nằm bất động quá lying_alert_sec (F08: 60 s)
            if lying_sec >= cfg.lying_alert_sec:
                self._fall_active = True
        else:
            self._lying_since = None
            self._still_since = None
            self._smooth_pos = pos_norm
            lying_sec = 0.0
            if self._upright_since is not None and (ts - self._upright_since) >= cfg.stand_recover_sec:
                self._fall_active = False
                self._last_rapid_drop_ts = None

        self._last_lying_sec = lying_sec

        return {
            "cam_fall": int(self._fall_active),
            "cam_lying_sec": round(lying_sec, 2),
            "is_lying": bool(is_lying),
            "torso_angle": round(torso_angle, 1) if torso_angle is not None else None,
        }
