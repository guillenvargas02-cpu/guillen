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
