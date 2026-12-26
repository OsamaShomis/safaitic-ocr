"""خط معالجة صور مرن لنقوش الصفائية.

لا يفرض هذا الملف جميع التحويلات؛ لأن النقوش الصخرية قد تفقد تفاصيلها
عند استخدام الثنائية أو Canny أو الإغلاق المورفولوجي بصورة غير مناسبة.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np


@dataclass(frozen=True)
class PreprocessingConfig:
    variant: str = "original"
    save_intermediate: bool = True
    clahe_clip_limit: float = 2.0
    clahe_grid_size: int = 8
    sauvola_window: int = 25
    sauvola_k: float = 0.2


class SafaiticPreprocessor:
    """ينتج نسخًا قابلة للمقارنة من الصورة نفسها."""

    def __init__(self, config: PreprocessingConfig | None = None) -> None:
        self.config = config or PreprocessingConfig()

    @staticmethod
    def grayscale(image: np.ndarray) -> np.ndarray:
        """يحافظ على تفاصيل الصورة ويحولها إلى قناة رمادية."""
        if image.ndim == 2:
            return image
        return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    def contrast(self, image: np.ndarray) -> np.ndarray:
        """يحسن التباين محليًا دون تغيير أبعاد الصورة."""
        gray = self.grayscale(image)
        clahe = cv2.createCLAHE(
            clipLimit=self.config.clahe_clip_limit,
            tileGridSize=(self.config.clahe_grid_size, self.config.clahe_grid_size),
        )
        return clahe.apply(gray)

    @staticmethod
    def illumination(image: np.ndarray, blur_size: int = 31) -> np.ndarray:
        """يخفف اختلاف الإضاءة مع إبقاء الصورة الأصلية محفوظة خارج الدالة."""
        gray = SafaiticPreprocessor.grayscale(image).astype(np.float32)
        background = cv2.GaussianBlur(gray, (blur_size, blur_size), 0)
        corrected = cv2.divide(gray, background + 1.0, scale=180.0)
        return np.clip(corrected, 0, 255).astype(np.uint8)

    def sauvola_like(self, image: np.ndarray) -> np.ndarray:
        """ثنائية تكيفية تقريبية للتجارب، وليست بديلًا عن فحص الخبير."""
        gray = self.grayscale(image)
        mean = cv2.boxFilter(gray.astype(np.float32), -1, (self.config.sauvola_window, self.config.sauvola_window))
        threshold = mean * (1.0 + self.config.sauvola_k * (gray.astype(np.float32) / 255.0 - 1.0))
        return ((gray > threshold) * 255).astype(np.uint8)

    def transform(self, image: np.ndarray) -> np.ndarray:
        """يطبق variant واحدًا واضحًا بدل سلسلة غير قابلة للتشخيص."""
        variant = self.config.variant
        if variant == "original":
            return image.copy()
        if variant == "grayscale":
            return self.grayscale(image)
        if variant == "contrast":
            return self.contrast(image)
        if variant == "illumination":
            return self.illumination(image)
        if variant == "sauvola":
            return self.sauvola_like(image)
        raise ValueError(f"معالجة غير معروفة: {variant}")

    def save(self, image: np.ndarray, output_path: str | Path) -> None:
        """يحفظ المخرج مع إنشاء المجلد، ويبلغ عن فشل الحفظ بوضوح."""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if not cv2.imwrite(str(output_path), image):
            raise IOError(f"تعذر حفظ الصورة: {output_path}")
