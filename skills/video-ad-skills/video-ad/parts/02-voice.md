# video-ad part: Step 3: voice (before any video)

Part of the video-ad skill. Scripts are in `~/.claude/skills/video-ad/scripts/`.

## 3. Voice (before any video)
- Write `02_AUDIO/script.tsv`: `NN_slug<TAB>text`.
- **Tags:** ONE-word only (`[ironic]`, `[bored]`, `[quietly]`, `[short pause]`). Multi-word tags such as "[honest, a bit amused]" get READ ALOUD.
- **Brand names, Italian:** encode the IPA as Italian spelling, never as a <phoneme> tag (tested 14 Dec 2026, eleven_v4 reads the tag as 'radikeo', multilingual_v2 drops the word). A grave accent marks the open vowel and the stress: /ra.diˈtʃɛ.o/ -> `Radicèo`; keep the real spelling in script.tsv and the respelling in `glossary.tts_spelling` / script_tts.tsv. Check the word unbiased (Whisper in two languages on the word slice), not with a prompt that names the brand.
- **Italian stress:** write the accent where the model guesses wrong ("impazzéndo", closed é). Write "sì", not "si", when it means yes.
- **Fast path: ONE take per line, all lines in one call**, then redo only the lines that fail. On the Pixar ad 14 of 15 first takes were correct, so 2 takes of everything doubled the work for one line.
  - **ALWAYS the ElevenLabs connector** (user rule, 2026-11-28): `creative_list_voices` to find the voice ID (the project's house voice if on the account; otherwise pick and say which), `creative_create_flow` first, then `creative_generate_speech` per line with that flow_id. New character voice: `creative_design_voice` with a description + a line from the script, then `creative_save_designed_voice`. Never repeat a generation call to retry (each one charges); save takes to `02_AUDIO/_takes/NN_t1.mp3`.
  - Fallback only if the connector is down or refuses: Higgsfield `generate_audio_batch` (`text2speech_v2`, ElevenLabs variant). Tell the user when you fall back.
- `py -3 scripts/check_voice.py <project> --pick`: local Whisper, free, ~1 min. OK/DIFF per take, copies an OK take to `02_AUDIO/NN_slug.mp3`, writes `picks.tsv`, prints `REDO: ...`. Make one new take (`NN_t2`) only for the REDO lines and run it again. Takes do differ: one said "Te ti" for "Se ti", one dropped the [chuckles].
- The automatic pick is the shortest correct take; if the user wants to choose by tone, send the takes and let them override `picks.tsv`.
- **Don't wait for every line:** start frames (section 4) at the same time as the voice; they don't depend on each other.
- **Existing ad's voice unknown?** Generate the same short line in 3–5 candidate voices and run `scripts/voice_match.py <ad.mp4> <candidates...>`. Send the user the samples and let them choose. Then store `voice.id` in project.json.
