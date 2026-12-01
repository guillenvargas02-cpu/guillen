#!/usr/bin/env python3
"""Diseño sonoro y mezcla.

Efectos sintetizados (deterministas) + música, sincronizados con edl.json:
  - clack de reflector por letra de SOMOS (paneo de izquierda a derecha)
  - golpe de luz total (boom + brillo) y succión previa
  - whoosh del zoom a través de la O, barridos y paneles
  - riser hacia el silencio de la canción e impacto del cierre
Salida: build/audio/mix.wav (48 kHz, estéreo, -14 LUFS, -1 dBTP)
"""
import json
import subprocess
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
EDL = json.loads((ROOT / "edl.json").read_text())
OUT = ROOT / "build" / "audio"
SR = 48000
TOTAL = EDL["total"]
N = int(TOTAL * SR) + SR  # cola extra
rng = np.random.default_rng(1234)


def t_axis(d):
    return np.arange(int(d * SR)) / SR


def noise(d):
    return rng.standard_normal(int(d * SR))


def onepole_lp(x, fc):
    """Paso bajo de un polo; fc puede ser escalar o arreglo (Hz)."""
    fc = np.broadcast_to(np.asarray(fc, dtype=float), x.shape)
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = (1 - a[i]) * x[i] + a[i] * acc
        y[i] = acc
    return y


def hp(x, fc):
    return x - onepole_lp(x, fc)


def bp(x, lo, hi):
    return onepole_lp(hp(x, lo), hi)


def pan(x, p):
    """p en [-1, 1], ley de potencia constante."""
    a = (p + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], 1)


def place(buf, sig, t0, gain=1.0):
    i = int(round(t0 * SR))
    if sig.ndim == 1:
        sig = pan(sig, 0)
    j0, s0 = max(i, 0), max(0, -i)
    n = min(len(sig) - s0, len(buf) - j0)
    if n > 0:
        buf[j0:j0 + n] += gain * sig[s0:s0 + n]


def reverb(x, decay=0.45, length=1.6, wet=0.25, tone=5000, seed=7):
    r = np.random.default_rng(seed)
    t = t_axis(length)
    irs = []
    for _ in range(2):
        ir = r.standard_normal(len(t)) * np.exp(-t / decay)
        ir = onepole_lp(ir, tone)
        ir[: int(0.012 * SR)] *= np.linspace(0, 1, int(0.012 * SR))
        irs.append(ir / np.sqrt((ir ** 2).sum()))
    if x.ndim == 1:
        x = pan(x, 0)
    n = len(x) + len(t)
    out = np.zeros((n, 2))
    for c in range(2):
        X = np.fft.rfft(x[:, c], n)
        out[:, c] = np.fft.irfft(X * np.fft.rfft(irs[c], n), n)
    dry = np.zeros((n, 2))
    dry[: len(x)] = x
    return dry + wet * out


# ---------------- efectos ----------------
def clack(pitch=1.0):
    """Reflector de escenario encendiéndose: clic mecánico + golpe grave + zumbido."""
    d = 0.9
    t = t_axis(d)
    click = hp(noise(d), 1800) * np.exp(-t / 0.0035) * 0.9
    f = 46 + 30 * pitch * np.exp(-t / 0.05)
    thump = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.085) * (1 - np.exp(-t / 0.002)) * 1.1
    body = bp(noise(d), 180, 700) * np.exp(-t / 0.035) * 0.45
    ring = (np.sin(2 * np.pi * 1180 * pitch * t) + 0.6 * np.sin(2 * np.pi * 2410 * pitch * t)) * np.exp(-t / 0.05) * 0.05
    hum_env = (1 - np.exp(-t / 0.02)) * np.exp(-t / 0.3)
    hum = (np.sin(2 * np.pi * 100 * t) + 0.5 * np.sin(2 * np.pi * 200 * t) + 0.25 * np.sin(2 * np.pi * 300 * t)) * hum_env * 0.05
    return click + thump + body + ring + hum


def boom(d=2.0, f0=58, f1=30, tau=0.5, bright=1.0):
    t = t_axis(d)
    f = f1 + (f0 - f1) * np.exp(-t / 0.12)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / tau) * (1 - np.exp(-t / 0.003))
    punch = onepole_lp(noise(d), 900) * np.exp(-t / 0.03) * 2.2
    air = hp(noise(d), 5000) * np.exp(-t / 0.5) * 0.10 * bright
    shimmer = sum(np.sin(2 * np.pi * fr * t + k) for k, fr in enumerate([2093, 2640, 3136, 4186, 5274]))
    shimmer = shimmer * np.exp(-t / 0.9) * (1 - np.exp(-t / 0.01)) * 0.018 * bright
    return sub * 1.0 + punch * 0.5 + air + shimmer


def swell(d=0.5):
    """Succión previa (reverb invertida) que termina en el golpe."""
    t = t_axis(d)
    x = bp(noise(d), 300, 6000) * (t / d) ** 2.2
    return x * 0.35


def whoosh(d, f_lo=300, f_hi=4000, shape=2.0, tail=0.12, gain=0.5):
    """Ráfaga con barrido de filtro; el pico llega en d y cae en `tail`."""
    tt = t_axis(d + tail)
    u = np.clip(tt / d, 0, 1)
    env = np.where(tt < d, u ** shape, np.exp(-(tt - d) / (tail / 3)))
    fc = f_lo + (f_hi - f_lo) * u ** 1.5
    x = onepole_lp(hp(noise(d + tail), 120), fc)
    x = onepole_lp(x, fc * 1.2)
    return x * env * gain


