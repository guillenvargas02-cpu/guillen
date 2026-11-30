"""Motor de render de los videos del Ulama (SOMOS).

Todo se compone cuadro por cuadro en numpy/OpenCV a 2160x3840 (vertical 4K) y se
entrega por tubería a ffmpeg. La misma descripción renderiza un preview a 1/4 de
resolución (PREVIEW=1) para revisar rápido.

Piezas:
  Reader     — decodifica un clip "mezzanine" (4K) desde un punto, hacia adelante.
  Shot       — una toma: clip, entrada, duración, velocidad, reencuadre y zoom.
  Caption    — texto en la tipografía secundaria de la marca (Hind Siliguri) sobre barras rosa cívico.
  efectos    — barrido con desenfoque, golpe de zoom, destello, glitch, luz, grano, viñeta.
"""
from __future__ import annotations

import math
import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
MEZZ = ROOT / "media" / "mezz"
FONTS = ROOT / "assets" / "fonts"
BRAND = ROOT / "assets" / "brand"

PREVIEW = os.environ.get("PREVIEW", "0") == "1"
K = 0.25 if PREVIEW else 1.0  # factor de escala
W, H = int(2160 * K), int(3840 * K)
FPS = 30

PINK = np.array([228, 0, 124], np.float32)  # Rosa Cívico #E4007C
WHITE = np.array([255, 255, 255], np.float32)

cv2.setNumThreads(4)


# ----------------------------------------------------------------------------- utilidades

def clamp01(x):
    return max(0.0, min(1.0, x))


def ease_out(x, p=3):
    x = clamp01(x)
    return 1 - (1 - x) ** p


def ease_in(x, p=3):
    x = clamp01(x)
    return x ** p


def ease_io(x):
    x = clamp01(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def back_out(x, s=1.7):
    x = clamp01(x)
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2


def lerp(a, b, t):
    return a + (b - a) * t


def S(v):
    """Escala una medida pensada a 4K (2160 de ancho) a la resolución actual."""
    return v * K


# ----------------------------------------------------------------------------- lectura de video

class Reader:
    """Lee un mezzanine hacia adelante y entrega el cuadro para un tiempo de fuente."""

    def __init__(self, clip: str, t_in: float, vf: str | None = None):
        path = MEZZ / f"{clip}.mp4"
        info = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
             "stream=width,height,r_frame_rate", "-of", "csv=p=0", str(path)],
            capture_output=True, text=True, check=True).stdout.strip().split(",")
        sw, sh = int(info[0]), int(info[1])
        num, den = info[2].split("/")
        self.fps = float(num) / float(den)
        self.t_in = t_in
        if vf is None:
            # Llenar el cuadro vertical (crop centrado si la proporción no es 9:16).
            vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
                  f"crop={W}:{H}")
        cmd = ["ffmpeg", "-v", "error", "-ss", f"{t_in:.4f}", "-i", str(path),
               "-vf", vf + ",format=rgb24", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        self.p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=W * H * 3 * 2)
        self.idx = -1
        self.cur = None
        self.prev = None
        self.size = W * H * 3

    def _read(self):
        buf = self.p.stdout.read(self.size)
        if len(buf) < self.size:
            return False
        self.prev = self.cur
        self.cur = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        self.idx += 1
        return True

    def at(self, t_src: float, blend=True):
        """Cuadro para t_src segundos después de t_in (debe ser no decreciente)."""
        f = t_src * self.fps
        target = int(math.floor(f + 1e-6))
        while self.idx < target + (1 if blend else 0):
            if not self._read():
                break
        if not blend or self.prev is None or self.idx <= target:
            return self.cur
        a = f - target  # fracción entre prev(target) y cur(target+1)
        if a < 0.08:
            return self.prev
        if a > 0.92:
            return self.cur
        return cv2.addWeighted(self.prev, 1 - a, self.cur, a, 0)

    def close(self):
        try:
            self.p.stdout.close()
            self.p.kill()
            self.p.wait()
        except Exception:
            pass


