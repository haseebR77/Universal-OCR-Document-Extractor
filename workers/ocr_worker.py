"""Background OCR worker thread."""

from __future__ import annotations

import numpy as np
from PyQt6.QtCore import QThread, pyqtSignal

from core.image_processor import ImageProcessor, PreprocessParams
from core.ocr_engine import OCREngine
from models.ocr_result import OCRResult


class OCRWorker(QThread):
    finished = pyqtSignal(object)
    progress = pyqtSignal(int)
    log_message = pyqtSignal(str)
    error = pyqtSignal(str)
    cancelled = pyqtSignal()

    def __init__(
        self,
        image: np.ndarray,
        engine: OCREngine,
        preprocess_params: PreprocessParams,
        confidence_threshold: float,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._image = image
        self._engine = engine
        self._params = preprocess_params
        self._threshold = confidence_threshold
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        try:
            self.progress.emit(10)
            if self._cancelled:
                self.cancelled.emit()
                return

            processor = ImageProcessor()
            log: list[str] = []
            processed, prep_ms = processor.apply(self._image, self._params)
            self.progress.emit(40)
            self.log_message.emit(f"Preprocessing complete ({prep_ms:.0f}ms)")

            if self._cancelled:
                self.cancelled.emit()
                return

            result = self._engine.run(processed, self._threshold, log)
            result.statistics.preprocessing_time_ms = prep_ms
            self.progress.emit(90)

            if self._cancelled:
                self.cancelled.emit()
                return

            self.progress.emit(100)
            self.finished.emit(result)
        except Exception as exc:
            self.error.emit(str(exc))
