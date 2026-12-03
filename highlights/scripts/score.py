#!/usr/bin/env python3
"""Pista original instrumental (sin voz), compuesta a la medida del video. Libre de derechos.

100 BPM, rejilla de semicorcheas de 0.15 s. Progresión himno La m – Fa – Do – Sol que resuelve en Do mayor.
  0.0–2.4   intro: una nota de piano por letra de SOMOS (La-Do-Mi-Sol-La), pad y trémolo que crecen
  2.4       luz total: golpe orquestal (cuerdas, metales, timbal)
  3.6       entra el ritmo (fin del zoom por la O)
  3.6–20.4  montaje: batería, bajo 808, arpegio de piano, pad y cuerdas que crecen
  20.4–22.65 compás de subida: redoble que acelera; silencio corto
  22.8      gran acorde (destello a blanco)
  22.8–27.0 cortinillas: medio tiempo con coros y cuerdas; ta-ta en 26.4/26.7
  27.0      SOMOS final: Do mayor con timbal, queda sonando hasta el final

Instrumentos: FluidR3 GM (licencia MIT) con FluidSynth; batería y 808 sintetizados aquí.
Salida: build/audio/score.wav
"""
import json
import subprocess
import tempfile
from pathlib import Path

import mido
import numpy as np

from audio import SR, onepole_lp, hp, bp, pan, reverb, write_wav, read_wav, fft_band

ROOT = Path(__file__).resolve().parent.parent
EDL = json.loads((ROOT / "edl.json").read_text())
OUT = ROOT / "build" / "audio"
SF2 = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
TOTAL = EDL["total"]
N = int((TOTAL + 0.5) * SR)
BEAT = 60 / EDL["bpm"]          # 0.6 s
S16 = BEAT / 4                  # 0.15 s
rng = np.random.default_rng(77)

# ---------------- armonía ----------------
CH = {  # bajo 808, voces del pad/cuerdas, arpegio de piano
    "Am": dict(b=33, pad=[57, 60, 64, 69], arp=[57, 64, 72, 64, 69, 64, 72, 76]),
    "F": dict(b=29, pad=[57, 60, 65, 69], arp=[53, 60, 69, 60, 65, 60, 69, 72]),
    "C": dict(b=36, pad=[55, 60, 64, 67], arp=[48, 55, 64, 55, 60, 55, 64, 67]),
    "G": dict(b=31, pad=[55, 59, 62, 67], arp=[55, 62, 71, 62, 67, 62, 71, 74]),
}
GROOVE = [(3.6, "Am"), (6.0, "F"), (8.4, "C"), (10.8, "G"), (13.2, "Am"), (15.6, "F"), (18.0, "C")]
BUILD = (20.4, "G")
MELODY = {"Am": [72, 76], "F": [72, 69], "C": [76, 79], "G": [74, 71]}  # dos blancas por compás

notes = {k: [] for k in ["piano", "pad", "strings", "trem", "brass", "choir", "timp"]}
PROG = {"piano": 0, "pad": 89, "strings": 48, "trem": 44, "brass": 61, "choir": 52, "timp": 47}


def n(stem, t, dur, pitch, vel):
    notes[stem].append((t, dur, int(pitch), int(np.clip(vel, 1, 127))))


def chord(stem, t, dur, pitches, vel):
    for p in pitches:
        n(stem, t, dur, p, vel)


# ---------------- partitura ----------------
I, C = EDL["intro"], EDL["close"]
# intro: una nota por letra, que se queda sonando (luces que se encienden)
for k, (T, p) in enumerate(zip(I["letters"], [69, 72, 76, 79, 81])):
    n("piano", T, 2.4 - T + 0.4, p, 72 + 8 * k)
    n("piano", T, 2.4 - T + 0.4, p - 24, 50 + 6 * k)
chord("pad", 0.0, 2.4, [45, 57, 64], 70)
chord("trem", 0.0, 2.4, [45, 52, 57], 80)
# luz total
F = I["flood"]
chord("strings", F, 1.0, [45, 57, 64, 69, 72, 76], 118)
chord("brass", F, 0.55, [57, 60, 64, 69], 118)
n("timp", F, 1.2, 45, 124)
chord("pad", F, 1.2, [57, 60, 64], 60)
chord("choir", F, 1.2, [57, 64, 69], 70)

