"""
generate_test_v2.py
===================
مولّد Test Set V2 — نظيف ومستقل تماماً لـ Safaitic OCR

المتطلبات:
  - 3000 صورة جديدة (tv2_000001 ... tv2_003000)
  - Level A: 900 | Level B: 1500 | Level C: 600
  - الاتجاهات: RTL 80% + LTR 20% فقط (لا TTB، لا Diag)
  - لا Horizontal/Vertical Flip
  - Metadata JSON لكل صورة (direction، level، augmentations)
  - Ground Truth مرتّب حسب اتجاه القراءة الحقيقي
  - test.csv شامل

نفس DIFFICULTY_PRESETS المستخدمة في Training (مستخرجة من generator_v5.py)
"""

import os
import sys
import json
import csv
import math
import random
import shutil
import time
from pathlib import Path

import cv2
import numpy as np

# ──────────────────────────────────────────────────────────────
# UTF-8 console output (Windows fix)
# ──────────────────────────────────────────────────────────────
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ('utf-8', 'utf8'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

# ──────────────────────────────────────────────────────────────
# Paths
# ──────────────────────────────────────────────────────────────
ROOT_DIR   = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT_DIR / "fixed_test_set_v2"
MANIFEST   = ROOT_DIR / "fonts" / "font_manifest.json"
GLYPH_DIR  = ROOT_DIR / "glyph_images"

# ──────────────────────────────────────────────────────────────
# Distribution (mirrors Training ratios exactly)
# ──────────────────────────────────────────────────────────────
TOTAL = 3000
DISTRIBUTION = {
    'A': 900,   # 30%
    'B': 1500,  # 50%
    'C': 600,   # 20%
}

# ──────────────────────────────────────────────────────────────
# Directions — ONLY realistic Safaitic directions
# ──────────────────────────────────────────────────────────────
# RTL: primary direction of Safaitic script
# LTR: secondary (Boustrophedon inscriptions exist)
# TTB / Diag: EXCLUDED
DIRECTION_WEIGHTS = {'RTL': 0.80, 'LTR': 0.20}
DIRECTIONS        = list(DIRECTION_WEIGHTS.keys())
DIR_WEIGHTS_LIST  = list(DIRECTION_WEIGHTS.values())

# ──────────────────────────────────────────────────────────────
# DIFFICULTY PRESETS — copied VERBATIM from generator_v5.py
# (DO NOT modify — must match Training exactly)
# ──────────────────────────────────────────────────────────────
DIFFICULTY_PRESETS = {
    'A': {
        'rock_noise_strength': [5, 3, 1],
        'blend_strength':      (0.70, 0.90),
        'weathering_prob':     0.0,
        'weathering_thresh':   2.0,
        'chipping_chips':      (0, 0),
        'erosion_prob':        0.0,
        'perspective_shift':   0.02,
        'elastic_alpha':       0,
        'final_blur_sigma':    0.0,
        'noise_sigma':         2,
        'crack_prob':          0.0,
        'shadow_prob':         0.0,
        'deposit_prob':        0.0,
        'dof_prob':            0.0,
        'num_chars':           (10, 30),
        'rotation_range':      (-5, 5),
        'y_jitter':            0.1,
    },
    'B': {
        'rock_noise_strength': [18, 10, 5],
        'blend_strength':      (0.40, 0.70),
        'weathering_prob':     0.5,
        'weathering_thresh':   1.2,
        'chipping_chips':      (1, 4),
        'erosion_prob':        0.5,
        'perspective_shift':   0.07,
        'elastic_alpha':       10,
        'final_blur_sigma':    0.5,
        'noise_sigma':         8,
        'crack_prob':          0.25,
        'shadow_prob':         0.35,
        'deposit_prob':        0.4,
        'dof_prob':            0.3,
        'num_chars':           (20, 50),
        'rotation_range':      (-15, 15),
        'y_jitter':            0.25,
    },
    'C': {
        'rock_noise_strength': [30, 18, 10],
        'blend_strength':      (0.15, 0.40),
        'weathering_prob':     0.90,
        'weathering_thresh':   0.7,
        'chipping_chips':      (4, 12),
        'erosion_prob':        0.85,
        'perspective_shift':   0.15,
        'elastic_alpha':       25,
        'final_blur_sigma':    2.0,
        'noise_sigma':         20,
        'crack_prob':          0.65,
        'shadow_prob':         0.70,
        'deposit_prob':        0.70,
        'dof_prob':            0.55,
        'num_chars':           (30, 60),
        'rotation_range':      (-30, 30),
        'y_jitter':            0.4,
    },
}

# ──────────────────────────────────────────────────────────────
# Rock colour palette (copied verbatim from generator_v5.py)
# ──────────────────────────────────────────────────────────────
ROCK_CONFIGS = {
    'sandstone_warm':  {'base': np.array([110, 155, 200], np.float32), 'vein': 0.14, 'weight': 15},
    'sandstone_deep':  {'base': np.array([ 95, 140, 185], np.float32), 'vein': 0.12, 'weight': 10},
    'brown_stone':     {'base': np.array([ 80, 125, 170], np.float32), 'vein': 0.10, 'weight': 12},
    'terracotta':      {'base': np.array([ 75, 110, 175], np.float32), 'vein': 0.11, 'weight': 10},
    'rust_stone':      {'base': np.array([ 70, 105, 168], np.float32), 'vein': 0.09, 'weight':  8},
    'limestone_warm':  {'base': np.array([150, 175, 210], np.float32), 'vein': 0.10, 'weight': 10},
    'desert_sand':     {'base': np.array([140, 185, 225], np.float32), 'vein': 0.13, 'weight':  5},
    'warm_beige':      {'base': np.array([145, 178, 215], np.float32), 'vein': 0.08, 'weight':  5},
    'ochre_stone':     {'base': np.array([100, 130, 170], np.float32), 'vein': 0.09, 'weight':  6},
    'basalt_warm':     {'base': np.array([110, 125, 148], np.float32), 'vein': 0.08, 'weight':  3},
    'flint_ochre':     {'base': np.array([105, 120, 140], np.float32), 'vein': 0.07, 'weight':  3},
    'dark_basalt':     {'base': np.array([ 95, 100, 118], np.float32), 'vein': 0.09, 'weight':  1},
    'dark_desert':     {'base': np.array([ 88,  98, 118], np.float32), 'vein': 0.07, 'weight':  1},
    'obsidian':        {'base': np.array([ 80,  90, 108], np.float32), 'vein': 0.06, 'weight':  1},
}

_WARM  = ['sandstone_warm','sandstone_deep','brown_stone','terracotta','rust_stone']
_SANDY = ['limestone_warm','desert_sand','warm_beige']
_OCHRE = ['ochre_stone','basalt_warm','flint_ochre']
_DARK  = ['dark_basalt','dark_desert','obsidian']

LEVEL_ROCK_POOLS = {
    'A': _WARM * 13 + _SANDY * 4,
    'B': _WARM * 10 + _SANDY * 4 + _OCHRE * 3,
    'C': _WARM *  9 + _SANDY * 3 + _OCHRE * 3 + _DARK * 3,
}


# ──────────────────────────────────────────────────────────────
# Helpers — identical logic to generator_v5.py
# ──────────────────────────────────────────────────────────────

def create_rock_background(width, height, rock_type, noise_strength):
    cfg = ROCK_CONFIGS[rock_type]
    base_color = np.clip(cfg['base'].copy(), 90, 240)
    vein_s = cfg['vein']

    composite = np.zeros((height, width), dtype=np.float32)
    for i, sigma in enumerate([max(height, width) * 0.15,
                                max(height, width) * 0.04,
                                max(height, width) * 0.01]):
        layer = np.random.randn(height, width).astype(np.float32) * noise_strength[i]
        ksize = max(int(sigma * 3) | 1, 3)
        composite += cv2.GaussianBlur(layer, (ksize, ksize), sigma)

    vein_raw = np.random.randn(height, width).astype(np.float32)
    vein_angle = random.uniform(0, math.pi)
    kx = max(int(width * 0.3) | 1, 3)
    ky = max(int(height * 0.02) | 1, 3)
    vein = cv2.GaussianBlur(vein_raw, (kx, ky), 0)
    M_rot = cv2.getRotationMatrix2D((width // 2, height // 2), math.degrees(vein_angle), 1)
    vein = cv2.warpAffine(vein, M_rot, (width, height))
    composite += np.abs(vein) * vein_s * 30

    bg = np.zeros((height, width, 3), dtype=np.float32)
    for c in range(3):
        bg[:, :, c] = base_color[c] + composite

    grad_angle = random.uniform(0, 2 * math.pi)
    gy = (np.linspace(0.96, 1.04, height) * (0.5 + 0.5 * math.sin(grad_angle))).reshape(-1, 1, 1)
    gx = (np.linspace(0.96, 1.04, width)  * (0.5 + 0.5 * math.cos(grad_angle))).reshape(1, -1, 1)
    bg = np.clip(bg * gy * gx, 90, 255).astype(np.uint8)
    bg = cv2.GaussianBlur(bg, (3, 3), 0)
    grain = np.random.randint(-5, 6, (height, width, 3), dtype=np.int16)
    bg = np.clip(bg.astype(np.int16) + grain, 90, 255).astype(np.uint8)
    return bg


def apply_perspective(img, boxes, shift_factor):
    h, w = img.shape[:2]
    pts1 = np.float32([[0, 0], [w, 0], [0, h], [w, h]])
    dx, dy = w * shift_factor, h * shift_factor
    pts2 = np.float32([
        [random.uniform(0, dx),     random.uniform(0, dy)],
        [w - random.uniform(0, dx), random.uniform(0, dy)],
        [random.uniform(0, dx),     h - random.uniform(0, dy)],
        [w - random.uniform(0, dx), h - random.uniform(0, dy)],
    ])
    M   = cv2.getPerspectiveTransform(pts1, pts2)
    dst = cv2.warpPerspective(img, M, (w, h), borderMode=cv2.BORDER_REPLICATE)
    new_boxes = []
    for (cls_id, x1, y1, x2, y2) in boxes:
        corners = np.float32([[x1, y1],[x2, y1],[x1, y2],[x2, y2]]).reshape(-1, 1, 2)
        tc = cv2.perspectiveTransform(corners, M).reshape(-1, 2)
        new_boxes.append((cls_id, float(np.min(tc[:,0])), float(np.min(tc[:,1])),
                                   float(np.max(tc[:,0])), float(np.max(tc[:,1]))))
    return dst, new_boxes


def apply_elastic_transform(image, alpha, sigma=4):
    if alpha == 0:
        return image
    try:
        from scipy.ndimage import map_coordinates
    except ImportError:
        return image
    rs    = np.random.RandomState(None)
    shape = image.shape
    dx = cv2.GaussianBlur((rs.rand(*shape[:2]) * 2 - 1), (0, 0), sigma) * alpha
    dy = cv2.GaussianBlur((rs.rand(*shape[:2]) * 2 - 1), (0, 0), sigma) * alpha
    x, y = np.meshgrid(np.arange(shape[1]), np.arange(shape[0]))
    indices = np.reshape(y + dy, (-1, 1)), np.reshape(x + dx, (-1, 1))
    dst = np.zeros_like(image)
    if len(shape) == 3:
        for i in range(shape[2]):
            dst[:,:,i] = map_coordinates(image[:,:,i], indices, order=1, mode='reflect').reshape(shape[:2])
    else:
        dst = map_coordinates(image, indices, order=1, mode='reflect').reshape(shape[:2])
    return dst


def apply_chipping(glyph_mask, num_chips_range):
    h, w = glyph_mask.shape
    for _ in range(random.randint(*num_chips_range)):
        cx, cy = random.randint(0, w), random.randint(0, h)
        cv2.circle(glyph_mask, (cx, cy), random.randint(1, 5), 0, -1)
    return glyph_mask


def apply_erosion_dilation(glyph_mask, do_erosion):
    if not do_erosion:
        return glyph_mask
    kernel = np.ones((3, 3), np.uint8)
    if random.random() > 0.5:
        return cv2.erode(glyph_mask, kernel, iterations=random.randint(1, 2))
    return cv2.dilate(glyph_mask, kernel, iterations=random.randint(1, 2))


def load_glyphs(directory):
    glyphs = {}
    if not os.path.exists(directory):
        return glyphs
    import glob as _glob
    for filepath in _glob.glob(os.path.join(directory, '*.png')) + \
                    _glob.glob(os.path.join(directory, '*.jpg')):
        raw = os.path.splitext(os.path.basename(filepath))[0]
        name = '_'.join(raw.split('_')[1:]) if '_' in raw and raw.split('_')[0].isdigit() else raw
        img = cv2.imread(filepath, cv2.IMREAD_UNCHANGED)
        if img is None:
            continue
        if len(img.shape) == 3:
            if img.shape[2] == 4:
                alpha = img[:, :, 3]
                _, mask = cv2.threshold(alpha, 10, 255, cv2.THRESH_BINARY)
            else:
                img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                if np.mean(img) > 127:
                    img = 255 - img
                _, mask = cv2.threshold(img, 10, 255, cv2.THRESH_BINARY)
        else:
            if np.mean(img) > 127:
                img = 255 - img
            _, mask = cv2.threshold(img, 10, 255, cv2.THRESH_BINARY)
        glyphs[name] = mask
    return glyphs


# ──────────────────────────────────────────────────────────────
# Core sample generator (V2 — direction-aware, no TTB/Diag)
# ──────────────────────────────────────────────────────────────

def generate_sample_v2(manifest, normal_glyphs, square_glyphs,
                        image_id: str, level: str, direction: str,
                        out_images: Path, out_labels: Path,
                        out_metadata: Path, out_gt: Path,
                        class_names: list) -> bool:
    """
    Generate one annotated sample.
    Returns True on success, False if no characters could be placed.
    """
    P = DIFFICULTY_PRESETS[level]
    classes = manifest['class_order']

    # Canvas
    sizes = [(640, 640), (800, 640), (640, 800), (960, 480), (480, 960)]
    width, height = random.choice(sizes)

    # Rock background
    rock_type = random.choice(LEVEL_ROCK_POOLS[level])
    bg = create_rock_background(width, height, rock_type, P['rock_noise_strength'])

    # Layout parameters
    num_chars  = random.randint(*P['num_chars'])
    num_lines  = random.randint(1, 3)
    chars_per_line = max(1, num_chars // num_lines)
    base_glyph_h   = max(20, min(int((height / (num_lines + 1)) * 0.55), 200))

    text_mask = np.zeros((height, width), dtype=np.uint8)
    occupied  = np.zeros((height, width), dtype=np.uint8)
    boxes = []   # list of (cls_id, x1, y1, x2, y2)

    # Track augmentation decisions for metadata
    aug_record = {
        'weathering_applied': False,
        'cracks_applied':     False,
        'shadows_applied':    False,
        'erosion_applied':    False,
        'chipping_applied':   False,
        'deposit_applied':    False,
        'dof_applied':        False,
        'elastic_applied':    P['elastic_alpha'] > 0,
        'blur_sigma':         P['final_blur_sigma'],
        'noise_sigma':        P['noise_sigma'],
        'perspective_shift':  P['perspective_shift'],
        'elastic_alpha':      P['elastic_alpha'],
        'rock_type':          rock_type,
        'canvas_size':        [width, height],
    }

    for line in range(num_lines):
        line_center_y = int((height / (num_lines + 1)) * (line + 1))

        if direction == 'RTL':
            start_x = int(width * 0.95)
        else:  # LTR
            start_x = int(width * 0.05)

        current_x = start_x
        current_y = line_center_y

        line_glyph_dict = normal_glyphs if random.random() > 0.5 else square_glyphs

        for _ in range(chars_per_line):
            char_info = random.choice(classes)
            cls_id    = char_info['class_id']
            glyph_name = char_info['glyph_name']

            if random.random() < 0.3:
                gap = random.randint(10, 30)
                current_x += -gap if direction == 'RTL' else gap

            glyph_dict = line_glyph_dict
            if glyph_name not in glyph_dict:
                alt = square_glyphs if line_glyph_dict is normal_glyphs else normal_glyphs
                if glyph_name not in alt:
                    continue
                glyph_dict = alt

            glyph_img = glyph_dict[glyph_name]
            target_h  = max(10, int(base_glyph_h * random.uniform(0.75, 1.15)))
            gh, gw    = glyph_img.shape[:2]
            if gh == 0:
                continue
            scale  = target_h / gh
            new_gh = max(1, int(gh * scale))
            new_gw = max(1, int(gw * scale))

            g_resized = cv2.resize(glyph_img, (new_gw, new_gh))

            do_erosion = random.random() < P['erosion_prob']
            if do_erosion:
                aug_record['erosion_applied'] = True
            g_aug = apply_erosion_dilation(g_resized, do_erosion)

            chips = random.randint(*P['chipping_chips'])
            if chips > 0:
                aug_record['chipping_applied'] = True
            g_aug = apply_chipping(g_aug, P['chipping_chips'])

            # Per-glyph rotation (no 90/180/270 — range capped by preset)
            rot_min, rot_max = P['rotation_range']
            angle = random.uniform(rot_min, rot_max)
            rot_M = cv2.getRotationMatrix2D((new_gw / 2, new_gh / 2), angle, 1)
            g_rotated = cv2.warpAffine(g_aug, rot_M, (new_gw, new_gh))

            y_jitter = int(new_gh * random.uniform(-P['y_jitter'], P['y_jitter']))

            if direction == 'RTL':
                current_x -= new_gw + random.randint(3, 15)
                paste_x = current_x
            else:  # LTR
                paste_x = current_x
                current_x += new_gw + random.randint(3, 15)

            paste_y = current_y - new_gh // 2 + y_jitter
            paste_x, paste_y = int(paste_x), int(paste_y)

            if paste_x < 0 or paste_y < 0:
                break
            if paste_x + new_gw > width or paste_y + new_gh > height:
                break

            region     = occupied[paste_y:paste_y+new_gh, paste_x:paste_x+new_gw]
            glyph_pix  = (g_rotated > 64)
            total      = glyph_pix.sum()
            overlap    = np.logical_and(region > 0, glyph_pix).sum()

            if total > 0 and overlap / total > 0.15:
                nudge = new_gw // 3
                paste_x += -nudge if direction == 'RTL' else nudge
                current_x += -nudge if direction == 'RTL' else nudge
                if paste_x < 0 or paste_x + new_gw > width:
                    continue
                region  = occupied[paste_y:paste_y+new_gh, paste_x:paste_x+new_gw]
                overlap = np.logical_and(region > 0, glyph_pix).sum()
                if total > 0 and overlap / total > 0.15:
                    continue

            roi = text_mask[paste_y:paste_y+new_gh, paste_x:paste_x+new_gw]
            text_mask[paste_y:paste_y+new_gh, paste_x:paste_x+new_gw] = np.maximum(roi, g_rotated)
            occupied[paste_y:paste_y+new_gh, paste_x:paste_x+new_gw] = np.maximum(
                region, (g_rotated > 64).astype(np.uint8) * 255)
            boxes.append((cls_id, paste_x, paste_y, paste_x + new_gw, paste_y + new_gh))

    if not boxes:
        return False

    # Elastic distortion
    if P['elastic_alpha'] > 0:
        text_mask = apply_elastic_transform(text_mask, alpha=P['elastic_alpha'])

    # Mineral deposits
    if random.random() < P['deposit_prob']:
        aug_record['deposit_applied'] = True
        dep_noise = cv2.GaussianBlur(np.random.randn(height, width).astype(np.float32), (15,15), 0)
        dep_mask  = (dep_noise > 1.2).astype(np.float32)[..., np.newaxis]
        dep_color = np.array([170,190,210] if random.random()<0.6 else [90,120,180], dtype=np.float32)
        bg = np.clip(bg.astype(np.float32)*(1-dep_mask*0.6)+dep_color*(dep_mask*0.6), 55, 255).astype(np.uint8)

    # Weathering
    if random.random() < P['weathering_prob']:
        aug_record['weathering_applied'] = True
        w_noise = cv2.GaussianBlur(np.random.randn(height, width).astype(np.float32), (3,3), 0)
        w_mask  = (w_noise > P['weathering_thresh']).astype(np.uint8)
        text_mask = np.where(w_mask, 0, text_mask)

    # Blend
    float_mask     = text_mask.astype(np.float32) / 255.0
    blend_strength = random.uniform(*P['blend_strength'])
    light_angle    = random.uniform(0, 2 * math.pi)
    lx, ly = math.cos(light_angle), math.sin(light_angle)
    sobel_x   = cv2.Sobel(text_mask.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3)
    sobel_y   = cv2.Sobel(text_mask.astype(np.float32), cv2.CV_32F, 0, 1, ksize=3)
    lighting  = -(sobel_x * lx + sobel_y * ly)
    lighting /= np.max(np.abs(lighting)) + 1e-6
    bg_f              = bg.astype(np.float32)
    glyph_darkening   = float_mask * (blend_strength * 0.5)
    edge_highlight    = (lighting * 20).astype(np.float32)
    for c in range(3):
        bg_f[:,:,c] = bg_f[:,:,c] * (1.0 - glyph_darkening) + edge_highlight
    bg = np.clip(bg_f, 60, 255).astype(np.uint8)

    # Perspective
    bg, boxes = apply_perspective(bg, boxes, P['perspective_shift'])

    # Cracks
    if random.random() < P['crack_prob']:
        aug_record['cracks_applied'] = True
        for _ in range(random.randint(1, 3)):
            cx, cy = random.randint(0, width), random.randint(0, height)
            pts = [(cx, cy)]
            for _ in range(random.randint(100, 600)):
                cx += random.choice([-2,-1,0,1,2])
                cy += random.choice([-2,-1,0,1,2])
                pts.append((cx, cy))
            pts_arr  = np.array(pts, np.int32).reshape(-1, 1, 2)
            c_color  = (random.randint(55,90), random.randint(58,95), random.randint(60,100))
            cv2.polylines(bg, [pts_arr], False, c_color, random.randint(1,3))
            hi = (min(c_color[0]+60,200), min(c_color[1]+60,200), min(c_color[2]+60,200))
            cv2.polylines(bg, [pts_arr+np.array([1,1])], False, hi, 1)

    # Shadows
    if random.random() < P['shadow_prob']:
        aug_record['shadows_applied'] = True
        shadow_mask = np.zeros((height, width), dtype=np.float32)
        n_pts = random.randint(3, 5)
        pts = np.array([[random.randint(-width//2, width+width//2),
                         random.randint(-height//2, height+height//2)]
                        for _ in range(n_pts)], np.int32).reshape(-1,1,2)
        cv2.fillPoly(shadow_mask, [pts], 1.0)
        shadow_mask = cv2.GaussianBlur(shadow_mask, (151,151), 0)
        shadow_mask = shadow_mask[...,np.newaxis] * random.uniform(0.3, 0.6)
        bg = np.clip(bg.astype(np.float32)*(1-shadow_mask), 55, 255).astype(np.uint8)

    # Depth of Field
    if random.random() < P['dof_prob']:
        aug_record['dof_applied'] = True
        fx = random.randint(width//4, 3*width//4)
        fy = random.randint(height//4, 3*height//4)
        Y, X    = np.ogrid[:height, :width]
        dist    = np.sqrt((X-fx)**2 + (Y-fy)**2)
        max_d   = np.sqrt(width**2+height**2)*0.7
        bm      = np.clip(dist/max_d, 0, 1).astype(np.float32)**1.5
        blurred = cv2.GaussianBlur(bg, (15,15), 0)
        bm3     = np.stack([bm]*3, axis=2)
        bg = np.clip(bg.astype(np.float32)*(1-bm3)+blurred.astype(np.float32)*bm3, 55, 255).astype(np.uint8)

    # Final blur
    if P['final_blur_sigma'] > 0:
        ks = int(P['final_blur_sigma'] * 4) | 1
        bg = cv2.GaussianBlur(bg, (ks, ks), P['final_blur_sigma'])

    # Final noise
    noise = np.random.randn(height, width, 3) * P['noise_sigma']
    bg = np.clip(bg.astype(np.float32)+noise, 55, 255).astype(np.uint8)

    # ── Save image ──────────────────────────────────────────────
    img_path = out_images / f"{image_id}.jpg"
    cv2.imwrite(str(img_path), bg)

    # ── Save YOLO label ─────────────────────────────────────────
    lbl_path = out_labels / f"{image_id}.txt"
    with open(lbl_path, 'w', encoding='utf-8') as f:
        for (cls_id, x1, y1, x2, y2) in boxes:
            bw = x2 - x1;  bh = y2 - y1
            xc = (x1 + bw/2) / width;  yc = (y1 + bh/2) / height
            bwn = bw / width;           bhn = bh / height
            xc  = max(0.001, min(xc, 0.999))
            yc  = max(0.001, min(yc, 0.999))
            bwn = max(0.001, min(bwn, 1.0))
            bhn = max(0.001, min(bhn, 1.0))
            if 0.001 < xc < 0.999 and 0.001 < yc < 0.999:
                f.write(f"{cls_id} {xc:.6f} {yc:.6f} {bwn:.6f} {bhn:.6f}\n")

    # ── Build Ground Truth sequence (direction-aware) ────────────
    #    Each box entry: (cls_id, x1, y1, x2, y2)
    valid_boxes = []
    for (cls_id, x1, y1, x2, y2) in boxes:
        xc = (x1 + (x2-x1)/2) / width
        yc = (y1 + (y2-y1)/2) / height
        if 0.001 < xc < 0.999 and 0.001 < yc < 0.999:
            valid_boxes.append({'cls_id': cls_id, 'xc': xc, 'yc': yc})

    if direction == 'RTL':
        ordered = sorted(valid_boxes, key=lambda b: -b['xc'])
        reading_order = 'right_to_left'
    else:  # LTR
        ordered = sorted(valid_boxes, key=lambda b: b['xc'])
        reading_order = 'left_to_right'

    gt_sequence  = [class_names[b['cls_id']] for b in ordered]
    gt_class_ids = [b['cls_id']              for b in ordered]

    gt_data = {
        'image_id':     image_id,
        'direction':    direction,
        'reading_order': reading_order,
        'sequence':     gt_sequence,
        'class_ids':    gt_class_ids,
        'num_chars':    len(gt_sequence),
    }
    gt_path = out_gt / f"{image_id}.json"
    gt_path.write_text(json.dumps(gt_data, ensure_ascii=False, indent=2), encoding='utf-8')

    # ── Save Metadata ────────────────────────────────────────────
    rot_min, rot_max = P['rotation_range']
    metadata = {
        'image_id':           image_id,
        'direction':          direction,
        'level':              level,
        'num_chars':          len(valid_boxes),
        'rotation_min':       rot_min,
        'rotation_max':       rot_max,
        'noise_sigma':        P['noise_sigma'],
        'blur_sigma':         P['final_blur_sigma'],
        'perspective_shift':  P['perspective_shift'],
        'elastic_alpha':      P['elastic_alpha'],
        'weathering_applied': aug_record['weathering_applied'],
        'cracks_applied':     aug_record['cracks_applied'],
        'shadows_applied':    aug_record['shadows_applied'],
        'erosion_applied':    aug_record['erosion_applied'],
        'chipping_applied':   aug_record['chipping_applied'],
        'deposit_applied':    aug_record['deposit_applied'],
        'dof_applied':        aug_record['dof_applied'],
        'elastic_applied':    aug_record['elastic_applied'],
        'rock_type':          aug_record['rock_type'],
        'canvas_width':       width,
        'canvas_height':      height,
        # Confirmation: no flips, no TTB, no Diag
        'horizontal_flip':    False,
        'vertical_flip':      False,
        'rotation_90_180_270': False,
    }
    meta_path = out_metadata / f"{image_id}.json"
    meta_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')

    return True


# ──────────────────────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  Safaitic OCR — Test Set V2 Generator")
    print(f"  Total: {TOTAL} | A:{DISTRIBUTION['A']} B:{DISTRIBUTION['B']} C:{DISTRIBUTION['C']}")
    print(f"  Directions: RTL {DIRECTION_WEIGHTS['RTL']*100:.0f}% / LTR {DIRECTION_WEIGHTS['LTR']*100:.0f}%")
    print(f"  TTB=0  Diag=0  HFlip=0  VFlip=0")
    print("=" * 60)

    # ── Setup output directories ────────────────────────────────
    if OUTPUT_DIR.exists():
        print(f"[!] '{OUTPUT_DIR.name}' already exists. Removing...")
        shutil.rmtree(OUTPUT_DIR)

    out_images   = OUTPUT_DIR / "images"
    out_labels   = OUTPUT_DIR / "labels"
    out_metadata = OUTPUT_DIR / "metadata"
    out_gt       = OUTPUT_DIR / "ground_truth"

    for d in [out_images, out_labels, out_metadata, out_gt]:
        d.mkdir(parents=True, exist_ok=True)

    # ── Load resources ──────────────────────────────────────────
    print("[*] Loading resources...")
    with open(MANIFEST, 'r', encoding='utf-8') as f:
        manifest = json.load(f)
    class_names = [c['glyph_name'] for c in manifest['class_order']]
    nc = len(class_names)

    normal_glyphs = load_glyphs(str(GLYPH_DIR / 'Normal'))
    square_glyphs = load_glyphs(str(GLYPH_DIR / 'Square'))
    if not normal_glyphs and not square_glyphs:
        normal_glyphs = load_glyphs(str(GLYPH_DIR))
    print(f"[+] {len(normal_glyphs)} Normal glyphs, {len(square_glyphs)} Square glyphs, {nc} classes")

    # ── Generate by level ───────────────────────────────────────
    csv_rows       = []
    total_generated = 0
    dir_counts     = {'RTL': 0, 'LTR': 0}
    aug_counts     = {k: 0 for k in ['weathering','cracks','shadows','erosion','deposit','dof','elastic']}
    img_counter    = 1  # global unique 1-based counter → tv2_000001 ... tv2_003000

    t_start = time.time()

    for level, count in DISTRIBUTION.items():
        print(f"\n{'='*50}")
        print(f"  Level {level}: {count} images")
        print(f"{'='*50}")

        generated = 0
        attempts  = 0

        while generated < count and attempts < count * 6:
            attempts += 1
            image_id  = f"tv2_{img_counter:06d}"
            direction = random.choices(DIRECTIONS, weights=DIR_WEIGHTS_LIST)[0]

            ok = generate_sample_v2(
                manifest      = manifest,
                normal_glyphs = normal_glyphs,
                square_glyphs = square_glyphs,
                image_id      = image_id,
                level         = level,
                direction     = direction,
                out_images    = out_images,
                out_labels    = out_labels,
                out_metadata  = out_metadata,
                out_gt        = out_gt,
                class_names   = class_names,
            )

            if ok:
                dir_counts[direction] += 1

                # Read saved metadata for aug tracking
                meta = json.loads((out_metadata / f"{image_id}.json").read_text())
                for k, mk in [('weathering','weathering_applied'),('cracks','cracks_applied'),
                               ('shadows','shadows_applied'),('erosion','erosion_applied'),
                               ('deposit','deposit_applied'),('dof','dof_applied'),
                               ('elastic','elastic_applied')]:
                    if meta.get(mk, False):
                        aug_counts[k] += 1

                gt_data = json.loads((out_gt / f"{image_id}.json").read_text())
                csv_rows.append({
                    'image_id':      image_id,
                    'image_path':    f"images/{image_id}.jpg",
                    'label_path':    f"labels/{image_id}.txt",
                    'metadata_path': f"metadata/{image_id}.json",
                    'gt_path':       f"ground_truth/{image_id}.json",
                    'direction':     direction,
                    'level':         level,
                    'num_chars':     gt_data['num_chars'],
                    'ground_truth':  ','.join(gt_data['sequence']),
                })

                img_counter  += 1
                generated    += 1
                total_generated += 1

                if generated % 200 == 0:
                    elapsed = time.time() - t_start
                    print(f"    {generated}/{count} images  [{elapsed:.0f}s]")

        print(f"  [OK] Level {level}: {generated} images")

    # ── Write dataset.yaml (Ultralytics compatible) ─────────────
    yaml_txt = (
        f"path: {OUTPUT_DIR.as_posix()}\n"
        f"train: images\n"
        f"val:   images\n"
        f"test:  images\n"
        f"nc: {nc}\n"
        f"names: {class_names}\n"
    )
    (OUTPUT_DIR / "dataset.yaml").write_text(yaml_txt, encoding='utf-8')

    # ── Write test.csv ───────────────────────────────────────────
    csv_path = OUTPUT_DIR / "test.csv"
    fieldnames = ['image_id','image_path','label_path','metadata_path','gt_path',
                  'direction','level','num_chars','ground_truth']
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(csv_rows)

    # ── Final Report ─────────────────────────────────────────────
    elapsed = time.time() - t_start
    print("\n" + "="*60)
    print("  GENERATION COMPLETE")
    print("="*60)
    print(f"  Total images     : {total_generated}")
    print(f"  Level A          : {DISTRIBUTION['A']}")
    print(f"  Level B          : {DISTRIBUTION['B']}")
    print(f"  Level C          : {DISTRIBUTION['C']}")
    print()
    print(f"  Direction RTL    : {dir_counts['RTL']}  ({dir_counts['RTL']/total_generated*100:.1f}%)")
    print(f"  Direction LTR    : {dir_counts['LTR']}  ({dir_counts['LTR']/total_generated*100:.1f}%)")
    print(f"  Direction TTB    : 0  (0.0%)")
    print(f"  Direction Diag   : 0  (0.0%)")
    print(f"  Horizontal Flip  : 0  (0.0%)")
    print(f"  Vertical Flip    : 0  (0.0%)")
    print()
    for aug, cnt in aug_counts.items():
        pct = cnt / total_generated * 100
        print(f"  {aug:<20}: {cnt}  ({pct:.1f}%)")
    print()
    print(f"  Time elapsed     : {elapsed:.1f}s")
    print(f"  Output dir       : {OUTPUT_DIR}")
    print(f"  test.csv         : {csv_path}")
    print("="*60)

    # ── Write generation summary JSON ────────────────────────────
    summary = {
        'total':          total_generated,
        'distribution':   DISTRIBUTION,
        'directions':     dir_counts,
        'augmentations':  aug_counts,
        'nc':             nc,
        'classes':        class_names,
        'id_prefix':      'tv2_',
        'horizontal_flip': 0,
        'vertical_flip':   0,
        'ttb':             0,
        'diag':            0,
        'time_seconds':   round(elapsed, 1),
    }
    (OUTPUT_DIR / "generation_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
    print("[+] generation_summary.json saved.")


if __name__ == "__main__":
    main()
