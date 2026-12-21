#!/usr/bin/env bash
# Free shot coverage from one high-res master still. No credits.
#
#   coverage.sh crop MASTER OUT CX CY W [ASPECT]
#       Cut a shot out of MASTER. CX CY = centre of the shot (0-1 of the frame),
#       W = shot width as a fraction of the master (0.33 = a third).
#       ASPECT 16:9 (default) or 9:16. Output is 1920x1080 or 1080x1920.
#       Rule of thumb: W >= 0.33 on a 4K master stays sharp at 1080p.
#
#   coverage.sh push IMAGE OUT SECONDS ZOOM CX CY
#       Slow push-in on a still, ending at ZOOM (1.05 subtle .. 1.3 strong),
#       centred on CX CY (0-1). Output size follows the image's aspect.
#
#   coverage.sh join OUT clip1.mp4 clip2.mp4 ...
#       Hard-cut clips together (same size/fps, as made by push).
set -euo pipefail
FPS=25
dims(){ ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 "$1"; }

cmd=${1:-}; shift || true
case "$cmd" in
crop)
  M=$1 OUT=$2 CX=$3 CY=$4 W=$5 AS=${6:-16:9}
  IFS=, read -r MW MH < <(dims "$M")
  read -r X Y CW CH SW SH < <(awk -v mw="$MW" -v mh="$MH" -v cx="$CX" -v cy="$CY" -v w="$W" -v as="$AS" 'BEGIN{
    if(as=="9:16"){r=9/16; sw=1080; sh=1920} else {r=16/9; sw=1920; sh=1080}
    cw=int(mw*w); ch=int(cw/r); if(ch>mh){ch=mh; cw=int(ch*r)}
    cw-=cw%2; ch-=ch%2
    x=int(mw*cx-cw/2); y=int(mh*cy-ch/2)
    if(x<0)x=0; if(y<0)y=0; if(x+cw>mw)x=mw-cw; if(y+ch>mh)y=mh-ch
    print x,y,cw,ch,sw,sh}')
  [ "$CW" -lt "$SW" ] && echo "warn: crop ${CW}px wide is below output ${SW}px (upscaled, may look soft)" >&2
  ffmpeg -v error -y -i "$M" -vf "crop=$CW:$CH:$X:$Y,scale=$SW:$SH:flags=lanczos" "$OUT"
  echo "$OUT  (crop ${CW}x${CH} at $X,$Y)";;
push)
  I=$1 OUT=$2 SEC=$3 Z=$4 CX=$5 CY=$6
  IFS=, read -r IW IH < <(dims "$I")
  if [ "$IH" -gt "$IW" ]; then S=1080x1920; UP="scale=-1:7680"; else S=1920x1080; UP="scale=7680:-1"; fi
  N=$(awk -v s="$SEC" -v f=$FPS 'BEGIN{print int(s*f+0.5)}')
  ffmpeg -v error -y -loop 1 -i "$I" -vf "$UP,zoompan=z='1+($Z-1)*on/$N':x='max(0,min(iw-iw/zoom,iw*$CX-iw/zoom/2))':y='max(0,min(ih-ih/zoom,ih*$CY-ih/zoom/2))':d=$N:s=$S:fps=$FPS,format=yuv420p" -frames:v "$N" -c:v libx264 -crf 18 "$OUT"
  echo "$OUT  (${SEC}s, zoom to $Z at $CX,$CY)";;
join)
  OUT=$1; shift; L=$(mktemp); for c in "$@"; do echo "file '$(cd "$(dirname "$c")" && pwd -W 2>/dev/null || pwd)/$(basename "$c")'" >> "$L"; done
  ffmpeg -v error -y -f concat -safe 0 -i "$L" -c copy "$OUT"; rm -f "$L"; echo "$OUT";;
*) sed -n '2,18p' "$0"; exit 1;;
esac
