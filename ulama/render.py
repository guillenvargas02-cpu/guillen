#!/usr/bin/env python3
"""Renderiza un video del Ulama a partir de su guion (spec_a / spec_b).

Uso:
  PREVIEW=1 python3 render.py a            # preview 540x960 rápido
  python3 render.py a                      # 4K final (2160x3840)
  python3 render.py a --from 3 --to 6      # solo un tramo (para revisar)
  python3 render.py a --stills 1.0,3.2     # PNG de esos segundos
"""
from __future__ import annotations

import argparse
import importlib
import math
import sys
import time
from pathlib import Path

import cv2
import numpy as np

import engine as E

OUT = E.ROOT / "renders"


def cut_fx(t, shots, i):
    """Devuelve (dx, dy, zoom_mult, blur_h, blur_v, zblur, white, glitch, shake) por transiciones
    alrededor de los bordes de la toma i."""
    sh = shots[i]
    fx = dict(dx=0.0, dy=0.0, z=1.0, bh=0.0, bv=0.0, zb=0.0, white=0.0, glitch=0.0, over=0.0)
    D = 0.14  # duración de cada mitad del barrido
    # --- entrada de esta toma
    kinds = sh.tin.split("+")
    u = t - sh.start
    for k in kinds:
        if k.startswith("whip"):
            d = {"whip_l": (-1, 0), "whip_r": (1, 0), "whip_u": (0, -1), "whip_d": (0, 1)}[k]
            if u < D:
                q = 1 - E.ease_out(u / D, 2)
                fx["dx"] += -d[0] * q * E.W * 0.55
                fx["dy"] += -d[1] * q * E.H * 0.35
                if d[0]:
                    fx["bh"] = max(fx["bh"], q * E.W * 0.35)
                else:
                    fx["bv"] = max(fx["bv"], q * E.H * 0.25)
        elif k == "zoom":
            if u < 0.32:
                q = 1 - E.ease_out(u / 0.32, 3)
                fx["z"] *= 1 + 0.32 * q
                fx["zb"] = max(fx["zb"], 0.16 * q)
        elif k == "zoomout":
            if u < 0.35:
                q = 1 - E.ease_out(u / 0.35, 3)
                fx["z"] *= 1 - 0.12 * q
                fx["zb"] = max(fx["zb"], 0.10 * q)
        elif k == "flash":
            if u < 0.22:
                fx["white"] = max(fx["white"], 0.85 * (1 - E.ease_out(u / 0.22, 2)))
        elif k == "softflash":
            if u < 0.35:
                fx["white"] = max(fx["white"], 0.45 * (1 - E.ease_out(u / 0.35, 2)))
        elif k == "glitch":
            if u < 0.12:
                fx["glitch"] = 1 - u / 0.12
        elif k == "burn":  # entra quemada en blanco y se asienta
            if u < 0.55:
                fx["over"] = max(fx["over"], 1 - E.ease_out(u / 0.55, 2.2))
        elif k == "shake":
            if u < 0.35:
                a = (1 - u / 0.35) ** 2
                fx["dx"] += math.sin(u * 95) * E.S(26) * a
                fx["dy"] += math.cos(u * 77) * E.S(34) * a
    # --- salida hacia la siguiente toma (mitad de barrido / zoom de salida)
    if i + 1 < len(shots):
        nx = shots[i + 1]
        v = nx.start - t  # tiempo que falta para el corte
        for k in nx.tin.split("+"):
            if k.startswith("whip") and v < D:
                d = {"whip_l": (-1, 0), "whip_r": (1, 0), "whip_u": (0, -1), "whip_d": (0, 1)}[k]
                q = E.ease_in(1 - v / D, 2)
                fx["dx"] += d[0] * q * E.W * 0.55
                fx["dy"] += d[1] * q * E.H * 0.35
                if d[0]:
                    fx["bh"] = max(fx["bh"], q * E.W * 0.35)
                else:
                    fx["bv"] = max(fx["bv"], q * E.H * 0.25)
            elif k == "zoom" and v < 0.12:
                q = E.ease_in(1 - v / 0.12, 2)
                fx["z"] *= 1 + 0.18 * q
                fx["zb"] = max(fx["zb"], 0.12 * q)
            elif k == "flash" and v < 0.05:
                fx["white"] = max(fx["white"], 0.5 * (1 - v / 0.05))
            elif k == "glitch" and v < 0.07:
                fx["glitch"] = max(fx["glitch"], 1 - v / 0.07)
    return fx


