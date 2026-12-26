from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path('/home/ubuntu/safaitic_ocr')
font_path = ROOT / 'fonts/NotoSansOldNorthArabian-Regular.ttf'
# This sequence is a visual smoke test of native Old North Arabian Unicode output.
native_text = '𐪁𐪑𐪂𐪃𐪄𐪅𐪆𐪇𐪈𐪉𐪊𐪋𐪌𐪍𐪎𐪐𐪑𐪒𐪓𐪔𐪕𐪖𐪗𐪘𐪙𐪚𐪛𐪜'
font = ImageFont.truetype(str(font_path), 64)
canvas = Image.new('RGB', (1800, 150), 'white')
draw = ImageDraw.Draw(canvas)
draw.text((20, 30), native_text, font=font, fill='black', direction='rtl')
out = ROOT / 'outputs/samples/native_safaitic_unicode_smoke_test.png'
out.parent.mkdir(parents=True, exist_ok=True)
canvas.save(out)
print({'text_length': len(native_text), 'output': str(out), 'font': str(font_path)})
