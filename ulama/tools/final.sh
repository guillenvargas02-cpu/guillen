#!/bin/bash
# Render final 4K de un video + mezcla de audio + empaquetado para redes.
set -e
cd "$(dirname "$0")/.."
w=$1; N=$(echo $w | tr a-z A-Z)
python3 audio.py $w
python3 render.py $w
ffmpeg -v error -y -i renders/ulama_${N}_video.mp4 -i renders/ulama_${N}_audio.wav \
  -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -ar 48000 -ac 2 -movflags +faststart -shortest \
  renders/SOMOS_Ulama_${N}_4K.mp4
echo "FINAL OK renders/SOMOS_Ulama_${N}_4K.mp4"
