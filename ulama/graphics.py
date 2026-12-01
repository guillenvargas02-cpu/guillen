"""Gráficos de marca animados: logotipo, pleca, lema, partículas, barridos.

Reglas del manual que se respetan aquí:
  * El logotipo oficial es rosa cívico (#E4007C) sobre blanco.  Sobre rosa (o sobre video)
    se usa la pleca blanca que lo contiene.  Nunca logotipo blanco sobre rosa.
  * El logotipo no se rota, inclina, deforma ni se cambia de color; solo se escala de
    forma uniforme, se revela con máscaras o cambia de opacidad.
  * El lema "LA FUERZA QUE NOS UNE" va debajo, fuera de la pleca; en negativo (blanco)
    solo sobre fondo rosa, en rosa sobre blanco.  Mismo ancho que el logotipo.
"""
from __future__ import annotations

import math

import cv2
import numpy as np

from engine import (H, PINK, W, K, S, brand_alpha, clamp01, ease_in, ease_io, ease_out,
                    back_out, lerp, paste_color, pill_alpha, pleca_geometry)

WHITE = (255, 255, 255)
PINK_T = tuple(float(c) for c in PINK)

_cache = {}


def slant_wipe(alpha, p, soft=0.06, slant=0.22, reverse=False):
    """Máscara de barrido con el ángulo de la itálica del logotipo (solo la máscara se inclina)."""
    h, w = alpha.shape
    key = ("grid", h, w)
    if key not in _cache:
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        _cache[key] = (x / w, (h - y) / h)
    xn, yn = _cache[key]
    span = 1 + slant + soft
    edge = p * span - soft
    pos = xn + yn * slant * h / w * 5
    if reverse:
        pos = (1 + slant * h / w * 5) - pos
    m = np.clip((edge - pos) / soft + 1, 0, 1)
    return alpha * m


def scaled(alpha, s):
    if abs(s - 1) < 1e-3:
        return alpha
    h, w = alpha.shape
    return cv2.resize(alpha, (max(1, int(w * s)), max(1, int(h * s))), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)


def draw_logo(img_f, cx, cy, width, wipe=1.0, scale=1.0, opacity=1.0, color=PINK_T, slant_rev=False):
    a = brand_alpha("somos-logo", int(width))
    if wipe < 1:
        a = slant_wipe(a, wipe, reverse=slant_rev)
    a = scaled(a, scale)
    h, w = a.shape
    paste_color(img_f, a, color, cx - w / 2, cy - h / 2, opacity)
    return h * 1.0


def draw_lema(img_f, cx, top, width, color=WHITE, wipe=1.0, opacity=1.0, rise=0.0):
    a = brand_alpha("lema", int(width))
    h, w = a.shape
    if wipe < 1:
        # el texto sube desde detrás de su línea base (se recorta abajo)
        shift = int(round((1 - clamp01(wipe)) * h * 1.15))
        out = np.zeros_like(a)
        if shift < h:
            out[shift:] = a[: h - shift]
        a = out
    paste_color(img_f, a, color, cx - w / 2, top + rise, opacity)
    return h


def draw_pleca(img_f, cx, cy, logo_w, scale=1.0, logo_wipe=1.0, opacity=1.0, logo_opacity=1.0,
               fill=WHITE):
    pw, ph, _ = pleca_geometry(int(logo_w))
    key = ("pill", int(pw * scale), int(ph * scale))
    if key not in _cache:
        _cache[key] = pill_alpha(max(2, int(pw * scale)), max(2, int(ph * scale)))
    pa = _cache[key]
    paste_color(img_f, pa, fill, cx - pa.shape[1] / 2, cy - pa.shape[0] / 2, opacity)
    if logo_opacity > 0:
        draw_logo(img_f, cx, cy, logo_w * scale, wipe=logo_wipe, opacity=opacity * logo_opacity)
    return pw * scale, ph * scale


def pleca_size(logo_w):
    pw, ph, a = pleca_geometry(int(logo_w))
    return pw, ph


# ----------------------------------------------------------------------------- partículas

_sprite = {}


def sprite(r):
    r = max(1, int(r))
    if r not in _sprite:
        s = r * 4 + 1
        y, x = np.mgrid[0:s, 0:s].astype(np.float32) - s // 2
        d = np.sqrt(x * x + y * y) / r
        _sprite[r] = np.exp(-d * d * 1.6).astype(np.float32)
    return _sprite[r]


