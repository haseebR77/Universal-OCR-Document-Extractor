"""OCR engine abstraction with Tesseract and EasyOCR backends."""

from __future__ import annotations

import re
import time
from typing import Any

import cv2
import numpy as np
import psutil

from models.ocr_result import OCRResult, OCRStatistics, TableData, TextBlock


class OCREngine:
    ENGINES = ("Tesseract", "EasyOCR")

    def __init__(self, engine: str = "Tesseract", language: str = "eng", use_gpu: bool = False) -> None:
        self.engine_name = engine if engine in self.ENGINES else "Tesseract"
        self.language = language
        self.use_gpu = use_gpu
        self._easyocr_reader = None

    def configure(self, engine: str, language: str, use_gpu: bool) -> None:
        self.engine_name = engine if engine in self.ENGINES else self.engine_name
        self.language = language
        self.use_gpu = use_gpu
        if engine != "EasyOCR":
            self._easyocr_reader = None

    def run(
        self,
        image: np.ndarray,
        confidence_threshold: float = 0.5,
        log: list[str] | None = None,
    ) -> OCRResult:
        log = log if log is not None else []
        result = OCRResult(engine=self.engine_name)
        h, w = image.shape[:2]
        result.image_resolution = (w, h)

        process = psutil.Process()
        mem_before = process.memory_info().rss / (1024 * 1024)
        cpu_before = psutil.cpu_percent(interval=None)

        start = time.perf_counter()
        log.append(f"[{self._timestamp()}] Starting OCR with {self.engine_name}")

        if self.engine_name == "EasyOCR":
            blocks, recognition_ms = self._run_easyocr(image, confidence_threshold, log)
        else:
            blocks, recognition_ms = self._run_tesseract(image, confidence_threshold, log)

        result.blocks = blocks
        result.full_text = "\n".join(b.text for b in blocks)
        result.tables = self._detect_tables(blocks, w, h)
        result.structured = self._extract_structured(result.full_text, blocks)
        result.log_entries = log

        total_ms = (time.perf_counter() - start) * 1000
        mem_after = process.memory_info().rss / (1024 * 1024)
        cpu_after = psutil.cpu_percent(interval=None)

        stats = OCRStatistics(
            languages=[self._lang_display()],
            ocr_time_ms=total_ms,
            recognition_time_ms=recognition_ms,
            memory_usage_mb=max(0, mem_after - mem_before),
            cpu_usage_percent=max(cpu_before, cpu_after),
            gpu_usage_percent=100.0 if self.use_gpu and self.engine_name == "EasyOCR" else 0.0,
        )
        result.statistics = stats
        result.compute_statistics()
        log.append(f"[{self._timestamp()}] OCR complete: {len(blocks)} blocks, {total_ms:.0f}ms")
        return result

    def _run_tesseract(
        self,
        image: np.ndarray,
        threshold: float,
        log: list[str],
    ) -> tuple[list[TextBlock], float]:
        import pytesseract

        from utils.tesseract_setup import configure_tesseract

        if configure_tesseract() is None:
            raise RuntimeError(
                "Tesseract is not installed. Run: winget install UB-Mannheim.TesseractOCR"
            )

        start = time.perf_counter()
        lang = self._tesseract_lang()
        data = pytesseract.image_to_data(image, lang=lang, output_type=pytesseract.Output.DICT)
        blocks: list[TextBlock] = []
        idx = 1
        n = len(data["text"])

        for i in range(n):
            text = (data["text"][i] or "").strip()
            conf = float(data["conf"][i])
            if not text or conf < 0:
                continue
            confidence = conf / 100.0
            if confidence < threshold:
                continue
            x, y, bw, bh = data["left"][i], data["top"][i], data["width"][i], data["height"][i]
            block = TextBlock(
                index=idx,
                text=text,
                confidence=confidence,
                bbox=(x, y, x + bw, y + bh),
                polygon=[(x, y), (x + bw, y), (x + bw, y + bh), (x, y + bh)],
                line_id=data["line_num"][i],
                paragraph_id=data["par_num"][i],
            )
            blocks.append(block)
            idx += 1

        elapsed = (time.perf_counter() - start) * 1000
        log.append(f"[{self._timestamp()}] Tesseract: {len(blocks)} detections")
        return blocks, elapsed

    def _run_easyocr(
        self,
        image: np.ndarray,
        threshold: float,
        log: list[str],
    ) -> tuple[list[TextBlock], float]:
        import easyocr

        start = time.perf_counter()
        if self._easyocr_reader is None:
            langs = self._easyocr_langs()
            self._easyocr_reader = easyocr.Reader(langs, gpu=self.use_gpu)

        detections = self._easyocr_reader.readtext(image)
        blocks: list[TextBlock] = []
        for idx, (polygon, text, conf) in enumerate(detections, start=1):
            if conf < threshold or not text.strip():
                continue
            points = [(int(p[0]), int(p[1])) for p in polygon]
            xs = [p[0] for p in points]
            ys = [p[1] for p in points]
            bbox = (min(xs), min(ys), max(xs), max(ys))
            blocks.append(
                TextBlock(
                    index=idx,
                    text=text.strip(),
                    confidence=float(conf),
                    bbox=bbox,
                    polygon=points,
                    line_id=idx,
                    paragraph_id=idx,
                )
            )

        elapsed = (time.perf_counter() - start) * 1000
        log.append(f"[{self._timestamp()}] EasyOCR: {len(blocks)} detections")
        return blocks, elapsed

    def _detect_tables(self, blocks: list[TextBlock], width: int, height: int) -> list[TableData]:
        if len(blocks) < 4:
            return []

        rows: dict[int, list[TextBlock]] = {}
        for block in blocks:
            row_key = block.bbox[1] // max(20, height // 30)
            rows.setdefault(row_key, []).append(block)

        sorted_rows = sorted(rows.values(), key=lambda r: r[0].bbox[1])
        if len(sorted_rows) < 2:
            return []

        table_rows: list[list[str]] = []
        for row_blocks in sorted_rows:
            row_blocks.sort(key=lambda b: b.bbox[0])
            if len(row_blocks) >= 2:
                table_rows.append([b.text for b in row_blocks])

        if len(table_rows) < 2:
            return []

        headers = table_rows[0]
        data_rows = table_rows[1:]
        return [
            TableData(
                index=1,
                headers=headers,
                rows=data_rows,
                bbox=(0, 0, width, height),
            )
        ]

    def _extract_structured(self, text: str, blocks: list[TextBlock]) -> dict[str, Any]:
        structured: dict[str, Any] = {
            "languages": [self._lang_display()],
            "emails": re.findall(r"[\w.+-]+@[\w-]+\.[\w.-]+", text),
            "phones": re.findall(r"\+?[\d\s\-().]{7,}", text),
            "dates": re.findall(r"\b\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\b", text),
            "urls": re.findall(r"https?://[\w./?=&%-]+", text),
            "amounts": re.findall(r"[\$€£]?\s?\d+[.,]\d{2}", text),
            "block_count": len(blocks),
        }
        return structured

    def _tesseract_lang(self) -> str:
        mapping = {"eng": "eng", "deu": "deu", "fra": "fra", "spa": "spa", "ara": "ara"}
        return mapping.get(self.language, self.language)

    def _easyocr_langs(self) -> list[str]:
        mapping = {"eng": "en", "deu": "de", "fra": "fr", "spa": "es", "ara": "ar"}
        return [mapping.get(self.language, "en")]

    def _lang_display(self) -> str:
        names = {"eng": "English", "deu": "German", "fra": "French", "spa": "Spanish", "ara": "Arabic"}
        return names.get(self.language, self.language)

    @staticmethod
    def _timestamp() -> str:
        return time.strftime("%H:%M:%S")