# ----------------------------------------------------------------------------- tomas

@dataclass
class Shot:
    clip: str
    t_in: float          # segundo de entrada en el clip
    dur: float           # duración en el video final
    speed: float = 1.0   # velocidad (puede ser lista de (t_norm, speed) para rampas)
    z0: float = 1.0      # zoom al inicio
    z1: float = 1.06     # zoom al final
    cx: tuple = (0.5, 0.5)  # centro de encuadre (inicio)
    cx1: tuple | None = None  # centro de encuadre (fin)
    tin: str = "cut"     # transición de entrada: cut | whip_l | whip_r | whip_u | zoom | flash | glitch | dip
    vf: str | None = None
    ramp: list | None = None  # [(t_norm, speed), ...] rampa de velocidad
    grade: dict = field(default_factory=dict)
    start: float = 0.0   # se asigna al armar la línea de tiempo

    def src_time(self, t_local: float) -> float:
        if not self.ramp:
            return t_local * self.speed
        # integra la velocidad por tramos lineales
        pts = self.ramp
        total, n = 0.0, 24
        dt = t_local / n if n else 0
        for i in range(n):
            u = (i + 0.5) * dt / self.dur
            total += _interp(pts, u) * dt
        return total


def _interp(pts, u):
    if u <= pts[0][0]:
        return pts[0][1]
    for (a, va), (b, vb) in zip(pts, pts[1:]):
        if u <= b:
            k = (u - a) / (b - a) if b > a else 0
            k = ease_io(k)
            return va + (vb - va) * k
    return pts[-1][1]


def transform(img, zoom, cx, cy, dx=0.0, dy=0.0):
    """Zoom alrededor de (cx,cy) normalizados + desplazamiento en px de salida."""
    if abs(zoom - 1) < 1e-4 and abs(cx - .5) < 1e-4 and abs(cy - .5) < 1e-4 and dx == 0 and dy == 0:
        return img
    # Punto de la fuente (cx,cy) queda en el centro de salida.
    sx, sy = cx * W, cy * H
    # limitar para no mostrar bordes
    half_w, half_h = W / (2 * zoom), H / (2 * zoom)
    sx = min(max(sx, half_w), W - half_w)
    sy = min(max(sy, half_h), H - half_h)
    M = np.array([[zoom, 0, W / 2 - zoom * sx + dx], [0, zoom, H / 2 - zoom * sy + dy]], np.float32)
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


# ----------------------------------------------------------------------------- efectos

