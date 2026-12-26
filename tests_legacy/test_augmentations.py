# -*- coding: utf-8 -*-
import sys
import os
import yaml

# إضافة مجلد code إلى مسار النظام لاستيراد الملفات
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.synthetic_generator import MongolianSyntheticGenerator
from data.augmentations import get_train_transforms, apply_augmentations

def run_test():
    print("="*50)
    print("بدء فحص تضخيم الصور (المرحلة 5.3)...")
    print("="*50)
    
    # 1. تهيئة المولد
    generator = MongolianSyntheticGenerator()
    
    # 2. تحديد مجلد حفظ العينات
    output_dir = os.path.join(generator.config['paths']['output_samples_dir'], "augmented")
    os.makedirs(output_dir, exist_ok=True)
    print(f"[✅] مجلد حفظ صور التضخيم: {output_dir}")
    
    # 3. الحصول على تحويلات التدريب
    try:
        transform = get_train_transforms()
        print("[✅] تم تحميل خط أنابيب Albumentations بنجاح.")
    except Exception as e:
        print(f"[❌] فشل تحميل تحويلات Albumentations: {e}")
        sys.exit(1)
        
    # 4. توليد عينة وحفظ التضخيمات المختلفة لها
    # نولد كلمة منغولية
    text = generator.generate_random_line(num_words=2)
    original_img, txt = generator.draw_text_image(text)
    
    # حفظ الصورة الأصلية
    original_path = os.path.join(output_dir, "sample_original.png")
    original_img.save(original_path)
    print(f"الصورة الأصلية: النص='{txt}' تم حفظها في: {original_path}")
    
    # تطبيق 5 تضخيمات مختلفة عليها وحفظها
    print("\n--- جاري تطبيق وتوليد 5 أشكال تضخيم مختلفة ---")
    for i in range(1, 6):
        augmented_img = apply_augmentations(original_img, transform)
        augmented_path = os.path.join(output_dir, f"sample_augmented_{i}.png")
        augmented_img.save(augmented_path)
        print(f"شكل التضخيم {i}: تم حفظه في: {augmented_path}")
        
    print("\n" + "="*50)
    print(f"[✅] انتهى اختبار تضخيم الصور بنجاح. يرجى معاينة النتائج في:")
    print(f"file:///{output_dir.replace(os.sep, '/')}")
    print("="*50)

if __name__ == "__main__":
    run_test()
