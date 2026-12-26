from pathlib import Path
FONTS_DIR = Path(__file__).resolve().parent.parent / "fonts"
"""
app.py — Safaitic Annotator Pro
Flask backend: serves images, runs YOLO auto-label, applies image filters, saves annotations.
Run: python app.py
"""

import os, sys, json, base64, time, math
from pathlib import Path
from datetime import datetime

import cv2
import numpy as np
from flask import Flask, render_template, jsonify, request, send_file, abort, Response
from ultralytics import YOLO

# ─────────────────────────────────────────────────────────────
# Paths
# ─────────────────────────────────────────────────────────────
BASE_DIR        = Path(__file__).resolve().parent.parent
DATASETS = {
    "inscriptions":  BASE_DIR / "data" / "organized" / "inscriptions",
    "inscriptions2": BASE_DIR / "data" / "organized" / "inscriptions2",
}
INSCRIPTIONS    = DATASETS["inscriptions"]
GLYPH_NORMAL    = BASE_DIR / "glyph_images" / "normal"
GLYPH_SQUARE    = BASE_DIR / "glyph_images" / "square"
MANIFEST        = BASE_DIR / "fonts" / "font_manifest.json"
WEIGHTS         = BASE_DIR / "models" / "safaitic_super_hybrid_best.pt"
ANNOTATIONS_DIR = Path(__file__).resolve().parent / "annotations"   # metadata JSON
ANNOTATIONS_DIR.mkdir(exist_ok=True)

def resolve_image_path(rel_path, dataset_name=None):
    """Resolve relative image path across all datasets and benchmark directories."""
    if not rel_path:
        return None
    rel_p = Path(rel_path)
    fname = rel_p.name

    search_dirs = [
        BASE_DIR / "data" / "super_hybrid_dataset" / "test" / "images",
        BASE_DIR / "data" / "finetune_dataset" / "val" / "images",
        BASE_DIR / "data" / "real_annotated" / "images",
        BASE_DIR / "safaitic_flutter_app" / "assets" / "stones",
        DATASETS.get("inscriptions2", BASE_DIR / "data" / "organized" / "inscriptions2"),
        DATASETS.get("inscriptions", BASE_DIR / "data" / "organized" / "inscriptions"),
    ]

    if dataset_name and dataset_name in DATASETS:
        cand = DATASETS[dataset_name] / rel_p
        if cand.exists():
            return cand

    for sdir in search_dirs:
        if sdir.exists():
            cand = sdir / fname
            if cand.exists():
                return cand
            cand_rel = sdir / rel_p
            if cand_rel.exists():
                return cand_rel

    direct = BASE_DIR / rel_p
    if direct.exists():
        return direct

    return None

# Fine-tuning ready output (images + labels side by side)
REAL_OUT_DIR   = BASE_DIR / "data" / "real_annotated"
IMG_OUT_DIR    = REAL_OUT_DIR / "images"
LBL_OUT_DIR    = REAL_OUT_DIR / "labels"
IMG_OUT_DIR.mkdir(parents=True, exist_ok=True)
LBL_OUT_DIR.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
app.config['TEMPLATES_AUTO_RELOAD'] = True

@app.after_request
def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
    return response


# ─────────────────────────────────────────────────────────────
# Load resources at startup
# ─────────────────────────────────────────────────────────────
with open(MANIFEST, "r", encoding="utf-8") as f:
    _manifest = json.load(f)

CLASS_NAMES = [c["glyph_name"] for c in _manifest["class_order"]]
NC = len(CLASS_NAMES)

# Preload model (once)
print("[*] Loading YOLO model...")
_model = YOLO(str(WEIGHTS))
print(f"[+] Model loaded: {WEIGHTS.name}, {NC} classes")


def _load_inscriptions(dataset_name="inscriptions"):
    """Scan inscriptions directory and return list with annotation status."""
    target_dir = DATASETS.get(dataset_name, DATASETS["inscriptions"])
    if not target_dir.exists():
        target_dir = DATASETS["inscriptions"]
        dataset_name = "inscriptions"

    items = []
    for folder in sorted(target_dir.iterdir()):
        if not folder.is_dir() or folder.name.startswith(('.', '_')):
            continue
        siglum = folder.name
        img_dir = folder / "images"
        images = sorted(img_dir.glob("*.jpg")) + sorted(img_dir.glob("*.png")) + sorted(img_dir.glob("*.jpeg")) if img_dir.exists() else []

        # Check annotation status per image
        total = len(images)
        done = sum(
            1 for img in images
            if (LBL_OUT_DIR / f"{img.stem}.txt").exists()
            or (ANNOTATIONS_DIR / f"{img.stem}.txt").exists()
        )

        # Load metadata
        meta_path = folder / "metadata.json"
        transliteration = ""
        translation = ""
        if meta_path.exists():
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                transliteration = meta.get("transliteration", "")
                translation = meta.get("translation", "")
            except Exception:
                pass

        items.append({
            "siglum":         siglum,
            "total_images":   total,
            "annotated":      done,
            "transliteration": transliteration,
            "translation":    translation,
            "images":         [img.name for img in images],
            "dataset":        dataset_name,
        })
    return items


