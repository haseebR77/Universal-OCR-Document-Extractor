"""Export OCR results to multiple formats."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Callable

from models.ocr_result import OCRResult


class ExportManager:
  FORMATS = ("TXT", "JSON", "CSV", "Excel", "PDF", "Searchable PDF")

  def export(
      self,
      result: OCRResult,
      path: str,
      fmt: str,
      progress_callback: Callable[[int], None] | None = None,
  ) -> None:
      fmt = fmt.upper()
      path_obj = Path(path)
      path_obj.parent.mkdir(parents=True, exist_ok=True)

      steps = 5
      if progress_callback:
          progress_callback(10)

      if fmt == "TXT":
          self._export_txt(result, path_obj)
      elif fmt == "JSON":
          self._export_json(result, path_obj)
      elif fmt == "CSV":
          self._export_csv(result, path_obj)
      elif fmt == "EXCEL":
          self._export_excel(result, path_obj)
      elif fmt in ("PDF", "SEARCHABLE PDF"):
          self._export_pdf(result, path_obj, searchable=fmt == "SEARCHABLE PDF")
      else:
          raise ValueError(f"Unsupported format: {fmt}")

      if progress_callback:
          for i in range(2, steps + 1):
              progress_callback(int(i / steps * 100))

  def _export_txt(self, result: OCRResult, path: Path) -> None:
      path.write_text(result.full_text, encoding="utf-8")

  def _export_json(self, result: OCRResult, path: Path) -> None:
      data = {
          "text": result.full_text,
          "engine": result.engine,
          "resolution": list(result.image_resolution),
          "statistics": {
              "characters": result.statistics.characters,
              "words": result.statistics.words,
              "lines": result.statistics.lines,
              "average_confidence": result.statistics.average_confidence,
          },
          "blocks": [
              {
                  "index": b.index,
                  "text": b.text,
                  "confidence": b.confidence,
                  "bbox": list(b.bbox),
              }
              for b in result.blocks
          ],
          "structured": result.structured,
          "tables": [
              {"headers": t.headers, "rows": t.rows}
              for t in result.tables
          ],
      }
      path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

  def _export_csv(self, result: OCRResult, path: Path) -> None:
      with path.open("w", newline="", encoding="utf-8") as handle:
          writer = csv.writer(handle)
          writer.writerow(["Index", "Text", "Confidence", "X1", "Y1", "X2", "Y2"])
          for block in result.blocks:
              writer.writerow(
                  [block.index, block.text, f"{block.confidence:.3f}", *block.bbox]
              )

  def _export_excel(self, result: OCRResult, path: Path) -> None:
      from openpyxl import Workbook

      wb = Workbook()
      ws = wb.active
      ws.title = "OCR Results"
      ws.append(["Index", "Text", "Confidence", "X1", "Y1", "X2", "Y2"])
      for block in result.blocks:
          ws.append([block.index, block.text, block.confidence, *block.bbox])

      if result.tables:
          for i, table in enumerate(result.tables, start=1):
              sheet = wb.create_sheet(f"Table {i}")
              sheet.append(table.headers)
              for row in table.rows:
                  sheet.append(row)

      wb.save(path)

  def _export_pdf(self, result: OCRResult, path: Path, searchable: bool = False) -> None:
      from reportlab.lib.pagesizes import letter
      from reportlab.pdfgen import canvas

      c = canvas.Canvas(str(path), pagesize=letter)
      width, height = letter
      y = height - 50
      c.setFont("Helvetica", 10)
      c.drawString(50, y, f"OCR Export — Engine: {result.engine}")
      y -= 20
      for line in result.full_text.split("\n"):
          if y < 50:
              c.showPage()
              y = height - 50
              c.setFont("Helvetica", 10)
          c.drawString(50, y, line[:120])
          y -= 14
      c.save()

      if searchable and result.blocks:
          self._append_ocr_layer(path, result)

  def _append_ocr_layer(self, path: Path, result: OCRResult) -> None:
      try:
          import fitz

          doc = fitz.open(str(path))
          page = doc[0]
          for block in result.blocks:
              rect = fitz.Rect(*block.bbox)
              page.insert_text(rect.tl, block.text, fontsize=8, render_mode=3)
          doc.save(str(path), incremental=True, encryption=fitz.PDF_ENCRYPT_KEEP)
          doc.close()
      except Exception:
          pass
