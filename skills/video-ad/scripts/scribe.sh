#!/bin/bash
# usage: scribe.sh <audio_or_video> <out_dir> [language_code=it]  -> <out_dir>/<name>.json (ElevenLabs Scribe word timings)
K=$(tr -d '[:space:]' < ~/.config/elevenlabs/api_key)
n=$(basename "$1"); n=${n%.*}; t=$(mktemp --suffix=.mp3)
ffmpeg -loglevel error -y -i "$1" -vn -ac 1 -ar 44100 -b:a 128k "$t"
curl -s -X POST https://api.elevenlabs.io/v1/speech-to-text -H "xi-api-key: $K" -F model_id=scribe_v1 \
  -F language_code="${3:-it}" -F timestamps_granularity=word -F "file=@$t" -o "$2/$n.json"
unset K; rm -f "$t"
