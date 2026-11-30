"""Música + diseño sonoro.  Los efectos se sintetizan aquí (sin bancos externos):
whoosh, impacto, golpe grave, subida, oleaje en reversa, destellos, crujido de copal, glitch.

Uso:  python3 audio.py a   → renders/ulama_A_audio.wav (48 kHz, -14 LUFS, -1 dBTP)
"""
from __future__ import annotations

import importlib
import subprocess
import sys

import numpy as np
import soundfile as sf
from scipy import signal

from engine import ROOT

SR = 48000
MUSIC = ROOT / "assets" / "music"


def load(name):
    y, sr = sf.read(str(MUSIC / f"{name}.wav"), dtype="float32", always_2d=True)
    if sr != SR:
        y = signal.resample_poly(y, SR, sr, axis=0).astype(np.float32)
    return y


def db(x):
    return 10 ** (x / 20)


def env_ar(n, a, r, curve=3.0):
    """Envolvente ataque/caída (en muestras)."""
    e = np.ones(n, np.float32)
    a = max(1, int(a))
    e[:a] = np.linspace(0, 1, a) ** 2
    if r > 0:
        r = min(int(r), n - a)
        e[n - r:] *= np.linspace(1, 0, r) ** curve
    return e


def stereo(m, pan=0.0):
    l = np.sqrt(0.5 * (1 - pan))
    r = np.sqrt(0.5 * (1 + pan))
    return np.stack([m * l, m * r], axis=1).astype(np.float32)


rng = np.random.default_rng(3)


def noise(n):
    return rng.normal(0, 1, n).astype(np.float32)


def sweep_bandpass(x, f0, f1, q=1.2):
    """Filtro pasabanda que barre de f0 a f1 (por bloques)."""
    n = len(x)
    out = np.zeros_like(x)
    blk = 512
    zi = None
    for i in range(0, n, blk):
        u = i / max(1, n - 1)
        fc = f0 * (f1 / f0) ** u
        bw = fc / q
        lo, hi = max(20, fc - bw / 2), min(SR / 2 - 100, fc + bw / 2)
        b, a = signal.butter(2, [lo, hi], btype="band", fs=SR)
        if zi is None:
            zi = signal.lfilter_zi(b, a) * 0
        seg, zi = signal.lfilter(b, a, x[i:i + blk], zi=zi)
        out[i:i + blk] = seg
    return out


def whoosh(dur=0.45, f0=300, f1=4000, peak=0.6, pan=(-0.7, 0.7)):
    n = int(dur * SR)
    x = sweep_bandpass(noise(n), f0, f1, q=1.4)
    pk = int(n * peak)
    e = np.concatenate([np.linspace(0, 1, pk) ** 2.5, np.linspace(1, 0, n - pk) ** 1.8]).astype(np.float32)
    x = x * e
    x /= np.abs(x).max() + 1e-9
    p = np.linspace(pan[0], pan[1], n)
    return np.stack([x * np.sqrt(0.5 * (1 - p)), x * np.sqrt(0.5 * (1 + p))], axis=1).astype(np.float32)


def impact(dur=1.6, f_hi=70, f_lo=38, click=0.6):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f_lo + (f_hi - f_lo) * np.exp(-t * 9)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t * 2.6)
    # golpe de ruido filtrado + transitorio
    nz = noise(n)
    b, a = signal.butter(2, 2500, btype="low", fs=SR)
    nz = signal.lfilter(b, a, nz) * np.exp(-t * 18) * 0.5
    clk = noise(n) * np.exp(-t * 220) * click
    x = body * 0.9 + nz + clk
    x = np.tanh(x * 1.6)
    x /= np.abs(x).max() + 1e-9
    return stereo(x.astype(np.float32))


def boom(dur=2.4):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 32 + 40 * np.exp(-t * 5)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.5)
    x = np.tanh(x * 2.0)
    return stereo((x / np.abs(x).max()).astype(np.float32))


