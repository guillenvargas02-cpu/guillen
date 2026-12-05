#!/usr/bin/env python3
"""Codifica las 12 cortinillas 4K (2160x3840, 30 fps, H.264 + AAC) y un muestrario 1080p etiquetado."""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAMES = {1: "encendido", 2: "trazo-neon", 3: "barrido", 4: "eco-contornos", 5: "rendija", 6: "zumbido"}
FONT = ROOT.parent / "highlights" / "assets" / "fonts" / "HindSiliguri-Medium.ttf"
out = ROOT / "renders"
out.mkdir(exist_ok=True)
parts = []
for v, name in NAMES.items():
    for bg in ("blanco", "rosa"):
        f = out / f"somos-cortinilla-{v:02d}-{name}-fondo-{bg}-4k.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "30", "-i", ROOT / f"build/frames/{v}-{bg}/%04d.jpg",
                        "-i", ROOT / f"build/audio/{v}-{bg}.wav", "-map", "0:v", "-map", "1:a", "-t", "3",
                        "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-profile:v", "high", "-color_range", "tv",
                        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", f], check=True)
        parts.append((f, f"{v}  {name.replace('-', ' ')}  ·  fondo {bg}"))
        print(f.name)
# muestrario: las 12 seguidas en 1080p con su nombre abajo
lst = []
for k, (f, label) in enumerate(parts):
    p = ROOT / "build" / f"m{k:02d}.mp4"
    color = "0x333333" if "blanco" in label else "white"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-vf",
                    f"scale=1080:1920:flags=lanczos,drawtext=fontfile={FONT}:text='{label}':fontsize=40:"
                    f"fontcolor={color}:x=(w-tw)/2:y=h-160",
                    "-c:v", "libx264", "-crf", "20", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", p], check=True)
    lst.append(f"file '{p}'")
(ROOT / "build" / "list.txt").write_text("\n".join(lst))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", ROOT / "build/list.txt",
                "-c", "copy", "-movflags", "+faststart", out / "somos-cortinillas-muestrario-1080p.mp4"], check=True)
print("muestrario ok")
