"""VIDEO A — "Raíces en movimiento".

Música: intro con la pista tradicional de ulama (flauta → reentrada de percusión en el
logotipo), cuerpo con "battle drums" desde su entrada plena (9.42 s), quiebre emotivo y
segunda caída.  Cortes sobre la cuadrícula de 130 BPM (tiempo = 0.4614 s).

Cortinilla de entrada: el humo del copal crece y quema la imagen a blanco; sobre el blanco
aparece SOMOS en rosa (uso oficial).  Cortinilla de cierre: barras diagonales rosas barren
la foto grupal, entra la pleca blanca con el logotipo y el lema en blanco, con brasas de copal.
"""
import math

import numpy as np

import engine as E
import graphics as G
from engine import Caption, Line, Shot

NAME = "ulama_A"
TOTAL = 36.0
GRADE = dict(contrast=1.10, sat=1.10, warm=0.035)
VIGNETTE = 0.30
GRAIN = 3.2

# Tiempos clave (segundos del video)
LOGO_IN = 3.00          # reentrada de la percusión de la pista de ulama (219.9 s)
BODY = 4.60             # entrada plena de los tambores (battle 9.421 s)
OFF = 9.421 - BODY      # battle = video + OFF
BEAT = 0.4614


def bv(battle_t):
    return battle_t - OFF


# compases de 4 tiempos en tiempo de video (de la lista de beats detectados)
G4 = [bv(x) for x in (9.421, 11.262, 13.108, 14.957, 16.803, 18.651, 20.492, 22.338, 24.186,
                      26.027, 27.873, 29.719, 31.568, 33.416, 35.26, 37.105)]
# G4: 4.60 6.44 8.29 10.14 11.98 13.83 15.67 17.52 19.37 | 21.21 23.05 24.90 | 26.75 28.60 30.44 32.28
HALF = [bv(x) for x in (31.568, 32.491, 33.416, 34.339, 35.26, 36.182)]
OUTRO = G4[15]          # 32.28

SHOTS = [
    # --- cortinilla: copal
    Shot("S121524", 0.25, 1.60, z0=1.06, z1=1.16, cx=(0.40, 0.34)),
    Shot("S121323", 0.75, LOGO_IN - 1.60, z0=1.08, z1=1.38, cx=(0.50, 0.38), tin="softflash"),
    Shot(None, 0, BODY - LOGO_IN),  # tarjeta blanca con el logotipo
    # --- cuerpo 1: ceremonia → gente → juego  (compases de 4 tiempos)
    Shot("IMG_0979", 0.40, G4[1] - G4[0], z0=1.00, z1=1.08, cx=(0.45, 0.45), tin="burn+zoom"),
    Shot("S120232", 0.30, G4[2] - G4[1], z0=1.12, z1=1.04, cx=(0.42, 0.55), tin="whip_l"),
    Shot("S115429", 0.80, G4[3] - G4[2], z0=1.02, z1=1.10, cx=(0.45, 0.50), tin="zoom"),
    Shot("IMG_0979", 30.6, G4[4] - G4[3], z0=1.10, z1=1.02, cx=(0.50, 0.55), tin="whip_u"),
    Shot("S114012", 0.30, G4[5] - G4[4], speed=0.5, z0=1.04, z1=1.10, cx=(0.50, 0.60), tin="flash"),
    Shot("S121914", 0.00, G4[6] - G4[5], z0=1.14, z1=1.04, cx=(0.50, 0.50), tin="glitch"),
    Shot("S122440", 0.10, G4[7] - G4[6], z0=1.00, z1=1.08, cx=(0.50, 0.50), tin="whip_r"),
    Shot("S121914", 2.95, G4[8] - G4[7], z0=1.06, z1=1.16, cx=(0.62, 0.62), tin="zoom"),
    # --- quiebre: el protagonista de la playera rosa en la limpia
    Shot("S121955", 1.35, G4[9] - G4[8], z0=1.10, z1=1.02, cx=(0.52, 0.45), tin="softflash"),
    Shot("S121955", 4.55, G4[10] - G4[9], z0=1.00, z1=1.10, cx=(0.50, 0.45), tin="cut"),
    Shot("S121931", 1.85, G4[11] - G4[10], z0=1.04, z1=1.12, cx=(0.50, 0.42), tin="whip_l"),
    Shot("S113104", 0.70, G4[12] - G4[11], z0=1.05, z1=1.30, cx=(0.58, 0.40), tin="cut"),
    # --- segunda caída: cortes de 2 tiempos
    Shot("S115657", 2.40, HALF[1] - HALF[0], z0=1.06, z1=1.00, cx=(0.50, 0.55), tin="zoom+flash+shake"),
    Shot("S121914", 5.90, HALF[2] - HALF[1], z0=1.12, z1=1.06, cx=(0.45, 0.62), tin="whip_r"),
    Shot("S120232", 6.30, HALF[3] - HALF[2], z0=1.10, z1=1.04, cx=(0.45, 0.58), tin="glitch"),
    Shot("S113425", 4.20, HALF[4] - HALF[3], z0=1.04, z1=1.10, cx=(0.40, 0.60), tin="whip_l"),
    Shot("S123642", 1.80, TOTAL - HALF[4], z0=1.12, z1=1.02, cx=(0.50, 0.52), tin="zoom+flash"),
]
t = 0.0
for s in SHOTS:
    s.start = t
    t += s.dur
