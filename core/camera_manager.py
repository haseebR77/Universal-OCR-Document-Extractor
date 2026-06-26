"""Camera capture and live preview management."""

from __future__ import annotations

import time
from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class CameraInfo:
    device_index: int = 0
    name: str = "Default Camera"
    resolution: tuple[int, int] = (0, 0)
    fps: float = 0.0


@dataclass
class CameraFrame:
    image: np.ndarray
    timestamp: float
    frame_time_ms: float


class CameraManager:
    def __init__(self) -> None:
        self._capture: cv2.VideoCapture | None = None
        self._device_index = 0
        self._last_frame_time = 0.0
        self._fps = 0.0
        self.snapshot_history: list[np.ndarray] = []

    @property
    def is_open(self) -> bool:
        return self._capture is not None and self._capture.isOpened()

    def list_devices(self, max_devices: int = 5) -> list[CameraInfo]:
        devices: list[CameraInfo] = []
        for i in range(max_devices):
            cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
            if cap.isOpened():
                w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                devices.append(CameraInfo(device_index=i, name=f"Camera {i}", resolution=(w, h)))
                cap.release()
        return devices

    def open(self, device_index: int = 0) -> bool:
        self.close()
        self._capture = cv2.VideoCapture(device_index, cv2.CAP_DSHOW)
        self._device_index = device_index
        if self._capture.isOpened():
            self._capture.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            self._capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            self._last_frame_time = time.perf_counter()
            return True
        self._capture = None
        return False

    def close(self) -> None:
        if self._capture is not None:
            self._capture.release()
            self._capture = None

    def read_frame(self) -> CameraFrame | None:
        if not self.is_open or self._capture is None:
            return None

        start = time.perf_counter()
        ret, frame = self._capture.read()
        if not ret or frame is None:
            return None

        now = time.perf_counter()
        delta = now - self._last_frame_time
        if delta > 0:
            self._fps = 0.9 * self._fps + 0.1 * (1.0 / delta) if self._fps > 0 else 1.0 / delta
        self._last_frame_time = now
        frame_ms = (now - start) * 1000

        return CameraFrame(image=frame, timestamp=now, frame_time_ms=frame_ms)

    def capture_snapshot(self) -> np.ndarray | None:
        frame = self.read_frame()
        if frame is not None:
            self.snapshot_history.insert(0, frame.image.copy())
            self.snapshot_history = self.snapshot_history[:20]
            return frame.image
        return None

    def get_info(self) -> CameraInfo:
        if not self.is_open or self._capture is None:
            return CameraInfo()
        w = int(self._capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(self._capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        return CameraInfo(
            device_index=self._device_index,
            name=f"Camera {self._device_index}",
            resolution=(w, h),
            fps=round(self._fps, 1),
        )
