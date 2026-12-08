#!/usr/bin/env python3
"""Sonido de las 12 cortinillas (sutil, eléctrico/percusivo, sin brillos). Salida: build/audio/<variante>-<fondo>.wav"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent / "highlights" / "scripts"))
import numpy as np  # noqa: E402
from audio import (SR, t_axis, noise, onepole_lp, hp, bp, pan, reverb, write_wav,  # noqa: E402
                   whoosh, swish, clack, drum, wide, swell)

DUR = 3.0
N = int(DUR * SR)
OUT = ROOT / "build" / "audio"


def place(buf, sig, t0, gain=1.0):
    if sig.ndim == 1:
        sig = pan(sig, 0)
    i = int(round(t0 * SR))
    j0, s0 = max(i, 0), max(0, -i)
    n = min(len(sig) - s0, len(buf) - j0)
    if n > 0:
        buf[j0:j0 + n] += gain * sig[s0:s0 + n]


def thump(gain=1.0, f_hi=120, f_lo=52, tau=0.35):
    return wide(drum, f_hi=f_hi, f_lo=f_lo, tau=tau, sub=True, snare=0.15, d=2.2) * gain


def buzz(d, gate=None):
    t = t_axis(d)
    x = np.sign(np.sin(2 * np.pi * 100 * t)) * bp(noise(d), 800, 4500)
    x = onepole_lp(x, 5000) * 0.12
    if gate is not None:
        x *= gate
    return x


def hum(d, gain=0.05):
    t = t_axis(d)
    env = (1 - np.exp(-t / 0.05)) * np.exp(-t / 0.8)
    return (np.sin(2 * np.pi * 100 * t) + 0.5 * np.sin(2 * np.pi * 200 * t)) * env * gain


def build(variant, bg):
    b = np.zeros((N, 2))
    pink = bg == "rosa"
    if variant == 1:  # encendido letra por letra
        T = [0.32, 0.5, 0.68, 0.86, 1.04]
        if pink:
            place(b, pan(swish(0.25, 0.25), 0), 0.08)
        for k, t in enumerate(T):
            place(b, reverb(pan(clack(1.0 + 0.05 * k), -0.5 + 0.25 * k), decay=0.45, wet=0.3), t - 0.004, 0.55)
        place(b, pan(hum(1.6, 0.06), 0), 1.05)
    elif variant == 2:  # trazo de neón y relleno
        fillT = 1.25 if pink else 1.3
        d = fillT - 0.15
        t = t_axis(d)
        f = 300 + 900 * (t / d) ** 1.5
        tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.03 * (t / d)
        place(b, pan(buzz(d) * (0.4 + 0.6 * t / d) + tone, 0), 0.15)
        place(b, reverb(thump(0.8), decay=0.8, wet=0.28), fillT)
    elif variant == 3:  # barrido de izquierda a derecha
        w = whoosh(1.05, 250, 3500, 1.4, 0.25, 0.45)
        p = np.linspace(-0.8, 0.8, len(w))
        st = np.stack([w * np.cos((p + 1) * np.pi / 4), w * np.sin((p + 1) * np.pi / 4)], 1)
        place(b, reverb(st, decay=0.4, wet=0.2), 0.25)
        place(b, reverb(thump(0.6, 140, 60, 0.25), decay=0.6, wet=0.25), 1.3)
    elif variant == 4:  # ecos que convergen
        for k, t0 in enumerate([0.15, 0.32, 0.49]):
            place(b, pan(swell(0.7) * (0.6 + 0.2 * k), -0.3 + 0.3 * k), t0, 0.8)
        place(b, reverb(thump(0.9), decay=0.9, wet=0.3), 1.12)
    elif variant == 5:  # rendija que se abre
        place(b, reverb(whoosh(0.45, 400, 3000, 1.2, 0.1, 0.35), decay=0.4, wet=0.2), 0.15)
        place(b, pan(swell(0.55) * 0.8 + hum(0.55, 0.04), 0), 0.6)
        place(b, reverb(thump(0.75, 110, 48, 0.4), decay=0.8, wet=0.28), 1.15)
    elif variant == 6:  # zumbido de tubo de neón
        pat = [0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 1, 0, 0, 1, 0, 0, 1, 1, 1, 0, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1]
        d = len(pat) / 30
        t = t_axis(d)
        gate = np.array([pat[min(int(x * 30), len(pat) - 1)] for x in t], float)
        gate = onepole_lp(gate, 300)
        place(b, pan(buzz(d, gate) * 1.6, 0), 0.0)
        for k, v in enumerate(pat):
            if v and (k == 0 or not pat[k - 1]):
                tk = t_axis(0.05)
                place(b, hp(noise(0.05), 2500) * np.exp(-tk / 0.004) * 0.25, k / 30)
        place(b, reverb(thump(0.55, 130, 60, 0.3), decay=0.7, wet=0.25), d)
        place(b, pan(hum(1.4, 0.05), 0), d)
    elif variant == 7:  # línea que se traza y logotipo que sube
        place(b, pan(whoosh(0.45, 600, 3200, 1.3, 0.08, 0.22), 0), 0.2)
        place(b, reverb(thump(0.5, 140, 62, 0.25), decay=0.6, wet=0.25), 0.62)
    elif variant == 8:  # punto que se abre y se vuelve logotipo
        place(b, pan(swell(0.57) * 0.6, 0), 0.15)
        place(b, reverb(thump(0.6, 130, 56, 0.3), decay=0.7, wet=0.28), 0.72)
    elif variant == 9:  # letras que suben en escalón
        t0 = 0.42 if pink else 0.25
        if pink:
            place(b, pan(swish(0.22, 0.18), 0), 0.12)
        for k in range(5):
            tk = t_axis(0.12)
            tick = bp(noise(0.12), 1500, 5000) * np.exp(-tk / 0.015) * 0.2
            place(b, pan(tick, -0.5 + 0.25 * k), t0 + k * 0.08)
        place(b, reverb(thump(0.4, 140, 64, 0.25), decay=0.6, wet=0.25), t0 + 0.7)
    elif variant == 10:  # aparición de corte y respiro
        place(b, reverb(thump(0.55, 120, 52, 0.4), decay=1.0, wet=0.32), 0.35)
        place(b, pan(hum(1.4, 0.035), 0), 0.4)
    elif variant == 11:  # esquinas que encuadran
        for k, tk in enumerate([0.15, 0.2]):
            place(b, pan(swish(0.18, 0.15), -0.4 + 0.8 * k), tk)
        place(b, reverb(thump(0.5, 135, 60, 0.28), decay=0.6, wet=0.25), 0.5)
    elif variant == 12:  # letras que se juntan
        place(b, pan(whoosh(0.3, 300, 2500, 1.5, 0.15, 0.3), 0), 0.2)
        place(b, reverb(thump(0.5, 130, 58, 0.3), decay=0.7, wet=0.28), 0.75)
    # cola suave al final
    fade = int(0.35 * SR)
    b[-fade:] *= (np.linspace(1, 0, fade) ** 2)[:, None]
    return b


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    import os
    v0, v1 = map(int, os.environ.get('VARIANTS', '1-12').split('-'))
    for v in range(v0, v1 + 1):
        for bg in ("blanco", "rosa"):
            x = build(v, bg)
            raw = OUT / f"{v}-{bg}.raw.wav"
            write_wav(raw, x / max(1e-9, np.abs(x).max()) * 0.8)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af",
                            "loudnorm=I=-18:TP=-1.5:LRA=11,aresample=192000,alimiter=limit=0.84:level=false,aresample=48000",
                            "-ar", str(SR), OUT / f"{v}-{bg}.wav"], check=True)
            print("ok", v, bg)