assert abs(t - TOTAL) < 1e-6, t

CAPTIONS = [
    Caption([Line("Celebrando", "SemiBold", 205), Line("nuestras tradiciones", "Bold", 205, box=True)],
            BODY + 0.35, G4[2] + 0.75, x=0.075, y=0.14),
    Caption([Line("Así se vivió el", "SemiBold", 190), Line("ULAMA", "Bold", 400, box=True),
             Line("en la Ciudad de México", "SemiBold", 190)],
            G4[5] + 0.15, G4[7] + 1.25, x=0.075, y=0.12),
    Caption([Line("Raíces", "Bold", 330, box=True), Line("en movimiento", "SemiBold", 230)],
            G4[9] + 0.10, G4[11] + 0.6, x=0.075, y=0.13),
    Caption([Line("En familia", "SemiBold", 215), Line("y en equipo", "Bold", 270, box=True)],
            HALF[4] + 0.10, OUTRO - 0.02, x=0.075, y=0.14),
]

LEAKS = [(BODY, 0), (G4[4], 1), (G4[8], 2), (HALF[0], 3)]
EMBERS = G.Embers(n=85, seed=4, color=(255, 236, 225), rise=(0.04, 0.12), size=(7, 22), area=(0.05, 0.95, 0.45, 1.1))
INTRO_EMBERS = G.Embers(n=40, seed=9, color=(255, 190, 120), rise=(0.06, 0.16), size=(4, 11), area=(0.2, 0.8, 0.5, 1.0))


def pulse(t):
    """Golpe de zoom en cada tiempo de la segunda caída."""
    if HALF[0] <= t < OUTRO:
        k = (t - HALF[0]) / BEAT
        ph = k - math.floor(k)
        return 0.022 * math.exp(-ph * 6)
    if BODY <= t < G4[8]:
        k = (t - BODY) / (2 * BEAT)
        ph = k - math.floor(k)
        return 0.008 * math.exp(-ph * 6)
    return 0.0


def pre(t, frame):
    # el humo del copal se quema hasta blanco puro
    if 2.10 <= t < LOGO_IN:
        a = E.ease_in((t - 2.10) / (LOGO_IN - 2.10 - 0.04), 1.7)
        frame = E.overexpose(frame, min(1.0, a))
    return frame


LOGO_W = int(0.74 * E.W)


def vig(t):
    if t < LOGO_IN:
        return 1 - E.clamp01((t - 2.1) / 0.6)
    if BODY <= t < BODY + 0.6:
        return E.clamp01((t - BODY) / 0.6)
    return 1.0


def overlay(t, f, frame):
    # --- brasas cálidas en el sahumador (primeros segundos)
    if t < 2.2:
        INTRO_EMBERS.draw(f, t, opacity=0.85 * (1 - E.clamp01((t - 1.6) / 0.6)))
    # --- tarjeta del logotipo
    if LOGO_IN <= t < BODY + 0.45:
        if t < BODY:
            f[:] = 255.0
            # el humo del copal sigue flotando, muy tenue, sobre el blanco
            sm = G.smoke_layer(t, seed=3, speed=0.06)[..., None]
            f[:] = f - sm * 0.16 * np.array((40.0, 48.0, 55.0), np.float32)
        u = t - LOGO_IN
        wipe = E.ease_out(u / 0.42, 3)
        sc = 1.0 + 0.035 * E.ease_out(u / 2.0, 2)
        op = 1.0
        if t >= BODY:  # la imagen entra quemada desde blanco; el logotipo crece y se desvanece
            v = (t - BODY) / 0.45
            sc *= 1 + 0.10 * E.ease_in(v, 2)
            op = 1 - E.ease_in(v, 1.5)
        G.draw_logo(f, E.W / 2, E.H * 0.47, LOGO_W, wipe=wipe, scale=sc, opacity=op)
    # --- fugas de luz cálida (copal) en cortes clave
    for tc, seed in LEAKS:
        if tc - 0.05 <= t < tc + 0.7:
            a = math.sin(math.pi * E.clamp01((t - tc + 0.05) / 0.75))
            layer = E.light_leak(t * 3, seed, color=(255, 170, 90), strength=0.42 * a)
            f[:] = 255 - (255 - f) * (1 - layer)
    # --- textos
    for c in CAPTIONS:
        c.draw(f, t)
    # --- cortinilla de cierre
    if t >= OUTRO - 0.02:
        outro(t, f)
    return f


