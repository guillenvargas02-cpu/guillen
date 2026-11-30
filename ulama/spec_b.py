"""VIDEO B — "La tradición también se juega".

Música: "música 3" (≈100 BPM, compás = 2.40 s).  La intro corre sobre el colchón de la pista
hasta su entrada plena (12.16 s) = 4.00 s del video; el cierre salta al golpe final de la
pista (93.75 s) para que la pleca caiga en ese golpe.

Cortinilla de entrada: tres tomas rápidas (danzante girando con rampa de velocidad, limpia con
humo, ofrenda) y un diafragma de cámara que se cierra en blanco; al cerrarse aparece SOMOS en rosa.
El diafragma se vuelve a abrir y descubre la toma en la entrada plena de la música.
Cortinilla de cierre: la última toma se encoge dentro de una ventana con forma de pleca sobre
rosa cívico; la pleca blanca cae en el golpe final y las letras S-O-M-O-S aparecen una por una
en los golpes de tambor que siguen.  Pantalla quieta, sin pulsos ni brillos.
"""
import math

import numpy as np

import engine as E
import graphics as G
from engine import Caption, Line, Shot

NAME = "ulama_B"
TOTAL = 36.0
GRADE = dict(contrast=1.09, sat=1.16, warm=0.018)
VIGNETTE = 0.26
GRAIN = 2.8

OFF = 8.162            # música3 = video + OFF  (entrada plena 12.162 → 4.00)
BAR = 2.40
DROP = 4.00
DB = [DROP + BAR * k for k in range(12)]   # 4.0 6.4 8.8 11.2 13.6 16.0 18.4 20.8 23.2 25.6 28.0 30.4
HB = 1.20
BODY_END = DB[11] + HB  # 31.6
HIT = 32.20             # golpe final de la pista (93.754)
END_OFF = 93.754 - HIT

CLOSE0, CLOSE1 = 1.62, 2.16   # el diafragma se cierra
LOGO_POP = 2.16
OPEN0 = 3.42                   # el diafragma se abre hacia la caída (DROP)
HOOK = [0.0, 0.82, 1.50, 2.16]

SHOTS = [
    # --- cortinilla
    Shot("S120232", 2.35, HOOK[1] - HOOK[0], z0=1.22, z1=1.08, cx=(0.47, 0.42),
         ramp=[(0.0, 1.9), (0.45, 1.9), (0.75, 0.45), (1.0, 0.45)]),
    Shot("IMG_0989", 28.30, HOOK[2] - HOOK[1], z0=1.06, z1=1.16, cx=(0.56, 0.42), tin="whip_l"),
    Shot("IMG_0979", 9.70, HOOK[3] - HOOK[2], z0=1.04, z1=1.14, cx=(0.42, 0.55), tin="whip_r"),
    Shot(None, 0, OPEN0 - HOOK[3]),
    # --- ceremonia y protagonista
    Shot("IMG_0979", 22.15, DB[1] - OPEN0, z0=1.14, z1=1.04, cx=(0.50, 0.48), tin="cut"),
    Shot("S114428", 0.20, HB, z0=1.08, z1=1.02, cx=(0.55, 0.45), tin="whip_l"),
    Shot("S121649", 0.20, HB, z0=1.02, z1=1.10, cx=(0.45, 0.50), tin="zoom"),
    Shot("S122011", 0.50, BAR, z0=1.10, z1=1.02, cx=(0.52, 0.45), tin="flash"),
    Shot("IMG_0989", 4.30, HB, z0=1.04, z1=1.12, cx=(0.55, 0.42), tin="cut"),
    Shot("IMG_0978", 16.9, HB, z0=1.12, z1=1.04, cx=(0.50, 0.55), tin="whip_r"),
    # --- baile y comunidad
    Shot("S120137", 0.15, HB, z0=1.02, z1=1.10, cx=(0.50, 0.55), tin="zoom"),
    Shot("S113955", 0.15, HB, z0=1.10, z1=1.03, cx=(0.45, 0.50), tin="whip_l"),
    Shot("S113555", 1.20, HB, z0=1.03, z1=1.10, cx=(0.50, 0.55), tin="flash"),
    Shot("S122422", 3.00, HB, z0=1.08, z1=1.02, cx=(0.50, 0.55), tin="cut"),
    # --- el juego
    Shot("S122440", 7.40, HB, z0=1.16, z1=1.06, cx=(0.50, 0.58), tin="zoom+flash"),
    Shot("S122919", 0.00, HB, z0=1.04, z1=1.12, cx=(0.48, 0.58), tin="whip_r"),
    Shot("S122919", 2.25, HB, z0=1.16, z1=1.08, cx=(0.52, 0.60), tin="zoom"),
    Shot("S122817", 0.00, 0.90, z0=1.06, z1=1.10, cx=(0.40, 0.55), tin="glitch"),
    Shot("S122817", 1.30, DB[9] - 22.90, z0=1.04, z1=1.20,
         cx=(0.55, 0.56), cx1=(0.62, 0.56), tin="flash+zoom"),
    # --- el protagonista y la gente
    Shot("S112826", 0.40, HB, z0=1.08, z1=1.16, cx=(0.58, 0.45), tin="whip_l"),
    Shot("S121448", 0.00, HB, z0=1.12, z1=1.04, cx=(0.62, 0.42), tin="cut"),
    Shot("IMG_0968", 0.20, HB, z0=1.02, z1=1.10, cx=(0.50, 0.55), tin="zoom"),
    Shot("S122422", 0.15, HB, z0=1.06, z1=1.12, cx=(0.45, 0.50), tin="whip_r"),
    Shot("IMG_0978", 2.80, None, z0=1.08, z1=1.0, cx=(0.50, 0.55), tin="flash"),
]
# duraciones: la toma del lanzamiento cubre de 22.90 a 25.60; la última llega al final
_t = 0.0
for s in SHOTS:
    s.start = _t
    if s.dur is None:
        s.dur = TOTAL - _t
    _t += s.dur
