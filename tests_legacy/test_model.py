# -*- coding: utf-8 -*-
import sys
import os

# إضافة مجلد code إلى مسار النظام لاستيراد الملفات
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import torch
from models.crnn import CRNN

def run_test():
    print("="*50)
    print("بدء فحص نموذج CRNN (المرحلة 5.5)...")
    print("="*50)
    
    # 1. تهيئة النموذج
    num_classes = 31 # 29 حرف + 1 فاصل + 1 blank
    try:
        model = CRNN(num_classes=num_classes)
        print("[✅] تم بناء نموذج CRNN بنجاح.")
    except Exception as e:
        print(f"[❌] فشل بناء النموذج: {e}")
        sys.exit(1)
        
    # 2. حساب عدد المعاملات (Parameters)
    total_params = sum(p.numel() for p in model.parameters())
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"[✅] إجمالي عدد المعاملات: {total_params:,}")
    print(f"[✅] المعاملات القابلة للتدريب: {trainable_params:,}")
    
    # 3. محاكاة Forward Pass
    # نقوم بتمرير دفعة تجريبية (Batch of 4 images, height 32, width 128)
    batch_size = 4
    height = 32
    width = 128
    dummy_input = torch.randn(batch_size, 1, height, width)
    
    print(f"\n--- جاري محاكاة تمرير البيانات عبر النموذج (Forward Pass) ---")
    print(f"أبعاد المدخلات: {dummy_input.shape}")
    
    try:
        output = model(dummy_input)
        print(f"[✅] تم التمرير بنجاح.")
        print(f"أبعاد المخرجات (seq_len, batch, num_classes): {output.shape}")
        
        # التحقق من أن أبعاد المخرج تتناسب مع CTC Loss
        # يجب أن يكون seq_len = width // 4 - 1 = 128 // 4 - 1 = 31
        # ويجب أن يكون البعد الثاني = batch = 4
        # والبعد الثالث = num_classes = 31
        expected_seq_len = width // 4 - 1
        assert output.shape == (expected_seq_len, batch_size, num_classes), \
            f"خطأ في أبعاد المخرجات! المتوقع: {(expected_seq_len, batch_size, num_classes)}، وُجد: {output.shape}"
        print(f"[✅] أبعاد المخرجات صحيحة تماماً لـ CTC Loss (طول التسلسل = {expected_seq_len}).")
        
    except Exception as e:
        print(f"[❌] فشل التمرير عبر النموذج: {e}")
        sys.exit(1)
        
    print("\n" + "="*50)
    print("[✅] انتهى فحص نموذج CRNN بنجاح تام.")
    print("="*50)

if __name__ == "__main__":
    run_test()
