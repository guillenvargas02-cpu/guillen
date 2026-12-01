"""VIDEO B — "La tradición también se juega".

Música: "música 3" (≈100 BPM, compás = 2.40 s).  La intro corre sobre el colchón de la pista
hasta su entrada plena (12.16 s) = 4.00 s del video; el cierre salta al golpe final de la
pista (93.75 s) para que la pleca caiga en ese golpe.

Cortinilla de entrada: tres tomas de humo de copal (el soplo en la cara del protagonista, el humo
que lo envuelve, el danzante entre el humo); una ráfaga de humo sube y llena la pantalla de blanco;
SOMOS emerge al disiparse el humo y el humo se abre desde el centro hacia la toma de la caída.
Cortinilla de cierre: la cámara entra (zoom in) en la última toma, una pleca rosa crece desde el
centro hasta llenar la pantalla; la pleca blanca entra en el golpe final y las letras S-O-M-O-S
entran una por una en los golpes de tambor; la última letra remata el cierre.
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

HOOK = [0.0, 0.95, 1.80, 2.55]   # tres tomas de humo
RUSH0, RUSH1 = 1.70, 2.55        # la ráfaga de humo llena la pantalla
LOGO_POP = 2.55                  # SOMOS emerge del humo
OPEN0 = 3.50                     # el humo se abre hacia la caída (DROP)

SHOTS = [
    # --- cortinilla
    Shot("IMG_0989", 27.50, HOOK[1] - HOOK[0], z0=1.22, z1=1.10, cx=(0.47, 0.40)),
    Shot("S122011", 6.30, HOOK[2] - HOOK[1], z0=1.06, z1=1.18, cx=(0.55, 0.40), tin="softflash"),
    Shot("S121323", 3.00, HOOK[3] - HOOK[2], z0=1.08, z1=1.30, cx=(0.52, 0.40), tin="softflash"),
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
    if t < HOOK[3]:
        # velos de humo que cruzan las primeras tomas
        fld = G.smoke_field(t, seed=7, rise=0.35)
        veil = G.smooth(0.55, 0.95, fld)[..., None] * 0.22
        f[:] = f * (1 - veil) + 250.0 * veil
    if RUSH0 <= t < HOOK[3]:
        # ráfaga: el humo sube desde abajo y cubre todo
        p = E.ease_in(E.clamp01((t - RUSH0) / (RUSH1 - RUSH0)), 1.6)
        fld = G.smoke_field(t, seed=2, rise=1.1)
        v = fld * 0.6 + G.ygrad() * 0.55 + p * 1.35 - 0.95
        m = G.smooth(0.0, 0.40, v)[..., None]
        col = G.smoke_color(G.smoke_field(t + 3, seed=5, rise=1.1))
        f[:] = f * (1 - m) + col * m
        f[:] = f + (255 - f) * (max(0.0, (p - 0.70) / 0.30) ** 2)
    if HOOK[3] <= t < DROP:
        f_video = f.copy() if t >= OPEN0 else None
        f[:] = 255.0
        # SOMOS emerge al disiparse el humo y se va con él en la caída
        u = t - LOGO_POP
        sc = 1.10 - 0.10 * E.ease_out(E.clamp01(u / 0.65), 2.5)
        sc *= 1 + 0.03 * E.ease_out(E.clamp01(u / (OPEN0 - LOGO_POP)), 1.2)
        op = 1.0
        if t >= OPEN0:
            v = E.clamp01((t - OPEN0) / 0.30)
            sc *= 1 + 0.22 * E.ease_in(v, 2)
            op = 1 - E.ease_in(v, 1.4)
        G.draw_logo(f, cx, cy, LOGO_W, scale=sc, opacity=op)
        # humo que se disipa sobre el logotipo (queda una bruma muy leve)
        dens = 1 - E.ease_out(E.clamp01(u / 0.70), 2.2)
        dens = max(dens, 0.10)
        fld = G.smoke_field(t, seed=4, rise=0.45)
        m = G.smooth(0.0, 0.45, fld * 0.8 + dens * 1.25 - 0.75)[..., None]
        col = G.smoke_color(G.smoke_field(t + 5, seed=6, rise=0.45))
        f[:] = f * (1 - m) + col * m
        if f_video is not None:
            # el humo se abre desde el centro y descubre la toma
            q = E.ease_in(E.clamp01((t - OPEN0) / (DROP - OPEN0)), 1.5)
            vis = G.smooth(0.0, 0.30, q * 1.7 - G.rgrad() - (1 - fld) * 0.35 + 0.05)[..., None]
            if q >= 0.999:
                vis = np.ones_like(vis)
            f[:] = f * (1 - vis) + f_video * vis
    # --- textos
    for c in CAPTIONS:
        c.draw(f, t)
    # --- cortinilla de cierre
    if t >= BODY_END:
        outro(t, f)
    return f


PINK = np.array(E.PINK, np.float32)


def outro(t, f):
    import cv2
    W, H = E.W, E.H
    cx, cy = W / 2, H * 0.50
    pw, ph = G.pleca_size(OUT_LOGO_W)
    if t < HIT:
        # 1) zoom in: la cámara entra en la última toma, con desenfoque radial
        q = E.ease_in(E.clamp01((t - BODY_END) / (HIT - BODY_END)), 2.2)
        z = 1 + 1.6 * q
        M = np.array([[z, 0, (1 - z) * cx], [0, z, (1 - z) * cy]], np.float32)
        img = cv2.warpAffine(np.clip(f, 0, 255).astype(np.uint8), M, (W, H), flags=cv2.INTER_LINEAR,
                             borderMode=cv2.BORDER_REFLECT)
        if q > 0.05:
            img = E.zoom_blur(img, 0.22 * q)
        f[:] = img.astype(np.float32)
        # 2) una pleca rosa crece desde el centro y llena la pantalla
        g = E.ease_in(E.clamp01((t - (BODY_END + 0.12)) / (HIT - BODY_END - 0.12)), 1.6)
        if g > 0:
            s = 0.06 * (14.0 / 0.06) ** g  # crecimiento exponencial: se siente como entrar en ella
            m = G.rrect_mask(cx, cy, pw * s, ph * s)[..., None]
            f[:] = f * (1 - m) + PINK * m
        return f
    f[:] = PINK
    u = t - HIT
    # 3) la pleca blanca entra hacia la cámara en el golpe final
    sc = 1 + 0.35 * (1 - E.ease_out(E.clamp01(u / 0.20), 3))
    last = LETTER_HITS[-1]
    if t >= last:  # remate: un solo golpe al completar SOMOS
        sc *= 1 + 0.06 * (1 - E.ease_out(E.clamp01((t - last) / 0.30), 3))
    m = G.rrect_mask(cx, cy, pw * sc, ph * sc, soft=1.2, scale=1)[..., None]
    f[:] = f * (1 - m) + 255.0 * m
    v = u / 0.70
    if 0 <= v < 1:
        e = E.ease_out(v, 2)
        ring = G.rrect_ring(cx, cy, pw * (1 + 1.2 * e), ph * (1 + 1.2 * e), E.S(10) * (1 - e) + E.S(3))
        f[:] = f + (255 - f) * ring[..., None] * 0.6 * (1 - v)
    if t >= last:
        v2 = (t - last) / 0.80
        if v2 < 1:
            e = E.ease_out(v2, 2)
            ring = G.rrect_ring(cx, cy, pw * (1 + 1.5 * e), ph * (1 + 1.5 * e), E.S(16) * (1 - e) + E.S(3))
            f[:] = f + (255 - f) * ring[..., None] * 0.75 * (1 - v2)
    # 4) S-O-M-O-S: cada letra entra con su golpe de tambor
    lv, scs = [], []
    for th in LETTER_HITS:
        k = E.clamp01((t - th) / 0.14)
        lv.append(E.clamp01((t - th) / 0.06))
        scs.append((1 + 0.55 * (1 - E.ease_out(k, 3))) * sc)
    if any(x > 0 for x in lv):
        G.draw_letters_each(f, cx, cy, OUT_LOGO_W, lv, scs)
    return f


# ----------------------------------------------------------------------------- audio
MUSIC = [
    dict(file="musica3", src=OFF, at=0.0, dur=BODY_END + 0.06, fade_in=0.35, fade_out=0.30, gain=0.0),
    dict(file="musica3", src=93.754 - 0.03, at=HIT - 0.03, dur=TOTAL - HIT + 0.03, fade_in=0.005, fade_out=0.9, gain=0.0),
]
SFX_BUS_DB = 0.0
SFX_EVENTS = [
    ("impact", 0.0, -7),
    ("boom", 0.0, -10),
    ("crackle", 0.0, -16),
    ("whoosh_soft", HOOK[1], -10, "peak"),
    ("whoosh_soft", HOOK[2], -10, "peak"),
    ("riser", LOGO_POP, -8, "end"),
    ("whoosh_long", RUSH1 - 0.15, -5, "peak"),
    ("impact", LOGO_POP, -2),
    ("boom", LOGO_POP, -5),
    ("whoosh_long", OPEN0 + 0.30, -8, "peak"),
    ("swell", DROP, -7, "end"),
    ("impact", DROP, -5),
    ("boom", DROP, -9),
    ("riser", HIT, -9, "end"),
    ("whoosh_up", HIT - 0.12, -6, "peak"),
    ("impact", HIT, -2),
    ("boom", HIT, -5),
]
SFX_EVENTS += [("impact", th, -13) for th in LETTER_HITS[:-1]]
SFX_EVENTS += [("impact", LETTER_HITS[-1], -1), ("boom", LETTER_HITS[-1], -3)]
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
