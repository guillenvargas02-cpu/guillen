#!/bin/bash
# Divide un video en 3 partes < 10 MB (1080x1920, H.264 2 pasadas, AAC 160k).
# Uso: split.sh A 415 803   |   split.sh B 408 804   (cortes en cuadros a 30 fps)
set -e
cd "$(dirname "$0")/../renders"
V=${1:-A}; C1=${2:-415}; C2=${3:-803}
SRC=SOMOS_Ulama_${V}_4K.mp4
parts=("1 0 $C1" "2 $C1 $C2" "3 $C2 1080")
for p in "${parts[@]}"; do
  set -- $p; n=$1; f0=$2; f1=$3
  dur=$(python3 -c "print(($f1-$f0)/30)")
  t0=$(python3 -c "print($f0/30)")
  vk=$(python3 -c "print(int(((9.35e6*8/$dur) - 160e3)/1000*0.97))")
  fi=0.02; fo=0.30; [ $n = 3 ] && fo=0.0
  af="atrim=start=$t0:duration=$dur,asetpts=PTS-STARTPTS"
  [ $n != 1 ] && af="$af,afade=t=in:d=$fi"
  [ $n != 3 ] && af="$af,afade=t=out:st=$(python3 -c "print($dur-$fo)"):d=$fo"
  vf="trim=start_frame=$f0:end_frame=$f1,setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos,format=yuv420p"
  common=(-c:v libx264 -preset slow -b:v ${vk}k -maxrate $((vk*2))k -bufsize $((vk*2))k -profile:v high -level 4.1
          -color_primaries bt709 -color_trc bt709 -colorspace bt709 -g 60)
  ffmpeg -v error -y -i $SRC -filter_complex "[0:v]$vf[v]" -map "[v]" "${common[@]}" -pass 1 -passlogfile partes/p${V}$n -an -f mp4 /dev/null
  ffmpeg -v error -y -i $SRC -filter_complex "[0:v]$vf[v];[0:a]$af[a]" -map "[v]" -map "[a]" "${common[@]}" -pass 2 -passlogfile partes/p${V}$n \
    -c:a aac -b:a 160k -ar 48000 -ac 2 -movflags +faststart partes/SOMOS_Ulama_${V}_parte${n}.mp4
  echo "parte $n: ${dur}s video ${vk}k -> $(stat -c %s partes/SOMOS_Ulama_${V}_parte${n}.mp4) bytes"
done
rm -f partes/p*.log*
