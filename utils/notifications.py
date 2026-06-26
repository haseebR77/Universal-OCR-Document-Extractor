"""Non-intrusive toast notifications."""

from __future__ import annotations

from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, Qt, QTimer
from PyQt6.QtWidgets import QFrame, QGraphicsOpacityEffect, QLabel, QVBoxLayout, QWidget


class NotificationToast(QFrame):
    def __init__(self, parent: QWidget, message: str, level: str = "info") -> None:
        super().__init__(parent)
        self.setObjectName("NotificationToast")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.ToolTip)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)

        colors = {
            "info": "#3A7AFE",
            "success": "#34A853",
            "warning": "#FBBC04",
            "error": "#EA4335",
        }
        self.setStyleSheet(
            f"""
            QFrame#NotificationToast {{
                background-color: #313335;
                border: 1px solid {colors.get(level, '#3A7AFE')};
                border-left: 3px solid {colors.get(level, '#3A7AFE')};
                border-radius: 2px;
                padding: 8px 12px;
            }}
            QLabel {{
                color: #E8EAED;
                font-size: 12px;
            }}
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        label = QLabel(message)
        label.setWordWrap(True)
        layout.addWidget(label)

        self._opacity = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._opacity)
        self._opacity.setOpacity(0.0)

        self._fade_in = QPropertyAnimation(self._opacity, b"opacity")
        self._fade_in.setDuration(200)
        self._fade_in.setStartValue(0.0)
        self._fade_in.setEndValue(1.0)
        self._fade_in.setEasingCurve(QEasingCurve.Type.OutCubic)

        self._fade_out = QPropertyAnimation(self._opacity, b"opacity")
        self._fade_out.setDuration(300)
        self._fade_out.setStartValue(1.0)
        self._fade_out.setEndValue(0.0)
        self._fade_out.setEasingCurve(QEasingCurve.Type.InCubic)
        self._fade_out.finished.connect(self.deleteLater)

        QTimer.singleShot(3000, self._dismiss)

    def show_animated(self) -> None:
        self.show()
        self._fade_in.start()

    def _dismiss(self) -> None:
        self._fade_out.start()


class NotificationManager:
    def __init__(self, parent: QWidget) -> None:
        self._parent = parent
        self._offset_y = 16

    def show(self, message: str, level: str = "info") -> None:
        toast = NotificationToast(self._parent, message, level)
        toast.adjustSize()
        parent_rect = self._parent.rect()
        x = parent_rect.width() - toast.width() - 16
        y = self._offset_y
        toast.move(x, y)
        height = toast.height()
        self._offset_y += height + 8
        toast.show_animated()
        QTimer.singleShot(3500, lambda h=height: self._reset_offset(h))

    def _reset_offset(self, height: int) -> None:
        self._offset_y = max(16, self._offset_y - height - 8)
