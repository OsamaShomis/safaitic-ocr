## PROJECT: OCR المنغولي
goal: CRNN+CRAFT OCR على نقوش حجرية | lang: Mongolian | chars: 28 | dir: RTL | unicode: U+10A80–U+10A9F
hw: T1000 4GB VRAM CC7.5 | RAM: 32GB | framework: PyTorch | data_real: OCIANA 50–200img
font: الخطوط/NotoSansOldNorthArabian-Regular.ttf ✅

## STATUS
[✅]1.لغة [✅]2.دراسة [✅]3.خطوط [✅]4.بحث_تقنيات [⏳]5.pretrain [⏳]6.finetune [⏳]7.demo [⏳]8.توثيق

## TECH_DECISIONS
ocr: CRNN(CNN+BiLSTM+CTC) | char_bb: CRAFT | word_bb: DB
preprocess: Bilateral+CLAHE+Retinex+Sauvola+Canny+Morphology
datagen: PIL+IterableDataset(RAM_only) | augment: Albumentations+Pix2Pix_inf+StyleGAN2_inf
fewshot: PrototypicalNetworks | loss: CTCLoss | optim: AdamW+CosineAnneal
vram: FP16+GradAccum | monitor: TensorBoard+WandB | demo: Gradio
metrics: CER<5%(fine) CER<15%(pre) | WER | IoU>0.75
ctrl: EarlyStopping+Checkpoint(resume) | env: T1000→ColabroPro(fallback)
annotation: LabelStudio(local) | pseudo_labeling(conf≥0.85) | active_learning | CRAFT_weakly_supervised(charBB)

## DATA_FORMAT
pretrain: A(img32px+text)→LMDB_E | finetune: A+B(WordBB) | craft: C(CharBB_weak) | test: D(1char/img)

## PRETRAIN_STRATEGY
phase1: PIL_synthetic+Albumentations → CER<15%
phase2: StyleGAN2_bg+Pix2Pix_erosion(inf_only) → reduce_domain_gap
phase3: OCIANA_augmented×5000img+PrototypicalNet → CER<5%
finetune_rules: LR÷10 | freeze_CNN_layers | mix 20%synth+80%real

## FILES
docs/rules.md | docs/project_memory.md | docs/توثيق.MD | docs/تقرير_التقنيات.md(13محاور,RTL) | docs/التقنيات_المختارة.md(ملخص_القرارات)
fonts/NotoSansOldNorthArabian-Regular.ttf

## RULES(rules.md)
no_delete_without_ask | popup_questions_first | keep_versions | changelog | verify_before_next | update_memory_after_task | APA7 | no_repeat

## CHANGELOG
2026-07-05|تقرير_التقنيات م1-6(OCR+BB+preprocess+optim+env)✅
2026-07-05|م7(معالجة_احترافية+Retinex+FFT+Patching)✅
2026-07-05|م8-9(TensorBoard+WandB+Gradio+Streamlit)✅
2026-07-05|م10(IterableDataset+CurriculumLearning)✅
2026-07-05|م11(CER+WER+IoU+EarlyStopping+Checkpoint)✅
2026-07-05|م12(GAN+FewShot+Pre→Fine strategy)✅
2026-07-05|م13(DataFormat A/B/C/D/E comparison)✅
2026-07-05|RTL تقرير_التقنيات✅
2026-07-05|GraphMemory_compressed✅
2026-07-15|التقنيات_المختارة.md(ملف_مستقل_بالقرارات_النهائية)✅
2026-07-15|محور_14_Annotation(تقرير_التقنيات+التقنيات_المختارة)✅
2026-07-17|إضافة_YOLO_كمقترح_مرفوض_مع_التبرير(محور_BB_تقرير_التقنيات)✅

## NEXT
→ المرحلة5: Pre-training pipeline | STATUS: ⏳ بانتظار_موافقة
