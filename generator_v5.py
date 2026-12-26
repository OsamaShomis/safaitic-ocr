"""
generator_v5.py — SafaiticYoloGeneratorV5
==========================================
Phase 2: YOLOv8 Small Pretraining
- Color distribution: 65% warm brown, 20% beige/sandy, 12% ochre/gray-brown, 3% dark
- No pure-black backgrounds (alpha channel fix enforced)
- Replay buffer: 15% samples from previous levels per chunk
- Fixed Validation/Test set generation mode
- Curriculum Learning: A (clean) -> B (weathered) -> C (hard)
"""

import os
import json
import glob
import random
import math
import csv
import shutil
import cv2
import numpy as np
from pathlib import Path

# ============================================================
# ROCK COLOR CONFIGS  — Warm Palette (65% warm, 20% sandy, 12% ochre, 3% dark)
# ============================================================

# (name, base_BGR, vein_strength, weight)
ROCK_CONFIGS = {
    # ---- WARM BROWN (65% combined weight) ----
    # OpenCV BGR order: (Blue, Green, Red)
    'sandstone_warm':    {'base': np.array([110, 155, 200], np.float32), 'vein': 0.14, 'weight': 15},  # warm orange-brown
    'sandstone_deep':    {'base': np.array([ 95, 140, 185], np.float32), 'vein': 0.12, 'weight': 10},  # medium brown
    'brown_stone':       {'base': np.array([ 80, 125, 170], np.float32), 'vein': 0.10, 'weight': 12},  # deep warm brown
    'terracotta':        {'base': np.array([ 75, 110, 175], np.float32), 'vein': 0.11, 'weight': 10},  # terracotta
    'rust_stone':        {'base': np.array([ 70, 105, 168], np.float32), 'vein': 0.09, 'weight':  8},  # rust
    # ---- SANDY / BEIGE (20% combined weight) ----
    'limestone_warm':    {'base': np.array([150, 175, 210], np.float32), 'vein': 0.10, 'weight': 10},  # warm beige
    'desert_sand':       {'base': np.array([140, 185, 225], np.float32), 'vein': 0.13, 'weight':  5},  # sandy
    'warm_beige':        {'base': np.array([145, 178, 215], np.float32), 'vein': 0.08, 'weight':  5},  # light beige
    # ---- OCHRE / GRAY-BROWN (12% combined weight) ----
    'ochre_stone':       {'base': np.array([100, 130, 170], np.float32), 'vein': 0.09, 'weight':  6},  # ochre
    'basalt_warm':       {'base': np.array([110, 125, 148], np.float32), 'vein': 0.08, 'weight':  3},  # warm gray
    'flint_ochre':       {'base': np.array([105, 120, 140], np.float32), 'vein': 0.07, 'weight':  3},  # flint
    # ---- DARK (3% weight — hard level only) ----
    'dark_basalt':       {'base': np.array([ 95, 100, 118], np.float32), 'vein': 0.09, 'weight':  1},  # dark stone
    'dark_desert':       {'base': np.array([ 88,  98, 118], np.float32), 'vein': 0.07, 'weight':  1},
    'obsidian':          {'base': np.array([ 80,  90, 108], np.float32), 'vein': 0.06, 'weight':  1},
}

# Pre-compute weighted lists for fast random selection
_WARM_TYPES  = ['sandstone_warm', 'sandstone_deep', 'brown_stone', 'terracotta', 'rust_stone']
_SANDY_TYPES = ['limestone_warm', 'desert_sand', 'warm_beige']
_OCHRE_TYPES = ['ochre_stone', 'basalt_warm', 'flint_ochre']
_DARK_TYPES  = ['dark_basalt', 'dark_desert', 'obsidian']

