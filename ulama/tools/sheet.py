#!/usr/bin/env python3
"""Hoja de contacto de un proxy: un cuadro cada STEP s con su tiempo marcado."""
import subprocess, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]
step = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
cols = int(sys.argv[4]) if len(sys.argv) > 4 else 10
w = int(sys.argv[5]) if len(sys.argv) > 5 else 160
p = subprocess.run(['ffprobe','-v','error','-show_entries','stream=width,height','-select_streams','v','-of','csv=p=0',src],capture_output=True,text=True).stdout.split(',')
sw, sh = int(p[0]), int(p[1]); h = int(round(sh*w/sw/2))*2
raw = subprocess.run(['ffmpeg','-v','error','-i',src,'-vf',f'fps=1/{step},scale={w}:{h}','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
n = len(raw)//(w*h*3); fr = np.frombuffer(raw,np.uint8)[:n*w*h*3].reshape(n,h,w,3)
rows = (n+cols-1)//cols; sheet = Image.new('RGB',(cols*w,rows*(h+2)),(30,30,30)); d = ImageDraw.Draw(sheet)
f = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', 14)
for i in range(n):
    x, y = (i%cols)*w, (i//cols)*(h+2); sheet.paste(Image.fromarray(fr[i]),(x,y))
    d.text((x+4,y+3),f'{i*step:.1f}',fill=(255,255,0),font=f,stroke_width=2,stroke_fill=(0,0,0))
sheet.save(out, quality=85); print(out, n, 'frames')