PINK = tuple(float(c) for c in E.PINK)


def outro(t, f):
    u = t - OUTRO
    # 1) barras rosas diagonales barren la foto (medio compás) → pantalla rosa
    p = E.clamp01(u / (2 * BEAT))
    if p < 1:
        m = G.slant_bars_mask(p, n=3, angle=0.42)[..., None]
        f[:] = f * (1 - m) + np.array(PINK, np.float32) * m
    else:
        f[:] = np.array(PINK, np.float32)
    # luz que cruza el rosa
    if u > 1.5:
        q = E.clamp01((u - 1.5) / 1.3)
        if q < 1:
            band = G.light_sweep(E.ease_io(q), width=0.20, strength=0.22)[..., None]
            f[:] = 255 - (255 - f) * (1 - band)
    # brasas de copal (claras) que suben
    if u > 0.6:
        EMBERS.draw(f, t, opacity=0.85 * E.clamp01((u - 0.6) / 0.6))
    # 2) pleca + logotipo
    t_pl = 2 * BEAT  # en el tiempo fuerte
    if u >= t_pl - 0.02:
        v = u - t_pl
        sc = E.back_out(E.clamp01(v / 0.40), 2.2) * (1 + 0.025 * E.ease_out(v / 3.0))
        sc = max(sc, 0.02)
        logo_w = int(0.64 * E.W)
        cy = E.H * 0.455
        G.draw_pleca(f, E.W / 2, cy, logo_w, scale=sc,
                     logo_wipe=E.ease_out((v - 0.12) / 0.38, 3), logo_opacity=1.0 if v > 0.12 else 0.0)
        # 3) lema en blanco, debajo y fuera de la pleca, mismo ancho que el logotipo
        pw, ph = G.pleca_size(logo_w)
        lema_w = logo_w * (1 + 0.025 * E.ease_out(v / 3.0))
        lema_h = G.brand_alpha("lema", int(lema_w)).shape[0]
        top = cy + ph * (1 + 0.025 * E.ease_out(v / 3.0)) / 2 + lema_h * 1.15
        w = E.clamp01((v - 0.45) / 0.40)
        if w > 0:
            G.draw_lema(f, E.W / 2, top, lema_w, color=(255, 255, 255), wipe=E.ease_out(w, 3))
    return f


# ----------------------------------------------------------------------------- audio
PLECA_HIT = OUTRO + 2 * BEAT  # 33.20, golpe de la pleca = tiempo fuerte (battle 38.03)

MUSIC = [
    # flauta + reentrada de percusión de la pista tradicional de ulama (219.9 s → logotipo)
    dict(file="ulama", src=217.034, at=0.0, dur=BODY + 0.15, fade_in=0.5, fade_out=0.15, gain=-1.0),
    # tambores desde su entrada plena; se cortan en el golpe de la pleca con cola de reverberación
    dict(file="battle_drums", src=9.421 - 0.02, at=BODY - 0.02, dur=PLECA_HIT - BODY + 0.14,
         fade_in=0.01, fade_out=0.09, gain=0.0, tail_reverb=3.2, tail_db=-3),
]

SFX_BUS_DB = 0.0
SFX_EVENTS = [
    ("crackle", 0.0, -15),
    ("riser", LOGO_IN, -8, "end"),
    ("swell", LOGO_IN, -6, "end"),
    ("impact", LOGO_IN, -3),
    ("boom", LOGO_IN, -6),
    ("shimmer", LOGO_IN + 0.03, -13),
    ("whoosh_up", BODY, -7, "peak"),
    ("impact", BODY, -7),
    ("riser", HALF[0], -12, "end"),
    ("impact", HALF[0], -8),
    ("whoosh_long", OUTRO + 0.25, -7, "peak"),
    ("swell", PLECA_HIT, -7, "end"),
    ("impact", PLECA_HIT, -1),
    ("boom", PLECA_HIT, -3),
    ("shimmer", PLECA_HIT + 0.05, -9),
    ("crackle", PLECA_HIT + 0.1, -17),
    ("swish", PLECA_HIT + 0.45, -12),
]
for s in SHOTS[3:]:
    for k in s.tin.split("+"):
        if k.startswith("whip"):
            SFX_EVENTS.append(("whoosh", s.start, -9, "peak"))
        elif k == "zoom":
            SFX_EVENTS.append(("whoosh_up", s.start, -12, "peak"))
        elif k == "glitch":
            SFX_EVENTS.append(("glitch", s.start - 0.03, -12))
for c in CAPTIONS:
    SFX_EVENTS.append(("swish", c.t0, -15))
