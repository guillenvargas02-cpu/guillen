#!/bin/bash
# Render final 4K de un video + mezcla de audio + empaquetado para redes.
set -e
cd "$(dirname "$0")/.."
w=$1; N=$(echo $w | tr a-z A-Z)
python3 audio.py $w
python3 render.py $w
# techo bajo para que el AAC no rebase 0 dBFS
ffmpeg -v error -y -i renders/ulama_${N}_audio.wav -af "volume=-0.8dB,alimiter=limit=0.70:attack=1:release=60:level=false" \
  -c:a aac -b:a 320k -ar 48000 renders/aud_${N}.m4a
ffmpeg -v error -y -i renders/ulama_${N}_video.mp4 -i renders/aud_${N}.m4a \
  -map 0:v -map 1:a -c copy -movflags +faststart -shortest renders/SOMOS_Ulama_${N}_4K.mp4
# versión para redes (4K, ~45 Mb/s)
ffmpeg -v error -y -i renders/SOMOS_Ulama_${N}_4K.mp4 -c:v libx264 -preset slow -crf 17 -maxrate 45M -bufsize 90M \
  -profile:v high -level 5.1 -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
  -c:a copy -movflags +faststart renders/SOMOS_Ulama_${N}_4K_redes.mp4
echo "FINAL OK renders/SOMOS_Ulama_${N}_4K.mp4"
