# Safaitic OCR | نظام التعرف البصري على النقوش الصفائية

مشروع بحثي وتطبيقي متكامل لبناء نظام تعرف بصري (OCR) على **النقوش الصفائية** (Old North Arabian / Safaitic Inscriptions) من الصور، يشمل خط أنابيب البيانات والتوليد الاصطناعي، تدريب وتقييم نماذج **YOLO**، أداة وسم تفاعلية، وتطبيق جوال بـ **Flutter** يعمل محلياً عبر **ONNX Runtime**.

---

## المكونات الرئيسية للمشروع

| المسار | الوصف |
|---|---|
| `src/preprocessing/` | جمع صور وسجلات OCIANA ومعالجتها وتنظيمها |
| `src/data/` | مولّد البيانات الاصطناعية بصيغة YOLO (`yolo_synthetic_generator.py`) |
| `src/training/` | سكربتات تدريب نماذج YOLO (`train_yolo.py`, `train_chunked.py`) |
| `src/inference/` | التنبؤ والاستدلال باستخدام YOLO (`predict_yolo.py`) |
| `safaitic_annotator/` | أداة وسم ويب محلية (`app.py`) لحفظ ومراجعة وسوم النقوش بصيغة JSON |
| `safaitic_flutter_app/` | تطبيق جوال بـ Flutter للتعرف على النقوش الصفائية على الجهاز باستخدام `onnxruntime` |
| `configs/` | ملفات إعدادات التدريب والنماذج (`safaitic_yolo.yaml`, `safaitic_chunked.yaml`, إلخ) |
| `documentation/` | التوثيق الهندسي، الذاكرة البحثية، وتقارير التقنيات |
| السكربتات الجذرية | سكربتات الضبط الدقيق (`train_finetune*.py`)، التقييم (`evaluate_v2.py`)، والمراقبة الحية (`live_inference.py`, `live_webcam.py`, `finetune_monitor.py`) |

---

## البداية السريعة (Python)

1. تثبيت الاعتماديات المطلوبة (مثل `ultralytics`, `opencv-python`, `numpy`, `flask`, إلخ) حسب السكربت المستخدم.
2. تشغيل الاستدلال أو التقييم من جذر المشروع:

```bash
python evaluate_v2.py
# أو للاستدلال المباشر
python live_inference.py
```

### تشغيل أداة الوسم (`safaitic_annotator`)

```bash
cd safaitic_annotator
python app.py
```

### تشغيل تطبيق الجوال (`safaitic_flutter_app`)

```bash
cd safaitic_flutter_app
flutter pub get
flutter run
```

---

## ملاحظة حول الأوزان والبيانات والتطبيق (Releases)

للحفاظ على خفة المستودع وسرعة استنساخه، تم استبعاد الملفات التالية عبر `.gitignore`:
- مجموعات البيانات والصور المولدة (`data/`, `fixed_test_set*/`, `full_test_set/`, `final_test_set/`, `runs/`, `outputs/`).
- أوزان النماذج المدربة (`*.pt`, `*.onnx`).
- ملف تثبيت أندرويد (`*.apk`).

> يمكن رفع الأوزان المدربة وملف الـ APK في قسم **GitHub Releases** وإضافة روابطها هنا بعد النشر.

---

## مصادر البيانات

يعتمد المشروع في بياناته المرجعية على أرشيف [OCIANA](https://ociana.osu.edu/) للنقوش العربية الشمالية القديمة مع الالتزام بشروط الاستخدام والتوثيق العلمي.
