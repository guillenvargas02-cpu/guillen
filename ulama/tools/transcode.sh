#!/bin/bash
# Uso: transcode.sh <archivo fuente> <id>
# Mezzanine 2160x3840 (o nativo si es menor) + proxy 360x640 en una sola decodificación.
set -e
src="$1"; id="$2"; out="$(dirname "$0")/../media"
[ -s "$out/mezz/$id.mp4" ] && exit 0
w=$(ffprobe -v error -select_streams v -show_entries stream=width -of csv=p=0 "$src")
if [ "$w" -ge 3840 ]; then mz="scale=2160:3840:flags=lanczos"; else mz="null"; fi
ffmpeg -v error -y -threads 2 -i "$src" -filter_complex "[0:v]split=2[a][b];[a]${mz},format=yuv420p[m];[b]scale=-2:640,format=yuv420p[p]" \
  -map "[m]" -an -c:v libx264 -preset veryfast -crf 11 -g 15 -bf 0 "$out/mezz/$id.tmp.mp4" \
  -map "[p]" -an -c:v libx264 -preset veryfast -crf 24 -g 15 "$out/proxy/$id.mp4"
mv "$out/mezz/$id.tmp.mp4" "$out/mezz/$id.mp4"
echo "done $id"
