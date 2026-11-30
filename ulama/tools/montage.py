#!/usr/bin/env python3
"""Une PNGs en una hoja con su nombre. Uso: montage.py salida.jpg cols ancho img1 img2 ..."""
import sys
from PIL import Image, ImageDraw, ImageFont
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
ims = [Image.open(p).convert('RGB') for p in sys.argv[4:]]
h = int(ims[0].height * w / ims[0].width)
rows = (len(ims) + cols - 1) // cols
sheet = Image.new('RGB', (cols * w, rows * (h + 24)), (25, 25, 25))
d = ImageDraw.Draw(sheet)
f = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', 16)
for i, (im, p) in enumerate(zip(ims, sys.argv[4:])):
    x, y = (i % cols) * w, (i // cols) * (h + 24)
    sheet.paste(im.resize((w, h), Image.LANCZOS), (x, y + 24))
    d.text((x + 4, y + 3), p.split('/')[-1], fill=(255, 255, 0), font=f)
sheet.save(out, quality=88)