def render(spec, t_from=0.0, t_to=None, stills=None, out=None):
    shots = spec.SHOTS
    total = spec.TOTAL
    t_to = total if t_to is None else min(t_to, total)
    n0, n1 = int(round(t_from * E.FPS)), int(round(t_to * E.FPS))
    times = [n / E.FPS for n in range(n0, n1)]
    if stills:
        times = stills
    readers = {}
    enc = None
    if not stills:
        OUT.mkdir(exist_ok=True)
        out = out or OUT / f"{spec.NAME}{'_preview' if E.PREVIEW else ''}_video.mp4"
        enc = E.Encoder(out)
    t_start = time.time()
    white = np.full((E.H, E.W, 3), 255, np.uint8)
    for fi, t in enumerate(times):
        # toma activa
        idx = None
        for i, sh in enumerate(shots):
            if sh.start - 1e-6 <= t < sh.start + sh.dur - 1e-6:
                idx = i
                break
        if idx is None:
            frame = white
        else:
            sh = shots[idx]
            # abrir lectores (y pre-abrir el siguiente)
            for j in (idx, idx + 1):
                if j < len(shots) and j not in readers and shots[j].clip:
                    s = shots[j]
                    t_local0 = max(0.0, t - s.start) if j == idx else 0.0
                    readers[j] = E.Reader(s.clip, s.t_in + s.src_time(t_local0) - 0.0, s.vf)
                    readers[j].base_local = t_local0
            for j in list(readers):
                if j < idx:
                    readers[j].close()
                    del readers[j]
            if not sh.clip:
                frame = white
            else:
                rd = readers[idx]
                tl = t - sh.start
                src = sh.src_time(tl) - sh.src_time(rd.base_local)
                frame = rd.at(max(0.0, src), blend=sh.speed < 0.98 or bool(sh.ramp))
                if frame is None:
                    frame = white
                u = E.clamp01(tl / sh.dur)
                eu = E.ease_io(u) if sh.grade.get("ease", True) else u
                z = E.lerp(sh.z0, sh.z1, eu)
                c0 = sh.cx
                c1 = sh.cx1 or sh.cx
                cx, cy = E.lerp(c0[0], c1[0], eu), E.lerp(c0[1], c1[1], eu)
                fx = cut_fx(t, shots, idx)
                pz = spec.pulse(t) if hasattr(spec, "pulse") else 0.0
                frame = E.transform(frame, z * fx["z"] * (1 + pz), cx, cy, fx["dx"], fx["dy"])
                if fx["bh"] > 1:
                    frame = E.motion_blur(frame, fx["bh"], True)
                if fx["bv"] > 1:
                    frame = E.motion_blur(frame, fx["bv"], False)
                if fx["zb"] > 0.005:
                    frame = E.zoom_blur(frame, fx["zb"], cx=0.5, cy=0.5)
                if fx["glitch"] > 0:
                    frame = E.rgb_split(frame, E.S(40) * fx["glitch"])
                    frame = E.slice_glitch(frame, fx["glitch"], seed=int(t * 1000))
                g = spec.GRADE
                frame = E.grade(frame, **g)
                if fx["over"] > 0:
                    frame = E.overexpose(frame, fx["over"])
                if fx["white"] > 0:
                    frame = E.add_white(frame, fx["white"])
                if hasattr(spec, "pre"):
                    frame = spec.pre(t, frame)
        f = frame.astype(np.float32)
        if idx is not None and shots[idx].clip:
            vs = spec.vig(t) if hasattr(spec, "vig") else 1.0
            if vs > 0.01:
                f *= 1 - (1 - E._vig(spec.VIGNETTE)) * vs
        f = spec.overlay(t, f, frame)
        if spec.GRAIN:
            f += E.grain_layer(fi + n0) * spec.GRAIN
        np.clip(f, 0, 255, out=f)
        img = f.astype(np.uint8)
        if stills:
            p = OUT / f"{spec.NAME}_{t:06.2f}.png"
            OUT.mkdir(exist_ok=True)
            cv2.imwrite(str(p), cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
            print(p)
            # en modo stills cerrar lectores para buscar de nuevo
            for r in readers.values():
                r.close()
            readers.clear()
        else:
            enc.write(img)
        if fi % 30 == 0 and not stills:
            el = time.time() - t_start
            print(f"  {spec.NAME} t={t:5.2f}s  frame {fi}/{len(times)}  {el / (fi + 1):.2f}s/f", flush=True)
    for r in readers.values():
        r.close()
    if enc:
        enc.close()
        print("listo:", out)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("which")
    ap.add_argument("--from", dest="t_from", type=float, default=0.0)
    ap.add_argument("--to", dest="t_to", type=float, default=None)
    ap.add_argument("--stills", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    spec = importlib.import_module(f"spec_{a.which}")
    st = [float(x) for x in a.stills.split(",")] if a.stills else None
    render(spec, a.t_from, a.t_to, st, Path(a.out) if a.out else None)
