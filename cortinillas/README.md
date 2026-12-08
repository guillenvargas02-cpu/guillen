# Cortinillas SOMOS (24, 4K vertical, 3 s)

6 efectos de luz neón × 2 fondos. Las letras (y la pleca) nunca cambian de color ni textura: la luz vive
alrededor o detrás, y el logotipo siempre aparece a color pleno (máscaras o corte, nunca transparencias).

| # | efecto | qué hace |
|---|--------|----------|
| 1 | encendido | cada letra prende con chispazo (on-off-on) y halo que se apaga |
| 2 | trazo-neon | un tubo de luz dibuja el contorno; después aparece el relleno |
| 3 | barrido | barra de luz de izquierda a derecha que va dejando el logotipo |
| 4 | eco-contornos | tres contornos de luz convergen y encienden el logotipo |
| 5 | rendija | línea de luz que crece desde el centro y se abre en vertical |
| 6 | zumbido | parpadeo irregular de tubo de neón que se estabiliza |
| 7 | minimal-linea | una línea fina de luz se traza y el logotipo sube desde detrás |
| 8 | minimal-punto | un punto de luz se abre en línea y se convierte en el logotipo |
| 9 | minimal-escalon | las letras suben una por una desde una máscara; un solo pulso de halo |
| 10 | minimal-respiro | aparece de corte y su halo respira una sola vez |
| 11 | minimal-encuadre | cuatro esquinas finas de luz enmarcan el logotipo y se retiran |
| 12 | minimal-cierre | las letras llegan más espaciadas y se juntan en su lugar exacto |

- Fondo blanco: logotipo rosa (uso oficial). Fondo rosa: logotipo dentro de la pleca blanca (manual pág. 16-18).
- Sonido sintetizado por variante (eléctrico/percusivo, sin brillos), -18 LUFS.

```bash
node render/render.mjs --workers 4 [--variants 7-12]   # cuadros en build/frames/<n>-<fondo>
python3 scripts/sfx.py               # audio (usa funciones de ../highlights/scripts/audio.py)
python3 scripts/encode.py            # renders/*.mp4 + muestrario 1080p (VARIANTS=7-12 REEL=... para una serie)
```
