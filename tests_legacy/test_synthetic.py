# -*- coding: utf-8 -*-
import sys
import os
import yaml

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

# إضافة مجلد code إلى مسار النظام لاستيراد الملفات
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.synthetic_generator import MongolianSyntheticGenerator

def run_test():
    print("="*50)
    print("بدء فحص مولّد البيانات الاصطناعية (المرحلة 5.2)...")
    print("="*50)
    
    # 1. تهيئة المولد
    try:
        generator = MongolianSyntheticGenerator()
        print("[✅] تم تهيئة MongolianSyntheticGenerator بنجاح.")
    except Exception as e:
        print(f"[❌] فشل تهيئة المولد: {e}")
        sys.exit(1)
        
    # 2. تحديد مجلد حفظ العينات وتكوينه
    output_dir = os.path.join(generator.config['paths']['output_samples_dir'], "synthetic")
    os.makedirs(output_dir, exist_ok=True)
    print(f"[✅] مجلد حفظ العينات: {output_dir}")
    
    # 3. توليد وحفظ 10 عينات تجريبية
    print("\n--- جاري توليد وحفظ 10 عينات تجريبية ---")
    for i in range(1, 11):
        # توليد سطر نصي عشوائي (كلمتان مفصولتان بـ '|')
        text = generator.generate_random_line(num_words=2)
        
        # رسم الصورة
        image, generated_text = generator.draw_text_image(text)
        
        # تسمية الملف باسم رقم العينة
        file_name = f"sample_{i}.png"
        file_path = os.path.join(output_dir, file_name)
        
        # حفظ الصورة
        image.save(file_path)
        
        # طباعة تفاصيل العينة (مع حماية ضد خطأ التشفير في الكونسول)
        safe_text = generated_text.encode('unicode_escape').decode('ascii')
        print(f"العينة {i:02d}: الملف={file_name} | النص={safe_text} | أبعاد الصورة={image.size}")
        
    print("\n" + "="*50)
    print(f"[✅] انتهى توليد العينات بنجاح. يرجى معاينة الصور في:")
    print(f"file:///{output_dir.replace(os.sep, '/')}")
    print("="*50)

if __name__ == "__main__":
    run_test()
