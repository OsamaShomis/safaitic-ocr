# -*- coding: utf-8 -*-
import editdistance

def calculate_cer(predicted, ground_truth):
    """
    حساب نسبة الخطأ في الحروف (Character Error Rate - CER).
    """
    if len(ground_truth) == 0:
        if len(predicted) == 0:
            return 0.0
        return 1.0
        
    dist = editdistance.eval(predicted, ground_truth)
    return float(dist) / len(ground_truth)

def calculate_wer(predicted, ground_truth):
    """
    حساب نسبة الخطأ في الكلمات (Word Error Rate - WER).
    """
    # تقسيم النص إلى كلمات بناءً على الفاصل '|' أو الفراغات
    pred_words = predicted.split('|')
    gt_words = ground_truth.split('|')
    
    if len(gt_words) == 0:
        if len(pred_words) == 0:
            return 0.0
        return 1.0
        
    dist = editdistance.eval(pred_words, gt_words)
    return float(dist) / len(gt_words)

def calculate_batch_metrics(predictions, targets):
    """
    حساب متوسط CER و WER لدفعة كاملة (Batch).
    predictions: قائمة بالنصوص المتوقعة
    targets: قائمة بالنصوص الصحيحة
    """
    total_cer = 0.0
    total_wer = 0.0
    num_samples = len(targets)
    
    for pred, gt in zip(predictions, targets):
        total_cer += calculate_cer(pred, gt)
        total_wer += calculate_wer(pred, gt)
        
    return total_cer / num_samples, total_wer / num_samples