# Per-level allowed types (to enforce 3% dark only for C)
LEVEL_ROCK_POOLS = {
    'A': _WARM_TYPES * 13 + _SANDY_TYPES * 4,             # 100% warm/sandy
    'B': _WARM_TYPES * 10 + _SANDY_TYPES * 4 + _OCHRE_TYPES * 3,  # ~97% warm
    'C': _WARM_TYPES *  9 + _SANDY_TYPES * 3 + _OCHRE_TYPES * 3 + _DARK_TYPES * 3,  # ~3% dark
}

# ============================================================
# DIFFICULTY PRESETS
# ============================================================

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


# ============================================================
# ROCK BACKGROUND GENERATOR
# ============================================================

def create_rock_background(width, height, rock_type, noise_strength):
    """Generate a realistic warm-toned rock background."""
    cfg = ROCK_CONFIGS[rock_type]
    base_color = cfg['base'].copy()
    vein_s = cfg['vein']

    # Ensure no pure black output (minimum brightness 90)
    base_color = np.clip(base_color, 90, 240)

    composite = np.zeros((height, width), dtype=np.float32)
    for i, sigma in enumerate([max(height, width) * 0.15,
                                max(height, width) * 0.04,
                                max(height, width) * 0.01]):
        layer = np.random.randn(height, width).astype(np.float32) * noise_strength[i]
        ksize = int(sigma * 3) | 1
        ksize = max(ksize, 3)
        blurred = cv2.GaussianBlur(layer, (ksize, ksize), sigma)
        composite += blurred

    # Stone veins
    vein_raw = np.random.randn(height, width).astype(np.float32)
    vein_angle = random.uniform(0, math.pi)
    kx = max(int(width * 0.3) | 1, 3)
    ky = max(int(height * 0.02) | 1, 3)
    vein = cv2.GaussianBlur(vein_raw, (kx, ky), 0)
    M_rot = cv2.getRotationMatrix2D((width // 2, height // 2), math.degrees(vein_angle), 1)
    vein = cv2.warpAffine(vein, M_rot, (width, height))
    composite += np.abs(vein) * vein_s * 30  # reduced from 40 to keep lighter

    bg = np.zeros((height, width, 3), dtype=np.float32)
    for c in range(3):
        bg[:, :, c] = base_color[c] + composite

    # Gradient for realism (very subtle)
    grad_angle = random.uniform(0, 2 * math.pi)
    gy = (np.linspace(0.96, 1.04, height) * (0.5 + 0.5 * math.sin(grad_angle))).reshape(-1, 1, 1)
    gx = (np.linspace(0.96, 1.04, width) * (0.5 + 0.5 * math.cos(grad_angle))).reshape(1, -1, 1)
    bg = np.clip(bg * gy * gx, 90, 255).astype(np.uint8)  # min=90 prevents darkness

    bg = cv2.GaussianBlur(bg, (3, 3), 0)

    # Very subtle grain
    grain = np.random.randint(-5, 6, (height, width, 3), dtype=np.int16)
    bg = np.clip(bg.astype(np.int16) + grain, 90, 255).astype(np.uint8)

    return bg


# ============================================================
# AUGMENTATION HELPERS
# ============================================================

def apply_perspective(img, boxes, shift_factor):
    h, w = img.shape[:2]
    pts1 = np.float32([[0, 0], [w, 0], [0, h], [w, h]])
    dx = w * shift_factor
    dy = h * shift_factor
    pts2 = np.float32([
        [random.uniform(0, dx), random.uniform(0, dy)],
        [w - random.uniform(0, dx), random.uniform(0, dy)],
        [random.uniform(0, dx), h - random.uniform(0, dy)],
        [w - random.uniform(0, dx), h - random.uniform(0, dy)]
    ])
    M = cv2.getPerspectiveTransform(pts1, pts2)
    dst = cv2.warpPerspective(img, M, (w, h), borderMode=cv2.BORDER_REPLICATE)
    new_boxes = []
    for (cls_id, x_min, y_min, x_max, y_max) in boxes:
        corners = np.float32([[x_min, y_min], [x_max, y_min],
                               [x_min, y_max], [x_max, y_max]]).reshape(-1, 1, 2)
        tc = cv2.perspectiveTransform(corners, M).reshape(-1, 2)
        nx_min, ny_min = np.min(tc, axis=0)
        nx_max, ny_max = np.max(tc, axis=0)
        new_boxes.append((cls_id, nx_min, ny_min, nx_max, ny_max))
    return dst, new_boxes


def apply_elastic_transform(image, alpha, sigma=4):
    if alpha == 0:
        return image
    try:
        from scipy.ndimage import map_coordinates
    except ImportError:
        return image
    rs = np.random.RandomState(None)
    shape = image.shape
    dx = cv2.GaussianBlur((rs.rand(*shape[:2]) * 2 - 1), (0, 0), sigma) * alpha
    dy = cv2.GaussianBlur((rs.rand(*shape[:2]) * 2 - 1), (0, 0), sigma) * alpha
    x, y = np.meshgrid(np.arange(shape[1]), np.arange(shape[0]))
    indices = np.reshape(y + dy, (-1, 1)), np.reshape(x + dx, (-1, 1))
    dst = np.zeros_like(image)
    if len(shape) == 3:
        for i in range(shape[2]):
            dst[:, :, i] = map_coordinates(image[:, :, i], indices, order=1, mode='reflect').reshape(shape[:2])
    else:
        dst = map_coordinates(image, indices, order=1, mode='reflect').reshape(shape[:2])
    return dst


def apply_chipping(glyph_mask, num_chips_range):
    h, w = glyph_mask.shape
    num_chips = random.randint(*num_chips_range)
    for _ in range(num_chips):
        cx, cy = random.randint(0, w), random.randint(0, h)
        r = random.randint(1, 5)
        cv2.circle(glyph_mask, (cx, cy), r, 0, -1)
    return glyph_mask


def apply_erosion_dilation(glyph_mask, do_erosion):
    if not do_erosion:
        return glyph_mask
    kernel = np.ones((3, 3), np.uint8)
    if random.random() > 0.5:
        return cv2.erode(glyph_mask, kernel, iterations=random.randint(1, 2))
    else:
        return cv2.dilate(glyph_mask, kernel, iterations=random.randint(1, 2))


# ============================================================
# MAIN SAMPLE GENERATOR
# ============================================================

def generate_sample(manifest, normal_glyphs, square_glyphs, output_dir,
                    split, img_id, difficulty='B'):
    """
    Generate a single annotated sample.

    Args:
        difficulty: 'A' (clean), 'B' (realistic), or 'C' (hard)
        split: 'train', 'val', or 'test'
    """
    P = DIFFICULTY_PRESETS[difficulty]

    # Canvas size — balanced for good thumbnail visibility
    sizes = [(640, 640), (800, 640), (640, 800), (960, 480), (480, 960)]
    width, height = random.choice(sizes)

    # Rock background — warm-weighted selection
    rock_pool = LEVEL_ROCK_POOLS[difficulty]
    rock_type = random.choice(rock_pool)
    bg = create_rock_background(width, height, rock_type, P['rock_noise_strength'])

    classes = manifest['class_order']

    # Glyph Layout
    num_chars = random.randint(*P['num_chars'])
    num_lines = random.randint(1, 3)
    chars_per_line = max(1, num_chars // num_lines)

    direction = random.choice(['LTR', 'RTL', 'TTB', 'Diag'])

    text_mask = np.zeros((height, width), dtype=np.uint8)
    occupied = np.zeros((height, width), dtype=np.uint8)
    boxes = []

    base_glyph_h = int((height / (num_lines + 1)) * 0.55)
    base_glyph_h = max(20, min(base_glyph_h, 200))

    for line in range(num_lines):
        line_center_y = int((height / (num_lines + 1)) * (line + 1))
        line_center_x = int((width / (num_lines + 1)) * (line + 1))
        start_x = int(width * 0.05)
        start_y = int(height * 0.05)

        if direction == 'RTL':
            start_x = int(width * 0.95)
        elif direction == 'TTB':
            start_y = int(height * 0.05)
        elif direction == 'Diag':
            start_y = int(height * 0.05) + (line * int(height * 0.15))

        current_x = start_x
        current_y = line_center_y if direction in ['LTR', 'RTL'] else start_y

        line_glyph_dict = normal_glyphs if random.random() > 0.5 else square_glyphs

        for _ in range(chars_per_line):
            char_info = random.choice(classes)
            cls_id = char_info['class_id']
            glyph_name = char_info['glyph_name']

            if random.random() < 0.3:
                gap = random.randint(10, 30)
                if direction == 'LTR':    current_x += gap
                elif direction == 'RTL':  current_x -= gap
                elif direction == 'TTB':  current_y += gap
                else:                     current_x += gap // 2; current_y += gap // 2

            glyph_dict = line_glyph_dict
            if glyph_name not in glyph_dict:
                alt = square_glyphs if line_glyph_dict is normal_glyphs else normal_glyphs
                if glyph_name not in alt:
                    continue
                glyph_dict = alt

            glyph_img = glyph_dict[glyph_name]

            target_h = int(base_glyph_h * random.uniform(0.75, 1.15))
            target_h = max(10, target_h)
            gh, gw = glyph_img.shape[:2]
            if gh == 0:
                continue
            scale = target_h / gh
            new_gh = max(1, int(gh * scale))
            new_gw = max(1, int(gw * scale))

            g_resized = cv2.resize(glyph_img, (new_gw, new_gh))

            do_erosion = random.random() < P['erosion_prob']
            g_aug = apply_erosion_dilation(g_resized, do_erosion)
            g_aug = apply_chipping(g_aug, P['chipping_chips'])

            rot_min, rot_max = P['rotation_range']
            angle = random.uniform(rot_min, rot_max)
            rot_M = cv2.getRotationMatrix2D((new_gw / 2, new_gh / 2), angle, 1)
            g_rotated = cv2.warpAffine(g_aug, rot_M, (new_gw, new_gh))

            y_jitter = int(new_gh * random.uniform(-P['y_jitter'], P['y_jitter']))

            if direction == 'RTL':
                current_x -= new_gw + random.randint(3, 15)
                paste_x, paste_y = current_x, current_y - new_gh // 2 + y_jitter
            elif direction == 'LTR':
                paste_x, paste_y = current_x, current_y - new_gh // 2 + y_jitter
                current_x += new_gw + random.randint(3, 15)
            elif direction == 'TTB':
                paste_x = line_center_x - new_gw // 2 + int(new_gw * random.uniform(-0.2, 0.2))
                paste_y = current_y
                current_y += new_gh + random.randint(3, 15)
            else:
                paste_x, paste_y = current_x, current_y + y_jitter
                current_x += new_gw + random.randint(2, 8)
                current_y += int(new_gh * 0.6) + random.randint(2, 8)

            paste_x, paste_y = int(paste_x), int(paste_y)
            if paste_x < 0 or paste_y < 0:
                if direction in ['LTR', 'RTL', 'Diag']:
                    break
                continue
            if paste_x + new_gw > width or paste_y + new_gh > height:
                if direction in ['LTR', 'RTL', 'Diag']:
                    break
                continue

            region = occupied[paste_y:paste_y + new_gh, paste_x:paste_x + new_gw]
            glyph_pixels = (g_rotated > 64)
            total = glyph_pixels.sum()
            overlap = np.logical_and(region > 0, glyph_pixels).sum()

            if total > 0 and overlap / total > 0.15:
                nudge = new_gw // 3
                paste_x += nudge if direction == 'LTR' else -nudge
                current_x += nudge if direction == 'LTR' else -nudge
                if paste_x < 0 or paste_x + new_gw > width:
                    continue
                region = occupied[paste_y:paste_y + new_gh, paste_x:paste_x + new_gw]
                overlap = np.logical_and(region > 0, glyph_pixels).sum()
                if total > 0 and overlap / total > 0.15:
                    continue

            roi = text_mask[paste_y:paste_y + new_gh, paste_x:paste_x + new_gw]
            text_mask[paste_y:paste_y + new_gh, paste_x:paste_x + new_gw] = np.maximum(roi, g_rotated)
            occupied[paste_y:paste_y + new_gh, paste_x:paste_x + new_gw] = np.maximum(
                region, (g_rotated > 64).astype(np.uint8) * 255
            )
            boxes.append((cls_id, paste_x, paste_y, paste_x + new_gw, paste_y + new_gh))

    if not boxes:
        return False

    # Elastic distortion
    text_mask = apply_elastic_transform(text_mask, alpha=P['elastic_alpha'])

    # Mineral Deposits (warm-toned)
    if random.random() < P['deposit_prob']:
        dep_noise = np.random.randn(height, width).astype(np.float32)
        dep_noise = cv2.GaussianBlur(dep_noise, (15, 15), 0)
        dep_mask = (dep_noise > 1.2).astype(np.float32)[..., np.newaxis]
        # Warm deposits: salt/mineral (beige) or iron oxide (reddish)
        dep_color = np.array([170, 190, 210] if random.random() < 0.6 else [90, 120, 180], dtype=np.float32)
        bg = (bg.astype(np.float32) * (1 - dep_mask * 0.6) + dep_color * (dep_mask * 0.6)).astype(np.uint8)
        bg = np.clip(bg, 55, 255)  # Anti-black guard

    # Text Weathering / Sandblasting
    if random.random() < P['weathering_prob']:
        w_noise = np.random.randn(height, width).astype(np.float32)
        w_noise = cv2.GaussianBlur(w_noise, (3, 3), 0)
        w_mask = (w_noise > P['weathering_thresh']).astype(np.uint8)
        text_mask = np.where(w_mask, 0, text_mask)

    # BLEND — Engraved glyphs into stone (background stays warm/bright!)
    float_mask = text_mask.astype(np.float32) / 255.0
    blend_min, blend_max = P['blend_strength']
    blend_strength = random.uniform(blend_min, blend_max)

    light_angle = random.uniform(0, 2 * math.pi)
    lx = math.cos(light_angle)
    ly = math.sin(light_angle)

    sobel_x = cv2.Sobel(text_mask.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3)
    sobel_y = cv2.Sobel(text_mask.astype(np.float32), cv2.CV_32F, 0, 1, ksize=3)
    lighting = -(sobel_x * lx + sobel_y * ly)
    max_l = np.max(np.abs(lighting)) + 1e-6
    lighting = lighting / max_l

    # Engrave: carve glyph area slightly darker into the stone
    # Background is kept at full brightness; only the glyph pixels are slightly darkened
    bg_f = bg.astype(np.float32)
    # glyph_darkening: 0 = no change, blend_strength*0.5 = max darkening
    glyph_darkening = float_mask * (blend_strength * 0.5)
    # Edge highlights (natural stone reflection from chisel)
    edge_highlight = (lighting * 20).astype(np.float32)

    for c in range(3):
        bg_f[:, :, c] = bg_f[:, :, c] * (1.0 - glyph_darkening) + edge_highlight
    bg = np.clip(bg_f, 60, 255).astype(np.uint8)


    # Perspective
    bg, boxes = apply_perspective(bg, boxes, P['perspective_shift'])

    # Rock Cracks (natural brown-gray)
    if random.random() < P['crack_prob']:
        for _ in range(random.randint(1, 3)):
            cx, cy = random.randint(0, width), random.randint(0, height)
            pts = [(cx, cy)]
            for _ in range(random.randint(100, 600)):
                cx += random.choice([-2, -1, 0, 1, 2])
                cy += random.choice([-2, -1, 0, 1, 2])
                pts.append((cx, cy))
            pts_arr = np.array(pts, np.int32).reshape(-1, 1, 2)
            crack_color = (random.randint(55, 90), random.randint(58, 95), random.randint(60, 100))
            cv2.polylines(bg, [pts_arr], False, crack_color, random.randint(1, 3))
            highlight = (min(crack_color[0]+60, 200), min(crack_color[1]+60, 200), min(crack_color[2]+60, 200))
            cv2.polylines(bg, [pts_arr + np.array([1, 1])], False, highlight, 1)

    # Cast Shadows
    if random.random() < P['shadow_prob']:
        shadow_mask = np.zeros((height, width), dtype=np.float32)
        n_pts = random.randint(3, 5)
        pts = np.array([[random.randint(-width // 2, width + width // 2),
                         random.randint(-height // 2, height + height // 2)]
                        for _ in range(n_pts)], np.int32).reshape(-1, 1, 2)
        cv2.fillPoly(shadow_mask, [pts], 1.0)
        shadow_mask = cv2.GaussianBlur(shadow_mask, (151, 151), 0)
        shadow_mask = shadow_mask[..., np.newaxis] * random.uniform(0.3, 0.6)
        bg = np.clip((bg.astype(np.float32) * (1 - shadow_mask)), 55, 255).astype(np.uint8)

    # Depth of Field blur
    if random.random() < P['dof_prob']:
        fx = random.randint(width // 4, 3 * width // 4)
        fy = random.randint(height // 4, 3 * height // 4)
        Y, X = np.ogrid[:height, :width]
        dist = np.sqrt((X - fx) ** 2 + (Y - fy) ** 2)
        max_dist = np.sqrt(width ** 2 + height ** 2) * 0.7
        blur_mask = np.clip(dist / max_dist, 0, 1).astype(np.float32) ** 1.5
        blurred = cv2.GaussianBlur(bg, (15, 15), 0)
        bm3 = np.stack([blur_mask] * 3, axis=2)
        bg = np.clip(bg.astype(np.float32) * (1 - bm3) + blurred.astype(np.float32) * bm3, 55, 255).astype(np.uint8)

    # Final Blur
    if P['final_blur_sigma'] > 0:
        ks = int(P['final_blur_sigma'] * 4) | 1
        bg = cv2.GaussianBlur(bg, (ks, ks), P['final_blur_sigma'])

    # Final noise
    noise = np.random.randn(height, width, 3) * P['noise_sigma']
    bg = np.clip(bg.astype(np.float32) + noise, 55, 255).astype(np.uint8)

    # SAVE
    os.makedirs(os.path.join(output_dir, 'images', split), exist_ok=True)
    os.makedirs(os.path.join(output_dir, 'labels', split), exist_ok=True)

    img_path = os.path.join(output_dir, 'images', split, f'sample_{img_id:05d}.jpg')
    cv2.imwrite(img_path, bg)

    label_path = os.path.join(output_dir, 'labels', split, f'sample_{img_id:05d}.txt')
    with open(label_path, 'w') as f:
        for (cls_id, x1, y1, x2, y2) in boxes:
            bw = x2 - x1
            bh = y2 - y1
            xc = (x1 + bw / 2) / width
            yc = (y1 + bh / 2) / height
            bw_n = bw / width
            bh_n = bh / height
            xc = max(0.001, min(xc, 0.999))
            yc = max(0.001, min(yc, 0.999))
            bw_n = max(0.001, min(bw_n, 1.0))
            bh_n = max(0.001, min(bh_n, 1.0))
            if 0.001 < xc < 0.999 and 0.001 < yc < 0.999:
                f.write(f"{cls_id} {xc:.6f} {yc:.6f} {bw_n:.6f} {bh_n:.6f}\n")

    return True


# ============================================================
# GLYPH LOADER
# ============================================================

def load_glyphs(directory):
    """Load glyph images, stripping numeric prefixes (e.g. 16_alif -> alif)."""
    glyphs = {}
    if not os.path.exists(directory):
        return glyphs
    for filepath in glob.glob(os.path.join(directory, '*.png')) + glob.glob(os.path.join(directory, '*.jpg')):
        raw_name = os.path.splitext(os.path.basename(filepath))[0]
        if '_' in raw_name and raw_name.split('_')[0].isdigit():
            name = '_'.join(raw_name.split('_')[1:])
        else:
            name = raw_name

        img = cv2.imread(filepath, cv2.IMREAD_UNCHANGED)
        if img is None:
            continue
        if len(img.shape) == 3:
            if img.shape[2] == 4:
                # Alpha channel fix: prevent pure-black from missing alpha
                alpha = img[:, :, 3]
                # If alpha is near-zero but pixel not black, treat as opaque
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


# ============================================================
# DATASET.YAML WRITER
# ============================================================

def write_dataset_yaml(output_dir, manifest):
    classes = manifest['class_order']
    yaml_content = (
        f"path: {os.path.abspath(output_dir)}\n"
        f"train: images/train\n"
        f"val:   images/val\n"
        f"test:  images/test\n"
        f"nc: {len(classes)}\n"
        f"names: {[c['glyph_name'] for c in classes]}\n"
    )
    os.makedirs(output_dir, exist_ok=True)
    with open(os.path.join(output_dir, 'dataset.yaml'), 'w') as f:
        f.write(yaml_content)
    print(f"[+] dataset.yaml written: {len(classes)} classes.")


# ============================================================
# CONTACT SHEET — visual QA
# ============================================================

def build_contact_sheet(image_dir, out_path, cols=5, thumb_size=(200, 200)):
    """Build a contact sheet image from a directory of images."""
    paths = sorted(glob.glob(os.path.join(image_dir, '**', '*.jpg'), recursive=True))[:50]
    if not paths:
        print("[!] No images found for contact sheet.")
        return

    thumbs = []
    for p in paths:
        img = cv2.imread(p)
        if img is None:
            continue
        img = cv2.resize(img, thumb_size)
        thumbs.append(img)

    rows = math.ceil(len(thumbs) / cols)
    h, w = thumb_size[1], thumb_size[0]
    sheet = np.ones((rows * h, cols * w, 3), dtype=np.uint8) * 255

    for i, thumb in enumerate(thumbs):
        r, c = divmod(i, cols)
        sheet[r*h:(r+1)*h, c*w:(c+1)*w] = thumb

    cv2.imwrite(out_path, sheet)
    print(f"[+] Contact sheet saved: {out_path}")


# ============================================================
# MAIN
# ============================================================

if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description="SafaiticYoloGeneratorV5 — Phase 2 Curriculum")
    parser.add_argument('--mode', choices=['preview', 'train', 'fixed_val', 'fixed_test'],
                        default='preview',
                        help="'preview': 50 images for QA. 'train': chunk data. "
                             "'fixed_val': generate fixed validation set. 'fixed_test': generate fixed test set.")
    parser.add_argument('--count', type=int, default=500,
                        help="[train mode] Images per chunk.")
    parser.add_argument('--level', type=str, choices=['A', 'B', 'C', 'mixed'], default='A',
                        help="Difficulty level.")
    parser.add_argument('--start-id', type=int, default=0,
                        help="Starting image ID (for resume support).")
    parser.add_argument('--output-dir', type=str, default='synthetic_dataset',
                        help="Output directory.")
    parser.add_argument('--replay-dir', type=str, default=None,
                        help="Directory of previous-level images to include as 15% replay.")
    args = parser.parse_args()

    # Load resources
    print("[*] Loading resources...")
    with open('fonts/font_manifest.json', 'r', encoding='utf-8') as f:
        manifest = json.load(f)

    normal_glyphs = load_glyphs('glyph_images/Normal')
    square_glyphs = load_glyphs('glyph_images/Square')
    if not normal_glyphs and not square_glyphs:
        normal_glyphs = load_glyphs('glyph_images')
    print(f"[+] Loaded {len(normal_glyphs)} Normal glyphs and {len(square_glyphs)} Square glyphs.")

    if args.mode == 'preview':
        # Generate 50 preview images: 17A + 20B + 13C
        out = 'preview_v5'
        os.makedirs(out, exist_ok=True)
        counts = {'A': 17, 'B': 20, 'C': 13}
        img_id = 0
        for lvl, cnt in counts.items():
            lvl_dir = os.path.join(out, f'level_{lvl.lower()}')
            ok = 0
            while ok < cnt:
                if generate_sample(manifest, normal_glyphs, square_glyphs,
                                   lvl_dir, 'all', img_id, difficulty=lvl):
                    ok += 1
                    img_id += 1
            print(f"  [Level {lvl}] Generated {ok} images -> {lvl_dir}/images/all/")

        build_contact_sheet(out, 'preview_v5_contact_sheet.jpg', cols=5, thumb_size=(240, 180))
        print("\n[+] Preview done!")
        print("[+] Contact sheet: preview_v5_contact_sheet.jpg")
        print("[*] Please review the contact sheet before running --mode train.")

    elif args.mode in ('fixed_val', 'fixed_test'):
        # Generate a balanced fixed set (A+B+C combined)
        out = 'fixed_val_set' if args.mode == 'fixed_val' else 'fixed_test_set'
        split = 'val' if args.mode == 'fixed_val' else 'test'
        total = 300 if args.mode == 'fixed_val' else 150
        per_level = total // 3
        img_id = 0
        write_dataset_yaml(out, manifest)
        for lvl in ['A', 'B', 'C']:
            ok = 0
            while ok < per_level:
                if generate_sample(manifest, normal_glyphs, square_glyphs,
                                   out, split, img_id, difficulty=lvl):
                    ok += 1
                    img_id += 1
        print(f"[+] {args.mode}: {img_id} images saved to '{out}/{split}/'.")

    elif args.mode == 'train':
        output_dir = args.output_dir
        write_dataset_yaml(output_dir, manifest)

        level = args.level
        total = args.count
        replay_count = int(total * 0.15) if args.replay_dir else 0
        main_count = total - replay_count

        print(f"\n[*] TRAIN MODE (Level {level}): {main_count} main + {replay_count} replay images...")

        img_id = args.start_id
        generated = 0

        for i in range(main_count):
            split = 'val' if (i % 5 == 0) else 'train'
            if generate_sample(manifest, normal_glyphs, square_glyphs,
                               output_dir, split, img_id, difficulty=level):
                img_id += 1
                generated += 1
            if (i + 1) % 100 == 0:
                print(f"  Progress: {i+1}/{main_count} main, {generated} saved.")

        # Replay buffer — copy random samples from previous level's output
        if args.replay_dir and os.path.exists(args.replay_dir):
            prev_images = glob.glob(os.path.join(args.replay_dir, 'images', 'train', '*.jpg'))
            prev_labels = [p.replace('images', 'labels').replace('.jpg', '.txt') for p in prev_images]
            replay_pairs = [(i, l) for i, l in zip(prev_images, prev_labels) if os.path.exists(l)]
            random.shuffle(replay_pairs)
            replay_pairs = replay_pairs[:replay_count]
            os.makedirs(os.path.join(output_dir, 'images', 'train'), exist_ok=True)
            os.makedirs(os.path.join(output_dir, 'labels', 'train'), exist_ok=True)
            for src_img, src_lbl in replay_pairs:
                dst_img = os.path.join(output_dir, 'images', 'train', f'replay_{img_id:05d}.jpg')
                dst_lbl = os.path.join(output_dir, 'labels', 'train', f'replay_{img_id:05d}.txt')
                shutil.copy(src_img, dst_img)
                shutil.copy(src_lbl, dst_lbl)
                img_id += 1
            print(f"  [+] Replay: copied {len(replay_pairs)} samples from previous level.")

        print(f"\n[+] Done! {generated} images saved to '{output_dir}'.")