# ─────────────────────────────────────────────────────────────
# Image enhancement utilities
# ─────────────────────────────────────────────────────────────

def _read_image(img_path: Path) -> np.ndarray:
    img = cv2.imread(str(img_path))
    if img is None:
        raise FileNotFoundError(f"Cannot read: {img_path}")
    return img


def enhance_clahe(img: np.ndarray, clip: float = 3.0, tile: int = 8) -> np.ndarray:
    """CLAHE on L channel for stone inscription clarity."""
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=clip, tileGridSize=(tile, tile))
    l_eq = clahe.apply(l)
    merged = cv2.merge([l_eq, a, b])
    return cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)


def enhance_edge(img: np.ndarray, low: int = 30, high: int = 100) -> np.ndarray:
    """Canny edge detection overlay on original."""
    gray  = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur  = cv2.GaussianBlur(gray, (3, 3), 0)
    edges = cv2.Canny(blur, low, high)
    edges_3ch = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
    # Blend edges (amber) onto dark version of original
    dark = (img.astype(np.float32) * 0.4).astype(np.uint8)
    mask = edges > 0
    dark[mask] = [0, 180, 255]  # amber colour for edges
    return dark


def enhance_unsharp(img: np.ndarray, strength: float = 1.5, sigma: float = 1.0) -> np.ndarray:
    """Unsharp mask to make inscriptions sharper."""
    blurred = cv2.GaussianBlur(img, (0, 0), sigma)
    sharp   = cv2.addWeighted(img, 1 + strength, blurred, -strength, 0)
    return np.clip(sharp, 0, 255).astype(np.uint8)


def enhance_gamma(img: np.ndarray, gamma: float = 1.8) -> np.ndarray:
    lut = np.array([((i / 255.0) ** (1.0 / gamma)) * 255 for i in range(256)], dtype=np.uint8)
    return cv2.LUT(img, lut)


def enhance_grayscale(img: np.ndarray) -> np.ndarray:
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return cv2.cvtColor(g, cv2.COLOR_GRAY2BGR)


def enhance_invert(img: np.ndarray) -> np.ndarray:
    return cv2.bitwise_not(img)


