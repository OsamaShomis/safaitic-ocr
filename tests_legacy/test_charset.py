# -*- coding: utf-8 -*-
import sys
import os
import yaml

# إضافة مجلد code إلى مسار النظام لاستيراد الملفات
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.charset import CHARSET, CHAR_TO_IDX, IDX_TO_CHAR, text_to_labels, labels_to_text, get_vocabulary_size

def run_test():
    print("="*50)
    print("بدء فحص الأبجدية والإعدادات (المرحلة 5.1)...")
    print("="*50)
    
    # 1. التحقق من حجم الأبجدية
    vocab_size = get_vocabulary_size()
    print(f"[✅] حجم الأبجدية الكلي: {vocab_size}")
    
    # يجب أن يكون العدد = 1 blank + 29 حرفاً + 1 فاصل عمودي = 31 فئة
    assert vocab_size == 31, f"خطأ: حجم الأبجدية المتوقع 31 ولكن وُجد {vocab_size}"
    print("[✅] حجم الأبجدية صحيح تماماً (31 فئة).")
    
    # 2. طباعة بعض الحروف ونطاق اليونيكود الخاص بها للتحقق
    print("\n--- عينة من الأحرف وتفاصيلها ---")
    for i in range(1, 6):
        char = CHARSET[i]
        print(f"الحرف {i}: {char} | ترميز: U+{ord(char):04X} | المعرف (Index): {CHAR_TO_IDX[char]}")
    
    print(f"الفاصل العمودي: {CHARSET[-1]} | ترميز: U+{ord(CHARSET[-1]):04X} | المعرف (Index): {CHAR_TO_IDX[CHARSET[-1]]}")
    
    # 3. اختبار التشفير وفك التشفير
    original_text = CHARSET[1] + CHARSET[5] + "|" + CHARSET[10] + CHARSET[15]
    print(f"\nالنص الأصلي للتجربة: {original_text}")
    
    encoded = text_to_labels(original_text)
    print(f"المعرفات الناتجة (Encoded): {encoded}")
    
    decoded = labels_to_text(encoded)
    print(f"النص بعد فك التشفير (Decoded): {decoded}")
    
    assert original_text == decoded, f"خطأ: النص المسترجع {decoded} لا يطابق الأصلي {original_text}"
    print("[✅] عمليات التشفير وفك التشفير تعمل بدقة 100%.")
    
    # 4. قراءة ملف الإعدادات والتحقق منه
    config_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "configs", "config.yaml")
    print(f"\nجاري قراءة ملف الإعدادات من: {config_path}")
    
    if os.path.exists(config_path):
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        print("[✅] تم قراءة ملف الإعدادات بنجاح.")
        print(f"بيئة التدريب الافتراضية: {config['paths']['workspace_dir']}")
        print(f"أبعاد الصور: الارتفاع={config['image']['height']}, القنوات={config['image']['channels']}")
        print(f"حجم الدفعة (Batch Size): {config['training']['batch_size']}")
        print(f"استخدام AMP (FP16): {config['training']['use_amp']}")
    else:
        print("[❌] خطأ: لم يتم العثور على ملف الإعدادات!")
        sys.exit(1)
        
    print("\n" + "="*50)
    print("[✅] انتهى فحص المرحلة 5.1 بنجاح تام.")
    print("="*50)

if __name__ == "__main__":
    run_test()