def riser(dur=2.0, f0=200, f1=6000):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = sweep_bandpass(noise(n), f0, f1, q=2.0)
    tone_f = 110 * (8 ** (t / dur))
    tone = np.sin(2 * np.pi * np.cumsum(tone_f) / SR) * 0.25
    e = (t / dur) ** 2.2
    x = (x / (np.abs(x).max() + 1e-9) + tone) * e
    x[-int(0.02 * SR):] *= np.linspace(1, 0, int(0.02 * SR))
    l = x * (1 + 0.2 * np.sin(t * 9))
    r = x * (1 - 0.2 * np.sin(t * 9))
    return np.stack([l, r], axis=1).astype(np.float32) / 1.3


def reverse_swell(dur=1.2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = noise(n)
    b, a = signal.butter(2, [800, 9000], btype="band", fs=SR)
    x = signal.lfilter(b, a, x) * np.exp(-t * 3.5)
    x = x[::-1].copy()
    x /= np.abs(x).max() + 1e-9
    return stereo(x.astype(np.float32))


def shimmer(dur=2.2, n_part=26, seed=5):
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2), np.float32)
    for i in range(n_part):
        f = r.uniform(1800, 7000)
        t0 = r.uniform(0, dur * 0.6)
        dec = r.uniform(3, 9)
        e = np.where(t >= t0, np.exp(-(t - t0) * dec), 0)
        s = np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * e * r.uniform(0.3, 1)
        p = r.uniform(-0.9, 0.9)
        out[:, 0] += s * np.sqrt(0.5 * (1 - p))
        out[:, 1] += s * np.sqrt(0.5 * (1 + p))
    out /= np.abs(out).max() + 1e-9
    return out


def crackle(dur=3.0, density=28, seed=7):
    """Crujido de brasas de copal."""
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    out = np.zeros((n, 2), np.float32)
    k = int(density * dur)
    for _ in range(k):
        i = r.integers(0, n - 2000)
        ln = r.integers(60, 900)
        c = r.normal(0, 1, ln) * np.exp(-np.arange(ln) / r.uniform(40, 250)) * r.uniform(0.2, 1)
        p = r.uniform(-0.8, 0.8)
        out[i:i + ln, 0] += c * np.sqrt(0.5 * (1 - p))
        out[i:i + ln, 1] += c * np.sqrt(0.5 * (1 + p))
    b, a = signal.butter(2, [900, 9000], btype="band", fs=SR)
    out = signal.lfilter(b, a, out, axis=0)
    # soplo suave del fuego
    hiss = noise(n)
    b2, a2 = signal.butter(2, [300, 2500], btype="band", fs=SR)
    hiss = signal.lfilter(b2, a2, hiss) * 0.08
    out += stereo(hiss)
    out /= np.abs(out).max() + 1e-9
    return out.astype(np.float32)


def glitch(dur=0.14):
    n = int(dur * SR)
    x = noise(n)
    step = 24
    x = np.repeat(x[::step], step)[:n]
    x = np.round(x * 3) / 3
    t = np.arange(n) / SR
    tone = np.sign(np.sin(2 * np.pi * 1300 * t)) * 0.4
    x = (x * 0.6 + tone) * env_ar(n, 0.002 * SR, 0.04 * SR, 1.5)
    return stereo(x / (np.abs(x).max() + 1e-9))


def swish(dur=0.28):
    return whoosh(dur, 1500, 7000, peak=0.35, pan=(-0.3, 0.3))


def reverb_ir(dur=2.8, decay=2.2, seed=1):
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    ir = r.normal(0, 1, (n, 2)) * np.exp(-t * decay)[:, None]
    b, a = signal.butter(1, 6000, btype="low", fs=SR)
    ir = signal.lfilter(b, a, ir, axis=0)
    ir /= np.sqrt((ir ** 2).sum(axis=0))
    return ir.astype(np.float32)


