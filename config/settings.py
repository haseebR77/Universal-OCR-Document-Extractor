"""Application configuration and persisted user preferences."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


APP_NAME = "Universal OCR Document Extractor"
APP_VERSION = "1.0.0"
ORG_NAME = "VisionLab"
CONFIG_DIR = Path.home() / ".universal_ocr"
CONFIG_FILE = CONFIG_DIR / "settings.json"
RECENT_FILES_FILE = CONFIG_DIR / "recent_files.json"
HISTORY_DIR = CONFIG_DIR / "history"
EXPORT_DEFAULT_DIR = Path.home() / "Documents" / "OCR_Exports"


@dataclass
class ThemeColors:
    background: str = "#202124"
    panel: str = "#2B2B2B"
    card: str = "#313335"
    accent: str = "#3A7AFE"
    success: str = "#34A853"
    warning: str = "#FBBC04"
    error: str = "#EA4335"
    text_primary: str = "#E8EAED"
    text_secondary: str = "#9AA0A6"
    border: str = "#3C4043"
    hover: str = "#3C4043"


@dataclass
class PreprocessingDefaults:
    brightness: int = 0
    contrast: int = 0
    sharpness: int = 0
    noise_reduction: int = 0
    threshold: int = 255
    gamma: float = 1.0
    rotation: int = 0
    perspective: int = 0


@dataclass
class AppSettings:
    ocr_engine: str = "Tesseract"
    language: str = "eng"
    use_gpu: bool = False
    theme: str = "dark"
    confidence_threshold: float = 0.5
    export_format: str = "JSON"
    save_location: str = str(EXPORT_DEFAULT_DIR)
    auto_save: bool = False
    recent_files_limit: int = 20
    preprocessing: PreprocessingDefaults = field(default_factory=PreprocessingDefaults)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AppSettings:
        prep = data.pop("preprocessing", {})
        settings = cls(**{k: v for k, v in data.items() if k != "preprocessing"})
        if prep:
            settings.preprocessing = PreprocessingDefaults(**prep)
        return settings


class SettingsManager:
    def __init__(self) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        HISTORY_DIR.mkdir(parents=True, exist_ok=True)
        EXPORT_DEFAULT_DIR.mkdir(parents=True, exist_ok=True)
        self.colors = ThemeColors()
        self.settings = self._load()

    def _load(self) -> AppSettings:
        if CONFIG_FILE.exists():
            try:
                with CONFIG_FILE.open("r", encoding="utf-8") as handle:
                    settings = AppSettings.from_dict(json.load(handle))
                    if settings.preprocessing.threshold < 200:
                        settings.preprocessing.threshold = 255
                    return settings
            except (json.JSONDecodeError, TypeError, ValueError):
                pass
        return AppSettings()

    def save(self) -> None:
        with CONFIG_FILE.open("w", encoding="utf-8") as handle:
            json.dump(self.settings.to_dict(), handle, indent=2)

    def load_recent_files(self) -> list[str]:
        if not RECENT_FILES_FILE.exists():
            return []
        try:
            with RECENT_FILES_FILE.open("r", encoding="utf-8") as handle:
                files = json.load(handle)
                return [f for f in files if Path(f).exists()]
        except (json.JSONDecodeError, TypeError):
            return []

    def add_recent_file(self, path: str) -> None:
        files = self.load_recent_files()
        if path in files:
            files.remove(path)
        files.insert(0, path)
        limit = self.settings.recent_files_limit
        files = files[:limit]
        with RECENT_FILES_FILE.open("w", encoding="utf-8") as handle:
            json.dump(files, handle, indent=2)
