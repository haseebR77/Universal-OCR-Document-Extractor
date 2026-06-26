"""Live camera interface panel."""

from __future__ import annotations

from PyQt6.QtCore import QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.camera_manager import CameraManager


class CameraPanel(QWidget):
    snapshot_captured = pyqtSignal(object)
    closed = pyqtSignal()

    def __init__(self, camera_manager: CameraManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._camera = camera_manager
        self._live_ocr = False
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_frame)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)

        info_grid = QGridLayout()
        self._fps_label = QLabel("FPS: —")
        self._res_label = QLabel("Resolution: —")
        self._device_label = QLabel("Device: —")
        self._frame_time_label = QLabel("Frame: — ms")

        for i, lbl in enumerate([self._fps_label, self._res_label, self._device_label, self._frame_time_label]):
            lbl.setStyleSheet("color: #9AA0A6; font-size: 11px;")
            info_grid.addWidget(lbl, i // 2, i % 2)

        layout.addLayout(info_grid)

        controls = QHBoxLayout()
        self._live_ocr_check = QCheckBox("Live OCR")
        self._live_ocr_check.toggled.connect(lambda v: setattr(self, "_live_ocr", v))
        controls.addWidget(self._live_ocr_check)

        self._capture_btn = QPushButton("Capture")
        self._capture_btn.setObjectName("accentButton")
        self._capture_btn.clicked.connect(self._capture)
        controls.addWidget(self._capture_btn)

        self._close_btn = QPushButton("Close Camera")
        self._close_btn.clicked.connect(self._close_camera)
        controls.addWidget(self._close_btn)
        controls.addStretch()
        layout.addLayout(controls)

        self._snapshot_header = QLabel("SNAPSHOT HISTORY")
        self._snapshot_header.setStyleSheet(
            "color: #9AA0A6; font-size: 10px; font-weight: 600; letter-spacing: 1px;"
        )
        layout.addWidget(self._snapshot_header)

        self._snapshot_info = QLabel("No snapshots yet")
        self._snapshot_info.setStyleSheet("color: #5F6368; font-size: 11px;")
        layout.addWidget(self._snapshot_info)
        layout.addStretch()

    def start(self, device_index: int = 0) -> bool:
        if self._camera.open(device_index):
            self._timer.start(33)
            self._update_info()
            return True
        return False

    def _on_frame(self) -> None:
        frame = self._camera.read_frame()
        if frame is None:
            return
        self._frame_time_label.setText(f"Frame: {frame.frame_time_ms:.1f} ms")
        self._update_info()
        if self._live_ocr:
            self.snapshot_captured.emit(frame.image)

    def _update_info(self) -> None:
        info = self._camera.get_info()
        self._fps_label.setText(f"FPS: {info.fps}")
        self._res_label.setText(f"Resolution: {info.resolution[0]}×{info.resolution[1]}")
        self._device_label.setText(f"Device: {info.name}")

    def _capture(self) -> None:
        snapshot = self._camera.capture_snapshot()
        if snapshot is not None:
            count = len(self._camera.snapshot_history)
            self._snapshot_info.setText(f"{count} snapshot(s) captured")
            self.snapshot_captured.emit(snapshot)

    def _close_camera(self) -> None:
        self._timer.stop()
        self._camera.close()
        self.closed.emit()

    def stop(self) -> None:
        self._close_camera()
