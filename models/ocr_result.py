"""Data models for OCR output and structured extraction."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class TextBlock:
    index: int
    text: str
    confidence: float
    bbox: tuple[int, int, int, int]
    polygon: list[tuple[int, int]] = field(default_factory=list)
    line_id: int = 0
    paragraph_id: int = 0

    @property
    def x(self) -> int:
        return self.bbox[0]

    @property
    def y(self) -> int:
        return self.bbox[1]

    @property
    def width(self) -> int:
        return self.bbox[2] - self.bbox[0]

    @property
    def height(self) -> int:
        return self.bbox[3] - self.bbox[1]


@dataclass
class TableData:
    index: int
    headers: list[str]
    rows: list[list[str]]
    bbox: tuple[int, int, int, int] = (0, 0, 0, 0)


@dataclass
class OCRStatistics:
    characters: int = 0
    words: int = 0
    lines: int = 0
    paragraphs: int = 0
    tables: int = 0
    languages: list[str] = field(default_factory=list)
    average_confidence: float = 0.0
    ocr_time_ms: float = 0.0
    preprocessing_time_ms: float = 0.0
    recognition_time_ms: float = 0.0
    memory_usage_mb: float = 0.0
    gpu_usage_percent: float = 0.0
    cpu_usage_percent: float = 0.0


@dataclass
class OCRResult:
    blocks: list[TextBlock] = field(default_factory=list)
    tables: list[TableData] = field(default_factory=list)
    full_text: str = ""
    structured: dict[str, Any] = field(default_factory=dict)
    statistics: OCRStatistics = field(default_factory=OCRStatistics)
    engine: str = "Tesseract"
    image_resolution: tuple[int, int] = (0, 0)
    log_entries: list[str] = field(default_factory=list)

    def compute_statistics(self) -> None:
        stats = self.statistics
        stats.characters = len(self.full_text.replace("\n", "").replace(" ", ""))
        stats.words = len(self.full_text.split())
        stats.lines = self.full_text.count("\n") + (1 if self.full_text else 0)
        stats.paragraphs = len({b.paragraph_id for b in self.blocks}) if self.blocks else 0
        stats.tables = len(self.tables)
        if self.blocks:
            stats.average_confidence = sum(b.confidence for b in self.blocks) / len(self.blocks)
        stats.languages = list({lang for lang in self.structured.get("languages", []) if lang})
