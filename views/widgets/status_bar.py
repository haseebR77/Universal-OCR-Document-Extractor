"""Bottom status bar with live metrics."""

from __future__ import annotations

from PyQt6.QtWidgets import QLabel, QStatusBar, QWidget


class StatusBarPanel(QStatusBar):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._resolution = self._add_metric("— × —")
        self._engine = self._add_metric("Tesseract")
        self._device = self._add_metric("CPU")
        self._proc_time = self._add_metric("— ms")
        self._confidence = self._add_metric("— %")
        self._mouse_pos = self._add_metric("— , —")
        self._zoom = self._add_metric("100%")
        self._status = self._add_metric("Ready", permanent=True)

    def _add_metric(self, text: str, permanent: bool = False) -> QLabel:
        label = QLabel(text)
        label.setMinimumWidth(80)
        if permanent:
            self.addPermanentWidget(label)
        else:
            self.addWidget(label)
        return label

    def set_resolution(self, width: int, height: int) -> None:
        if width > 0:
            self._resolution.setText(f"{width} × {height}")
        else:
            self._resolution.setText("— × —")

    def set_engine(self, engine: str) -> None:
        self._engine.setText(engine)

    def set_device(self, device: str) -> None:
        self._device.setText(device)

    def set_processing_time(self, ms: float) -> None:
        self._proc_time.setText(f"{ms:.0f} ms" if ms > 0 else "— ms")

    def set_confidence(self, value: float) -> None:
        self._confidence.setText(f"{value * 100:.1f}%" if value > 0 else "— %")

    def set_mouse_position(self, x: int, y: int) -> None:
        self._mouse_pos.setText(f"{x}, {y}")

    def set_zoom(self, percent: float) -> None:
        self._zoom.setText(f"{percent:.0f}%")

    def set_status(self, text: str) -> None:
        self._status.setText(text)
