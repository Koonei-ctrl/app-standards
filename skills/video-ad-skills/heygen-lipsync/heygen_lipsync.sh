#!/usr/bin/env bash
# HeyGen lip-sync translation: upload a video, translate it, wait, download the result.
#
# usage: heygen_lipsync.sh <video> [languages] [mode]
#   languages  comma-separated HeyGen names, default "Italian"
#              e.g. "Spanish,Polish,French,German,Dutch,Portuguese (Brazil),Portuguese (Portugal)"
#   mode       precision (default) | speed | audio   (audio = translate audio only, no lip-sync)
# key: HEYGEN_API_KEY=... in .env next to this script, else HEYGEN_KEY_FILE (default ~/.config/heygen/api_key_2)
# env: GLOSSARY_ID (default: the "Fated Cards" glossary;
#      set to "none" to skip), SPEAKERS (number of speakers, optional), OUT_DIR (default: next to the video)
# Output: <OUT_DIR>/<video name>_<TAG>.mp4 per language, HeyGen's embedded subtitle track removed.
set -euo pipefail

SRC=${1:?usage: heygen_lipsync.sh <video> [languages] [mode]}
LANGS=${2:-Italian}
MODE=${3:-precision}
KEY_FILE=${HEYGEN_KEY_FILE:-$HOME/.config/heygen/api_key_2}
ENV_FILE="$(dirname "$(readlink -f "$0")")/.env"     # HEYGEN_API_KEY=... next to this script wins if set
GLOSSARY_ID=${GLOSSARY_ID:-b22b11ff26ed490badfcb9966758b58d}
NAME=$(basename "${SRC%.*}"); NAME=${NAME%_EN}
OUT_DIR=${OUT_DIR:-$(dirname "$SRC")}
mkdir -p "$OUT_DIR"
K=""
[ -f "$ENV_FILE" ] && K=$(sed -n 's/^HEYGEN_API_KEY=//p' "$ENV_FILE" | tr -d '[:space:]"'"'"'')
[ -n "$K" ] || K=$(tr -d '[:space:]' < "$KEY_FILE")
api() { curl -s -H "X-Api-Key: $K" "$@"; }
tag() { case "$1" in
  "Portuguese (Brazil)") echo PT-BR;; "Portuguese (Portugal)") echo PT-PT;; Italian) echo IT;; Spanish) echo ES;;
  French) echo FR;; German) echo DE;; Dutch) echo NL;; Polish) echo PL;; English) echo EN;;
  *) echo "$1" | tr ' ()' '_' | tr -s _ | sed 's/_$//';; esac; }

echo "wallet before: $(api https://api.heygen.com/v3/users/me | jq -r '.data.wallet.remaining_balance // "?"') USD"

# 1. upload (the content type must match the real container: some .mp4 files are QuickTime)
CT=video/mp4; file -b "$SRC" | grep -qi quicktime && CT=video/quicktime
AID=$(api -X POST https://upload.heygen.com/v1/asset -H "Content-Type: $CT" --data-binary @"$SRC" | jq -r '.data.id // empty')
[ -n "$AID" ] || { echo "upload failed" >&2; exit 1; }
echo "uploaded: asset $AID"

# 2. submit
BODY=$(jq -n --arg aid "$AID" --arg langs "$LANGS" --arg mode "$MODE" --arg title "$NAME" \
             --arg g "$GLOSSARY_ID" --arg sp "${SPEAKERS:-}" '
  {video: {type: "asset_id", asset_id: $aid},
   output_languages: ($langs | split(",") | map(gsub("^ +| +$"; ""))),
   title: $title}
  + (if $mode == "audio" then {translate_audio_only: true} else {mode: $mode} end)
  + (if $g != "none" and $g != "" then {brand_glossary_id: $g} else {} end)
  + (if $sp != "" then {speaker_num: ($sp | tonumber)} else {} end)')
IDS=$(api -X POST https://api.heygen.com/v3/video-translations -H "Content-Type: application/json" -d "$BODY" \
      | jq -r '.data.video_translation_ids[]? // empty')
[ -n "$IDS" ] || { echo "submit failed: $BODY" >&2; exit 1; }
echo "submitted ($MODE): $(echo $IDS)"

# 3. wait, 4. download each (subtitle track stripped)
for id in $IDS; do
  while :; do
    t=$(api "https://api.heygen.com/v3/video-translations/$id"); s=$(echo "$t" | jq -r .data.status)
    case $s in completed|failed) break;; esac; sleep 30
  done
  lang=$(echo "$t" | jq -r .data.output_language)
  if [ "$s" = failed ]; then echo "FAILED $lang: $(echo "$t" | jq -r '.data.failure_message // ""')"; continue; fi
  out="$OUT_DIR/${NAME}_$(tag "$lang").mp4"
  curl -sL -o "$out.raw.mp4" "$(echo "$t" | jq -r .data.video_url)"
  ffmpeg -loglevel error -y -i "$out.raw.mp4" -map 0:v -map 0:a -c copy -sn -movflags +faststart "$out" && rm "$out.raw.mp4"
  echo "done $lang -> $out ($(ffprobe -v error -show_entries format=duration -of csv=p=0 "$out") s)"
done

echo "wallet after: $(api https://api.heygen.com/v3/users/me | jq -r '.data.wallet.remaining_balance // "?"') USD"
unset K
