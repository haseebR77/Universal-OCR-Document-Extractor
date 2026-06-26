"""Central image viewer with zoom, pan, ROI, and OCR overlays."""

from __future__ import annotations

from PyQt6.QtCore import QPointF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QDragEnterEvent, QDropEvent, QFont, QImage, QMouseEvent, QPainter, QPen, QPixmap, QResizeEvent, QWheelEvent
from PyQt6.QtWidgets import QGraphicsPixmapItem, QGraphicsRectItem, QGraphicsScene, QGraphicsTextItem, QGraphicsView, QWidget

import cv2
import numpy as np

from models.ocr_result import OCRResult, TextBlock


class OverlayRect(QGraphicsRectItem):
    def __init__(self, block: TextBlock, scale: float) -> None:
        x1, y1, x2, y2 = block.bbox
        super().__init__(x1 * scale, y1 * scale, (x2 - x1) * scale, (y2 - y1) * scale)
        self.block = block
        self._highlighted = False
        self._update_style()

    def set_highlighted(self, highlighted: bool) -> None:
        self._highlighted = highlighted
        self._update_style()

    def _update_style(self) -> None:
        if self._highlighted:
            pen = QPen(QColor("#3A7AFE"), 2)
            self.setBrush(QColor(58, 122, 254, 40))
        else:
            conf = self.block.confidence
            if conf >= 0.8:
                color = QColor("#34A853")
            elif conf >= 0.5:
                color = QColor("#FBBC04")
            else:
                color = QColor("#EA4335")
            pen = QPen(color, 1)
            self.setBrush(QColor(color.red(), color.green(), color.blue(), 25))
        self.setPen(pen)