# Ajuste exacto de la toma del lanzamiento: inicia en el contratiempo 22.90 y termina en 25.60
THROW = [s for s in SHOTS if s.clip == "S122817"][1]
assert abs(THROW.start - 22.90) < 0.02 and abs(THROW.start + THROW.dur - DB[9]) < 0.02, (THROW.start, THROW.dur)
assert abs(_t - TOTAL) < 1e-6, _t

CAPTIONS = [
    Caption([Line("Compartiendo", "Bold", 300, box=True), Line("nuestra cultura", "SemiBold", 230)],
            DB[2] + 0.15, DB[3] + 1.3, align="center", y=0.12, style="punch"),
    Caption([Line("La tradición", "SemiBold", 230), Line("también se juega", "Bold", 250, box=True)],
            DB[6] + 0.12, DB[7] + 1.0, align="center", y=0.12, style="punch"),
    Caption([Line("De espectadores", "SemiBold", 220), Line("a jugadores", "Bold", 330, box=True)],
            22.90 + 0.10, DB[9] + 0.9, align="center", y=0.12, style="punch"),
    Caption([Line("Una tradición", "SemiBold", 220), Line("que sigue viva", "Bold", 270, box=True)],
            DB[10] + 0.10, BODY_END - 0.15, align="center", y=0.12, style="punch"),
]

# golpes de tambor del final de la pista → aparece cada letra
LETTER_HITS = [x - END_OFF for x in (94.243, 94.661, 95.146, 95.651, 96.164)]
LOGO_W = int(0.62 * E.W)
OUT_LOGO_W = int(0.68 * E.W)


def pre(t, frame):
    # destello corto en la caída
    if DROP <= t < DROP + 0.22:
        frame = E.add_white(frame, 0.35 * (1 - E.ease_out((t - DROP) / 0.22, 2)))
    return frame


def vig(t):
    return 1.0


def overlay(t, f, frame):
    W, H = E.W, E.H
    cx, cy = W / 2, H * 0.50
    # --- diafragma de cámara: se cierra en blanco, aparece SOMOS, se abre hacia la caída
    o = None
    if CLOSE0 <= t < LOGO_POP:
        q = E.ease_in(E.clamp01((t - CLOSE0) / (CLOSE1 - CLOSE0)), 1.8)
        o, rot = 1 - q, 0.9 * q
    elif OPEN0 <= t < DROP:
        q = E.ease_out(E.clamp01((t - OPEN0) / (DROP - OPEN0)), 2.2)
        o, rot = q, 0.9 * (1 - q)
    elif LOGO_POP <= t < OPEN0:
        f[:] = 255.0
    if o is not None:
        hole, shade = G.iris(o, rot, cx, cy)
        # láminas blancas con un sombreado gris muy leve (desaparece al cerrarse por completo)
        st = min(1.0, o * 6)
        blades = 255.0 - shade[..., None] * np.array([34.0, 32.0, 36.0], np.float32) * st
        f[:] = f * hole[..., None] + blades * (1 - hole[..., None])
    # --- logotipo: aparece en el instante en que el lente cierra; se va justo antes de abrir
    if LOGO_POP <= t < OPEN0 + 0.12:
        u = t - LOGO_POP
        sc = 1.0 + 0.05 * (1 - E.ease_out(E.clamp01(u / 0.22), 3))   # asienta, sin rebote
        sc *= 1 + 0.025 * E.ease_out(E.clamp01(u / (OPEN0 - LOGO_POP)), 1.5)
        op = E.clamp01(u / 0.05)
        if t >= OPEN0 - 0.10:
            op *= 1 - E.clamp01((t - (OPEN0 - 0.10)) / 0.20)
        G.draw_logo(f, cx, cy, LOGO_W, scale=sc, opacity=op)
    # --- textos
    for c in CAPTIONS:
        c.draw(f, t)
    # --- cortinilla de cierre
    if t >= BODY_END:
        outro(t, f)
    return f