class Embers:
    """Chispas/brasas de copal que suben (o destellos), deterministas por semilla."""

    def __init__(self, n=90, seed=1, color=(255, 214, 160), rise=(0.05, 0.16), size=(4, 14),
                 area=(0, 1, 0.3, 1.1)):
        rng = np.random.default_rng(seed)
        self.x = rng.uniform(area[0], area[1], n)
        self.y = rng.uniform(area[2], area[3], n)
        self.v = rng.uniform(rise[0], rise[1], n)
        self.sz = rng.uniform(size[0], size[1], n)
        self.ph = rng.uniform(0, 2 * np.pi, n)
        self.sw = rng.uniform(0.005, 0.02, n)
        self.life = rng.uniform(1.2, 3.0, n)
        self.t0 = rng.uniform(-3, 0, n)
        self.color = np.array(color, np.float32)

    def draw(self, img_f, t, opacity=1.0):
        if opacity <= 0.01:
            return
        for i in range(len(self.x)):
            age = (t - self.t0[i]) % self.life[i]
            k = age / self.life[i]
            a = math.sin(math.pi * k) ** 1.5 * opacity
            if a < 0.02:
                continue
            px = (self.x[i] + self.sw[i] * math.sin(t * 2 + self.ph[i])) * W
            py = (self.y[i] - self.v[i] * age) * H
            spr = sprite(S(self.sz[i]))
            h, w = spr.shape
            x0, y0 = int(px - w / 2), int(py - h / 2)
            if x0 < 0 or y0 < 0 or x0 + w > W or y0 + h > H:
                continue
            roi = img_f[y0:y0 + h, x0:x0 + w]
            roi += spr[..., None] * self.color * a  # aditivo


def additive_clip(img_f):
    np.clip(img_f, 0, 255, out=img_f)
    return img_f


# ----------------------------------------------------------------------------- barridos de marca

def slant_bars_mask(p, n=3, angle=0.30, direction=1, width_frac=0.55):
    """Máscara (H,W) de barras diagonales rosas que cruzan la pantalla.
    p: 0..1 progreso; las barras entran escalonadas y terminan cubriendo todo."""
    sw, sh = W // 4, H // 4
    y, x = np.mgrid[0:sh, 0:sw].astype(np.float32)
    xn = x / sw + (y / sh - 0.5) * angle * sh / sw  # coordenada a lo largo de la diagonal
    if direction < 0:
        xn = 1 + angle * sh / sw * 0.5 - xn
    m = np.zeros((sh, sw), np.float32)
    span = 1.0 + angle * sh / sw
    for i in range(n):
        q = ease_io(clamp01((p - i * 0.12) / (1 - (n - 1) * 0.12)))
        edge = lerp(-0.6, span + 0.1, q)
        m = np.maximum(m, np.clip((edge - xn) * 60, 0, 1))
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)


def ring_mask(cx, cy, r_px, soft_px):
    sw, sh = W // 4, H // 4
    y, x = np.mgrid[0:sh, 0:sw].astype(np.float32)
    d = np.sqrt((x - cx * sw) ** 2 + (y - cy * sh) ** 2) * 4
    m = np.clip((r_px - d) / max(soft_px, 1), 0, 1)
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)


def pill_mask_full(cx, cy, pw, ph, blur=0.0):
    """Máscara (H,W) con una pleca de pw x ph centrada en (cx,cy) px."""
    m = np.zeros((H, W), np.float32)
    pw, ph = max(2, int(pw)), max(2, int(ph))
    key = ("pillm", pw, ph)
    if key not in _cache:
        _cache.clear() if len(_cache) > 400 else None
        _cache[key] = pill_alpha(pw, ph, ss=2)
    pa = _cache[key]
    x0, y0 = int(cx - pw / 2), int(cy - ph / 2)
    xa0, ya0 = max(0, x0), max(0, y0)
    xa1, ya1 = min(W, x0 + pw), min(H, y0 + ph)
    if xa1 > xa0 and ya1 > ya0:
        m[ya0:ya1, xa0:xa1] = pa[ya0 - y0:ya1 - y0, xa0 - x0:xa1 - x0]
    return m