def motion_blur(img, length_px, horizontal=True):
    """Desenfoque direccional barato: se calcula a 1/4 y se reescala."""
    if length_px < 2:
        return img
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    L = max(3, int(length_px / 4) | 1)
    kern = np.zeros((L, L), np.float32)
    if horizontal:
        kern[L // 2, :] = 1.0 / L
    else:
        kern[:, L // 2] = 1.0 / L
    b = cv2.filter2D(small, -1, kern, borderType=cv2.BORDER_REFLECT)
    return cv2.resize(b, (W, H), interpolation=cv2.INTER_LINEAR)


def zoom_blur(img, amount, cx=0.5, cy=0.5, n=6):
    """Desenfoque radial: promedio de copias escaladas (a 1/4 de resolución)."""
    if amount < 0.005:
        return img
    sw, sh = W // 4, H // 4
    small = cv2.resize(img, (sw, sh), interpolation=cv2.INTER_AREA).astype(np.float32)
    acc = np.zeros_like(small)
    for i in range(n):
        z = 1 + amount * i / (n - 1)
        M = np.array([[z, 0, (1 - z) * cx * sw], [0, z, (1 - z) * cy * sh]], np.float32)
        acc += cv2.warpAffine(small, M, (sw, sh), borderMode=cv2.BORDER_REFLECT)
    acc /= n
    big = cv2.resize(acc, (W, H), interpolation=cv2.INTER_LINEAR)
    # conservar el detalle del centro: mezcla radial
    return big.clip(0, 255).astype(np.uint8)


def add_white(img, a):
    if a <= 0.001:
        return img
    return cv2.addWeighted(img, 1 - a, np.full_like(img, 255), a, 0)


def mix(a, b, t):
    if t <= 0:
        return a
    if t >= 1:
        return b
    return cv2.addWeighted(a, 1 - t, b, t, 0)


def rgb_split(img, px):
    if px < 1:
        return img
    px = int(px)
    out = img.copy()
    out[:, px:, 0] = img[:, :-px, 0]
    out[:, :-px, 2] = img[:, px:, 2]
    return out


def slice_glitch(img, strength, seed):
    rng = np.random.default_rng(seed)
    out = img.copy()
    n = int(4 + 8 * strength)
    for _ in range(n):
        y0 = rng.integers(0, H - 10)
        h = int(rng.integers(H // 80, H // 12))
        dx = int(rng.normal(0, W * 0.06 * strength))
        out[y0:y0 + h] = np.roll(img[y0:y0 + h], dx, axis=1)
    return out


def overexpose(img, amount):
    """Sobreexposición con 'bloom': lo brillante (humo, cielo) se quema primero y se expande.
    amount 0 = normal, 1 = blanco total."""
    if amount <= 0.001:
        return img
    a = clamp01(amount)
    f = img.astype(np.float32) / 255.0
    small = cv2.resize(f, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
    lum = small.max(axis=2, keepdims=True)
    thr = 0.92 - 0.55 * a
    glow = cv2.GaussianBlur(np.clip((lum - thr) / (1 - thr + 1e-3), 0, 1), (0, 0), max(1.0, 18 * K * 4 * (0.4 + a)))
    glow = cv2.resize(glow, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    gain = 1 + 2.2 * a ** 1.8
    out = f * gain + glow * (1.6 * a)
    out = 1 - (1 - np.clip(out, 0, 1)) * (1 - a ** 2.5)
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)


_vig_cache = {}


def vignette(img, strength=0.28):
    key = (W, H, strength)
    if key not in _vig_cache:
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((x - W / 2) / (W / 2)) ** 2 * 0.9 + ((y - H / 2) / (H / 2)) ** 2)
        v = 1 - strength * np.clip(d - 0.55, 0, 1) ** 1.6 / (0.85 ** 1.6)
        _vig_cache[key] = v[..., None].astype(np.float32)
    return (img.astype(np.float32) * _vig_cache[key]).astype(np.uint8)


_lut_cache = {}


def grade(img, contrast=1.08, sat=1.12, warm=0.03, lift=0.0):
    """Corrección de color: curva S suave, saturación y un toque cálido (LUT + HSV barato)."""
    key = (contrast, warm, lift)
    if key not in _lut_cache:
        x = np.arange(256, dtype=np.float32) / 255
        s = 0.5 + (x - 0.5) * contrast
        s = s + 0.06 * (contrast - 1) * np.sin(2 * np.pi * x) * -1  # S suave
        s = lift + s * (1 - lift)
        luts = []
        for ch, w in zip(range(3), (warm, warm * 0.3, -warm)):
            c = np.clip(s + w * (1 - np.abs(2 * x - 1)), 0, 1)
            luts.append((c * 255).astype(np.uint8))
        _lut_cache[key] = np.stack(luts, axis=1)[:, None, :].reshape(256, 1, 3)
    lut = _lut_cache[key]
    out = cv2.LUT(img, lut)
    if abs(sat - 1) > 0.01:
        gray = cv2.cvtColor(out, cv2.COLOR_RGB2GRAY)[..., None]
        out = cv2.addWeighted(out, sat, np.repeat(gray, 3, axis=2), 1 - sat, 0)
    return out


_grain = None


def grain(img, amount=5.0, seed=0):
    global _grain
    if _grain is None:
        rng = np.random.default_rng(7)
        g = rng.normal(0, 1, (H // 2 + 64, W // 2 + 64)).astype(np.float32)
        _grain = g
    rng = np.random.default_rng(seed)
    oy, ox = rng.integers(0, 64, 2)
    g = _grain[oy:oy + H // 2, ox:ox + W // 2]
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
    return np.clip(img.astype(np.float32) + g[..., None] * amount, 0, 255).astype(np.uint8)


def light_leak(t, seed=0, color=(255, 150, 60), strength=0.35):
    """Fuga de luz procedural (capa para 'screen')."""
    rng = np.random.default_rng(seed)
    sw, sh = W // 8, H // 8
    y, x = np.mgrid[0:sh, 0:sw].astype(np.float32)
    acc = np.zeros((sh, sw), np.float32)
    for i in range(3):
        px = rng.uniform(-0.2, 1.2) + 0.25 * math.sin(t * rng.uniform(0.6, 1.4) + i)
        py = rng.uniform(-0.1, 1.1) + 0.15 * math.cos(t * rng.uniform(0.5, 1.2) + i * 2)
        r = rng.uniform(0.35, 0.7)
        d = ((x / sw - px) ** 2 * 3 + (y / sh - py) ** 2) / r ** 2
        acc += np.exp(-d * 2.2)
    acc = np.clip(acc, 0, 1) * strength
    layer = acc[..., None] * np.array(color, np.float32)[None, None] / 255
    return cv2.resize(layer, (W, H), interpolation=cv2.INTER_LINEAR)


def screen(img, layer01):
    f = img.astype(np.float32) / 255
    return ((1 - (1 - f) * (1 - layer01)) * 255).clip(0, 255).astype(np.uint8)


# ----------------------------------------------------------------------------- logotipo y textos

_brand_cache = {}


def brand_alpha(name: str, width_px: int) -> np.ndarray:
    """Alfa (float32 0..1) del logotipo/lema vectorial extraído del manual, al ancho pedido."""
    key = (name, width_px)
    if key not in _brand_cache:
        im = Image.open(BRAND / f"{name}.png")
        a = np.asarray(im)[..., 3]
        h = int(round(a.shape[0] * width_px / a.shape[1]))
        a = cv2.resize(a, (width_px, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        _brand_cache[key] = a
    return _brand_cache[key]


def paste_color(img_f, alpha, color, x, y, opacity=1.0):
    """Compone un color plano con alfa sobre img_f (float32 0..255) en (x,y) esquina sup-izq."""
    h, w = alpha.shape
    x, y = int(round(x)), int(round(y))
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return img_f
    a = alpha[y0 - y:y1 - y, x0 - x:x1 - x][..., None] * opacity
    roi = img_f[y0:y1, x0:x1]
    roi[:] = roi * (1 - a) + np.asarray(color, np.float32) * a
    return img_f


def pill_alpha(w, h, ss=4):
    """Pleca: rectángulo 100 % redondeado (antialias)."""
    im = Image.new("L", (int(w * ss), int(h * ss)), 0)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], radius=h * ss / 2, fill=255)
    im = im.resize((int(w), int(h)), Image.LANCZOS)
    return np.asarray(im, np.float32) / 255


def pleca_geometry(logo_w):
    """Medidas de la pleca según el manual: margen lateral = ancho de la S,
    margen vertical = 2/3 de la altura de la M."""
    a = brand_alpha("somos-logo", logo_w)
    lh = a.shape[0]
    # Proporciones medidas en la lámina "Positivo & Pleca" del manual:
    # pleca = 1.311 x ancho del logotipo, 2.10 x alto del logotipo.
    pw = logo_w * 1.311
    ph = lh * 2.10
    return pw, ph, a


def font(weight="Bold", size=100):
    return ImageFont.truetype(str(FONTS / f"HindSiliguri-{weight}.ttf"), int(size))


@dataclass
class Line:
    text: str
    weight: str = "SemiBold"
    size: float = 150     # px a 4K
    box: bool = False     # barra rosa detrás (texto blanco sobre rosa, estilo RRSS del manual)
    color: tuple = (255, 255, 255)


def render_line(line: Line):
    """Devuelve (rgba float32, ancho, alto) del renglón; con barra rosa si box."""
    f = font(line.weight, S(line.size))
    asc, desc = f.getmetrics()
    bbox = f.getbbox(line.text)
    tw = bbox[2] - bbox[0]
    pad_x = S(line.size) * (0.34 if line.box else 0.02)
    pad_t = S(line.size) * (0.10 if line.box else 0.0)
    pad_b = S(line.size) * (0.02 if line.box else 0.0)
    cap_top = f.getbbox("H")[1]
    th = (asc - cap_top) + int(S(line.size) * 0.18)
    w = int(tw + 2 * pad_x) + 2
    h = int(th + pad_t + pad_b) + 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if line.box:
        d.rectangle([0, 0, w, h], fill=(228, 0, 124, 255))
    d.text((pad_x - bbox[0], pad_t - cap_top), line.text, font=f, fill=line.color + (255,))
    return np.asarray(im, np.float32) / 255.0


def shadow_of(rgba, blur, opacity=0.55):
    a = rgba[..., 3]
    pad = int(blur * 2)
    big = np.zeros((a.shape[0] + 2 * pad, a.shape[1] + 2 * pad), np.float32)
    big[pad:pad + a.shape[0], pad:pad + a.shape[1]] = a
    return cv2.GaussianBlur(big, (0, 0), blur) * opacity, pad


def composite_rgba(img_f, rgba, x, y, opacity=1.0, clip=None):
    """rgba float 0..1 premultiplicado no; clip=(x0,y0,x1,y1) en coords de pantalla."""
    h, w = rgba.shape[:2]
    x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if clip:
        x0, y0 = max(x0, int(clip[0])), max(y0, int(clip[1]))
        x1, y1 = min(x1, int(clip[2])), min(y1, int(clip[3]))
    if x1 <= x0 or y1 <= y0:
        return
    src = rgba[y0 - y:y1 - y, x0 - x:x1 - x]
    a = src[..., 3:4] * opacity
    roi = img_f[y0:y1, x0:x1]
    roi[:] = roi * (1 - a) + src[..., :3] * 255 * a


def composite_alpha(img_f, alpha, color, x, y, opacity=1.0):
    paste_color(img_f, alpha, color, x, y, opacity)


@dataclass
class Caption:
    """Bloque de texto animado.  Entrada: barra rosa que se despliega + texto que sube
    desde una máscara; salida: se barre hacia un lado."""
    lines: list
    t0: float
    t1: float
    x: float = 0.085      # borde izquierdo (normalizado)
    y: float = 0.62       # borde superior (normalizado)
    align: str = "left"
    gap: float = 0.012    # separación entre renglones (normalizado a H)
    style: str = "rise"   # rise | wipe | punch
    shadow: bool = True
    _cache: list = field(default=None, repr=False)

    def prepare(self):
        if self._cache is None:
            items = []
            maxw = W * (1 - 2 * min(self.x, 0.2)) if self.align != "center" else W * 0.86
            for ln in self.lines:
                rgba = render_line(ln)
                while rgba.shape[1] > maxw and ln.size > 40:
                    ln = Line(ln.text, ln.weight, ln.size * 0.95, ln.box, ln.color)
                    rgba = render_line(ln)
                sh = shadow_of(rgba, S(28), 0.45) if (self.shadow and not ln.box) else None
                items.append((ln, rgba, sh))
            self._cache = items
        return self._cache

    def draw(self, img_f, t):
        if t < self.t0 - 0.01 or t > self.t1 + 0.4:
            return
        items = self.prepare()
        y = self.y * H
        n = len(items)
        for i, (ln, rgba, sh) in enumerate(items):
            h, w = rgba.shape[:2]
            if self.align == "center":
                x = W / 2 - w / 2
            elif self.align == "right":
                x = W * (1 - self.x) - w
            else:
                x = self.x * W
            d_in = 0.07 * i
            u = (t - self.t0 - d_in) / 0.42
            v = (t - self.t1 + 0.06 * (n - 1 - i)) / 0.30  # salida
            if u <= 0:
                y += h + self.gap * H
                continue
            ein = ease_out(u, 4)
            eout = ease_in(v, 3) if v > 0 else 0.0
            if eout >= 1:
                y += h + self.gap * H
                continue
            if ln.box:
                # la barra se despliega de izquierda a derecha, el texto ya va dentro
                reveal = ein
                cx1 = x + w * reveal
                cx0 = x + w * eout
                composite_rgba(img_f, rgba, x, y, 1.0, clip=(cx0, y, cx1, y + h))
            else:
                if self.style == "punch":
                    s = lerp(1.25, 1.0, ease_out(u, 5))
                    op = clamp01(u * 3) * (1 - eout)
                    if abs(s - 1) > 0.003:
                        rs = cv2.resize(rgba, (int(w * s), int(h * s)), interpolation=cv2.INTER_LINEAR)
                    else:
                        rs = rgba
                    hh, ww = rs.shape[:2]
                    xx, yy = x + (w - ww) / 2, y + (h - hh) / 2
                    if sh is not None:
                        a, pad = sh
                        paste_color(img_f, a, (0, 0, 0), x - pad, y - pad + S(10), op)
                    composite_rgba(img_f, rs, xx, yy, op)
                else:
                    # sube desde una máscara a la altura del renglón
                    dy = (1 - ein) * h * 1.05
                    dx_out = -eout * W * 0.12
                    op = 1 - eout
                    if sh is not None:
                        a, pad = sh
                        paste_color(img_f, a, (0, 0, 0), x - pad + dx_out, y - pad + dy + S(10),
                                    clamp01(ein * 1.3) * op)
                    composite_rgba(img_f, rgba, x + dx_out, y + dy, op, clip=(0, y - S(8), W, y + h + S(4)))
            y += h + self.gap * H


# ----------------------------------------------------------------------------- salida

class Encoder:
    def __init__(self, path: Path, crf=15, preset="medium"):
        self.path = path
        args = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
        if PREVIEW:
            args += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"]
        else:
            args += ["-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p",
                     "-x264-params", "aq-mode=3:deblock=-1,-1"]
        args += ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", str(path)]
        self.p = subprocess.Popen(args, stdin=subprocess.PIPE, bufsize=W * H * 3 * 2)

    def write(self, img):
        self.p.stdin.write(np.ascontiguousarray(img, np.uint8).tobytes())

    def close(self):
        self.p.stdin.close()
        self.p.wait()


def _vig(strength=0.28):
    key = ("v", W, H, strength)
    if key not in _vig_cache:
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((x - W / 2) / (W / 2)) ** 2 * 0.9 + ((y - H / 2) / (H / 2)) ** 2)
        v = 1 - strength * np.clip(d - 0.55, 0, 1) ** 1.6 / (0.85 ** 1.6)
        _vig_cache[key] = v[..., None].astype(np.float32)
    return _vig_cache[key]


_grain_tiles = {}


def grain_layer(seed):
    """Grano fino (H,W,1) con desviación ~1; se elige un recorte distinto por cuadro."""
    if "g" not in _grain_tiles:
        rng = np.random.default_rng(11)
        g = rng.normal(0, 1, (H // 2 + 96, W // 2 + 96)).astype(np.float32)
        _grain_tiles["g"] = g
    g = _grain_tiles["g"]
    rng = np.random.default_rng(seed)
    oy, ox = rng.integers(0, 96, 2)
    tile = g[oy:oy + H // 2, ox:ox + W // 2]
    return cv2.resize(tile, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
