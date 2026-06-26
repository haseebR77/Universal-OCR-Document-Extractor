"""Interactive table viewer for extracted table data."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QGuiApplication
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from models.ocr_result import TableData


class TableViewer(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._tables: list[TableData] = []
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        search_row = QHBoxLayout()
        self._search = QLineEdit()
        self._search.setPlaceholderText("Search table...")
        self._search.textChanged.connect(self._filter_table)
        search_row.addWidget(self._search)
        layout.addLayout(search_row)

        self._table = QTableWidget()
        self._table.setSortingEnabled(True)
        self._table.setAlternatingRowColors(True)
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._table.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)

        copy_action = QAction("Copy Cell", self)
        copy_action.triggered.connect(self._copy_cell)
        self._table.addAction(copy_action)

        layout.addWidget(self._table)

    def set_tables(self, tables: list[TableData]) -> None:
        self._tables = tables
        if not tables:
            self._table.clear()
            self._table.setRowCount(0)
            self._table.setColumnCount(0)
            return
        self._display_table(tables[0])

    def _display_table(self, table: TableData) -> None:
        self._table.clear()
        self._table.setColumnCount(len(table.headers))
        self._table.setHorizontalHeaderLabels(table.headers)
        self._table.setRowCount(len(table.rows))

        for row_idx, row in enumerate(table.rows):
            for col_idx, cell in enumerate(row):
                item = QTableWidgetItem(cell)
                self._table.setItem(row_idx, col_idx, item)

    def _filter_table(self, text: str) -> None:
        text = text.lower()
        for row in range(self._table.rowCount()):
            match = False
            for col in range(self._table.columnCount()):
                item = self._table.item(row, col)
                if item and text in item.text().lower():
                    match = True
                    break
            self._table.setRowHidden(row, bool(text) and not match)

    def _copy_cell(self) -> None:
        item = self._table.currentItem()
        if item:
            QGuiApplication.clipboard().setText(item.text())