def light_sweep(p, width=0.18, angle=0.35, strength=0.35):
    """Banda de luz diagonal que cruza (capa 0..1 para 'screen')."""
    sw, sh = W // 8, H // 8
    y, x = np.mgrid[0:sh, 0:sw].astype(np.float32)
    xn = x / sw + (y / sh) * angle * sh / sw
    c = lerp(-0.4, 1 + angle * sh / sw + 0.4, p)
    band = np.exp(-((xn - c) / width) ** 2) * strength
    return cv2.resize(band, (W, H), interpolation=cv2.INTER_LINEAR)


def rrect_mask(cx, cy, w, h, r=None, soft=2.0, scale=4):
    """Máscara (H,W) de un rectángulo redondeado (pleca si r = h/2), calculada a 1/scale."""
    sw, sh = W // scale, H // scale
    key = ("grid_rr", sw, sh)
    if key not in _cache:
        y, x = np.mgrid[0:sh, 0:sw].astype(np.float32)
        _cache[key] = (x * scale + scale / 2, y * scale + scale / 2)
    X, Y = _cache[key]
    hw, hh = max(w, 1) / 2, max(h, 1) / 2
    r = min(hw, hh) if r is None else min(r, hw, hh)
    qx = np.abs(X - cx) - (hw - r)
    qy = np.abs(Y - cy) - (hh - r)
    d = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - r
    m = np.clip(0.5 - d / (soft * scale), 0, 1)
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)


def rrect_ring(cx, cy, w, h, thick):
    """Contorno de pleca (anillo) de grosor thick px."""
    outer = rrect_mask(cx, cy, w, h)
    inner = rrect_mask(cx, cy, max(1, w - 2 * thick), max(1, h - 2 * thick))
    return np.clip(outer - inner, 0, 1)


_smoke = {}


