# -*- coding: utf-8 -*-
import cv2
import numpy as np
from skimage.filters import threshold_sauvola

class MongolianPreprocessor:
    def __init__(self, config=None):
        self.config = config

    def to_grayscale(self, image):
        """1. تحويل الصورة إلى تدرج الرمادي"""
        if len(image.shape) == 3:
            return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        return image

    def remove_noise_bilateral(self, image):
        """2. إزالة ضوضاء الحجر باستخدام Bilateral Filter (يحافظ على الحواف)"""
        # d=9: قطر البكسل المحيط، sigmaColor=75، sigmaSpace=75
        return cv2.bilateralFilter(image, d=9, sigmaColor=75, sigmaSpace=75)

    def enhance_contrast_clahe(self, image):
        """3. تحسين التباين باستخدام CLAHE (Contrast Limited Adaptive Histogram Equalization)"""
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        return clahe.apply(image)

    def remove_texture_fft(self, image):
        """4. إزالة الأنماط المتكررة (نسيج الحجر) في نطاق الترددات (FFT)"""
        # نقوم بتحويل فورييه السريع للمصفوفة الثنائية
        dft = np.fft.fft2(image)
        dft_shift = np.fft.fftshift(dft)
        
        # إنشاء قناع مرشح لتمرير الترددات العالية/المنخفضة
        rows, cols = image.shape
        crow, ccol = rows // 2, cols // 2
        
        # إنشاء قناع دائري لحظر الترددات التي تمثل نسيج الحجر المتكرر
        mask = np.ones((rows, cols), np.uint8)
        r = 10 # نصف قطر مرشح إيقاف النطاق
        cv2.circle(mask, (ccol, crow), r, 0, -1)
        
        # تطبيق القناع وإعادة التحويل العكسي
        fshift = dft_shift * mask
        f_ishift = np.fft.ifftshift(fshift)
        img_back = np.fft.ifft2(f_ishift)
        img_back = np.abs(img_back)
        
        # تطبيع النتيجة إلى نطاق 0-255
        cv2.normalize(img_back, img_back, 0, 255, cv2.NORM_MINMAX)
        return img_back.astype(np.uint8)

    def remove_shadow_retinex(self, image):
        """5. إزالة الظلال ثلاثية الأبعاد الناتجة عن النحت باستخدام Multi-Scale Retinex (MSR) مبسط"""
        # نقوم بتطبيق Gaussian Blur بمقاييس مختلفة وطرح اللوغاريتمات لمحاكاة Retinex
        scales = [15, 80, 250]
        img_log = np.log1p(image.astype(np.float32))
        
        msr = np.zeros_like(img_log)
        for scale in scales:
            blur = cv2.GaussianBlur(image, (0, 0), scale)
            blur_log = np.log1p(blur.astype(np.float32))
            msr += (img_log - blur_log)
            
        msr = msr / len(scales)
        
        # إعادة التطبيع إلى نطاق 0-255
        msr_norm = cv2.normalize(msr, None, 0, 255, cv2.NORM_MINMAX)
        return msr_norm.astype(np.uint8)

    def binarize_sauvola(self, image, window_size=25, k=0.2):
        """6. ثنائية Sauvola التكيفية المخصصة لمعالجة صور المستندات القديمة والتآكل الحجري"""
        # حساب العتبة باستخدام Sauvola من مكتبة skimage
        thresh = threshold_sauvola(image, window_size=window_size, k=k)
        binary = (image > thresh) * 255
        return binary.astype(np.uint8)

    def morphological_closing(self, image, kernel_size=3):
        """7. وصل الأجزاء المكسورة من الأحرف باستخدام Morphological Closing"""
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (kernel_size, kernel_size))
        return cv2.morphologyEx(image, cv2.MORPH_CLOSE, kernel)

    def detect_edges_canny(self, image, threshold1=50, threshold2=150):
        """8. تعزيز الحواف وتحديد خطوط الحروف باستخدام Canny Edge Detection"""
        return cv2.Canny(image, threshold1, threshold2)

    def deskew_hough(self, image):
        """9. تصحيح زاوية تصوير النقوش (Deskewing) باستخدام تحويل هاف (Hough Transform)"""
        # نستخدم الكشف عن الحواف لحساب زاوية الخطوط السائدة
        edges = cv2.Canny(image, 50, 150, apertureSize=3)
        lines = cv2.HoughLinesP(edges, 1, np.pi/180, 100, minLineLength=100, maxLineGap=10)
        
        if lines is not None:
            angles = []
            for line in lines:
                x1, y1, x2, y2 = line[0]
                angle = np.arctan2(y2 - y1, x2 - x1) * 180 / np.pi
                if -45 < angle < 45: # تصفية الزوايا الكبيرة جداً
                    angles.append(angle)
            
            if angles:
                median_angle = np.median(angles)
                # تدوير الصورة بالزاوية المتوسطة لتصحيح الانحراف
                (h, w) = image.shape[:2]
                center = (w // 2, h // 2)
                M = cv2.getRotationMatrix2D(center, median_angle, 1.0)
                rotated = cv2.warpAffine(image, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
                return rotated
                
        return image

    def preprocess_pipeline(self, image):
        """
        تشغيل خط أنابيب المعالجة الكامل المكون من 9 مراحل
        """
        # [1] Grayscale
        x = self.to_grayscale(image)
        # [2] Noise reduction
        x = self.remove_noise_bilateral(x)
        # [3] Contrast enhancement
        x = self.enhance_contrast_clahe(x)
        # [4] FFT noise removal
        x = self.remove_texture_fft(x)
        # [5] Retinex shadow removal
        x = self.remove_shadow_retinex(x)
        # [6] Sauvola Binarization
        x = self.binarize_sauvola(x)
        # [7] Morphological Closing
        x = self.morphological_closing(x)
        # [8] Canny edge enhancement
        x = self.detect_edges_canny(x)
        # [9] Deskewing
        x = self.deskew_hough(x)
        
        return x