class ImageViewer(QGraphicsView):
    block_clicked = pyqtSignal(int)
    block_hovered = pyqtSignal(int)
    mouse_moved = pyqtSignal(int, int)
    zoom_changed = pyqtSignal(float)
    file_dropped = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setBackgroundBrush(QColor("#1A1A1A"))
        self.setAcceptDrops(True)

        self._pixmap_item: QGraphicsPixmapItem | None = None
        self._placeholder: QGraphicsTextItem | None = None
        self._overlay_items: list[OverlayRect] = []
        self._index_labels: list = []
        self._zoom_factor = 1.0
        self._image_array: np.ndarray | None = None
        self._show_overlays = True
        self._show_confidence = True
        self._rotation = 0
        self._roi_mode = False
        self._roi_start: QPointF | None = None
        self._roi_rect: QGraphicsRectItem | None = None
        self._highlighted_index = -1

        self.setMinimumSize(400, 300)
        self._show_placeholder()

    @property
    def zoom_factor(self) -> float:
        return self._zoom_factor

    @property
    def image_resolution(self) -> tuple[int, int]:
        if self._image_array is not None:
            h, w = self._image_array.shape[:2]
            return w, h
        return 0, 0

    def _show_placeholder(self) -> None:
        self._scene.clear()
        self._pixmap_item = None
        self._overlay_items.clear()
        self._index_labels.clear()

        self._placeholder = self._scene.addText(
            "No image loaded\n\n"
            "1. Click  Open  in the toolbar  (Ctrl+O)\n"
            "2. Or click  Upload Image  in the left sidebar\n"
            "3. Or drag and drop an image here\n\n"
            "Then press  F5  to run OCR",
            QFont("Segoe UI", 11),
        )
        self._placeholder.setDefaultTextColor(QColor("#9AA0A6"))
        self._center_placeholder()

    def _center_placeholder(self) -> None:
        if not self._placeholder:
            return
        view_rect = self.viewport().rect()
        text_rect = self._placeholder.boundingRect()
        x = (view_rect.width() - text_rect.width()) / 2
        y = (view_rect.height() - text_rect.height()) / 2
        self._placeholder.setPos(self.mapToScene(int(x), int(y)))

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        if self._placeholder and not self._pixmap_item:
            self._center_placeholder()

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        urls = event.mimeData().urls()
        if not urls:
            return
        path = urls[0].toLocalFile()
        if path:
            self.file_dropped.emit(path)
        event.acceptProposedAction()

    def _array_to_pixmap(self, image: np.ndarray) -> QPixmap:
        display = image.copy()
        if self._rotation != 0:
            h, w = display.shape[:2]
            center = (w // 2, h // 2)
            matrix = cv2.getRotationMatrix2D(center, self._rotation, 1.0)
            display = cv2.warpAffine(display, matrix, (w, h))
        rgb = cv2.cvtColor(display, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        qimg = QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888).copy()
        return QPixmap.fromImage(qimg)

    def update_image(self, image: np.ndarray | None) -> None:
        if image is None or self._pixmap_item is None:
            self.set_image(image)
            return
        self._image_array = image
        self._pixmap_item.setPixmap(self._array_to_pixmap(image))
        self._scene.setSceneRect(self._pixmap_item.boundingRect().toRectF())

    def set_image(self, image: np.ndarray | None) -> None:
        self._image_array = image
        self._clear_overlays()
        self._scene.clear()
        self._pixmap_item = None
        self._placeholder = None

        if image is None:
            self._show_placeholder()
            return

        self._image_array = image
        pixmap = self._array_to_pixmap(image)
        self._pixmap_item = self._scene.addPixmap(pixmap)
        self._scene.setSceneRect(self._pixmap_item.boundingRect())
        self.resetTransform()
        self._zoom_factor = 1.0
        self.fit_to_screen()

    def set_ocr_result(self, result: OCRResult | None) -> None:
        self._clear_overlays()
        if result is None or self._pixmap_item is None:
            return

        for block in result.blocks:
            overlay = OverlayRect(block, 1.0)
            overlay.setZValue(10)
            self._scene.addItem(overlay)
            self._overlay_items.append(overlay)

            if self._show_confidence:
                label = self._scene.addText(str(block.index), QFont("Consolas", 8))
                label.setDefaultTextColor(QColor("#E8EAED"))
                label.setPos(block.bbox[0], block.bbox[1] - 12)
                label.setZValue(11)
                self._index_labels.append(label)

    def highlight_block(self, index: int) -> None:
        self._highlighted_index = index
        for overlay in self._overlay_items:
            overlay.set_highlighted(overlay.block.index == index)

    def set_show_overlays(self, show: bool) -> None:
        self._show_overlays = show
        for item in self._overlay_items:
            item.setVisible(show)

    def set_show_confidence(self, show: bool) -> None:
        self._show_confidence = show
        for label in self._index_labels:
            label.setVisible(show)

    def zoom_in(self) -> None:
        self._apply_zoom(1.25)

    def zoom_out(self) -> None:
        self._apply_zoom(0.8)

    def fit_to_screen(self) -> None:
        if self._pixmap_item:
            self.resetTransform()
            self.fitInView(self._pixmap_item, Qt.AspectRatioMode.KeepAspectRatio)
            self._zoom_factor = self.transform().m11()
            self.zoom_changed.emit(self._zoom_factor * 100)

    def rotate_clockwise(self) -> None:
        self._rotation = (self._rotation + 90) % 360
        if self._image_array is not None:
            self.set_image(self._image_array)

    def set_roi_mode(self, enabled: bool) -> None:
        self._roi_mode = enabled
        if enabled:
            self.setDragMode(QGraphicsView.DragMode.NoDrag)
        else:
            self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
            if self._roi_rect:
                self._scene.removeItem(self._roi_rect)
                self._roi_rect = None

    def wheelEvent(self, event: QWheelEvent) -> None:
        if not self._pixmap_item:
            return
        if event.angleDelta().y() > 0:
            self._apply_zoom(1.15)
        else:
            self._apply_zoom(1 / 1.15)

    def _apply_zoom(self, factor: float) -> None:
        if not self._pixmap_item:
            return
        self._zoom_factor *= factor
        self._zoom_factor = max(0.1, min(self._zoom_factor, 20.0))
        self.resetTransform()
        self.scale(self._zoom_factor, self._zoom_factor)
        self.zoom_changed.emit(self._zoom_factor * 100)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        scene_pos = self.mapToScene(event.pos())
        x, y = int(scene_pos.x()), int(scene_pos.y())
        self.mouse_moved.emit(x, y)

        if self._roi_mode and self._roi_start and event.buttons() & Qt.MouseButton.LeftButton:
            if self._roi_rect:
                self._scene.removeItem(self._roi_rect)
            rect = self._roi_start
            self._roi_rect = QGraphicsRectItem(
                min(rect.x(), scene_pos.x()),
                min(rect.y(), scene_pos.y()),
                abs(scene_pos.x() - rect.x()),
                abs(scene_pos.y() - rect.y()),
            )
            pen = QPen(QColor("#3A7AFE"), 1, Qt.PenStyle.DashLine)
            self._roi_rect.setPen(pen)
            self._scene.addItem(self._roi_rect)

        for overlay in self._overlay_items:
            if overlay.contains(scene_pos):
                self.block_hovered.emit(overlay.block.index)
                break

        super().mouseMoveEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self._roi_mode and event.button() == Qt.MouseButton.LeftButton:
            self._roi_start = self.mapToScene(event.pos())
            return

        scene_pos = self.mapToScene(event.pos())
        for overlay in self._overlay_items:
            if overlay.contains(scene_pos):
                self.block_clicked.emit(overlay.block.index)
                return

        super().mousePressEvent(event)

    def _clear_overlays(self) -> None:
        for item in self._overlay_items + self._index_labels:
            self._scene.removeItem(item)
        self._overlay_items.clear()
        self._index_labels.clear()
