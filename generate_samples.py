import json
import random
import os
from PIL import Image, ImageDraw, ImageFont

# Load manifest
manifest_path = 'fonts/font_manifest.json'
with open(manifest_path, 'r', encoding='utf-8') as f:
    manifest = json.load(f)

# Extract characters
characters = [item['char'] for item in manifest['class_order']]

# Setup fonts
font_path = 'fonts/Safaitic-Normal.ttf'
try:
    font = ImageFont.truetype(font_path, 64)
except IOError:
    print(f"Error: Cannot open font resource {font_path}")
    exit(1)

output_dir = 'sample_images'
os.makedirs(output_dir, exist_ok=True)

for i in range(10):
    # Generate random text (5 to 10 characters)
    text_length = random.randint(5, 10)
    text = "".join(random.choices(characters, k=text_length))
    
    # Create a blank image
    # Size depends roughly on text length; 64px font size roughly equals 40px width per char
    img_width = 40 * text_length + 40
    img_height = 100
    img = Image.new('RGB', (img_width, img_height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    
    # Draw text
    draw.text((20, 10), text, font=font, fill=(0, 0, 0))
    
    # Save image
    out_path = os.path.join(output_dir, f'sample_{i+1:02d}.png')
    img.save(out_path)
    print(f"Generated {out_path} with text length: {text_length}")

print("Done! Generated 10 synthetic images.")
