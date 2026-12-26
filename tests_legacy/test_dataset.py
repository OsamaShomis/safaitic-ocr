# -*- coding: utf-8 -*-
import sys
import os
from torch.utils.data import DataLoader

# إضافة مجلد code إلى مسار النظام لاستيراد الملفات
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.dataset import SyntheticMongolianDataset, mongolian_collate_fn

def run_test():
    print("="*50)
    print("بدء فحص الـ Dataset والـ DataLoader (المرحلة 5.6)...")
    print("="*50)
    
    # 1. تهيئة الـ Dataset
    # ننشئ نسخة تدريب خفيفة (10 عينات) لتسريع الفحص
    try:
        dataset = SyntheticMongolianDataset(num_samples=10, is_training=True)
        print("[✅] تم إنشاء SyntheticMongolianDataset بنجاح.")
    except Exception as e:
        print(f"[❌] فشل إنشاء Dataset: {e}")
        sys.exit(1)
        
    # 2. تهيئة الـ DataLoader مع دالة التجميع المخصصة
    try:
        dataloader = DataLoader(
            dataset, 
            batch_size=4, 
            collate_fn=mongolian_collate_fn
        )
        print("[✅] تم تهيئة DataLoader بنجاح مع mongolian_collate_fn.")
    except Exception as e:
        print(f"[❌] فشل تهيئة DataLoader: {e}")
        sys.exit(1)
        
    # 3. سحب دفعة واحدة (Batch) وفحص محتوياتها
    print("\n--- جاري سحب دفعة تجريبية وفحص محتوياتها بـ CTC Loss ---")
    
    # سحب أول batch
    try:
        batch = next(iter(dataloader))
        images_tensor, targets_tensor, input_lengths_tensor, target_lengths, texts = batch
        
        print(f"[✅] تم سحب الدفعة بنجاح.")
        print(f"1. أبعاد صور الدفعة (batch_size, channels, height, max_width): {images_tensor.shape}")
        print(f"2. أبعاد المعرفات المدمجة (targets): {targets_tensor.shape} (1D Tensor)")
        print(f"3. أطوال مخرجات النموذج المتوقعة (input_lengths): {input_lengths_tensor.tolist()}")
        print(f"4. أطوال نصوص الدفعة (target_lengths): {target_lengths.tolist()}")
        print(f"5. النصوص المقروءة: {list(texts)}")
        
        # التحقق من أن حجم الصور مقاس لـ max_width يقبل القسمة على 4
        _, _, h, w = images_tensor.shape
        assert h == 32, f"خطأ: يجب أن يكون ارتفاع الصور 32 بكسل دائماً، وُجد {h}"
        assert w % 4 == 0, f"خطأ: يجب أن يكون العرض الأقصى قابلاً للقسمة على 4، وُجد {w}"
        print(f"[✅] ارتفاع الصور والـ padding للعرض صحيح ومطابق للشروط.")
        
    except Exception as e:
        print(f"[❌] فشل فحص الدفعة: {e}")
        sys.exit(1)
        
    print("\n" + "="*50)
    print("[✅] انتهى فحص الـ Dataset والـ DataLoader بنجاح تام.")
    print("="*50)

if __name__ == "__main__":
    run_test()
