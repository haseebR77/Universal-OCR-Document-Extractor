"""Image preprocessing slider controls."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from core.image_processor import PreprocessParams


class PreprocessingPanel(QGroupBox):
    params_changed = pyqtSignal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Image Processing", parent)
        self._params = PreprocessParams()
        self._sliders: dict[str, tuple[QSlider, QLabel]] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(8)

        slider_defs = [
            ("brightness", "Brightness", -100, 100, 0),
            ("contrast", "Contrast", -100, 100, 0),
            ("sharpness", "Sharpness", 0, 100, 0),
            ("noise_reduction", "Noise Reduction", 0, 100, 0),
            ("threshold", "Threshold", 0, 255, 255),
            ("rotation", "Rotation", -180, 180, 0),
            ("perspective", "Perspective", -100, 100, 0),
        ]

        for key, label, min_val, max_val, default in slider_defs:
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setMinimum(min_val)
            slider.setMaximum(max_val)
            slider.setValue(default)
            value_label = QLabel(str(default))
            value_label.setFixedWidth(36)
            value_label.setStyleSheet("color: #9AA0A6;")

            slider.valueChanged.connect(
                lambda v, k=key, vl=value_label: self._on_slider_changed(k, v, vl)
            )
            self._sliders[key] = (slider, value_label)
            form.addRow(label, self._slider_row(slider, value_label))

        self._gamma_spin = QDoubleSpinBox()
        self._gamma_spin.setRange(0.1, 3.0)
        self._gamma_spin.setSingleStep(0.1)
        self._gamma_spin.setValue(1.0)
        self._gamma_spin.valueChanged.connect(self._on_gamma_changed)
        form.addRow("Gamma", self._gamma_spin)

        layout.addLayout(form)

    def _slider_row(self, slider: QSlider, label: QLabel) -> QWidget:
        row = QWidget()
        from PyQt6.QtWidgets import QHBoxLayout

        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(slider, stretch=1)
        layout.addWidget(label)
        return row

    def _on_slider_changed(self, key: str, value: int, label: QLabel) -> None:
        label.setText(str(value))
        setattr(self._params, key, value)
        self.params_changed.emit(self._params)

    def _on_gamma_changed(self, value: float) -> None:
        self._params.gamma = value
        self.params_changed.emit(self._params)

    def get_params(self) -> PreprocessParams:
        return self._params

    def reset(self, emit: bool = True) -> None:
        defaults = PreprocessParams()
        self._params = defaults
        for key, (slider, label) in self._sliders.items():
            val = getattr(defaults, key)
            slider.blockSignals(True)
            slider.setValue(val)
            slider.blockSignals(False)
            label.setText(str(val))
        self._gamma_spin.blockSignals(True)
        self._gamma_spin.setValue(1.0)
        self._gamma_spin.blockSignals(False)
        if emit:
            self.params_changed.emit(self._params)
