"""VIDEO B — "La tradición también se juega".

Música: "música 3" (≈100 BPM, compás = 2.40 s).  La intro corre sobre el colchón de la pista
hasta su entrada plena (12.16 s) = 4.00 s del video; el cierre salta al golpe final de la
pista (93.75 s) para que la pleca caiga en ese golpe.

Cortinilla de entrada (distinta a la del video A): una pleca blanca crece desde el centro
hasta cubrir la pantalla; aparece SOMOS en rosa; el blanco se contrae a la pleca que contiene
al logotipo y deja ver el video; en la caída la pleca sale hacia la cámara.
Cortinilla de cierre: la última toma se encoge dentro de una ventana con forma de pleca sobre
rosa cívico, se vuelve blanca, aparece el logotipo con una onda expansiva y el lema en blanco,
con destellos que laten con la música.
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

IRIS0, IRIS1 = 1.40, 1.95
LOGO_POP = 2.08
CONTRACT0 = 3.55

SHOTS = [
    # --- cortinilla
    Shot("S113536", 0.20, 0.80, z0=1.10, z1=1.18, cx=(0.42, 0.45)),
    Shot("S121400", 0.55, IRIS1 + 0.05 - 0.80, z0=1.06, z1=1.16, cx=(0.50, 0.42), tin="whip_l"),
    Shot(None, 0, CONTRACT0 - (IRIS1 + 0.05)),
    # --- ceremonia y protagonista
    Shot("IMG_0979", 22.15, DB[1] - CONTRACT0, z0=1.14, z1=1.04, cx=(0.50, 0.48), tin="cut"),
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
    Shot("S122440", 7.40, HB, z0=1.16, z1=1.06, cx=(0.50, 0.58), tin="zoom+flash+shake"),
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

SPARKS = G.Embers(n=70, seed=21, color=(255, 255, 255), rise=(-0.01, 0.03), size=(7, 20), area=(0.04, 0.96, 0.08, 0.95))
PULSES = [x - END_OFF for x in (93.754, 94.062, 94.242, 94.662, 94.967, 95.147, 95.722, 96.166, 96.6, 97.1)]
LOGO_W = int(0.62 * E.W)
OUT_LOGO_W = int(0.68 * E.W)


def pulse(t):
    """Golpe de zoom en tiempos fuertes del cuerpo (compás y contratiempo 3/8)."""
    if DROP <= t < BODY_END:
        k = (t - DROP) % BAR
        p = 0.0
        for acc, amp in ((0.0, 0.022), (0.9, 0.012), (1.8, 0.014)):
            d = k - acc
            if 0 <= d < 0.4:
                p = max(p, amp * math.exp(-d * 9))
        return p
    return 0.0


def pre(t, frame):
    # destello de la caída (sale la pleca hacia la cámara)
    if DROP <= t < DROP + 0.25:
        frame = E.add_white(frame, 0.7 * (1 - E.ease_out((t - DROP) / 0.25, 2)))
    return frame


def vig(t):
    return 1.0


def overlay(t, f, frame):
    W, H = E.W, E.H
    cx, cy = W / 2, H * 0.47
    pw, ph = G.pleca_size(LOGO_W)
    # --- iris de pleca: crece desde el centro hasta cubrir la pantalla
    if IRIS0 <= t < IRIS1 + 0.05:
        q = E.ease_in(E.clamp01((t - IRIS0) / (IRIS1 - IRIS0)), 2.4)
        hh = E.lerp(H * 0.004, H * 1.25, q)
        m = G.rrect_mask(cx, cy, hh * (pw / ph), hh)[..., None]
        f[:] = f * (1 - m) + 255.0 * m
    # --- tarjeta blanca con el logotipo
    if IRIS1 <= t < CONTRACT0:
        f[:] = 255.0
    if IRIS1 <= t < DROP + 0.32:
        u = t - LOGO_POP
        if u >= 0:
            sc = E.back_out(E.clamp01(u / 0.30), 2.0) * 0.18 + 0.82
            sc *= 1 + 0.03 * E.ease_out((t - LOGO_POP) / 1.9)
            op = E.clamp01(u / 0.10)
            if t >= CONTRACT0:
                # el blanco se contrae hasta la pleca y deja ver la toma
                q = E.ease_io(E.clamp01((t - CONTRACT0) / (DROP - CONTRACT0)))
                hh = E.lerp(H * 1.02, ph * sc, q)
                ww = E.lerp(W * 1.02, pw * sc, q)
                m = G.rrect_mask(cx, cy, ww, hh, E.lerp(W * 0.12, ph * sc / 2, q))[..., None]
                ex = 1.0
                if t >= DROP:  # sale hacia la cámara
                    v = E.clamp01((t - DROP) / 0.32)
                    ex = 1 + 1.8 * E.ease_in(v, 2)
                    op *= 1 - E.ease_in(v, 1.3)
                    m = G.rrect_mask(cx, cy, pw * sc * ex, ph * sc * ex)[..., None]
                f[:] = f * (1 - m * op) + 255.0 * m * op
                sc *= ex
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
    cx, cy = W / 2, H * 0.455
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
            sc = 1 + 0.06 * (1 - E.ease_out(E.clamp01((t - HIT) / 0.35), 3))
            sc *= 1 + 0.02 * E.ease_out(E.clamp01((t - HIT) / 3.5))
            for pt in PULSES:
                d = t - pt
                if 0 <= d < 0.3:
                    sc *= 1 + 0.012 * math.exp(-d * 12)
            # resplandor rosa claro que late
            glow = 0.0
            for pt in PULSES:
                d = t - pt
                if 0 <= d < 0.6:
                    glow = max(glow, math.exp(-d * 6))
            m = G.rrect_mask(cx, cy, pw * sc, ph * sc)[..., None]
            f[:] = f * (1 - m * wq) + 255.0 * m * wq
            # onda expansiva con forma de pleca
            v = (t - HIT) / 0.75
            if 0 <= v < 1:
                e = E.ease_out(v, 2)
                ring = G.rrect_ring(cx, cy, pw * (1 + 1.6 * e), ph * (1 + 1.6 * e), E.S(14) * (1 - e) + E.S(3))
                f[:] = f + (255 - f) * ring[..., None] * 0.75 * (1 - v)
            # logotipo
            u = t - HIT
            if u >= 0:
                ls = (0.78 + 0.22 * E.back_out(E.clamp01(u / 0.28), 2.2)) * sc
                G.draw_logo(f, cx, cy, OUT_LOGO_W, scale=ls, opacity=E.clamp01(u / 0.08))
            # lema
            w = E.clamp01((t - HIT - 0.42) / 0.38)
            if w > 0:
                lema_w = OUT_LOGO_W * sc
                lema_h = G.brand_alpha("lema", int(lema_w)).shape[0]
                G.draw_lema(f, cx, cy + ph * sc / 2 + lema_h * 1.15, lema_w, color=(255, 255, 255), wipe=E.ease_out(w, 3))
        else:
            m = G.rrect_mask(cx, cy, ww, hh, r)[..., None]
            f[:] = f * (1 - m * wq) + 255.0 * m * wq
    if t >= HIT:
        SPARKS.draw(f, t, opacity=0.8 * E.clamp01((t - HIT) / 0.4))
    return f


# ----------------------------------------------------------------------------- audio
MUSIC = [
    dict(file="musica3", src=OFF, at=0.0, dur=BODY_END + 0.06, fade_in=0.35, fade_out=0.30, gain=0.0),
    dict(file="musica3", src=93.754 - 0.03, at=HIT - 0.03, dur=TOTAL - HIT + 0.03, fade_in=0.005, fade_out=0.9, gain=0.0),
]
SFX_BUS_DB = 0.0
SFX_EVENTS = [
    ("boom", 0.0, -10),
    ("impact", 0.0, -9),
    ("riser", IRIS1, -8, "end"),
    ("whoosh_up", IRIS1 - 0.08, -6, "peak"),
    ("impact", LOGO_POP, -3),
    ("boom", LOGO_POP, -6),
    ("shimmer", LOGO_POP + 0.02, -11),
    ("whoosh_long", CONTRACT0 + 0.3, -8, "peak"),
    ("riser", DROP, -10, "end"),
    ("impact", DROP, -5),
    ("boom", DROP, -8),
    ("whoosh_up", DROP + 0.08, -9, "peak"),
    ("riser", BODY_END + 0.55, -9, "end"),
    ("swell", HIT, -6, "end"),
    ("whoosh_long", BODY_END + 0.3, -9, "peak"),
    ("impact", HIT, -1),
    ("boom", HIT, -3),
    ("shimmer", HIT + 0.04, -8),
    ("swish", HIT + 0.42, -12),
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