def smoke_layer(t, seed=0, speed=0.05):
    """Humo procedural suave (H,W) 0..1 que sube lentamente."""
    if seed not in _smoke:
        r = np.random.default_rng(seed)
        sw, sh = W // 8, H // 8
        acc = np.zeros((sh * 2, sw), np.float32)
        for oct_, amp in ((48, 1.0), (24, 0.5), (12, 0.25)):
            n = r.normal(0, 1, (sh * 2 // oct_ + 2, sw // oct_ + 2)).astype(np.float32)
            n = cv2.resize(n, (sw + 2 * oct_, sh * 2 + 2 * oct_), interpolation=cv2.INTER_CUBIC)[oct_:oct_ + sh * 2, oct_:oct_ + sw]
            acc += n * amp
        acc = (acc - acc.mean()) / (acc.std() + 1e-6)
        _smoke[seed] = acc
    tex = _smoke[seed]
    sh = tex.shape[0] // 2
    off = int((t * speed * sh * 2) % sh)
    win = tex[sh - off:2 * sh - off] if off > 0 else tex[sh:2 * sh]
    m = np.clip((win - 0.2) / 1.6, 0, 1) ** 1.5
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_CUBIC)


# ----------------------------------------------------------------------------- letras del logotipo
# El logotipo oficial se separa en sus cinco letras (S O M O S) solo para animar cuándo aparece
# cada una; la forma y el color de las letras no cambian.

def _letter_labels():
    if "labels" not in _cache:
        from PIL import Image
        from engine import BRAND
        a = np.asarray(Image.open(BRAND / "somos-logo.png"))[..., 3]
        n, lab, st, cen = cv2.connectedComponentsWithStats((a > 80).astype(np.uint8), 8)
        order = np.argsort(cen[1:, 0]) + 1  # de izquierda a derecha
        idx = np.zeros_like(lab, np.uint8)
        for k, comp in enumerate(order):
            m = cv2.dilate((lab == comp).astype(np.uint8), np.ones((25, 25), np.uint8))
            idx[(m > 0) & (idx == 0)] = k + 1
        # contraforma (hueco) de cada O, a partir de la letra rellenada
        holes = np.zeros(a.shape, np.float32)
        for k in (2, 4):
            letter = (idx == k) & (a > 127)
            ys, xs = np.where(letter)
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            sub = (~letter[y0:y1, x0:x1]).astype(np.uint8)
            ff = np.pad(sub, 1, constant_values=1).copy()
            mask = np.zeros((ff.shape[0] + 2, ff.shape[1] + 2), np.uint8)
            cv2.floodFill(ff, mask, (0, 0), 2)
            hole = (ff[1:-1, 1:-1] == 1)
            hz = np.zeros(a.shape, bool)
            hz[y0:y1, x0:x1] = hole
            hz = cv2.dilate(hz.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
            holes[hz & (idx != 0)] = k
            holes[hz] = np.where(holes[hz] == 0, k, holes[hz])
        _cache["labels"] = (idx, holes, a.shape)
    return _cache["labels"]


def letter_alphas(width):
    """Lista de 5 alfas (una por letra) al ancho pedido, mismas dimensiones que el logotipo."""
    key = ("letters", int(width))
    if key not in _cache:
        idx, holes, shp = _letter_labels()
        a = brand_alpha("somos-logo", int(width))
        h, w = a.shape
        small = cv2.resize(idx, (w, h), interpolation=cv2.INTER_NEAREST)
        _cache[key] = [a * (small == k + 1) for k in range(5)]
    return _cache[key]


def counter_alpha(width, which=2):
    """Alfa del hueco interior de la O (which=2 primera O, 4 segunda) al ancho pedido."""
    key = ("counter", int(width), which)
    if key not in _cache:
        idx, holes, shp = _letter_labels()
        a = brand_alpha("somos-logo", int(width))
        h, w = a.shape
        hm = cv2.resize((holes == which).astype(np.float32), (w, h), interpolation=cv2.INTER_AREA)
        _cache[key] = np.clip(hm * (1 - a) * 1.0, 0, 1) * (hm > 0.01)
    return _cache[key]


def draw_letters(img_f, cx, cy, width, levels, scale=1.0, glow=0.0):
    """Dibuja el logotipo letra por letra con opacidad levels[i] (0..1).
    glow: halo rosa muy suave detrás de las letras encendidas (efecto neón)."""
    L = letter_alphas(int(width * scale))
    h, w = L[0].shape
    x, y = cx - w / 2, cy - h / 2
    if glow > 0:
        acc = None
        for a, lv in zip(L, levels):
            if lv > 0.01:
                acc = a * lv if acc is None else acc + a * lv
        if acc is not None:
            pad = int(h * 0.9)
            big = np.zeros((h + 2 * pad, w + 2 * pad), np.float32)
            big[pad:pad + h, pad:pad + w] = acc
            sm = cv2.resize(big, (big.shape[1] // 4, big.shape[0] // 4), interpolation=cv2.INTER_AREA)
            g1 = cv2.GaussianBlur(sm, (0, 0), h / 4 * 0.10)
            g2 = cv2.GaussianBlur(sm, (0, 0), h / 4 * 0.38)
            g = cv2.resize(g1 * 0.55 + g2 * 0.45, (big.shape[1], big.shape[0]), interpolation=cv2.INTER_LINEAR)
            paste_color(img_f, np.clip(g * glow, 0, 1), PINK_T, x - pad, y - pad)
    for a, lv in zip(L, levels):
        if lv > 0.01:
            paste_color(img_f, a, PINK_T, x, y, lv)


# ----------------------------------------------------------------------------- diafragma de lente

def iris(openness, rot, cx=None, cy=None, n=7, curl=0.55, scale=2):
    """Diafragma de cámara: devuelve (abertura 0..1, sombreado de láminas 0..1) a resolución W,H.
    openness: radio de la abertura como fracción de la media diagonal (1 = abierto, 0 = cerrado).
    rot: giro de las láminas en radianes."""
    cx = W / 2 if cx is None else cx
    cy = H / 2 if cy is None else cy
    sw, sh = W // scale, H // scale
    key = ("irisgrid", sw, sh, int(cx), int(cy))
    if key not in _cache:
        y, x = np.mgrid[0:sh, 0:sw].astype(np.float32)
        px, py = x * scale + scale / 2 - cx, y * scale + scale / 2 - cy
        _cache[key] = (px, py, np.sqrt(px * px + py * py), np.arctan2(py, px))
    px, py, rr, ang = _cache[key]
    R = max(openness, 0.0) * math.hypot(W, H) / 2 * 1.02
    apo = R * math.cos(math.pi / n)
    d = np.full(px.shape, -1e9, np.float32)
    for k in range(n):
        a = rot + 2 * math.pi * k / n
        d = np.maximum(d, px * math.cos(a) + py * math.sin(a) - apo)
    soft = 1.4 * scale
    hole = np.clip(0.5 - d / soft, 0, 1)
    # láminas: sectores en espiral alrededor de la abertura
    sp = (ang - rot + curl * np.log(np.maximum(rr, 1) / max(R, 1.0))) * n / (2 * math.pi)
    fr = sp - np.floor(sp)
    blade = 0.5 + 0.5 * np.cos(2 * math.pi * fr)           # degradado dentro de cada lámina
    edge = np.clip(1 - np.minimum(fr, 1 - fr) * n * 18, 0, 1)  # línea fina entre láminas
    shadow = np.exp(-np.maximum(d, 0) / (40 * K + 1))       # sombra junto al borde de la abertura
    shade = np.clip(blade * 0.55 + edge * 0.9 + shadow * 0.6, 0, 1.6) * (1 - hole)
    hole = cv2.resize(hole, (W, H), interpolation=cv2.INTER_LINEAR)
    shade = cv2.resize(shade, (W, H), interpolation=cv2.INTER_LINEAR)
    return hole, shade


# ----------------------------------------------------------------------------- ráfaga de humo

def _smoke_tex(seed):
    key = ("smoketex", seed, W, H)
    if key not in _cache:
        r = np.random.default_rng(seed)
        sw, sh = W // 6, H // 6 * 3  # textura tres pantallas de alto para desplazarla hacia arriba
        acc = np.zeros((sh, sw), np.float32)
        for cell, amp in ((90, 1.0), (45, 0.55), (22, 0.3), (11, 0.15)):
            c = max(2, int(cell * sw / 360))
            n = r.normal(0, 1, (sh // c + 3, sw // c + 3)).astype(np.float32)
            n = cv2.resize(n, ((sw // c + 3) * c, (sh // c + 3) * c), interpolation=cv2.INTER_CUBIC)[c:c + sh, c:c + sw]
            acc += n * amp
        acc = (acc - acc.mean()) / (acc.std() + 1e-6)
        _cache[key] = 0.5 + 0.5 * np.tanh(acc * 0.9)
    return _cache[key]


def smoke_field(t, seed=0, rise=0.55, swirl=0.04):
    """Campo de humo 0..1 (H,W) que sube; rise en pantallas por segundo."""
    tex = _smoke_tex(seed)
    sh = tex.shape[0] // 3
    sw = tex.shape[1]
    off = (t * rise * sh) % (2 * sh)
    y0 = int(2 * sh - off)
    win = tex[y0:y0 + sh]
    if win.shape[0] < sh:
        win = np.vstack([win, tex[:sh - win.shape[0]]])
    dx = int(math.sin(t * 1.7) * swirl * sw)
    win = np.roll(win, dx, axis=1)
    return cv2.resize(win, (W, H), interpolation=cv2.INTER_CUBIC)


_ygrad = {}


def ygrad():
    if (W, H) not in _ygrad:
        _ygrad[(W, H)] = np.repeat(np.linspace(0, 1, H, dtype=np.float32)[:, None], W, axis=1)
    return _ygrad[(W, H)]


def rgrad(cx=0.5, cy=0.5):
    key = ("rg", W, H, cx, cy)
    if key not in _cache:
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((x - cx * W) / W) ** 2 + ((y - cy * H) / W) ** 2)
        _cache[key] = d / d.max()
    return _cache[key]


def smooth(edge0, edge1, x):
    k = np.clip((x - edge0) / (edge1 - edge0), 0, 1)
    return k * k * (3 - 2 * k)


def smoke_color(field):
    """Humo blanco con volumen: sombras grises suaves donde el campo es más denso."""
    shade = 255.0 - (1 - field) * 34.0
    return np.stack([shade - 2, shade, shade + 1], axis=-1)


def draw_letters_each(img_f, cx, cy, width, levels, scales):
    """Como draw_letters, pero cada letra con su propia escala alrededor de su centro."""
    base = letter_alphas(int(width))
    h0, w0 = base[0].shape
    key = ("lcent", int(width))
    if key not in _cache:
        cents = []
        for a in base:
            ys, xs = np.nonzero(a > 0.5)
            cents.append((xs.mean(), ys.mean()))
        _cache[key] = cents
    cents = _cache[key]
    ox, oy = cx - w0 / 2, cy - h0 / 2
    for i, (lv, s) in enumerate(zip(levels, scales)):
        if lv <= 0.01:
            continue
        ws = max(8, int(round(width * s / 4)) * 4)  # cuantizado para reutilizar la caché
        a = letter_alphas(ws)[i]
        k = ws / width
        px = ox + cents[i][0] - cents[i][0] * k
        py = oy + cents[i][1] - cents[i][1] * k
        paste_color(img_f, a, PINK_T, px, py, lv)
