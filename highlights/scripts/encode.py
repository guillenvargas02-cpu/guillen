#!/usr/bin/env python3
"""Codifica los cuadros 4K + mezcla en el MP4 final (H.264 High, 2160x3840, 30 fps, AAC 48 kHz)."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EDL = json.loads((ROOT / "edl.json").read_text())
OUT = ROOT / "renders"
OUT.mkdir(exist_ok=True)
name = OUT / "somos-highlights-4k.mp4"

subprocess.run([
    "ffmpeg", "-v", "error", "-y",
    "-framerate", str(EDL["fps"]), "-i", str(ROOT / "build/out/%05d.jpg"),
    "-i", str(ROOT / "build/audio/mix.wav"),
    # grano fino de película para unificar footage y gráficos
    "-vf", "noise=c0s=5:c0f=t+u,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,"
           "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv",
    "-map", "0:v", "-map", "1:a", "-t", str(EDL["total"]),
    "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-profile:v", "high", "-level", "5.2",
    "-maxrate", "80M", "-bufsize", "160M", "-pix_fmt", "yuv420p",
    "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
    "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-movflags", "+faststart",
    str(name),
], check=True)
print(name)
