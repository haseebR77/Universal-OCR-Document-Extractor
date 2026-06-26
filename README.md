# Universal OCR Document Extractor

A professional desktop OCR application built with **Python** and **PyQt6**. Designed with an industrial computer-vision workflow in mind — clean dark UI, three-panel layout, live image inspection, and structured text extraction.

Extract text from images, PDFs, and live camera feeds. Visualize detections with confidence-coded bounding boxes, analyze results in a tabbed panel, and export to multiple formats.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![PyQt6](https://img.shields.io/badge/PyQt6-6.6%2B-green)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

---

## Features

### OCR & Document Processing
- **Dual OCR engines** — Tesseract (default) and EasyOCR (optional GPU)
- **Multi-format input** — PNG, JPG, JPEG, BMP, TIFF, WEBP, GIF, PDF
- **Background processing** — OCR runs on a worker thread; UI stays responsive
- **Confidence overlays** — Color-coded bounding boxes (green / yellow / red)
- **Interactive linking** — Click text in the results panel to highlight the matching region on the image

### Image Viewer
- Zoom, pan, rotate, and fit-to-screen
- Drag-and-drop file loading
- ROI drawing and numbered text-block overlays
- Live mouse coordinates and zoom percentage in the status bar

### Analysis Panel
| Tab | Description |
|-----|-------------|
| **Detected Text** | All OCR blocks with confidence scores |
| **Structured Info** | Emails, phone numbers, dates, URLs, amounts |
| **OCR Statistics** | Words, lines, timing, memory, CPU/GPU usage |
| **Processing Log** | Step-by-step OCR pipeline log |
| **Confidence** | Results grouped by confidence level |

### Image Preprocessing
Optional real-time adjustments before OCR:
- Brightness, contrast, sharpness, noise reduction
- Threshold, gamma, rotation, perspective correction

### Export
- TXT, JSON, CSV, Excel (`.xlsx`), PDF, Searchable PDF
- Configurable default export location and format

### Additional
- Live webcam capture with snapshot history
- Batch file queue (process multiple files)
- Persistent settings and recent-files list
- Non-intrusive toast notifications

---

## Screenshots

> Add screenshots of the main window, OCR results, and export dialog here after running the app.

---

## Requirements

### System
- **OS:** Windows 10/11 (primary), Linux and macOS supported with minor setup changes
- **Python:** 3.10 or newer
- **Tesseract OCR:** Required for the default engine

### Python Packages
All listed in `requirements.txt`:
- PyQt6, OpenCV, NumPy, Pillow, pytesseract, psutil
- openpyxl, reportlab, PyMuPDF
- easyocr (optional, for the EasyOCR engine)

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/haseebR77/Universal-OCR-Document-Extractor.git
cd Universal-OCR-Document-Extractor
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Install Tesseract OCR

**Windows (winget):**
```powershell
winget install UB-Mannheim.TesseractOCR
```

**Windows (manual):** Download from [UB Mannheim Tesseract builds](https://github.com/UB-Mannheim/tesseract/wiki)

**Ubuntu / Debian:**
```bash
sudo apt install tesseract-ocr
```

**macOS:**
```bash
brew install tesseract
```

Verify installation:
```bash
tesseract --version
```

The application auto-detects Tesseract at `C:\Program Files\Tesseract-OCR\tesseract.exe` on Windows even if it is not on your PATH.

---

## Usage

### Start the application

```bash
python main.py
```

The terminal will remain active while the app is open. Close the application window to exit.

### Quick workflow

1. **Open an image** — Toolbar **Open**, sidebar **Upload Image**, or `Ctrl+O`
2. **Run OCR** — Click **Run OCR** or press `F5`
3. **Review results** — Check the right-hand analysis panel
4. **Export** — `Ctrl+E` or toolbar **Export**

### Image viewer controls

| Action | Input |
|--------|-------|
| Zoom in / out | Mouse wheel |
| Pan | Click and drag |
| Fit to screen | View menu → Fit to Screen |
| Rotate 90° | View menu → Rotate 90° |
| Load file | Drag and drop onto the viewer |

### Keyboard shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+O` | Open image |
| `Ctrl+Shift+O` | Open PDF |
| `F5` | Run OCR |
| `Escape` | Stop OCR |
| `Ctrl+E` | Export results |
| `Ctrl+P` | Toggle preprocessing panel |
| `Ctrl+,` | Settings |
| `F1` | Help / About |

---

## Project Structure

```
Universal_OCR_Document_Extractor/
├── main.py                     # Application entry point
├── requirements.txt
├── config/
│   └── settings.py             # User preferences and theme
├── core/
│   ├── ocr_engine.py           # Tesseract & EasyOCR backends
│   ├── image_processor.py      # Preprocessing pipeline
│   ├── export_manager.py       # Multi-format export
│   └── camera_manager.py       # Webcam capture
├── models/
│   └── ocr_result.py           # OCR data models
├── viewmodels/
│   └── main_viewmodel.py       # UI ↔ business logic bridge
├── views/
│   ├── main_window.py          # Main application window
│   ├── widgets/                # Sidebar, toolbar, image viewer, etc.
│   └── styles/theme.qss        # Dark industrial theme
├── workers/
│   └── ocr_worker.py           # Background OCR thread
└── utils/
    ├── file_dialogs.py         # Cross-platform file pickers
    ├── notifications.py        # Toast notifications
    ├── tesseract_setup.py      # Tesseract auto-detection
    └── logger.py               # Application logging
```

---

## Architecture

The project follows an **MVVM** (Model–View–ViewModel) pattern:

```
┌─────────────┐   signals/slots   ┌──────────────────┐   calls   ┌─────────────┐
│    Views    │ ◄────────────────► │   ViewModel      │ ────────► │    Core     │
│  (PyQt6)    │                    │ (MainViewModel)  │           │ OCR, Image  │
└─────────────┘                    └──────────────────┘           └─────────────┘
                                           │
                                           ▼
                                    ┌─────────────┐
                                    │   Workers   │
                                    │  (QThread)  │
                                    └─────────────┘
```

- **Views** — Pure UI components; no business logic
- **ViewModel** — Coordinates state, emits signals to update the UI
- **Core** — OCR, image processing, export, camera
- **Workers** — Long-running OCR tasks off the main thread

---

## Configuration

Settings are stored per-user at:

```
~/.universal_ocr/
├── settings.json         # Engine, language, export defaults
├── recent_files.json     # Recently opened files
└── logs/                 # Daily application logs
```

Default export directory:

```
~/Documents/OCR_Exports/
```

Configure engine, language, GPU, confidence threshold, and export format via **Settings** (`Ctrl+,`).

---

## OCR Engines

| Engine | Pros | Notes |
|--------|------|-------|
| **Tesseract** | Fast, lightweight, widely supported | Requires Tesseract binary installed |
| **EasyOCR** | Strong on varied fonts and layouts | Larger download; enable GPU in Settings |

Supported languages (Settings): English, German, French, Spanish, Arabic.

---

## Troubleshooting

### `tesseract is not recognized`
Install Tesseract and restart your terminal. On Windows, the app will still find it at:
```
C:\Program Files\Tesseract-OCR\tesseract.exe
```

### File dialog does not appear when clicking Open
The dialog may open behind the main window. Use `Alt+Tab` to find it, or press `Ctrl+O`. The app uses an in-app file picker to avoid this on most systems.

### Image loads but looks blank or black-and-white
Open **Preprocess** (`Ctrl+P`) and set **Threshold** to `255` (disabled), then click **Reset**.

### OCR returns no text
- Use a clear, high-resolution image
- Try lowering the confidence threshold in Settings
- Switch OCR engine (Tesseract ↔ EasyOCR)
- Apply light contrast or brightness adjustment in the Preprocess panel

### `python main.py` — terminal does not return
This is expected. The terminal stays active while the GUI is running. Close the app window to get your prompt back.

---

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/my-feature`)
3. Commit your changes (`git commit -m "Add my feature"`)
4. Push to the branch (`git push origin feature/my-feature`)
5. Open a Pull Request

---

## License

This project is open source under the [MIT License](LICENSE).

---

## Author

**Haseeb** — [GitHub @haseebR77](https://github.com/haseebR77)

---

## Acknowledgments

- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract)
- [EasyOCR](https://github.com/JaidedAI/EasyOCR)
- [PyQt6](https://www.riverbankcomputing.com/software/pyqt/)
- [OpenCV](https://opencv.org/)
