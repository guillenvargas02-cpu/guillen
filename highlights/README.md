# Highlights SOMOS (4K vertical, 26.4 s)

Pasos para regenerar el video:

```bash
python3 scripts/prep.py      # limpieza, color, 30 fps y escalado 4K del material
python3 scripts/audio.py     # efectos sintetizados + música, -14 LUFS
node render/render.mjs --workers 4   # 792 cuadros 2160x3840 con Chromium
python3 scripts/encode.py    # renders/somos-highlights-4k.mp4
```

- `edl.json`: cortes sincronizados con la música (intro 0–3.34 s, montaje, cierre en el golpe de 22.709 s).
- `assets/brand/`: logotipo SOMOS vectorial extraído del manual (Rosa Cívico #E4007C).
- Intro: reflectores que encienden cada letra en el redoble (0.186, 0.627, 1.091, 1.556, 1.997 s),
  luz total a blanco en 2.438 s y zoom a través de la O hacia el footage.
- Cierre: corte a blanco en el silencio de la canción (22.58 s) y logo rosa sobre blanco en el golpe (22.709 s).
