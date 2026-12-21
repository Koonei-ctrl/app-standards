#!/bin/bash
# usage: tts_takes.sh <project_dir> [takes=1] [script=02_AUDIO/script.tsv] [only=slug1,slug2]
# script.tsv: <NN_slug>\t[speaker\t]<text with ONE-WORD tags like [ironic] [short pause]>
# Fast path: 1 take per line, ALL lines in parallel, then transcribe + OK/DIFF. It prints a ready command to
# add a new take (next free letter b, c...) only for the DIFF lines, instead of 2 takes of everything.
# Voice from project.json (voice.id / model / language_code / settings). Writes 02_AUDIO/_takes/<slug>_<a|b|c>.mp3.
P="$1"; N=${2:-1}; SCR=${3:-02_AUDIO/script.tsv}; SC="$P/$SCR"; ONLY=",${4:-},"; D=$(dirname "$0"); OUT="$(dirname "$SC")/_takes"; mkdir -p "$OUT"
PY="python3"; python3 -c "" >/dev/null 2>&1 || PY="py -3"   # Windows: python3 is a Store alias, use py -3
PW=$(cygpath -w "$P" 2>/dev/null || echo "$P")                # Windows Python can't open /c/... paths
[ -f ~/.config/elevenlabs/api_key ] || { echo "no ~/.config/elevenlabs/api_key: make the takes with Higgsfield generate_audio_batch instead, then check_voice.py"; exit 1; }
read VID MODEL LANG STAB SIM < <($PY -c "
import json;v=json.load(open(r'$PW/project.json',encoding='utf-8'))['voice'];s=v.get('settings',{})
print(v['id'],v.get('model','eleven_v4'),v.get('language_code','it'),s.get('stability',0.5),s.get('similarity_boost',0.75))")
K=$(tr -d '[:space:]' < ~/.config/elevenlabs/api_key)
L="abcdefghij"; NEW=()
while IFS=$'\t' read -r n a b; do [ -z "$n" ] && continue; txt=${b:-$a}
  [ "$ONLY" != ",," ] && [[ "$ONLY" != *",$n,"* ]] && continue
  made=0; for i in $(seq 0 9); do [ $made -ge "$N" ] && break; x=${L:$i:1}; [ -e "$OUT/${n}_$x.mp3" ] && continue
    $PY -c "import json,sys;print(json.dumps({'text':sys.argv[1],'model_id':'$MODEL','language_code':'$LANG','voice_settings':{'stability':$STAB,'similarity_boost':$SIM}}))" "$txt" \
    | curl -s -X POST "https://api.elevenlabs.io/v1/text-to-speech/$VID?output_format=mp3_44100_128" -H "xi-api-key: $K" -H "Content-Type: application/json" -d @- -o "$OUT/${n}_$x.mp3" &
    NEW+=("$OUT/${n}_$x.mp3"); made=$((made+1))
  done
done < "$SC"
wait; unset K
T=$(mktemp -d)
for f in "${NEW[@]}"; do bash "$D/scribe.sh" "$f" "$T" "$LANG" & done; wait
BAD=()
while IFS=$'\t' read -r n a b; do [ -z "$n" ] && continue; txt=${b:-$a}
  for f in "${NEW[@]}"; do case "$f" in "$OUT/${n}"_?.mp3) bn=$(basename "$f" .mp3)
    r=$($PY "$D/compare_text.py" "$txt" "$(cygpath -w "$T/$bn.json" 2>/dev/null || echo "$T/$bn.json")" "$PW")
    printf "%-28s %5.2fs  %s\n" "$bn" "$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")" "$r"
    [[ "$r" == OK* ]] || BAD+=("$n");; esac
  done
done < "$SC"
rm -rf "$T"
[ ${#BAD[@]} -gt 0 ] && echo "redo only these: bash $0 \"$P\" 1 $SCR $(IFS=,; echo "${BAD[*]}")" || echo "all lines OK"