def swish(d=0.22, gain=0.25):
    t = t_axis(d)
    env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    x = bp(noise(d), 900, 5000) * env
    thock = np.sin(2 * np.pi * 140 * t) * np.exp(-t / 0.03) * 0.25
    return x * gain + thock * gain


def riser(d):
    t = t_axis(d)
    u = t / d
    f = 180 + 620 * u ** 2
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.05 + np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR) * 0.025
    nz = onepole_lp(hp(noise(d), 400), 800 + 7000 * u ** 2) * 0.22
    return (tone + nz) * u ** 2.5


def build_sfx():
    I, C = EDL["intro"], EDL["close"]
    sfx = np.zeros((N, 2))
    # 1) clacks por letra, paneados según la posición en el logo
    pans = [-0.55, -0.28, 0.0, 0.28, 0.55]
    pitches = [1.0, 1.06, 0.94, 1.1, 1.02]
    for T, p, pi in zip(I["letters"], pans, pitches):
        place(sfx, reverb(pan(clack(pi), p), decay=0.5, wet=0.32, tone=4200), T - 0.004, 0.95)
    # 2) luz total
    place(sfx, pan(swell(0.45), 0), I["flood"] - 0.45, 1.0)
    place(sfx, reverb(boom(2.2, 60, 31, 0.55, 1.0), decay=0.7, wet=0.3), I["flood"], 1.0)
    # 3) zoom a través de la O
    d = I["zoomEnd"] - I["zoomStart"] + 0.08
    place(sfx, reverb(whoosh(d, 250, 5200, 2.6, 0.18, 0.55), decay=0.35, wet=0.2), I["zoomStart"] - 0.08, 1.0)
    # 4) barridos, paneles y destellos
    for s in EDL["shots"]:
        if s.get("whip"):
            w = whoosh(0.13, 500, 4500, 1.6, 0.2, 0.42)
            st = np.stack([w * (0.6 - 0.4 * s["whip"]), w * (0.6 + 0.4 * s["whip"])], 1)
            place(sfx, st, s["t0"] - 0.13, 1.0)
        for k, tin in enumerate(s.get("ins", [])):
            place(sfx, pan(swish(0.2, 0.28), -0.4 if k % 2 == 0 else 0.4), tin - 0.03, 1.0)
        if s.get("flash"):
            t = t_axis(0.3)
            pop = hp(noise(0.3), 3500) * np.exp(-t / 0.05) * 0.10
            place(sfx, reverb(pop, decay=0.3, wet=0.3), s["t0"], 1.0)
        if s.get("punch"):
            t = t_axis(0.3)
            place(sfx, onepole_lp(noise(0.3), 700) * np.exp(-t / 0.03) * 0.6, s["punch"][0], 1.0)
    # 5) tensión hacia el silencio y golpe final
    r0 = 20.062
    rz = riser(C["white"] - r0)
    rz[-int(0.01 * SR):] *= np.linspace(1, 0, int(0.01 * SR))
    place(sfx, pan(rz, 0), r0, 0.9)
    place(sfx, reverb(boom(3.0, 62, 29, 0.7, 1.3), decay=0.9, wet=0.35), C["hit"], 1.05)
    place(sfx, reverb(pan(clack(0.9), 0), decay=0.6, wet=0.3), C["hit"] - 0.004, 0.55)
    return sfx


def read_wav(p):
    w = wave.open(str(p))
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768
    return x.reshape(-1, w.getnchannels())


def write_wav(p, x):
    x = np.clip(x, -1, 1)
    w = wave.open(str(p), "wb")
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((x * 32767).astype(np.int16).tobytes())
    w.close()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ROOT / "assets/media/music.mp4", "-ar", str(SR), "-ac", "2",
                    OUT / "music.wav"], check=True)
    music = read_wav(OUT / "music.wav")
    m = np.zeros((N, 2))
    n = min(len(music), N)
    m[:n] = music[:n]
    # fin: la música respira tras el golpe y se va con el logo
    t = np.arange(N) / SR
    f0, f1 = 24.6, TOTAL
    g = np.where(t < f0, 1.0, np.where(t < f1, np.cos(np.pi / 2 * np.clip((t - f0) / (f1 - f0), 0, 1)), 0.0))
    m *= g[:, None]
    sfx = build_sfx()
    sfx[t >= TOTAL + 0.0] *= 0  # el video termina aquí
    mix = 0.80 * m + 0.62 * sfx
    mix = mix[: int(TOTAL * SR)]
    # cola corta para no cortar en seco el último sample
    fade = int(0.04 * SR)
    mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
    write_wav(OUT / "sfx.wav", np.clip(sfx[: int(TOTAL * SR)] * 0.6, -1, 1))
    write_wav(OUT / "mix_raw.wav", mix / max(1.0, np.abs(mix).max() * 1.05))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", OUT / "mix_raw.wav",
                    "-af", "loudnorm=I=-14:TP=-1.0:LRA=11,alimiter=limit=0.89:level=false", "-ar", str(SR),
                    OUT / "mix.wav"], check=True)
    print("ok", OUT / "mix.wav")
