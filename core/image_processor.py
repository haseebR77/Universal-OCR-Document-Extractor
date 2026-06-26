"""Image preprocessing pipeline with real-time parameter application."""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np


@dataclass
class PreprocessParams:
    brightness: int = 0
    contrast: int = 0
    sharpness: int = 0
    noise_reduction: int = 0
    threshold: int = 255
    gamma: float = 1.0
    rotation: int = 0
    perspective: int = 0


class ImageProcessor:
    def apply(self, image: np.ndarray, params: PreprocessParams) -> tuple[np.ndarray, float]:
        start = time.perf_counter()
        if image is None or image.size == 0:
            return image, 0.0

        result = image.copy()
        if len(result.shape) == 2:
            result = cv2.cvtColor(result, cv2.COLOR_GRAY2BGR)

        if params.brightness != 0:
            result = cv2.convertScaleAbs(result, alpha=1.0, beta=params.brightness)

        if params.contrast != 0:
            factor = 1.0 + params.contrast / 100.0
            result = cv2.convertScaleAbs(result, alpha=factor, beta=0)

        if params.gamma != 1.0:
            inv_gamma = 1.0 / max(params.gamma, 0.01)
            table = np.array(
                [((i / 255.0) ** inv_gamma) * 255 for i in range(256)],
                dtype=np.uint8,
            )
            result = cv2.LUT(result, table)

        if params.sharpness > 0:
            kernel = np.array(
                [[0, -1, 0], [-1, 5 + params.sharpness // 10, -1], [0, -1, 0]],
                dtype=np.float32,
            )
            result = cv2.filter2D(result, -1, kernel)

        if params.noise_reduction > 0:
            ksize = max(3, params.noise_reduction // 5 * 2 + 1)
            result = cv2.GaussianBlur(result, (ksize, ksize), 0)

        if params.rotation != 0:
            h, w = result.shape[:2]
            center = (w // 2, h // 2)
            matrix = cv2.getRotationMatrix2D(center, params.rotation, 1.0)
            result = cv2.warpAffine(result, matrix, (w, h), borderMode=cv2.BORDER_REPLICATE)

        if params.perspective != 0:
            h, w = result.shape[:2]
            offset = int(params.perspective * w / 200)
            src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
            dst = np.float32([[offset, 0], [w - offset, 0], [w, h], [0, h]])
            matrix = cv2.getPerspectiveTransform(src, dst)
            result = cv2.warpPerspective(result, matrix, (w, h))

        gray = cv2.cvtColor(result, cv2.COLOR_BGR2GRAY)
        if params.threshold < 255:
            _, thresh = cv2.threshold(gray, params.threshold, 255, cv2.THRESH_BINARY)
            result = cv2.cvtColor(thresh, cv2.COLOR_GRAY2BGR)

        elapsed_ms = (time.perf_counter() - start) * 1000
        return result, elapsed_ms

    @staticmethod
    def load_image(path: str) -> np.ndarray | None:
        file_path = Path(path)
        if not file_path.is_file():
            return None

        path_str = str(file_path)

        try:
            data = np.fromfile(path_str, dtype=np.uint8)
            if data.size > 0:
                image = cv2.imdecode(data, cv2.IMREAD_COLOR)
                if image is not None and image.size > 0:
                    return image
        except OSError:
            pass

        try:
            from PIL import Image

            with Image.open(path_str) as pil_img:
                pil_img = pil_img.convert("RGB")
                rgb = np.asarray(pil_img)
                return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        except Exception:
            pass

        image = cv2.imread(path_str, cv2.IMREAD_COLOR)
        if image is not None and image.size > 0:
            return image

        return None

    @staticmethod
    def load_pdf_first_page(path: str) -> np.ndarray | None:
        try:
            import fitz

            doc = fitz.open(path)
            page = doc[0]
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
            img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
            if pix.n == 4:
                img = cv2.cvtColor(img, cv2.COLOR_RGBA2BGR)
            doc.close()
            return img
        except Exception:
            return None
