# -*- coding: utf-8 -*-
import sys
import os
import cv2
import numpy as np

# إضافة مجلد code إلى مسار النظام لاستيراد الملفات
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.synthetic_generator import MongolianSyntheticGenerator
from preprocessing.pipeline import MongolianPreprocessor

def run_test():
    print("="*50)
    print("بدء فحص خط معالجة الصور (المرحلة 5.4)...")
    print("="*50)
    
    # 1. تهيئة المولد والمعالج
    generator = MongolianSyntheticGenerator()
    preprocessor = MongolianPreprocessor()
    
    # 2. تحديد مجلد حفظ العينات
    output_dir = os.path.join(generator.config['paths']['output_samples_dir'], "preprocessing")
    os.makedirs(output_dir, exist_ok=True)
    print(f"[✅] مجلد حفظ صور المعالجة: {output_dir}")
    
    # 3. توليد عينة
    text = generator.generate_random_line(num_words=2)
    original_img, txt = generator.draw_text_image(text)
    
    # تحويل صورة PIL إلى numpy array لـ OpenCV
    img_np = np.array(original_img)
    
    # حفظ الأصلية
    cv2.imwrite(os.path.join(output_dir, "step_0_original.png"), img_np)
    print("خطوة 0: الصورة الأصلية تم حفظها.")
    
    # تطبيق وتوثيق كل مرحلة من المراحل الـ 9 يدوياً للحفظ والمعاينة البصرية
    # [1] Grayscale (هي أصلاً Grayscale لكن نقوم بالتأكيد)
    gray = preprocessor.to_grayscale(img_np)
    cv2.imwrite(os.path.join(output_dir, "step_1_grayscale.png"), gray)
    print("خطوة 1: Grayscale تم حفظها.")
    
    # [2] Bilateral Filter
    denoised = preprocessor.remove_noise_bilateral(gray)
    cv2.imwrite(os.path.join(output_dir, "step_2_bilateral.png"), denoised)
    print("خطوة 2: Bilateral Denoise تم حفظها.")
    
    # [3] CLAHE Contrast Enhancement
    enhanced = preprocessor.enhance_contrast_clahe(denoised)
    cv2.imwrite(os.path.join(output_dir, "step_3_clahe.png"), enhanced)
    print("خطوة 3: CLAHE تم حفظها.")
    
    # [4] FFT Texture Removal
    fft_removed = preprocessor.remove_texture_fft(enhanced)
    cv2.imwrite(os.path.join(output_dir, "step_4_fft.png"), fft_removed)
    print("خطوة 4: FFT Texture Removal تم حفظها.")
    
    # [5] Retinex Shadow Removal
    shadow_removed = preprocessor.remove_shadow_retinex(fft_removed)
    cv2.imwrite(os.path.join(output_dir, "step_5_retinex.png"), shadow_removed)
    print("خطوة 5: Retinex Shadow Removal تم حفظها.")
    
    # [6] Sauvola Binarization
    try:
        binary = preprocessor.binarize_sauvola(shadow_removed)
        cv2.imwrite(os.path.join(output_dir, "step_6_sauvola.png"), binary)
        print("خطوة 6: Sauvola Binarization تم حفظها.")
    except Exception as e:
        print(f"خطوة 6: [❌] فشل Sauvola (غالباً بسبب نقص مكتبة skimage): {e}")
        binary = shadow_removed # كبديل مؤقت للمتابعة
        
    # [7] Morphological Closing
    closed = preprocessor.morphological_closing(binary)
    cv2.imwrite(os.path.join(output_dir, "step_7_closing.png"), closed)
    print("خطوة 7: Morphological Closing تم حفظها.")
    
    # [8] Canny Edge Detection
    edges = preprocessor.detect_edges_canny(closed)
    cv2.imwrite(os.path.join(output_dir, "step_8_canny.png"), edges)
    print("خطوة 8: Canny Edges تم حفظها.")
    
    # [9] Deskewing
    deskewed = preprocessor.deskew_hough(edges)
    cv2.imwrite(os.path.join(output_dir, "step_9_deskewed.png"), deskewed)
    print("خطوة 9: Deskewed تم حفظها.")
    
    print("\n" + "="*50)
    print(f"[✅] انتهت معاينة مراحل المعالجة بنجاح. يرجى مراجعة الصور في:")
    print(f"file:///{output_dir.replace(os.sep, '/')}")
    print("="*50)

if __name__ == "__main__":
    run_test()