def neon_zap(dur=0.075, seed=0):
    """Chispazo eléctrico de un tubo de neón al encender (zumbido de 120 Hz con armónicos)."""
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    f0 = 120 * r.uniform(0.98, 1.02)
    buzz = np.sign(np.sin(2 * np.pi * f0 * t)) * 0.5 + np.sin(2 * np.pi * f0 * 3 * t) * 0.3
    nz = r.normal(0, 1, n) * 0.6
    b, a = signal.butter(2, [1500, 7000], btype="band", fs=SR)
    nz = signal.lfilter(b, a, nz)
    x = (buzz + nz) * env_ar(n, 0.002 * SR, 0.03 * SR, 2.0)
    b2, a2 = signal.butter(2, 6000, btype="low", fs=SR)
    x = signal.lfilter(b2, a2, x)
    return stereo((x / (np.abs(x).max() + 1e-9)).astype(np.float32), r.uniform(-0.3, 0.3))


def neon_hum(level, sr=SR):
    """Zumbido continuo de neón; level = envolvente (N,) 0..1."""
    n = len(level)
    t = np.arange(n) / sr
    x = (np.sin(2 * np.pi * 120 * t) * 0.6 + np.sin(2 * np.pi * 240 * t) * 0.25
         + np.sin(2 * np.pi * 360 * t) * 0.12 + np.sign(np.sin(2 * np.pi * 120 * t)) * 0.08)
    hiss = noise(n)
    b, a = signal.butter(2, [2000, 8000], btype="band", fs=sr)
    x = x + signal.lfilter(b, a, hiss) * 0.05
    sm = signal.lfilter([0.002], [1, -0.998], level)  # suavizado
    return stereo((x * sm).astype(np.float32))


def thunk(dur=0.6):
    """Golpe de relevador / interruptor grande."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    clk = noise(n) * np.exp(-t * 400)
    b, a = signal.butter(2, [800, 5000], btype="band", fs=SR)
    clk = signal.lfilter(b, a, clk)
    low = np.sin(2 * np.pi * (55 + 60 * np.exp(-t * 25)) * t) * np.exp(-t * 7)
    x = clk * 0.8 + low
    return stereo((x / np.abs(x).max()).astype(np.float32))


def shutter(dur=0.35):
    """Diafragma/obturador mecánico: dos chasquidos metálicos y un roce corto."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    for t0, g, fc in ((0.0, 1.0, 3800), (0.055, 0.7, 2600)):
        i = int(t0 * SR)
        m = n - i
        tt = np.arange(m) / SR
        c = noise(m) * np.exp(-tt * 260)
        b, a = signal.butter(2, [fc * 0.6, min(fc * 1.8, 20000)], btype="band", fs=SR)
        c = signal.lfilter(b, a, c) + np.sin(2 * np.pi * fc * 1.3 * tt) * np.exp(-tt * 120) * 0.4
        out[i:] += c * g
    out += np.sin(2 * np.pi * 95 * t) * np.exp(-t * 30) * 0.5
    return stereo(out / (np.abs(out).max() + 1e-9))


def aperture(dur=0.5):
    """Roce de láminas del diafragma (ruido filtrado que barre, sin brillo)."""
    n = int(dur * SR)
    x = sweep_bandpass(noise(n), 600, 2200, q=2.5)
    rat = (np.sin(2 * np.pi * 38 * np.arange(n) / SR) > 0.6).astype(np.float32) * 0.6 + 0.4
    x = x * rat * env_ar(n, 0.15 * SR, 0.12 * SR, 1.5)
    return stereo((x / (np.abs(x).max() + 1e-9)).astype(np.float32))


def whoosh_soft(dur=0.35):
    return whoosh(dur, 250, 2200, 0.5, (-0.3, 0.3))


