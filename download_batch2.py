"""
download_batch2.py - Safaitic Batch-2 Downloader
Priority: WH, KRS, ASFF, BS, LP field survey collections
Target: 500 inscriptions WITH real photos (skip if no images found)
Output: data/organized/inscriptions/{siglum}/ (same structure as existing)
"""
from __future__ import annotations
import csv, json, os, re, time
from pathlib import Path
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup
from collections import Counter

ROOT         = Path(r"E:\مشاريع\image_prosccing_pro\safaitic_ocr")
CSV_PATH     = ROOT / "data" / "raw" / "safaitic_records_full.csv"
OUT_DIR      = ROOT / "data" / "organized" / "inscriptions"
REPORT_PATH  = ROOT / "data" / "raw" / "BATCH2_REPORT.json"
PROGRESS_LOG = ROOT / "data" / "raw" / "batch2_progress.json"
HEADERS = {"User-Agent": "Safaitic-OCR-research/0.2 (academic dataset preparation)"}
PRIORITY_PREFIXES = ["WH","KRS","ASFF","BS","LP","C","CSNS","AbaNS","SIJ",
                     "Is.H","Is.Mu","CEDS","KhBG","ISB","AWS","HaNSB","ASWS",
                     "HaNS","SSWS","RSIS","JaS","BTH"]
TARGET = 500
DELAY  = 0.6

def safe_name(v):
    v = v.strip().replace("/","__").replace("\\","__")
    v = re.sub(r'[<>:"|?*\x00-\x1f]',"_",v)
    return re.sub(r"\s+"," ",v).strip().rstrip(". ") or "UNKNOWN"

def load_progress():
    if PROGRESS_LOG.exists():
        with open(PROGRESS_LOG,"r",encoding="utf-8") as f:
            return set(json.load(f).get("attempted",[]))
    return set()

def save_progress(attempted,succeeded,skipped,errors):
    with open(PROGRESS_LOG,"w",encoding="utf-8") as f:
        json.dump({"attempted":list(attempted),
                   "succeeded_count":len(succeeded),
                   "skipped_count":len(skipped),
                   "error_count":len(errors),
                   "last10":succeeded[-10:]},f,ensure_ascii=False,indent=2)

def build_list(existing):
    with open(CSV_PATH,"r",encoding="utf-8") as f:
        all_r = list(csv.DictReader(f))
    candidates = [r for r in all_r
                  if r.get("siglum","").strip() not in existing
                  and r.get("url","").strip()]
    def key(r):
        p = r.get("siglum","").split()[0] if r.get("siglum","") else "ZZZ"
        try: idx = PRIORITY_PREFIXES.index(p)
        except: idx = len(PRIORITY_PREFIXES)
        return (idx, r.get("siglum",""))
    return sorted(candidates, key=key)

def extract_imgs(soup, page_url):
    urls=[]
    for img in soup.find_all("img"):
        src=img.get("src","")
        if "/uploads/inscription_image/" in src and "fullsize_" in src:
            u=urljoin(page_url,src)
            if u not in urls: urls.append(u)
    if not urls:
        for img in soup.find_all("img"):
            src=img.get("src","")
            if "/uploads/inscription_image/" in src:
                u=urljoin(page_url,src)
                if u not in urls: urls.append(u)
    return urls

def parse_meta(soup):
    out={}
    for dt in soup.select("dt"):
        dd=dt.find_next_sibling("dd")
        if dd:
            k=" ".join(dt.get_text(" ",strip=True).split()).lower()
            out[k]=" ".join(dd.get_text(" ",strip=True).split())
    return out

def main():
    OUT_DIR.mkdir(parents=True,exist_ok=True)
    existing = set(os.listdir(OUT_DIR))
    attempted = load_progress()
    candidates = build_list(existing | attempted)
    print(f"Existing: {len(existing)} | Previously tried: {len(attempted)} | Candidates: {len(candidates)}")
    session = requests.Session()
    session.headers.update(HEADERS)
    succeeded=[]; skipped=[]; errors=[]
    attempted_now = set(attempted)

    print(f"\nTarget: {TARGET} inscriptions with real images")
    print("="*60)

    for row in candidates:
        if len(succeeded) >= TARGET: break
        siglum   = row.get("siglum","").strip()
        page_url = row.get("url","").strip()
        if not siglum or not page_url: continue
        folder_name = safe_name(siglum)
        folder      = OUT_DIR / folder_name
        images_dir  = folder / "images"
        attempted_now.add(siglum)

        if folder.exists() and images_dir.exists() and any(images_dir.glob("*.jpg")):
            succeeded.append(siglum)
            print(f"[{len(succeeded):3d}/{TARGET}] ALREADY_EXISTS: {siglum}")
            continue

        try:
            resp = session.get(page_url, timeout=60)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            img_urls = extract_imgs(soup, page_url)

            if not img_urls:
                skipped.append(siglum)
                print(f"[---/{TARGET}] NO_IMG: {siglum}")
                time.sleep(DELAY)
                continue

            images_dir.mkdir(parents=True, exist_ok=True)
            details = parse_meta(soup)
            saved = []

            for idx, iurl in enumerate(img_urls, 1):
                try:
                    ir  = session.get(iurl, timeout=90)
                    ir.raise_for_status()
                    ext = Path(iurl.split("?",1)[0]).suffix.lower() or ".jpg"
                    fn  = f"{folder_name.replace(' ','_')}_{idx:02d}{ext}"
                    (images_dir / fn).write_bytes(ir.content)
                    saved.append(fn)
                except Exception as e:
                    print(f"    img_err {iurl}: {e}")

            if not saved:
                skipped.append(siglum)
                print(f"[---/{TARGET}] DL_FAIL: {siglum}")
                time.sleep(DELAY)
                continue

            meta = {
                "inscription_siglum": siglum,
                "image_count": len(saved),
                "images": saved,
                "transliteration": details.get("transliteration","") or row.get("transliteration",""),
                "translation":     details.get("translation","")     or row.get("translation",""),
                "provenance":      details.get("provenance","")      or row.get("provenance",""),
                "ociana_link":     page_url,
                "direction":       "RTL",
                "native_text":     "",
                "native_text_status": "needs_expert_transcription",
                "batch": "batch2",
            }
            (folder/"metadata.json").write_text(
                json.dumps(meta,ensure_ascii=False,indent=2)+"\n", encoding="utf-8")

            succeeded.append(siglum)
            prefix = siglum.split()[0] if siglum else "?"
            print(f"[{len(succeeded):3d}/{TARGET}] OK [{prefix:6s}] {siglum}: {len(saved)} imgs")

            if len(succeeded) % 20 == 0:
                save_progress(attempted_now, succeeded, skipped, errors)

        except Exception as exc:
            errors.append(siglum)
            print(f"[ERR] {siglum}: {exc}")

        time.sleep(DELAY)

    save_progress(attempted_now, succeeded, skipped, errors)
    col_cnt = Counter(s.split()[0] for s in succeeded)
    report = {
        "target": TARGET,
        "succeeded": len(succeeded),
        "skipped_no_image": len(skipped),
        "errors": len(errors),
        "collections_summary": dict(col_cnt.most_common(20)),
        "succeeded_sigla": succeeded,
    }
    with open(REPORT_PATH,"w",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2)

    print("\n"+"="*60)
    print(f"DONE! {len(succeeded)}/{TARGET} succeeded | {len(skipped)} no-img | {len(errors)} errors")
    print(f"Collections: {dict(col_cnt.most_common(8))}")
    print(f"Report: {REPORT_PATH}")
    print("="*60)

if __name__=="__main__":
    main()