PINK = np.array(E.PINK, np.float32)


def outro(t, f):
    W, H = E.W, E.H
    cx, cy = W / 2, H * 0.50
    pw, ph = G.pleca_size(OUT_LOGO_W)
    q = E.ease_io(E.clamp01((t - BODY_END) / (HIT - BODY_END)))
    # la toma se encoge dentro de la ventana con forma de pleca
    s = E.lerp(1.0, 0.42, q)
    ww = E.lerp(W, pw, q)
    hh = E.lerp(H, ph, q)
    r = E.lerp(0, ph / 2, q)
    if q < 1:
        import cv2
        small = cv2.resize(f, (max(2, int(W * s)), max(2, int(H * s))), interpolation=cv2.INTER_AREA)
        inner = np.empty_like(f)
        inner[:] = PINK
        y0, x0 = int(cy - small.shape[0] / 2), int(cx - small.shape[1] / 2)
        ya, xa = max(0, y0), max(0, x0)
        yb, xb = min(H, y0 + small.shape[0]), min(W, x0 + small.shape[1])
        inner[ya:yb, xa:xb] = small[ya - y0:yb - y0, xa - x0:xb - x0]
        m = G.rrect_mask(cx, cy, ww, hh, r)[..., None]
        f[:] = PINK * (1 - m) + inner * m
    else:
        m = G.rrect_mask(cx, cy, pw, ph)[..., None]
        f[:] = PINK
    # la ventana se vuelve blanca justo antes del golpe → pleca
    wq = E.clamp01((t - (HIT - 0.10)) / 0.10)
    if wq > 0:
        if q >= 1:
            sc = 1 + 0.04 * (1 - E.ease_out(E.clamp01((t - HIT) / 0.30), 3))
            m = G.rrect_mask(cx, cy, pw * sc, ph * sc, soft=1.2, scale=1)[..., None]
            f[:] = f * (1 - m * wq) + 255.0 * m * wq
            # una sola onda con forma de pleca en el golpe
            v = (t - HIT) / 0.75
            if 0 <= v < 1:
                e = E.ease_out(v, 2)
                ring = G.rrect_ring(cx, cy, pw * (1 + 1.2 * e), ph * (1 + 1.2 * e), E.S(10) * (1 - e) + E.S(3))
                f[:] = f + (255 - f) * ring[..., None] * 0.6 * (1 - v)
            # letras S-O-M-O-S, una por golpe de tambor (aparecen en 3 cuadros, sin moverse)
            lv = [E.clamp01((t - th) / 0.08) for th in LETTER_HITS]
            if any(x > 0 for x in lv):
                G.draw_letters(f, cx, cy, OUT_LOGO_W * sc, lv)
        else:
            m = G.rrect_mask(cx, cy, ww, hh, r)[..., None]
            f[:] = f * (1 - m * wq) + 255.0 * m * wq
    return f


# ----------------------------------------------------------------------------- audio
MUSIC = [
    dict(file="musica3", src=OFF, at=0.0, dur=BODY_END + 0.06, fade_in=0.35, fade_out=0.30, gain=0.0),
    dict(file="musica3", src=93.754 - 0.03, at=HIT - 0.03, dur=TOTAL - HIT + 0.03, fade_in=0.005, fade_out=0.9, gain=0.0),
]
SFX_BUS_DB = 0.0
SFX_EVENTS = [
    ("impact", 0.0, -6),
    ("boom", 0.0, -9),
    ("whoosh", HOOK[1], -8, "peak"),
    ("whoosh", HOOK[2], -8, "peak"),
    ("aperture", CLOSE0 + 0.02, -9),
    ("shutter", LOGO_POP - 0.01, -3),
    ("boom", LOGO_POP, -9),
    ("riser", OPEN0, -11, "end"),
    ("aperture", OPEN0, -10),
    ("impact", DROP, -5),
    ("boom", DROP, -9),
    ("whoosh_long", BODY_END + 0.3, -9, "peak"),
    ("riser", HIT, -11, "end"),
    ("impact", HIT, -2),
    ("boom", HIT, -5),
]
for s in SHOTS[4:]:
    for k in s.tin.split("+"):
        if k.startswith("whip"):
            SFX_EVENTS.append(("whoosh", s.start, -9, "peak"))
        elif k == "zoom":
            SFX_EVENTS.append(("whoosh_up", s.start, -12, "peak"))
        elif k == "glitch":
            SFX_EVENTS.append(("glitch", s.start - 0.03, -12))
for c in CAPTIONS:
    SFX_EVENTS.append(("whoosh_soft", c.t0, -17))
