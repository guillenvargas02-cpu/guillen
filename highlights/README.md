# Highlights SOMOS (4K vertical, 27 s)

Pasos para regenerar el video:

```bash
python3 scripts/prep.py      # limpieza, color, 30 fps y escalado 4K del material
python3 scripts/audio.py     # efectos sintetizados + música, -14 LUFS
node render/render.mjs --workers 4   # 792 cuadros 2160x3840 con Chromium
python3 scripts/encode.py    # renders/somos-highlights-4k.mp4
```

- `edl.json`: cortes sincronizados con la música (intro 0–3.34 s, montaje, cierre en el golpe de 22.709 s).
- `assets/brand/`: logotipo SOMOS vectorial extraído del manual (Rosa Cívico #E4007C).
- Intro: cada letra se enciende con luz propia (chispazo on-off-on, halo y pulso detrás; el relleno
  siempre es rosa plano) en el redoble (0.186, 0.627, 1.091, 1.556, 1.997 s), luz total a blanco en
  2.438 s y zoom a través de la O hacia el footage.
- Cierre: la canción termina en su silencio (22.58 s); logo rosa sobre blanco con percusión propia:
  golpe (22.709), ta-ta (23.315, 23.618) y golpe final con sacudida (23.92), cola hasta 27 s.
- Canción reparada: canales realineados (desfase de 10 muestras), graves en mono, EQ y compresión suave.
