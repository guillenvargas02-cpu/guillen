#!/usr/bin/env python3
"""Diseño sonoro y mezcla.

Efectos sintetizados (deterministas) + música, sincronizados con edl.json:
  - encendido eléctrico por letra de SOMOS (paneo de izquierda a derecha)
  - golpe de luz total (tambor grave) y succión previa
  - whoosh del zoom a través de la O, barridos y paneles
  - riser hacia el silencio de la canción y cierre de percusión (golpe, ta-ta, golpe final)
Mejora de la canción: realineación de canales (llegaban desfasados ~0.2 ms), graves en mono,
estéreo más sólido, ecualización correctiva y compresión suave.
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
        out[:, c] = fft_band(out[:, c], lo=150)  # la sala no retumba en graves
    dry = np.zeros((n, 2))
    dry[: len(x)] = x
    return dry + wet * out


# ---------------- efectos ----------------
def clack(pitch=1.0):
    """Letra que se enciende: clic de interruptor + golpe grave + chispazo eléctrico (on-off-on)."""
    d = 0.9
    t = t_axis(d)
    click = hp(noise(d), 1800) * np.exp(-t / 0.0035) * 0.8
    f = 46 + 34 * pitch * np.exp(-t / 0.05)
    thump = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.09) * (1 - np.exp(-t / 0.002)) * 1.15
    body = bp(noise(d), 160, 600) * np.exp(-t / 0.035) * 0.45
    buzz = np.sign(np.sin(2 * np.pi * 100 * t)) * bp(noise(d), 1500, 5000)
    gate = ((t < 0.03) | ((t > 0.066) & (t < 0.1))).astype(float)
    zap = onepole_lp(buzz * gate, 6000) * 0.18
    hum_env = (t > 0.066) * np.exp(-np.maximum(t - 0.066, 0) / 0.25)
    hum = (np.sin(2 * np.pi * 100 * t) + 0.5 * np.sin(2 * np.pi * 200 * t)) * hum_env * 0.04
    return click + thump + body + zap + hum


def drum(f_hi=120, f_lo=52, tau=0.38, sub=True, snare=0.3, d=2.5):
    """Tambor grave tipo taiko con capa opcional de tarola y sub."""
    t = t_axis(d)
    att = 1 - np.exp(-t / 0.0015)
    f = f_lo + (f_hi - f_lo) * np.exp(-t / 0.04)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / tau) * att
    skin = onepole_lp(noise(d), 2500) * np.exp(-t / 0.012) * 0.8
    body = bp(noise(d), 80, 500) * np.exp(-t / 0.06) * 0.5
    x = tone + skin + body
    if snare:
        x += (bp(noise(d), 1200, 6500) * np.exp(-t / 0.11) + 0.6 * np.sin(2 * np.pi * 185 * t) * np.exp(-t / 0.04)) * snare
    if sub:
        fs = 34 + 14 * np.exp(-t / 0.1)
        x += np.sin(2 * np.pi * np.cumsum(fs) / SR) * np.exp(-t / 0.6) * att * 0.9
    return x


def wide(fn, **kw):
    """Dos capas con afinación ligeramente distinta, abiertas en estéreo."""
    a = fn(**kw)
    kw2 = dict(kw)
    kw2["f_hi"] = kw["f_hi"] * 1.04
    kw2["f_lo"] = kw["f_lo"] * 1.03
    b = fn(**kw2)
    return np.stack([0.65 * a + 0.35 * b, 0.35 * a + 0.65 * b], 1)


def crash_dark(d=3.0):
    """Platillo oscuro (sin agudos brillantes) para el golpe final."""
    t = t_axis(d)
    x = onepole_lp(hp(noise(d), 350), 4500) * np.exp(-t / 0.8) * (1 - np.exp(-t / 0.004))
    return x * 0.22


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
    place(sfx, reverb(wide(drum, f_hi=115, f_lo=50, tau=0.4, sub=True, snare=0.35), decay=0.8, wet=0.3), I["flood"], 0.85)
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
            whump = onepole_lp(noise(0.3), 400) * np.exp(-t / 0.05) * 0.35
            place(sfx, whump, s["t0"], 1.0)
        if s.get("punch"):
            t = t_axis(0.3)
            place(sfx, onepole_lp(noise(0.3), 700) * np.exp(-t / 0.03) * 0.6, s["punch"][0], 1.0)
    # 5) textos de contexto: un roce suave al entrar
    for blk in EDL.get("texts", []):
        place(sfx, pan(swish(0.22, 0.14), -0.3), blk["t0"] - 0.05, 1.0)
    # 6) tensión hacia el silencio de la canción
    r0, r1 = EDL.get("build", [20.062, C["white"]])
    rz = riser(r1 - r0)
    rz[-int(0.18 * SR):] *= np.linspace(1, 0, int(0.18 * SR)) ** 2
    place(sfx, pan(rz, 0), r0, 0.5 if EDL.get("music") == "score" else 0.75)
    # 7) cierre: "Porque juntos SOMOS" -> "Miguel Hidalgo" -> ta-ta -> SOMOS
    place(sfx, pan(swish(0.18, 0.12), -0.2), C["porque"] - 0.04, 1.0)
    place(sfx, pan(swish(0.18, 0.12), 0.2), C["juntos"] - 0.04, 1.0)
    place(sfx, reverb(wide(drum, f_hi=120, f_lo=54, tau=0.35, sub=True, snare=0.3, d=2.0), decay=0.9, wet=0.3), C["somos1"], 0.8)
    place(sfx, reverb(whoosh(0.16, 300, 3800, 2.0, 0.15, 0.4), decay=0.4, wet=0.25), C["mh"] - 0.16, 1.0)
    place(sfx, reverb(wide(drum, f_hi=140, f_lo=64, tau=0.28, sub=True, snare=0.35, d=1.6), decay=0.9, wet=0.3), C["mh"], 0.8)
    place(sfx, reverb(wide(drum, f_hi=165, f_lo=86, tau=0.2, sub=False, snare=0.3, d=1.2), decay=0.7, wet=0.28), C["ta"][0], 0.75)
    place(sfx, reverb(wide(drum, f_hi=150, f_lo=76, tau=0.22, sub=False, snare=0.3, d=1.2), decay=0.7, wet=0.28), C["ta"][1], 0.8)
    place(sfx, reverb(whoosh(0.2, 250, 3000, 2.2, 0.1, 0.35), decay=0.4, wet=0.2), C["final"] - 0.2, 1.0)
    # redes sociales: golpe seco y corto por cada una (madera/tom agudo, sin brillos)
    for k, it in enumerate(C.get("socials", [])):
        tk = t_axis(0.25)
        tock = np.sin(2 * np.pi * (520 + 40 * k) * tk) * np.exp(-tk / 0.025) * 0.35 + onepole_lp(noise(0.25), 1800) * np.exp(-tk / 0.008) * 0.3
        place(sfx, reverb(pan(tock, -0.3 + 0.2 * k), decay=0.35, wet=0.2), it["t"], 0.55)
    fin = wide(drum, f_hi=125, f_lo=46, tau=0.6, sub=True, snare=0.55, d=3.2)
    fin[: len(crash_dark())] += pan(crash_dark(), 0)
    place(sfx, reverb(fin, decay=1.3, length=3.0, wet=0.36, tone=3500), C["final"], 1.1)
    return sfx


def fft_band(x, lo=None, hi=None):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    if lo is not None:
        X[f < lo] = 0
    if hi is not None:
        X[f >= hi] = 0
    return np.fft.irfft(X, len(x))


def enhance_music(src, dst):
    """Repara y pule la canción (viene de WhatsApp, AAC 128 kb/s)."""
    x = read_wav(src)
    L, R = x[:, 0].copy(), x[:, 1].copy()
    # 1) el canal derecho llega 10 muestras tarde: se adelanta (quita el efecto peine)
    lag = 10
    R = np.concatenate([R[lag:], np.zeros(lag)])
    # 2) medio/lados: graves en mono, lados un poco más contenidos
    M, S = (L + R) / 2, (L - R) / 2
    S = fft_band(S, lo=160) * 0.78
    write_wav(dst.with_suffix(".align.wav"), np.stack([M + S, M - S], 1) * 0.9)
    # 3) ecualización y compresión de pegamento
    eq = ",".join([
        "highpass=f=28:p=2",
        "bass=g=5.5:f=105:w=0.7",
        "equalizer=f=320:t=q:w=1.0:g=-0.5",
        "equalizer=f=750:t=q:w=0.9:g=-3",
        "equalizer=f=3000:t=q:w=1.1:g=2",
        "treble=g=3:f=9500:w=0.6",
        "acompressor=threshold=-20dB:ratio=2:attack=25:release=220:makeup=1.5",
    ])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", dst.with_suffix(".align.wav"), "-af", eq, "-ar", str(SR),
                    dst], check=True)
    y = read_wav(dst)
    return y / max(1.0, np.abs(y).max() / 0.98)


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
    t = np.arange(N) / SR
    C = EDL["close"]
    m = np.zeros((N, 2))
    if EDL.get("music") == "score":
        # pista original compuesta a la medida (scripts/score.py): ya trae su final, no se toca
        music = read_wav(OUT / "score.wav")
        n = min(len(music), N)
        m[:n] = music[:n]
    else:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ROOT / "assets/media/music.mp4", "-ar", str(SR),
                        "-ac", "2", OUT / "music.wav"], check=True)
        music = enhance_music(OUT / "music.wav", OUT / "music_fixed.wav")
        n = min(len(music), N)
        m[:n] = music[:n]
        # fin: la música sigue bajo las tarjetas y se disuelve (filtro que se cierra + eco) al caer el golpe final
        f0, f1 = C["mh"] + 0.1, C["final"] + 0.2
        u = np.clip((t - f0) / (f1 - f0), 0, 1)
        g = np.cos(np.pi / 2 * u) ** 1.3
        m *= g[:, None]
        i0, i1 = int(f0 * SR), int(min(f1 + 0.3, TOTAL) * SR)
        fc = 16000 * (450 / 16000) ** (u[i0:i1] ** 1.4)
        for ch in range(2):
            m[i0:i1, ch] = onepole_lp(m[i0:i1, ch], fc)
            m[i0:i1, ch] = onepole_lp(m[i0:i1, ch], fc * 1.3)
        m[i1:] = 0
        j0 = int((C["mh"] - 0.4) * SR)
        seg = m[j0:i1] * (np.linspace(0, 1, i1 - j0) ** 2)[:, None]
        wet = reverb(seg, decay=1.5, length=4.0, wet=1.0, tone=3000, seed=21)
        wet[: len(seg)] -= seg
        n2 = min(len(wet), N - j0)
        m[j0:j0 + n2] += 0.55 * wet[:n2]
    sfx = build_sfx()
    sfx[t >= TOTAL + 0.0] *= 0  # el video termina aquí
    gs = 0.5 if EDL.get("music") == "score" else 0.62
    mix = 0.80 * m + gs * sfx
    mix = mix[: int(TOTAL * SR)]
    # cola corta para no cortar en seco el último sample
    fade = int(0.5 * SR)
    mix[-fade:] *= (np.linspace(1, 0, fade) ** 2)[:, None]
    write_wav(OUT / "sfx.wav", np.clip(sfx[: int(TOTAL * SR)] * 0.6, -1, 1))
    write_wav(OUT / "mix_raw.wav", mix / max(1.0, np.abs(mix).max() * 1.05))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", OUT / "mix_raw.wav",
                    "-af", "loudnorm=I=-14:TP=-1.0:LRA=11,alimiter=limit=0.89:level=false", "-ar", str(SR),
                    OUT / "mix.wav"], check=True)
    # versión sin música: solo diseño sonoro, con la misma ganancia que tiene dentro de la mezcla completa
    sfx_only = gs * sfx[: int(TOTAL * SR)]
    sfx_only[-fade:] *= (np.linspace(1, 0, fade) ** 2)[:, None]
    write_wav(OUT / "sfx_only_raw.wav", sfx_only / max(1.0, np.abs(mix).max() * 1.05))
    print("ok", OUT / "mix.wav")
