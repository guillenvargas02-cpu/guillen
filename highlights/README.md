# Highlights SOMOS (4K vertical, 30 s)

Pasos para regenerar el video:

```bash
# requisitos de la música original: apt-get install fluidsynth fluid-soundfont-gm ; pip install mido
python3 scripts/prep.py      # limpieza, color, 30 fps y escalado 4K del material
python3 scripts/score.py     # pista original instrumental (100 BPM), build/audio/score.wav
python3 scripts/audio.py     # efectos sintetizados + música, -14 LUFS
node render/render.mjs --workers 4   # 792 cuadros 2160x3840 con Chromium
python3 scripts/encode.py    # renders/somos-highlights-4k.mp4
# versión sin música (solo efectos, mismo video):
ffmpeg -i build/audio/sfx_only_raw.wav -af "volume=4.3dB,aresample=192000,alimiter=limit=0.84:level=false:attack=1:release=60,aresample=48000" build/audio/sfx_only.wav
ffmpeg -i renders/somos-highlights-4k.mp4 -i build/audio/sfx_only.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -t 29.8 -movflags +faststart renders/somos-highlights-4k-sin-musica.mp4
```

- `edl.json`: cortes sincronizados con la música (intro 0–3.34 s, montaje, cierre en el golpe de 22.709 s).
- `assets/brand/`: logotipo SOMOS vectorial extraído del manual (Rosa Cívico #E4007C).
- Intro: cada letra se enciende con luz propia (chispazo on-off-on, halo y pulso detrás; el relleno
  siempre es rosa plano) en el redoble (0.186, 0.627, 1.091, 1.556, 1.997 s), luz total a blanco en
  2.438 s y zoom a través de la O hacia el footage.
- Textos de contexto (`texts` en edl.json): "Reunión vecinal · Colonia Popotla", "Escuchando a nuestros
  vecinos y vecinas", "Compartiendo nuestras ideas", "Una nueva alternativa". Fira Sans Condensed
  (sustituto libre de Bernino Narrow) y Hind Siliguri (secundaria del manual), licencia OFL en `assets/fonts`.
- Cierre (`close` en edl.json): "Porque juntos SOMOS" (23.0–24.5 s, tras una disolución luminosa a blanco con destello en el golpe de 22.709 s) → "SOMOS Miguel Hidalgo" con la
  proporción del logotipo local del manual (24.526 s) → SOMOS solo con el golpe final (26.343 s) hasta el fin.
  Tras el golpe final, SOMOS sube y aparecen las redes de Eduardo (Instagram, X, TikTok, Facebook;
  íconos en `assets/brand/social`, usuarios en `close.socials`).
  La música sigue bajo las tarjetas, se cierra con un filtro y se disuelve en eco; percusión en SOMOS,
  Miguel Hidalgo, ta-ta (25.738, 26.04) y golpe final.
- Canción reparada: canales realineados (desfase de 10 muestras), graves en mono, EQ y compresión suave.

## Música

Pista original instrumental, compuesta para este video (`scripts/score.py`): libre de derechos, sin voz.
100 BPM, progresión La m – Fa – Do – Sol que resuelve en Do mayor; los cortes de `edl.json` están en la
rejilla de semicorcheas (0.15 s). Cuerdas, piano, metales, coros y timbal: banco FluidR3 GM (licencia MIT)
con FluidSynth; batería y bajo 808 sintetizados. Para volver a la canción anterior: `"music"` distinto de
`"score"` en edl.json (sus tiempos de corte eran otros).
