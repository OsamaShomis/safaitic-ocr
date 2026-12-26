# -*- coding: utf-8 -*-
import os
import torch

def save_checkpoint(model, optimizer, scheduler, epoch, best_cer, checkpoint_dir, is_best=False):
    """
    حفظ نقطة تفتيش (Checkpoint) لاستئناف التدريب أو لحفظ أفضل نموذج.
    """
    os.makedirs(checkpoint_dir, exist_ok=True)
    
    state = {
        'epoch': epoch,
        'model_state_dict': model.state_dict(),
        'optimizer_state_dict': optimizer.state_dict(),
        'scheduler_state_dict': scheduler.state_dict() if scheduler else None,
        'best_cer': best_cer
    }
    
    # 1. حفظ أحدث نقطة تفتيش دائماً لاستئناف التدريب في حال الانقطاع
    latest_path = os.path.join(checkpoint_dir, "checkpoint_latest.pth")
    torch.save(state, latest_path)
    
    # 2. حفظ أفضل نموذج إذا تحقق تحسن في CER
    if is_best:
        best_path = os.path.join(checkpoint_dir, "checkpoint_best.pth")
        torch.save(state, best_path)
        print(f"[💾 Checkpoint] تم حفظ أفضل نموذج بنجاح (أفضل CER = {best_cer:.4f}).")

def load_checkpoint(model, optimizer, scheduler, checkpoint_dir, resume_best=False):
    """
    تحميل نقطة تفتيش لاستئناف التدريب.
    """
    name = "checkpoint_best.pth" if resume_best else "checkpoint_latest.pth"
    checkpoint_path = os.path.join(checkpoint_dir, name)
    
    if not os.path.exists(checkpoint_path):
        print(f"[⚠️ Checkpoint] لم يتم العثور على نقطة تفتيش في: {checkpoint_path}. سيتم البدء من الصفر.")
        return 0, float('inf')
        
    try:
        device = next(model.parameters()).device
        state = torch.load(checkpoint_path, map_location=device)
        
        model.load_state_dict(state['model_state_dict'])
        if optimizer and 'optimizer_state_dict' in state:
            optimizer.load_state_dict(state['optimizer_state_dict'])
        if scheduler and 'scheduler_state_dict' in state and state['scheduler_state_dict']:
            scheduler.load_state_dict(state['scheduler_state_dict'])
            
        epoch = state['epoch']
        best_cer = state.get('best_cer', float('inf'))
        
        print(f"[🔄 Checkpoint] تم تحميل نقطة التفتيش بنجاح من: {checkpoint_path}")
        print(f"الاستئناف من الـ Epoch: {epoch + 1} | أفضل CER سابق: {best_cer:.4f}")
        return epoch + 1, best_cer
        
    except Exception as e:
        print(f"[❌ Checkpoint] فشل تحميل نقطة التفتيش: {e}. سيتم البدء من الصفر.")
        return 0, float('inf')