# montaje
for bi, (T, name) in enumerate(GROOVE):
    c = CH[name]
    chord("pad", T, 2.4, c["pad"], 64 + 3 * bi)
    if bi >= 2:
        chord("strings", T, 2.4, c["pad"][:3], 70 + 4 * (bi - 2))
    if bi >= 4:
        for h, p in enumerate(MELODY[name]):
            n("strings", T + h * 1.2, 1.2, p, 92)
    for k in range(16):  # arpegio de piano en corcheas (cada 2 semicorcheas)
        if k % 2 == 0:
            n("piano", T + k * S16, 0.32, c["arp"][(k // 2) % 8], 84 if k % 8 == 0 else 64)
    if bi in (2, 4, 6):
        chord("brass", T, 0.3, c["pad"], 104)
    if bi in (0, 4):
        n("timp", T, 1.0, c["b"] + 12, 115)
# subida
T, name = BUILD
c = CH[name]
chord("pad", T, 2.25, c["pad"], 80)
chord("trem", T, 2.25, [43, 50, 55, 59, 62], 85)
for k, p in enumerate([67, 69, 71, 74]):
    n("strings", T + k * BEAT, BEAT, p, 85 + 9 * k)
chord("strings", T, 2.25, [55, 62], 80)
for k in range(16):
    if k % 2 == 0 and T + k * S16 < 22.6:
        n("piano", T + k * S16, 0.3, c["arp"][(k // 2) % 8], 70 + 2 * k)
n("timp", T + 3 * BEAT, 0.6, 43, 100)
# gran acorde en el destello
H = 22.8
chord("strings", H, 2.4, [45, 57, 64, 69, 72, 76], 120)
chord("brass", H, 1.2, [57, 60, 64, 69], 120)
chord("choir", H, 2.4, [57, 64, 69, 72], 92)
chord("pad", H, 2.4, [57, 60, 64, 69], 78)
n("timp", H, 1.4, 45, 127)
# cortinillas: medio tiempo, aura
for k in range(14):  # piano suave en corcheas hasta Miguel Hidalgo
    t = H + 2.4 * 0 + k * 2 * S16 + 0.6
    if t < C["mh"]:
        n("piano", t, 0.3, CH["Am"]["arp"][k % 8], 52)
for k in range(8):
    t = C["mh"] + k * 2 * S16
    if t < C["ta"][0]:
        n("piano", t, 0.3, CH["F"]["arp"][k % 8], 56)
chord("strings", C["mh"], 1.2, [41, 53, 60, 65, 69, 72], 104)
chord("choir", C["mh"], 1.2, [57, 60, 65, 69], 90)
chord("pad", C["mh"], 1.2, CH["F"]["pad"], 76)
n("timp", C["mh"], 0.8, 41, 112)
chord("strings", C["ta"][0], 0.6, [43, 55, 62, 67, 71, 74], 108)
chord("pad", C["ta"][0], 0.6, CH["G"]["pad"], 76)
for t in C["ta"]:
    chord("brass", t, 0.22, [55, 59, 62, 67], 112)
    n("timp", t, 0.4, 43, 110)
# SOMOS final: Do mayor que se queda sonando
FN = C["final"]
chord("strings", FN, TOTAL - FN, [36, 48, 55, 60, 64, 67, 72], 122)
chord("brass", FN, 1.6, [48, 55, 60, 64, 67], 124)
chord("choir", FN, TOTAL - FN, [55, 60, 64, 67], 96)
chord("pad", FN, TOTAL - FN, [48, 55, 60, 64], 84)
n("timp", FN, 2.0, 36, 127)
n("piano", FN, 2.8, 60, 90)
n("piano", FN, 2.8, 48, 80)


def render_stem(stem):
    ev = notes[stem]
    if not ev:
        return np.zeros((N, 2))
    mid = mido.MidiFile(ticks_per_beat=960)
    tr = mido.MidiTrack()
    mid.tracks.append(tr)
    tempo = mido.bpm2tempo(EDL["bpm"])
    tr.append(mido.MetaMessage("set_tempo", tempo=tempo, time=0))
    ch = 9 if stem == "drums" else 0
    tr.append(mido.Message("program_change", program=PROG[stem], channel=ch, time=0))
    tr.append(mido.Message("control_change", control=91, value=0, channel=ch, time=0))  # sin reverb interna
    tr.append(mido.Message("control_change", control=93, value=0, channel=ch, time=0))
    msgs = []
    for t, d, p, v in ev:
        msgs.append((t, 1, mido.Message("note_on", note=p, velocity=v, channel=ch)))
        msgs.append((t + d, 0, mido.Message("note_off", note=p, velocity=0, channel=ch)))
    msgs.sort(key=lambda m: (m[0], m[1]))
    last = 0
    for t, _, m in msgs:
        tick = int(round(t / BEAT * 960))
        m.time = max(0, tick - last)
        last = tick
        tr.append(m)
    with tempfile.TemporaryDirectory() as d:
        mp, wp = Path(d) / "s.mid", Path(d) / "s.wav"
        mid.save(mp)
        subprocess.run(["fluidsynth", "-ni", "-q", "-R", "0", "-C", "0", "-g", "0.7", "-r", str(SR),
                        "-F", str(wp), SF2, str(mp)], check=True, capture_output=True)
        x = read_wav(wp)
    y = np.zeros((N, 2))
    m = min(len(x), N)
    y[:m] = x[:m]
    return y


# ---------------- batería y 808 sintetizados ----------------
def t_ax(d):
    return np.arange(int(d * SR)) / SR


def kick(v=1.0):
    t = t_ax(0.5)
    f = 46 + 110 * np.exp(-t / 0.028)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.22) * (1 - np.exp(-t / 0.001))
    click = hp(rng.standard_normal(len(t)), 2500) * np.exp(-t / 0.002) * 0.25
    return np.tanh(1.6 * (x + click)) * v


def clap(v=1.0):
    t = t_ax(0.4)
    nz = bp(rng.standard_normal(len(t)), 900, 5000)
    env = sum(np.exp(-np.maximum(t - o, 0) / 0.006) * (t >= o) for o in (0, 0.011, 0.022)) * 0.6
    env += np.exp(-np.maximum(t - 0.03, 0) / 0.1) * (t >= 0.03)
    return nz * env * 0.8 * v


def snare(v=1.0):
    t = t_ax(0.3)
    return (bp(rng.standard_normal(len(t)), 1200, 7000) * np.exp(-t / 0.09) * 0.7
            + np.sin(2 * np.pi * 185 * t) * np.exp(-t / 0.035) * 0.5) * v


def hat(v=1.0, open_=False):
    t = t_ax(0.4 if open_ else 0.08)
    x = hp(hp(rng.standard_normal(len(t)), 7000), 7000)
    return x * np.exp(-t / (0.16 if open_ else 0.018)) * 0.45 * v


def tom(f0, v=1.0):
    t = t_ax(0.6)
    f = f0 * (0.75 + 0.25 * np.exp(-t / 0.05))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.25) * v


def crash(v=1.0):
    t = t_ax(2.5)
    x = onepole_lp(hp(rng.standard_normal(len(t)), 2500), 9000)
    return x * np.exp(-t / 0.9) * (1 - np.exp(-t / 0.003)) * 0.32 * v


def rev_swell(d):
    t = t_ax(d)
    x = onepole_lp(hp(rng.standard_normal(len(t)), 600), 7000)
    return x * (t / d) ** 2.5 * 0.35


def b808(pitch, d, v=1.0):
    t = t_ax(d + 0.05)
    f0 = 440 * 2 ** ((pitch - 69) / 12)
    f = f0 * (1 + 0.35 * np.exp(-t / 0.03))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR)
    env = (1 - np.exp(-t / 0.003)) * np.clip((d + 0.05 - t) / 0.05, 0, 1) * np.exp(-t / 1.4)
    return np.tanh(2.2 * x) * env * 0.6 * v


drums = np.zeros((N, 2))
bass = np.zeros((N, 2))
kick_env = np.zeros(N)


def put(buf, sig, t, p=0.0, g=1.0):
    i = int(round(t * SR))
    s = pan(sig, p) if sig.ndim == 1 else sig
    m = min(len(s), len(buf) - i)
    if m > 0:
        buf[i:i + m] += g * s[:m]


def K(t, v=1.0):
    put(drums, kick(v), t)
    i = int(round(t * SR))
    e = np.exp(-np.arange(int(0.25 * SR)) / (0.09 * SR))
    m = min(len(e), N - i)
    kick_env[i:i + m] = np.maximum(kick_env[i:i + m], e[:m] * v)


# intro: corazón muy bajo y succión hacia la luz total
for T in I["letters"]:
    K(T, 0.35)
put(drums, rev_swell(0.9), F - 0.9, 0, 0.9)
K(F, 1.0)
put(drums, crash(1.0), F)
put(drums, rev_swell(0.6), I["zoomEnd"] - 0.6, 0, 0.8)
# montaje
for bi, (T, name) in enumerate(GROOVE):
    st = lambda k: T + k * S16
    for k in (0, 7, 10) + ((14,) if bi % 2 else ()):
        K(st(k), 1.0 if k == 0 else 0.85)
    for k in (4, 12):
        put(drums, clap(), st(k), 0.05, 0.9)
    for k in range(0, 16, 2):
        put(drums, hat(0.9 if k % 4 == 2 else 0.6), st(k), 0.25)
    if bi % 2:
        for k in (13, 15):
            put(drums, hat(0.5), st(k), 0.25)
        put(drums, hat(0.6, True), st(14), 0.3)
    if bi in (0, 4):
        put(drums, crash(0.9), T, -0.2)
    b = CH[name]["b"]
    put(bass, b808(b, 6 * S16), st(0)); put(bass, b808(b, 3 * S16), st(7)); put(bass, b808(b, 6 * S16), st(10))
# acentos del tríptico y de los paneles divididos
for t, f0 in zip([9.3, 9.45, 9.6], [170, 135, 105]):
    put(drums, tom(f0), t, 0.0, 0.8)
for t in (12.0, 12.6):
    put(drums, tom(120), t, 0.0, 0.6)
# subida: bombo en negras, redoble que acelera, silencio antes del destello
T = BUILD[0]
for k in range(4):
    K(T + k * BEAT, 0.9)
    put(bass, b808(CH["G"]["b"], BEAT * 0.9), T + k * BEAT)
hits = [T + k * 2 * S16 for k in range(4)] + [T + 8 * S16 + k * S16 for k in range(4)] + \
       [T + 12 * S16 + k * S16 / 2 for k in range(8)]
for j, t in enumerate(hits):
    if t < 22.62:
        put(drums, snare(0.35 + 0.65 * j / len(hits)), t, 0.1)
# destello
K(H, 1.1); put(drums, crash(1.1), H); put(bass, b808(33, 1.8, 1.1), H)
put(drums, clap(1.0), H, 0, 0.8)
# medio tiempo en las cortinillas
for T in (23.4, 24.0, 24.6):
    put(drums, hat(0.45), T, 0.25)
K(24.0, 0.8); put(drums, clap(0.8), 24.6, 0, 0.7)
K(C["mh"], 0.9); put(bass, b808(29, 1.1, 0.9), C["mh"]); put(drums, crash(0.6), C["mh"])
for t in C["ta"]:
    K(t, 0.85); put(drums, snare(0.8), t, 0.1)
put(bass, b808(31, 0.55, 0.9), C["ta"][0])
put(drums, rev_swell(0.3), FN - 0.3, 0, 0.6)
K(FN, 1.2); put(drums, crash(1.2), FN); put(bass, b808(36, 2.6, 1.1), FN)


# ---------------- mezcla ----------------
def rms(x):
    return np.sqrt(np.mean(x[np.abs(x).max(1) > 1e-4] ** 2) + 1e-12) if np.abs(x).max() > 0 else 1.0


def automation(t):
    """Crescendo de la intro y apagado final."""
    g = np.ones_like(t)
    g = np.where(t < I["flood"], 0.35 + 0.65 * (t / I["flood"]) ** 1.5, g)
    tail0 = C["final"] + 1.2
    g = np.where(t > tail0, np.cos(np.pi / 2 * np.clip((t - tail0) / (TOTAL - tail0), 0, 1)) ** 1.2, g)
    return g


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    stems = {k: render_stem(k) for k in notes}
    # faders (dB) relativos tras igualar el nivel de cada pista
    fader = {"piano": -3, "pad": -7, "strings": -2, "trem": -6, "brass": -2.5, "choir": -4, "timp": -2}
    send = {"piano": 0.28, "pad": 0.35, "strings": 0.3, "trem": 0.3, "brass": 0.25, "choir": 0.4, "timp": 0.25}
    duck = 1 - 0.35 * np.clip(kick_env, 0, 1)
    t = np.arange(N) / SR
    mus = np.zeros((N, 2))
    for k, x in stems.items():
        x = x / rms(x) * 10 ** (-18 / 20) * 10 ** (fader[k] / 20)
        if k != "timp":
            x = np.stack([fft_band(x[:, 0], lo=90), fft_band(x[:, 1], lo=90)], 1)
        x = reverb(x, decay=1.6, length=3.5, wet=send[k], tone=6000, seed=sum(map(ord, k)))[:N]
        if k in ("pad", "strings", "trem", "choir", "piano"):
            x *= duck[:, None] ** 0.6
        mus += x
    b = bass / rms(bass) * 10 ** (-22 / 20)
    b *= (1 - 0.5 * np.clip(kick_env, 0, 1))[:, None]
    d = drums / rms(drums) * 10 ** (-19.5 / 20)
    d = d + 0.12 * reverb(d, decay=0.9, length=2.0, wet=1.0, tone=7000, seed=3)[:N]
    mix = (mus + b + d) * automation(t)[:, None]
    mix = mix[: int(TOTAL * SR)]
    write_wav(OUT / "score_raw.wav", mix / (np.abs(mix).max() * 1.12))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", OUT / "score_raw.wav", "-af",
                    "acompressor=threshold=-16dB:ratio=2.5:attack=15:release=180:makeup=2,"
                    "equalizer=f=3500:t=q:w=1:g=1.5,alimiter=limit=0.9:level=false",
                    "-ar", str(SR), OUT / "score.wav"], check=True)
    for k, x in stems.items():
        print(k, f"{20 * np.log10(rms(x)):.1f} dB", len(notes[k]), "notas")
    print("ok", OUT / "score.wav")
