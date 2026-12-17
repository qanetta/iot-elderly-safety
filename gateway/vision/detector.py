"""Nhận dạng khung xương người bằng YOLO-pose và áp dụng luật ngã (CV32, T09)."""

from __future__ import annotations

import time
from typing import Any, Optional, Sequence

import cv2
import numpy as np

from .fall_rules import FallRuleConfig, FallRuleEngine

# Các cặp khớp nối khung xương COCO 17 điểm để vẽ minh họa
COCO_SKELETON = (
    (5, 6), (5, 7), (7, 9), (6, 8), (8, 10),
    (5, 11), (6, 12), (11, 12),
    (11, 13), (13, 15), (12, 14), (14, 16),
)
FACE_KEYPOINT_INDICES = (0, 1, 2, 3, 4)


class FallDetector:
    """Bộ phát hiện ngã dựa trên YOLOv8-pose (lazy-load model khi chạy thật)."""

    def __init__(
        self,
        model_path: str = "yolov8n-pose.pt",
        device: Optional[str] = None,
        imgsz: int = 640,
        conf: float = 0.25,
        rule_config: Optional[FallRuleConfig] = None,
    ) -> None:
        self.model_path = model_path
        self.requested_device = device
        self.device: str = device or "cpu"
        self.imgsz = imgsz
        self.conf = conf
        self.rules = FallRuleEngine(rule_config)
        self._model: Any = None

    def load(self) -> None:
        """Tải model YOLO-pose và tự chọn CUDA nếu có"""
        if self._model is not None:
            return
        import torch
        from ultralytics import YOLO

        if self.requested_device is None:
            self.device = "0" if torch.cuda.is_available() else "cpu"
        else:
            self.device = self.requested_device

        self._model = YOLO(self.model_path)

    def reset(self) -> None:
        """Xóa lịch sử theo dõi ngã."""
        self.rules.reset()

    def detect(self, frame: np.ndarray, timestamp: Optional[float] = None) -> dict:
        """Phát hiện người, đánh giá ngã và trả về dict chuẩn gateway/vision."""
        if frame is None or getattr(frame, "size", 0) == 0:
            return {
                "cam_fall": 0,
                "cam_lying_sec": 0.0,
                "keypoints": [],
                "bbox": None,
                "person_detected": False,
                "torso_angle": None,
                "is_lying": False,
                "infer_ms": 0.0,
                "device": self.device,
            }

        self.load()
        t0 = time.perf_counter()
        results = self._model.predict(
            source=frame,
            imgsz=self.imgsz,
            conf=self.conf,
            device=self.device,
            verbose=False,
        )
        infer_ms = (time.perf_counter() - t0) * 1000.0

        best_bbox: Optional[list[float]] = None
        best_kpts: list[list[float]] = []

        if results:
            res = results[0]
            boxes = getattr(res, "boxes", None)
            kpts_obj = getattr(res, "keypoints", None)

            if boxes is not None and len(boxes) > 0:
                xyxy_arr = boxes.xyxy.cpu().numpy()
                areas = (xyxy_arr[:, 2] - xyxy_arr[:, 0]) * (
                    xyxy_arr[:, 3] - xyxy_arr[:, 1]
                )
                primary_idx = int(np.argmax(areas))
                best_bbox = [round(float(v), 1) for v in xyxy_arr[primary_idx]]

                if kpts_obj is not None and kpts_obj.data is not None and len(kpts_obj.data) > primary_idx:
                    pts = kpts_obj.data[primary_idx].cpu().numpy()
                    best_kpts = [
                        [round(float(p[0]), 1), round(float(p[1]), 1), round(float(p[2]), 3)]
                        for p in pts
                    ]

        frame_h = int(frame.shape[0])
        rule_out = self.rules.update(
            keypoints=best_kpts,
            bbox=best_bbox,
            frame_h=frame_h,
            timestamp=timestamp,
        )

        return {
            "cam_fall": rule_out["cam_fall"],
            "cam_lying_sec": rule_out["cam_lying_sec"],
            "keypoints": best_kpts,
            "bbox": best_bbox,
            "person_detected": best_bbox is not None,
            "torso_angle": rule_out["torso_angle"],
            "is_lying": rule_out["is_lying"],
            "infer_ms": round(infer_ms, 2),
            "device": self.device,
        }


def blur_face(
    frame: np.ndarray,
    keypoints: Sequence[Sequence[float]],
    conf_min: float = 0.25,
) -> np.ndarray:
    """Làm mờ vùng mặt dựa theo các keypoint khuôn mặt (0..4) để bảo vệ riêng tư."""
    out = frame.copy()
    face_pts = [
        (float(keypoints[i][0]), float(keypoints[i][1]))
        for i in FACE_KEYPOINT_INDICES
        if i < len(keypoints) and len(keypoints[i]) >= 3 and keypoints[i][2] >= conf_min
    ]
    if not face_pts:
        return out

    xs = [p[0] for p in face_pts]
    ys = [p[1] for p in face_pts]
    span = max(max(xs) - min(xs), max(ys) - min(ys), 24.0)
    pad = span * 0.8

    h, w = out.shape[:2]
    x1 = max(int(min(xs) - pad), 0)
    y1 = max(int(min(ys) - pad), 0)
    x2 = min(int(max(xs) + pad), w)
    y2 = min(int(max(ys) + pad), h)

    if x2 > x1 and y2 > y1:
        roi = out[y1:y2, x1:x2]
        k = max(15, (min(x2 - x1, y2 - y1) // 3) | 1)
        out[y1:y2, x1:x2] = cv2.GaussianBlur(roi, (k, k), 0)
    return out


def draw_overlay(
    frame: np.ndarray,
    result: dict,
    blur_faces: bool = False,
    conf_min: float = 0.30,
) -> np.ndarray:
    """Vẽ bbox, khung xương và thông tin trạng thái ngã lên khung hình."""
    kpts = result.get("keypoints") or []
    vis = blur_face(frame, kpts, conf_min=conf_min) if blur_faces else frame.copy()

    cam_fall = int(result.get("cam_fall", 0))
    is_lying = bool(result.get("is_lying", False))
    color = (0, 0, 255) if cam_fall else ((0, 200, 255) if is_lying else (0, 220, 0))

    bbox = result.get("bbox")
    if bbox is not None and len(bbox) == 4:
        x1, y1, x2, y2 = [int(v) for v in bbox]
        cv2.rectangle(vis, (x1, y1), (x2, y2), color, 2)

    for i, j in COCO_SKELETON:
        if i < len(kpts) and j < len(kpts):
            if kpts[i][2] >= conf_min and kpts[j][2] >= conf_min:
                p1 = (int(kpts[i][0]), int(kpts[i][1]))
                p2 = (int(kpts[j][0]), int(kpts[j][1]))
                cv2.line(vis, p1, p2, color, 2)

    for pt in kpts:
        if len(pt) >= 3 and pt[2] >= conf_min:
            cv2.circle(vis, (int(pt[0]), int(pt[1])), 3, (255, 255, 0), -1)

    angle = result.get("torso_angle")
    angle_txt = f"{angle:.0f}deg" if angle is not None else "--"
    status = "FALL!" if cam_fall else ("LYING" if is_lying else "OK")
    line1 = (
        f"Status={status} | lying={result.get('cam_lying_sec', 0.0):.1f}s "
        f"| angle={angle_txt}"
    )
    line2 = f"infer={result.get('infer_ms', 0.0):.1f}ms ({result.get('device', 'cpu')})"

    cv2.putText(vis, line1, (10, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2)
    cv2.putText(vis, line2, (10, 52), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
    return vis
