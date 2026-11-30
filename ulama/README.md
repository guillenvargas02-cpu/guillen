# SOMOS · Ulama — dos videos verticales 4K (2160×3840, 30 fps, ≤36 s)

- **Video A — "Raíces en movimiento"**: el humo real del copal quema la imagen a blanco y aparece SOMOS en rosa;
  tambores a 130 BPM; textos "Celebrando nuestras tradiciones", "Así se vivió el ULAMA en la Ciudad de México",
  "Raíces en movimiento", "En familia y en equipo"; cierre con barras diagonales rosas, pleca con SOMOS y brasas.
- **Video B — "La tradición también se juega"**: una pleca blanca crece y cubre la pantalla, SOMOS aparece y la
  pleca se contrae dejando ver el video; "Compartiendo nuestra cultura", "La tradición también se juega",
  "De espectadores a jugadores", "Una tradición que sigue viva"; cierre: la toma se encoge en una ventana-pleca,
  onda expansiva, logotipo SOMOS y destellos.

Ninguna toma (ni rango de cuadros) se repite entre los dos videos.

## Cómo reconstruir
1. Poner los clips en `media/mezz/<id>.mp4` (2160×3840) con `tools/transcode.sh <fuente> <id>`.
2. Copiar las pistas a `assets/music/` (`ulama.wav`, `battle_drums.wav`, `musica3.wav`).
3. `tools/final.sh a` y `tools/final.sh b` → `renders/SOMOS_Ulama_A_4K.mp4`, `renders/SOMOS_Ulama_B_4K.mp4`.
   Preview rápido: `PREVIEW=1 python3 render.py a`.

Marca: logotipo y lema vectoriales extraídos del manual de identidad (Rosa Cívico #E4007C, pleca blanca sobre
rosa/video; los cierres llevan solo SOMOS, sin lema); textos en Hind Siliguri (tipografía secundaria del manual).