SFX = {
    "whoosh": lambda: whoosh(0.42),
    "whoosh_long": lambda: whoosh(0.9, 200, 5000, 0.7),
    "whoosh_up": lambda: whoosh(0.5, 400, 6000, 0.8, (0, 0)),
    "impact": impact,
    "boom": boom,
    "riser": riser,
    "swell": reverse_swell,
    "crackle": crackle,
    "glitch": glitch,
    "swish": swish,
    "whoosh_soft": whoosh_soft,
    "zap": neon_zap,
    "thunk": thunk,
    "shutter": shutter,
    "aperture": aperture,
}


def place(buf, clip, t, gain_db=0.0, align="start"):
    """Suma clip en buf; align='end' termina en t, 'peak' centra el máximo en t."""
    g = db(gain_db)
    n = len(clip)
    if align == "end":
        i = int(t * SR) - n
    elif align == "peak":
        i = int(t * SR) - int(np.argmax(np.abs(clip).sum(axis=1)))
    else:
        i = int(t * SR)
    a0, a1 = max(0, i), min(len(buf), i + n)
    if a1 > a0:
        buf[a0:a1] += clip[a0 - i:a1 - i] * g


def build(spec):
    total = spec.TOTAL
    N = int(total * SR)
    music = np.zeros((N, 2), np.float32)
    for seg in spec.MUSIC:
        y = load(seg["file"])
        s0 = int(seg["src"] * SR)
        d = int(seg["dur"] * SR)
        part = y[s0:s0 + d].copy()
        fi, fo = int(seg.get("fade_in", 0.01) * SR), int(seg.get("fade_out", 0.02) * SR)
        if fi > 0:
            part[:fi] *= np.linspace(0, 1, fi)[:, None] ** 1.5
        if fo > 0:
            part[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5
        if seg.get("tail_reverb"):
            # cola de reverberación a partir del final del tramo
            ir = reverb_ir(seg["tail_reverb"], 2.0)
            last = part[-int(0.35 * SR):]
            tail = np.stack([signal.fftconvolve(last[:, c], ir[:, c]) for c in range(2)], axis=1)
            tail *= db(seg.get("tail_db", -4))
            part = np.concatenate([part, np.zeros((len(tail) - int(0.35 * SR), 2), np.float32)])
            part[-len(tail):] += tail
        place(music, part, seg["at"], seg.get("gain", 0.0))
    sfx = np.zeros((N, 2), np.float32)
    cache = {}
    for ev in spec.SFX_EVENTS:
        kind, t, g = ev[0], ev[1], ev[2]
        align = ev[3] if len(ev) > 3 else "start"
        if kind == "zap":
            cache[kind] = neon_zap(seed=int(t * 1000))
        elif kind not in cache or kind in ("whoosh", "swish", "glitch", "whoosh_soft"):
            cache[kind] = SFX[kind]()
        place(sfx, cache[kind], t, g, align)
    mix = music + sfx * db(spec.SFX_BUS_DB)
    if hasattr(spec, "extra_audio"):
        mix += spec.extra_audio(N, SR)
    # fundido final
    fo = int(0.25 * SR)
    mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
    out_raw = ROOT / "renders" / f"{spec.NAME}_audio_raw.wav"
    out = ROOT / "renders" / f"{spec.NAME}_audio.wav"
    (ROOT / "renders").mkdir(exist_ok=True)
    peak = np.abs(mix).max()
    sf.write(str(out_raw), (mix / max(1.0, peak * 1.05)).astype(np.float32), SR, subtype="FLOAT")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out_raw),
                    "-af", "loudnorm=I=-14:TP=-1.0:LRA=9:linear=true:print_format=summary",
                    "-ar", str(SR), "-c:a", "pcm_s24le", str(out)], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out),
                    "-af", "alimiter=limit=0.89:level=false", "-ar", str(SR), "-c:a", "pcm_s24le",
                    str(out).replace("_audio.wav", "_audio_lim.wav")], check=True)
    print("audio:", out)
    return out


if __name__ == "__main__":
    spec = importlib.import_module(f"spec_{sys.argv[1]}")
    build(spec)
