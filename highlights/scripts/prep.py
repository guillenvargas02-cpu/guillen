#!/usr/bin/env python3
"""Prepara el material: limpieza, color, 30 fps y escalado a 4K vertical.

Videos  -> build/frames/<shot>/%04d.jpg (2160x3840, ya con velocidad y a 30 fps)
Fotos   -> build/photos/<img>.jpg (escaladas con lanczos + nitidez)
"""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MEDIA = ROOT / "assets" / "media"
BUILD = ROOT / "build"
EDL = json.loads((ROOT / "edl.json").read_text())
FPS = EDL["fps"]
W, H = EDL["width"], EDL["height"]

# Limpieza + color (neutro, contraste suave, negros levantados, rosa vivo)
GRADE = (
    "hqdn3d=2:1.5:4:3,"
    "colorchannelmixer=rr=0.95:gg=1.0:bb=1.12,"
    "colorbalance=rs=-0.01:bs=0.012:gm=-0.008,"
    "eq=contrast=1.09:saturation=1.10:gamma=0.97,"
    "curves=master='0/0.025 0.25/0.215 0.6/0.625 1/0.985'"
)
UPSCALE = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},cas=0.55"


def run(cmd):
    subprocess.run([str(c) for c in cmd], check=True)


def video_shot(s):
    out = BUILD / "frames" / s["id"]
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("*.jpg"):
        f.unlink()
    n = round((s["t1"] - s["t0"]) * FPS) + 3
    src_dur = (n / FPS) * s["speed"] + 0.3
    vf = (
        f"setpts=(PTS-STARTPTS)/{s['speed']},"
        f"{GRADE},"
        f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,"
        f"{UPSCALE}"
    )
    run(["ffmpeg", "-v", "error", "-y", "-ss", s["ss"], "-t", f"{src_dur:.3f}", "-i", MEDIA / f"{s['src']}.mp4",
         "-vf", vf, "-frames:v", n, "-q:v", "2", out / "%04d.jpg"])
    print(s["id"], n, "frames")


def photo(name):
    out = BUILD / "photos" / f"{name}.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    # Ancho minimo 2600 (bandas) o alto 4300 (pantalla completa), lo que sea mayor
    vf = (f"{GRADE},scale='max(2600,iw*4300/ih)':-2:flags=lanczos,cas=0.5")
    run(["ffmpeg", "-v", "error", "-y", "-i", MEDIA / f"{name}.jpg", "-vf", vf, "-q:v", "2", out])
    print(name)


if __name__ == "__main__":
    import sys
    only = set(sys.argv[1:])  # opcional: ids de tomas a regenerar
    photos = set()
    for s in EDL["shots"]:
        if only and s["id"] not in only:
            continue
        if s["kind"] == "video":
            video_shot(s)
        elif s["kind"] == "photo":
            photos.add(s["src"])
        else:
            photos.update(s["srcs"])
    for p in sorted(photos):
        photo(p)
