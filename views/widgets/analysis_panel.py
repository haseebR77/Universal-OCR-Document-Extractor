"""Right analysis panel with tabbed OCR results."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QScrollArea,
    QSizePolicy,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from models.ocr_result import OCRResult, TextBlock


class StatCard(QFrame):
    def __init__(self, label: str, value: str = "—", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("statCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        self._value = QLabel(value)
        self._value.setObjectName("statValue")
        self._label = QLabel(label)
        self._label.setObjectName("statLabel")
        layout.addWidget(self._value)
        layout.addWidget(self._label)

    def set_value(self, value: str) -> None:
        self._value.setText(value)


class ExpandableSection(QWidget):
    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 4)
        layout.setSpacing(2)

        self._header = QLabel(f"▾ {title}")
        self._header.setStyleSheet(
            "color: #9AA0A6; font-weight: 600; font-size: 11px; padding: 4px 0;"
        )
        self._header.setCursor(Qt.CursorShape.PointingHandCursor)
        layout.addWidget(self._header)

        self._content = QWidget()
        self._content_layout = QVBoxLayout(self._content)
        self._content_layout.setContentsMargins(8, 0, 0, 0)
        layout.addWidget(self._content)

        self._expanded = True
        self._header.mousePressEvent = self._toggle  # type: ignore[method-assign]

    def add_widget(self, widget: QWidget) -> None:
        self._content_layout.addWidget(widget)

    def _toggle(self, event) -> None:
        self._expanded = not self._expanded
        self._content.setVisible(self._expanded)
        title = self._header.text()[2:]
        arrow = "▾" if self._expanded else "▸"
        self._header.setText(f"{arrow} {title}")


class AnalysisPanel(QTabWidget):
    block_selected = pyqtSignal(int)
    block_hovered = pyqtSignal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumWidth(280)
        self._result: OCRResult | None = None
        self._build_tabs()

    def _build_tabs(self) -> None:
        self._text_tab = self._create_text_tab()
        self._structured_tab = self._create_structured_tab()
        self._stats_tab = self._create_stats_tab()
        self._log_tab = self._create_log_tab()
        self._confidence_tab = self._create_confidence_tab()

        self.addTab(self._text_tab, "Detected Text")
        self.addTab(self._structured_tab, "Structured Info")
        self.addTab(self._stats_tab, "OCR Statistics")
        self.addTab(self._log_tab, "Processing Log")
        self.addTab(self._confidence_tab, "Confidence")

    def _create_text_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(4, 4, 4, 4)

        self._text_tree = QTreeWidget()
        self._text_tree.setHeaderLabels(["#", "Text", "Conf."])
        self._text_tree.setColumnWidth(0, 30)
        self._text_tree.setColumnWidth(2, 50)
        self._text_tree.setRootIsDecorated(False)
        self._text_tree.itemClicked.connect(self._on_text_clicked)
        self._text_tree.itemEntered.connect(self._on_text_hovered)
        layout.addWidget(self._text_tree)
        return widget

    def _create_structured_tab(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        self._structured_layout = QVBoxLayout(container)
        self._structured_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(container)
        return scroll

    def _create_stats_tab(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        grid = QGridLayout(container)
        grid.setSpacing(6)

        self._stat_cards = {
            "characters": StatCard("Characters"),
            "words": StatCard("Words"),
            "lines": StatCard("Lines"),
            "paragraphs": StatCard("Paragraphs"),
            "tables": StatCard("Tables"),
            "languages": StatCard("Languages"),
            "avg_conf": StatCard("Avg Confidence"),
            "ocr_time": StatCard("OCR Time"),
            "prep_time": StatCard("Preprocess"),
            "recog_time": StatCard("Recognition"),
            "memory": StatCard("Memory"),
            "gpu": StatCard("GPU"),
            "cpu": StatCard("CPU"),
        }

        keys = list(self._stat_cards.keys())
        for i, key in enumerate(keys):
            grid.addWidget(self._stat_cards[key], i // 2, i % 2)

        scroll.setWidget(container)
        return scroll

    def _create_log_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        self._log_view = QPlainTextEdit()
        self._log_view.setReadOnly(True)
        self._log_view.setMaximumBlockCount(500)
        layout.addWidget(self._log_view)
        return widget

    def _create_confidence_tab(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        self._confidence_layout = QVBoxLayout(container)
        self._confidence_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(container)
        return scroll

    def set_result(self, result: OCRResult | None) -> None:
        self._result = result
        self._update_text_tab()
        self._update_structured_tab()
        self._update_stats_tab()
        self._update_log_tab()
        self._update_confidence_tab()

    def append_log(self, message: str) -> None:
        self._log_view.appendPlainText(message)

    def _update_text_tab(self) -> None:
        self._text_tree.clear()
        if not self._result:
            return
        for block in self._result.blocks:
            item = QTreeWidgetItem(
                [str(block.index), block.text, f"{block.confidence * 100:.0f}%"]
            )
            item.setData(0, Qt.ItemDataRole.UserRole, block.index)
            self._text_tree.addTopLevelItem(item)

    def _update_structured_tab(self) -> None:
        while self._structured_layout.count():
            child = self._structured_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        if not self._result:
            return

        for key, value in self._result.structured.items():
            section = ExpandableSection(key.replace("_", " ").title())
            if isinstance(value, list):
                text = "\n".join(str(v) for v in value) if value else "None detected"
            else:
                text = str(value)
            label = QLabel(text)
            label.setWordWrap(True)
            label.setStyleSheet("color: #E8EAED; padding: 4px;")
            section.add_widget(label)
            self._structured_layout.addWidget(section)

    def _update_stats_tab(self) -> None:
        if not self._result:
            return
        s = self._result.statistics
        self._stat_cards["characters"].set_value(str(s.characters))
        self._stat_cards["words"].set_value(str(s.words))
        self._stat_cards["lines"].set_value(str(s.lines))
        self._stat_cards["paragraphs"].set_value(str(s.paragraphs))
        self._stat_cards["tables"].set_value(str(s.tables))
        self._stat_cards["languages"].set_value(", ".join(s.languages) or "—")
        self._stat_cards["avg_conf"].set_value(f"{s.average_confidence * 100:.1f}%")
        self._stat_cards["ocr_time"].set_value(f"{s.ocr_time_ms:.0f} ms")
        self._stat_cards["prep_time"].set_value(f"{s.preprocessing_time_ms:.0f} ms")
        self._stat_cards["recog_time"].set_value(f"{s.recognition_time_ms:.0f} ms")
        self._stat_cards["memory"].set_value(f"{s.memory_usage_mb:.1f} MB")
        self._stat_cards["gpu"].set_value(f"{s.gpu_usage_percent:.0f}%")
        self._stat_cards["cpu"].set_value(f"{s.cpu_usage_percent:.0f}%")

    def _update_log_tab(self) -> None:
        self._log_view.clear()
        if self._result:
            for entry in self._result.log_entries:
                self._log_view.appendPlainText(entry)

    def _update_confidence_tab(self) -> None:
        while self._confidence_layout.count():
            child = self._confidence_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        if not self._result:
            return

        ranges = [
            ("High (≥80%)", 0.8, "#34A853"),
            ("Medium (50–79%)", 0.5, "#FBBC04"),
            ("Low (<50%)", 0.0, "#EA4335"),
        ]

        for label, min_conf, color in ranges:
            if label.startswith("Medium"):
                blocks = [b for b in self._result.blocks if 0.5 <= b.confidence < 0.8]
            elif label.startswith("High"):
                blocks = [b for b in self._result.blocks if b.confidence >= 0.8]
            else:
                blocks = [b for b in self._result.blocks if b.confidence < 0.5]

            section = ExpandableSection(f"{label} ({len(blocks)})")
            for block in blocks[:20]:
                row = QHBoxLayout()
                idx_label = QLabel(f"#{block.index}")
                idx_label.setFixedWidth(30)
                idx_label.setStyleSheet(f"color: {color};")
                text_label = QLabel(block.text[:60])
                text_label.setStyleSheet("color: #E8EAED;")
                conf_label = QLabel(f"{block.confidence * 100:.0f}%")
                conf_label.setStyleSheet(f"color: {color};")
                conf_label.setFixedWidth(40)

                row_widget = QWidget()
                row_widget.setLayout(row)
                row.addWidget(idx_label)
                row.addWidget(text_label, stretch=1)
                row.addWidget(conf_label)
                section.add_widget(row_widget)

            self._confidence_layout.addWidget(section)

    def _on_text_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        index = item.data(0, Qt.ItemDataRole.UserRole)
        if index:
            self.block_selected.emit(index)

    def _on_text_hovered(self, item: QTreeWidgetItem, column: int) -> None:
        index = item.data(0, Qt.ItemDataRole.UserRole)
        if index:
            self.block_hovered.emit(index)

    def highlight_block(self, index: int) -> None:
        for i in range(self._text_tree.topLevelItemCount()):
            item = self._text_tree.topLevelItem(i)
            if item.data(0, Qt.ItemDataRole.UserRole) == index:
                self._text_tree.setCurrentItem(item)
                break