def enhance_emboss(img: np.ndarray) -> np.ndarray:
    """Emboss to reveal engraved letter outlines."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    kernel = np.array([[-2, -1, 0], [-1, 1, 1], [0, 1, 2]], dtype=np.float32)
    embossed = cv2.filter2D(gray, -1, kernel) + 128
    embossed = np.clip(embossed, 0, 255).astype(np.uint8)
    return cv2.cvtColor(embossed, cv2.COLOR_GRAY2BGR)


def enhance_tophat(img: np.ndarray) -> np.ndarray:
    """Top-hat transform to highlight fine engraved details."""
    gray    = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    kernel  = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
    tophat  = cv2.morphologyEx(gray, cv2.MORPH_TOPHAT, kernel)
    boosted = cv2.addWeighted(gray, 0.6, tophat, 2.5, 0)
    boosted = np.clip(boosted, 0, 255).astype(np.uint8)
    return cv2.cvtColor(boosted, cv2.COLOR_GRAY2BGR)


def _img_to_b64(img: np.ndarray, quality: int = 88) -> str:
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise RuntimeError("imencode failed")
    return base64.b64encode(buf).decode("utf-8")


# ─────────────────────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("test.html", nc=NC, class_names=CLASS_NAMES)

@app.route("/annotator")
def annotator_legacy():
    return render_template("index.html", nc=NC, class_names=CLASS_NAMES)


@app.route("/api/datasets")
def api_datasets():
    res = []
    labels = {
        "inscriptions": "المجموعة 1 (السابقة - inscriptions)",
        "inscriptions2": "المجموعة 2 (الجديدة - inscriptions2)"
    }
    for k, p in DATASETS.items():
        if p.exists():
            cnt = sum(1 for f in p.iterdir() if f.is_dir() and not f.name.startswith(('.', '_')))
            res.append({
                "id": k,
                "name": labels.get(k, k),
                "inscriptions_count": cnt
            })
    return jsonify(res)


@app.route("/api/inscriptions")
def api_inscriptions():
    dataset = request.args.get("dataset", "inscriptions2")
    items = _load_inscriptions(dataset)
    total_images   = sum(i["total_images"] for i in items)
    total_annotated = sum(i["annotated"]    for i in items)
    return jsonify({
        "inscriptions":    items,
        "total_images":    total_images,
        "total_annotated": total_annotated,
        "dataset":         dataset,
    })


@app.route("/api/progress")
def api_progress():
    dataset = request.args.get("dataset", "inscriptions2")
    items = _load_inscriptions(dataset)
    total   = sum(i["total_images"] for i in items)
    done    = sum(i["annotated"]    for i in items)
    return jsonify({"total": total, "done": done, "pct": round(done/total*100, 1) if total else 0})


@app.route("/image/<path:rel>")
def serve_image(rel):
    dataset = request.args.get("dataset")
    full = resolve_image_path(rel, dataset)
    if not full or not full.exists():
        abort(404)
    return send_file(str(full))


@app.route("/glyph/<variant>/<name>")
def serve_glyph(variant, name):
    base = GLYPH_NORMAL if variant == "normal" else GLYPH_SQUARE
    # Try exact name, then with numeric prefix
    for f in base.glob("*.png"):
        stem = f.stem
        clean = "_".join(stem.split("_")[1:]) if "_" in stem and stem.split("_")[0].isdigit() else stem
        if clean == name:
            return send_file(str(f))
    abort(404)


@app.route("/api/auto-label", methods=["POST"])
def api_auto_label():
    data     = request.json
    rel_path = data.get("image_path", "")
    dataset  = data.get("dataset")
    conf     = float(data.get("conf", 0.25))
    iou      = float(data.get("iou",  0.45))

    full = resolve_image_path(rel_path, dataset)
    if not full or not full.exists():
        return jsonify({"error": "Image not found"}), 404

    t0 = time.time()
    results = _model(str(full), conf=conf, iou=iou, imgsz=640, verbose=False)
    elapsed = round((time.time() - t0) * 1000)

    boxes_out = []
    if results and results[0].boxes is not None:
        res    = results[0]
        bxs    = res.boxes
        ih, iw = res.orig_shape
        for i in range(len(bxs)):
            cls_id  = int(bxs.cls[i].item())
            conf_sc = float(bxs.conf[i].item())
            # xyxyn → normalized
            x1n, y1n, x2n, y2n = bxs.xyxyn[i].tolist()
            xc  = (x1n + x2n) / 2
            yc  = (y1n + y2n) / 2
            w   = x2n - x1n
            h   = y2n - y1n
            boxes_out.append({
                "class_id":   cls_id,
                "class_name": CLASS_NAMES[cls_id] if cls_id < NC else "?",
                "conf":       round(conf_sc, 3),
                "xc": round(xc, 5), "yc": round(yc, 5),
                "w":  round(w, 5),  "h":  round(h, 5),
            })

    return jsonify({"boxes": boxes_out, "elapsed_ms": elapsed, "count": len(boxes_out)})


@app.route("/api/enhance", methods=["POST"])
def api_enhance():
    """Apply server-side image enhancement and return base64 JPEG."""
    data     = request.json
    rel_path = data.get("image_path", "")
    dataset  = data.get("dataset")
    mode     = data.get("mode", "original")   # clahe | edge | unsharp | gamma | grayscale | invert | emboss | tophat
    strength = float(data.get("strength", 1.0))

    full = resolve_image_path(rel_path, dataset)
    if not full or not full.exists():
        return jsonify({"error": "Image not found"}), 404

    img = _read_image(full)

    if   mode == "clahe":    img = enhance_clahe(img, clip=2.0 + strength * 2)
    elif mode == "edge":     img = enhance_edge(img, low=max(10,int(20*strength)), high=max(40,int(80*strength)))
    elif mode == "unsharp":  img = enhance_unsharp(img, strength=strength)
    elif mode == "gamma":    img = enhance_gamma(img, gamma=0.5 + strength)
    elif mode == "grayscale":img = enhance_grayscale(img)
    elif mode == "invert":   img = enhance_invert(img)
    elif mode == "emboss":   img = enhance_emboss(img)
    elif mode == "tophat":   img = enhance_tophat(img)
    # else: original — no change

    return jsonify({"image_b64": _img_to_b64(img)})


@app.route("/api/save", methods=["POST"])
def api_save():
    """
    Save annotation in two locations:
    1. real_annotated/images/<stem>.jpg  — copy of original image
    2. real_annotated/labels/<stem>.txt  — YOLO label (Fine-tuning ready)
    3. annotations/<stem>.json           — full metadata
    """
    data      = request.json
    image_path = data.get("image_path", "")
    dataset   = data.get("dataset")
    siglum    = data.get("siglum", "")
    direction = data.get("direction", "RTL")
    boxes     = data.get("boxes", [])         # [{class_id, xc, yc, w, h, class_name}]
    transliteration = data.get("transliteration", "")
    translation     = data.get("translation", "")

    stem     = Path(image_path).stem
    src_img  = resolve_image_path(image_path, dataset)

    # ── 1. YOLO label → real_annotated/labels/<stem>.txt ──
    lbl_path = LBL_OUT_DIR / f"{stem}.txt"
    with open(lbl_path, "w", encoding="utf-8") as f:
        for b in boxes:
            cid = int(b["class_id"])
            xc  = float(b["xc"]);  yc = float(b["yc"])
            w   = float(b["w"]);   h  = float(b["h"])
            xc  = max(0.001, min(xc, 0.999))
            yc  = max(0.001, min(yc, 0.999))
            w   = max(0.001, min(w,  1.0))
            h   = max(0.001, min(h,  1.0))
            f.write(f"{cid} {xc:.6f} {yc:.6f} {w:.6f} {h:.6f}\n")

    # ── 2. Copy image → real_annotated/images/<stem>.jpg ──
    img_dst = IMG_OUT_DIR / f"{stem}.jpg"
    if src_img.exists() and not img_dst.exists():
        import shutil
        shutil.copy2(str(src_img), str(img_dst))

    # ── 3. Metadata JSON → annotations/<stem>.json ─────────
    json_path = ANNOTATIONS_DIR / f"{stem}.json"
    meta_out = {
        "image_path":         image_path,
        "dataset":            dataset or "inscriptions",
        "inscription_siglum": siglum,
        "direction":          direction,
        "transliteration":    transliteration,
        "translation":        translation,
        "annotated_at":       datetime.now().isoformat(),
        "label_file":         str(lbl_path),
        "image_copy":         str(img_dst),
        "boxes": [
            {"order": idx + 1,
             "class_id": int(b["class_id"]), "class_name": b.get("class_name",""),
             "xc": float(b["xc"]), "yc": float(b["yc"]),
             "w":  float(b["w"]),  "h":  float(b["h"])}
            for idx, b in enumerate(boxes)
        ]
    }
    json_path.write_text(json.dumps(meta_out, indent=2, ensure_ascii=False), encoding="utf-8")

    return jsonify({
        "ok":          True,
        "label_file":  str(lbl_path),
        "image_copy":  str(img_dst),
        "json_file":   str(json_path),
        "boxes_saved": len(boxes),
    })


@app.route("/api/load-annotation", methods=["POST"])
def api_load_annotation():
    """Load existing annotation — checks real_annotated/labels/ first, then annotations/."""
    data = request.json
    stem = Path(data.get("image_path", "")).stem
    # Primary location: real_annotated/labels/
    txt  = LBL_OUT_DIR / f"{stem}.txt"
    if not txt.exists():
        txt = ANNOTATIONS_DIR / f"{stem}.txt"   # legacy fallback
    jf   = ANNOTATIONS_DIR / f"{stem}.json"

    if not txt.exists():
        return jsonify({"found": False, "boxes": [], "direction": "RTL"})

    direction = "RTL"
    if jf.exists():
        try:
            saved = json.loads(jf.read_text(encoding="utf-8"))
            direction = saved.get("direction", "RTL")
        except Exception:
            pass

    boxes = []
    # If JSON has saved boxes, load from JSON to preserve exact sequence order
    if jf.exists():
        try:
            saved = json.loads(jf.read_text(encoding="utf-8"))
            if saved.get("boxes"):
                boxes = saved["boxes"]
        except Exception:
            pass

    # Fallback to txt if no boxes found in JSON
    if not boxes:
        for line in txt.read_text(encoding="utf-8").splitlines():
            parts = line.strip().split()
            if len(parts) < 5:
                continue
            cid = int(parts[0])
            boxes.append({
                "class_id": cid,
                "class_name": CLASS_NAMES[cid] if cid < NC else "?",
                "xc": float(parts[1]), "yc": float(parts[2]),
                "w":  float(parts[3]), "h":  float(parts[4]),
            })

    return jsonify({"found": True, "boxes": boxes, "direction": direction})


@app.route("/api/classes")
def api_classes():
    return jsonify({"classes": CLASS_NAMES, "nc": NC})



# ─────────────────────────────────────────────────────────────
# Safaitic Character Mappings (Arabic & Transliteration)
# ─────────────────────────────────────────────────────────────
ARABIC_MAP = {
    "alif": "ا", "ba": "ب", "gim": "ج", "dal": "د", "dhal": "ذ", "ha": "هـ",
    "waw": "و", "zayn": "ز", "hha": "ح", "tta": "ط", "ya": "ي", "kaf": "ك",
    "lam": "ل", "mim": "م", "nun": "ن", "sin": "س", "ayn": "ع", "fa": "ف",
    "sad": "ص", "qaf": "ق", "ra": "ر", "shin": "ش", "ta": "ت", "tha": "ث",
    "kha": "خ", "dhad": "ض", "za": "ظ", "ghayn": "غ"
}

TRANSLIT_MAP = {
    "alif": "ʾ", "ba": "b", "gim": "g", "dal": "d", "dhal": "ḏ", "ha": "h",
    "waw": "w", "zayn": "z", "hha": "ḥ", "tta": "ṭ", "ya": "y", "kaf": "k",
    "lam": "l", "mim": "m", "nun": "n", "sin": "s", "ayn": "ʿ", "fa": "f",
    "sad": "ṣ", "qaf": "q", "ra": "r", "shin": "s²", "ta": "t", "tha": "ṯ",
    "kha": "ḫ", "dhad": "ḍ", "za": "ẓ", "ghayn": "ġ"
}

UNICODE_MAP = {c["glyph_name"]: c.get("char", "") for c in _manifest.get("class_order", [])}

@app.route("/fonts/<filename>")
def serve_font(filename):
    fpath = FONTS_DIR / filename
    if not fpath.exists():
        abort(404)
    return send_file(str(fpath))

# ──────────────────────────────────────────────────────────────
# Safaitic Lexicon & Archaeological Glossary
# ──────────────────────────────────────────────────────────────
SAFAITIC_LEXICON = {
    # Prepositions & Particles
    "l":     {"ar": "لِـ", "tag": "بادئة ملكية أو مؤلف (Preposition)", "trans": "لـ / بواسطة (لام الملكية والتأليف)"},
    "w":     {"ar": "وَ", "tag": "حرف عطف (Conjunction)", "trans": "وَ (حرف عطف)"},
    "f":     {"ar": "فَـ", "tag": "حرف عطف وسببية", "trans": "فـ (حرف ربط وسببية)"},
    "ḏ-":    {"ar": "ذُو", "tag": "اسم موصول / نسبة", "trans": "الذي من آل / صاحب"},
    "ʾl":    {"ar": "آل", "tag": "اسم جنس (قبيلة/عشيرة)", "trans": "آل (قبيلة أو جماعة)"},
    "s¹nt":  {"ar": "سَنَة", "tag": "ظرف زمان (تأريخ)", "trans": "سَنَة / عام"},

    # Patronymics
    "bn":    {"ar": "بْن", "tag": "صيغة نسب (Patronymic)", "trans": "ابن"},
    "bnt":   {"ar": "بِنْت", "tag": "صيغة نسب مؤنث", "trans": "ابنة"},

    # Common Verbs
    "wgd":   {"ar": "وَجَدَ", "tag": "فعل ماضٍ", "trans": "وَجَدَ (أثر أو كتابة)"},
    "bny":   {"ar": "بَنَى", "tag": "فعل ماضٍ", "trans": "بَنَى (رجماً أو قبراً)"},
    "rʿy":   {"ar": "رَعَى", "tag": "فعل ماضٍ", "trans": "رَعَى (الماشية)"},
    "qtl":   {"ar": "قَاتَلَ / قُتِلَ", "tag": "فعل ماضٍ", "trans": "قَاتَلَ أو قُتِلَ في حرب"},
    "ṣyr":   {"ar": "صَيَّرَ", "tag": "فعل ماضٍ", "trans": "ارْتَحَلَ أو نَزَلَ صيفاً"},
    "tšwq":  {"ar": "تَشَوَّقَ", "tag": "فعل ماضٍ", "trans": "اشْتاقَ أو حَزِنَ على"},
    "ḫrṣ":   {"ar": "خَرَصَ", "tag": "فعل ماضٍ", "trans": "تَرَقَّبَ وحَرَسَ"},

    # Divine Names (Theophoric)
    "lt":    {"ar": "اللَّات", "tag": "اسم معبود قديم (Deity)", "trans": "الإلهة اللَّات"},
    "rḍw":   {"ar": "رَضْو", "tag": "اسم معبود قديم (Deity)", "trans": "الإله رَضْو"},
    "bʿls¹mn":{"ar": "بَعْل سَمِين", "tag": "اسم معبود قديم (Deity)", "trans": "رب السماء (بعل سمين)"},
    "s²yʿhqm":{"ar": "شَيْع القَوْم", "tag": "اسم معبود قديم (Deity)", "trans": "حامي القافلة (شيع القوم)"},

    # Proper Names (Attested in Benchmark Stones)
    "ʾḥlm":  {"ar": "أَحْلَم", "tag": "اسم علم مذكر (Proper Name)", "trans": "أَحْلَم (اسم علم)"},
    "s¹lm":  {"ar": "سَلْم", "tag": "اسم علم مذكر (Proper Name)", "trans": "سَلْم أو سَالِم"},
    "tʾm":   {"ar": "تَوْأَم", "tag": "اسم علم مذكر (Proper Name)", "trans": "تَوْأَم (اسم علم)"},
    "whb":   {"ar": "وَهْب", "tag": "اسم علم مذكر (Proper Name)", "trans": "وَهْب / عَطِيَّة"},
    "ḥy":    {"ar": "حَيّ", "tag": "اسم علم مذكر (Proper Name)", "trans": "حَيّ (اسم علم)"},
    "qdm":   {"ar": "قادِم", "tag": "اسم علم مذكر (Proper Name)", "trans": "قادِم أو قُدَم"},
    "rbn":   {"ar": "رَبَّان", "tag": "اسم علم مذكر (Proper Name)", "trans": "رَبَّان (اسم علم)"},
    "mrd":   {"ar": "مَارِد", "tag": "اسم علم مذكر (Proper Name)", "trans": "مَارِد (اسم علم)"},
    "ḥl":    {"ar": "حَالّ", "tag": "اسم علم مذكر (Proper Name)", "trans": "حَالّ (النازل بالمكان)"},
    "bns¹r": {"ar": "بَنْسَر", "tag": "اسم علم مذكر (Proper Name)", "trans": "بَنْسَر (اسم علم)"},
    "ʾs¹m":  {"ar": "أَسْم", "tag": "اسم علم مذكر (Proper Name)", "trans": "أَسْم أو أَوْسَم"},
    "mbrb":  {"ar": "مَبْرَب", "tag": "اسم علم مذكر (Proper Name)", "trans": "مَبْرَب (اسم علم)"},
    "s¹y":   {"ar": "سَاي", "tag": "اسم علم مذكر (Proper Name)", "trans": "سَاي (اسم علم)"},
    "ms¹qq": {"ar": "مَسْقَق", "tag": "اسم علم / موضع", "trans": "مَسْقَق (اسم علم أو عشيرة)"},
    "ʿqbt":  {"ar": "عُقْبَة", "tag": "اسم علم مذكر", "trans": "عُقْبَة (اسم علم)"},
    "ṣr":    {"ar": "صُرّ", "tag": "اسم موضع أو قبيلة", "trans": "صُرّ (اسم قبيلة أو موضع)"},
}

def levenshtein_dist(a, b):
    la, lb = len(a), len(b)
    if la == 0: return lb
    if lb == 0: return la
    dp = list(range(lb + 1))
    for i in range(1, la + 1):
        prev = dp[:]
        dp[0] = i
        for j in range(1, lb + 1):
            cost = 0 if a[i-1] == b[j-1] else 1
            dp[j] = min(dp[j]+1, dp[j-1]+1, prev[j-1]+cost)
    return dp[lb]

def segment_safaitic_words(boxes_out, direction="RTL"):
    """
    Epigraphic Rule-Based Word Formation:
    Builds segmented words containing:
    - word_unicode (Safaitic Font glyphs)
    - word_translit (Phonetic romanization)
    - word_arabic (Arabic characters)
    - word_translation (Lexicon meaning)
    - word_tag (Grammatical category)
    """
    if not boxes_out:
        return []

    # Calculate average spatial gap
    gaps = []
    for i in range(len(boxes_out) - 1):
        gap = abs(boxes_out[i+1]["xc"] - boxes_out[i]["xc"])
        gaps.append(gap)
    avg_gap = sum(gaps) / len(gaps) if gaps else 0.05

    words_list = []
    current_boxes = []

    def make_word_entry(box_group):
        if not box_group:
            return None
        w_uni = "".join(b["unicode"] for b in box_group if b.get("unicode"))
        w_tr  = "".join(b["translit"] for b in box_group)
        w_ar  = "".join(b["arabic"] for b in box_group)

        # Lexicon lookup
        lex = SAFAITIC_LEXICON.get(w_tr, None)
        if not lex:
            # Check normalized forms
            clean_tr = w_tr.replace("¹", "").replace("²", "").replace("ʾ", "")
            for k, v in SAFAITIC_LEXICON.items():
                if k.replace("¹", "").replace("²", "").replace("ʾ", "") == clean_tr:
                    lex = v
                    break

        if lex:
            display_ar = lex["ar"]
            tag = lex["tag"]
            trans = lex["trans"]
        else:
            display_ar = w_ar
            tag = "اسم علم / جذر لغوي (Name/Root)"
            trans = f"{w_ar} (كلمة غير معجمية)"

        return {
            "unicode": w_uni or w_ar,
            "translit": w_tr,
            "arabic": display_ar,
            "raw_arabic": w_ar,
            "translation": trans,
            "tag": tag,
            "chars_count": len(box_group)
        }

    i = 0
    while i < len(boxes_out):
        cname = boxes_out[i]["class_name"]

        # Rule 1: 'l' at the very beginning is author preposition (By...)
        if i == 0 and cname == "lam":
            entry = make_word_entry([boxes_out[i]])
            if entry:
                words_list.append(entry)
            i += 1
            continue

        # Rule 2: 'bn' (ba + nun) or 'bnt' (ba + nun + ta)
        if i + 1 < len(boxes_out) and boxes_out[i]["class_name"] == "ba" and boxes_out[i+1]["class_name"] == "nun":
            if current_boxes:
                entry = make_word_entry(current_boxes)
                if entry:
                    words_list.append(entry)
                current_boxes = []
            if i + 2 < len(boxes_out) and boxes_out[i+2]["class_name"] == "ta":
                words_list.append(make_word_entry([boxes_out[i], boxes_out[i+1], boxes_out[i+2]]))
                i += 3
            else:
                words_list.append(make_word_entry([boxes_out[i], boxes_out[i+1]]))
                i += 2
            continue

        # Rule 3: Spatial gap clustering (gap > 1.75 * average)
        if current_boxes and i > 0:
            gap = abs(boxes_out[i]["xc"] - boxes_out[i-1]["xc"])
            if gap > avg_gap * 1.75:
                entry = make_word_entry(current_boxes)
                if entry:
                    words_list.append(entry)
                current_boxes = []

        current_boxes.append(boxes_out[i])
        i += 1

    if current_boxes:
        entry = make_word_entry(current_boxes)
        if entry:
            words_list.append(entry)

    return words_list

@app.route("/test")
def test_page():
    """Independent Testing & OCR Inference Lab Page."""
    return render_template("test.html")

@app.route("/api/test-stones")
def api_test_stones():
    """Get list of benchmark test stones with ground truth metadata."""
    test_dir = BASE_DIR / "data" / "super_hybrid_dataset" / "test" / "images"
    ann_dir  = BASE_DIR / "safaitic_annotator" / "annotations"
    stones = []
    if test_dir.exists():
        for img in sorted(test_dir.glob("*.*")):
            ann_file = ann_dir / f"{img.stem}.json"
            meta = {}
            if ann_file.exists():
                try:
                    meta = json.loads(ann_file.read_text(encoding="utf-8"))
                except:
                    pass
            stones.append({
                "filename": img.name,
                "siglum": meta.get("inscription_siglum", img.stem),
                "direction": meta.get("direction", "RTL"),
                "transliteration": meta.get("transliteration", ""),
                "translation": meta.get("translation", ""),
                "total_chars": len(meta.get("boxes", []))
            })
    return jsonify({"stones": stones})

@app.route("/api/ocr-test", methods=["POST", "OPTIONS"])
def api_ocr_test():
    if request.method == "OPTIONS":
        return Response(status=200)
    """Upload any image, run inference with fine-tuned model, build words, and compute CER / WER."""
    req_json = request.get_json(silent=True) or {}

    conf = float(request.form.get("conf") or req_json.get("conf") or 0.25)
    direction = request.form.get("direction") or req_json.get("direction") or "RTL"
    custom_gt = (request.form.get("ground_truth") or req_json.get("ground_truth") or "").strip()

    sample_name = request.form.get("sample") or request.form.get("sample_filename") or req_json.get("sample_filename") or req_json.get("sample")
    file = request.files.get("file") or request.files.get("image")

    img_bgr = None
    gt_transliteration = custom_gt
    english_translation = ""

    if file and file.filename:
        file_bytes = np.frombuffer(file.read(), np.uint8)
        img_bgr = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
    elif sample_name:
        cand = resolve_image_path(sample_name)
        if cand and cand.exists():
            raw_bytes = np.fromfile(str(cand), dtype=np.uint8)
            img_bgr = cv2.imdecode(raw_bytes, cv2.IMREAD_COLOR)

        ann_file = BASE_DIR / "safaitic_annotator" / "annotations" / f"{Path(sample_name).stem}.json"
        if ann_file.exists():
            try:
                ann_meta = json.loads(ann_file.read_text(encoding="utf-8"))
                if not gt_transliteration:
                    gt_transliteration = ann_meta.get("transliteration", "").strip()
                english_translation = ann_meta.get("translation", "")
                if "direction" in ann_meta and ann_meta.get("direction") and not (request.form.get("direction") or req_json.get("direction")):
                    direction = ann_meta.get("direction")
            except:
                pass

    if img_bgr is None:
        return jsonify({"error": "لم يتم العثور على الصورة المطلوبة"}), 400

    ih, iw = img_bgr.shape[:2]
    t0 = time.time()
    results = _model(img_bgr, conf=conf, iou=0.45, imgsz=640, verbose=False)
    elapsed_ms = round((time.time() - t0) * 1000)

    boxes_out = []
    res = results[0]
    if res.boxes is not None:
        bxs = res.boxes
        for i in range(len(bxs)):
            cls_id = int(bxs.cls[i].item())
            conf_sc = float(bxs.conf[i].item())
            x1n, y1n, x2n, y2n = bxs.xyxyn[i].tolist()
            xc = (x1n + x2n) / 2
            yc = (y1n + y2n) / 2
            w = x2n - x1n
            h = y2n - y1n
            cname = CLASS_NAMES[cls_id] if cls_id < NC else "?"
            ar_char = ARABIC_MAP.get(cname, cname)
            tr_char = TRANSLIT_MAP.get(cname, cname)
            uni_char = UNICODE_MAP.get(cname, "")

            boxes_out.append({
                "class_id": cls_id,
                "class_name": cname,
                "arabic": ar_char,
                "translit": tr_char,
                "unicode": uni_char,
                "glyph_normal": f"/glyph/normal/{cname}",
                "glyph_square": f"/glyph/square/{cname}",
                "conf": round(conf_sc, 3),
                "xc": round(xc, 5), "yc": round(yc, 5),
                "w": round(w, 5), "h": round(h, 5),
            })

    # Sort boxes according to direction
    if direction == "RTL":
        boxes_out.sort(key=lambda b: -b["xc"])
    elif direction == "LTR":
        boxes_out.sort(key=lambda b: b["xc"])

    # Original raw image (Before)
    _, orig_buf = cv2.imencode(".jpg", img_bgr, [cv2.IMWRITE_JPEG_QUALITY, 90])
    orig_img_b64 = base64.b64encode(orig_buf).decode("utf-8")

    # Annotated image (After)
    annotated_bgr = res.plot()
    _, buffer = cv2.imencode(".jpg", annotated_bgr, [cv2.IMWRITE_JPEG_QUALITY, 90])
    img_b64 = base64.b64encode(buffer).decode("utf-8")

    text_arabic = " ".join(b["arabic"] for b in boxes_out)
    text_translit = " ".join(b["translit"] for b in boxes_out)
    text_unicode = " ".join(b["unicode"] for b in boxes_out if b["unicode"])

    # Multi-Tier Word Formation
    formed_words = segment_safaitic_words(boxes_out, direction)
    pred_words_translit = [w["translit"] for w in formed_words]
    pred_words_arabic   = [w["arabic"] for w in formed_words]

    # Full Sentence Arabic Translation Synthesis
    full_sentence_ar = " ".join(pred_words_arabic)

    # Compute CER & WER if Ground Truth is provided
    cer_val = None
    wer_val = None
    char_acc = None
    word_acc = None
    gt_chars_list = []
    gt_words_list = []

    if gt_transliteration:
        gt_words_list = gt_transliteration.split()
        gt_chars_list = [c for c in gt_transliteration if not c.isspace()]
        pred_chars_list = [b["translit"] for b in boxes_out]

        if gt_chars_list:
            c_dist = levenshtein_dist(pred_chars_list, gt_chars_list)
            cer_val = round((c_dist / len(gt_chars_list)) * 100.0, 1)
            char_acc = round(max(0.0, 100.0 - cer_val), 1)

        if gt_words_list:
            w_dist = levenshtein_dist(pred_words_translit, gt_words_list)
            wer_val = round((w_dist / len(gt_words_list)) * 100.0, 1)
            word_acc = round(max(0.0, 100.0 - wer_val), 1)

    return jsonify({
        "success": True,
        "count": len(boxes_out),
        "elapsed_ms": elapsed_ms,
        "direction": direction,
        "text_arabic": text_arabic,
        "text_translit": text_translit,
        "text_unicode": text_unicode,
        "formed_words": formed_words,
        "full_translation_ar": full_sentence_ar,
        "full_translation_en": english_translation,
        "ground_truth": gt_transliteration,
        "gt_words": gt_words_list,
        "cer": cer_val,
        "wer": wer_val,
        "char_acc": char_acc,
        "word_acc": word_acc,
        "boxes": boxes_out,
        "image_b64": img_b64,
        "orig_image_b64": orig_img_b64
    })

if __name__ == "__main__":
    print("=" * 50)
    print("  Safaitic Annotator Pro")
    print("  http://localhost:5001")
    print("=" * 50)
    app.run(host="0.0.0.0", port=5001, debug=False)
