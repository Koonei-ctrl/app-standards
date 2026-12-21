"""models.py - the video models the clip scripts can use (DEFAULTS item 5, 16 Dec 2026) and the project folder names.

Lip-sync shots go to HeyGen; b-roll / non-speaking shots to MAGI-2, Kling or Happy Wan; Seedance only when really needed
and the user agreed (build_clips.py --allow-seedance). Credits per second are Higgsfield quotes from estimate_video_cost
on 16 Dec 2026 (no native audio); re-check with estimate_video_cost when a quote looks off, and update this table.

project.json may set: "models": {"broll": "happy_wan", "lipsync": "heygen"}, "resolution": "720p", "clips_dir": "...".
"""
import os

MODELS = {
    # id: Higgsfield model id; cps: credits per second by resolution; dur: allowed whole seconds; lipsync: can take audio_references
    "happy_wan":         {"name": "Happy Wan", "cps": {"480p": 1.0, "720p": 2.0, "1080p": 4.0}, "dur": (2, 45), "audio_param": True,
                          "extra": {"mode": "generate"}, "lipsync": False},
    "kling_4_5_preview": {"name": "Kling 4.5", "cps": {"480p": 1.0, "1080p": 2.5}, "dur": (3, 45), "audio_param": False,
                          "extra": {}, "lipsync": False},
    "magi_2":            {"name": "MAGI-2", "cps": {"1080p": 2.5}, "dur": (4, 30), "audio_param": True,
                          "extra": {}, "lipsync": False},  # MAGI-2 failed lip-sync on almost every clip, 2 Dec: b-roll only
    "seedance_2_5":      {"name": "Seedance 2.5", "cps": {"480p": 3.0, "720p": 7.0}, "dur": (4, 30), "audio_param": True,
                          "extra": {"mode": "omni_reference"}, "lipsync": True, "exception": True},
}
ALIASES = {"wan": "happy_wan", "happywan": "happy_wan", "kling": "kling_4_5_preview", "magi": "magi_2", "magi2": "magi_2",
           "magi-2": "magi_2", "seedance": "seedance_2_5"}
DEFAULT_BROLL, DEFAULT_LIPSYNC = "happy_wan", "heygen"


def resolve(name):
    m = ALIASES.get((name or "").lower(), (name or "").lower())
    if m != "heygen" and m not in MODELS:
        raise SystemExit(f"unknown video model '{name}': use heygen (lip-sync) or one of {', '.join(MODELS)}")
    return m


def pick_res(model, want):
    """the wanted resolution if the model has it, else the cheapest it offers (MAGI-2 is 1080p only)"""
    cps = MODELS[model]["cps"]
    return want if want in cps else min(cps, key=cps.get)


def fit_duration(model, d):
    lo, hi = MODELS[model]["dur"]
    return max(lo, min(hi, int(d)))


def credits(model, res, seconds):
    return MODELS[model]["cps"][res] * seconds


def params(model, res, duration, prompt, medias, audio=False):
    p = {"model": model, **MODELS[model]["extra"], "resolution": res, "aspect_ratio": "9:16", "duration": duration,
         "prompt": prompt, "medias": medias}
    if MODELS[model]["audio_param"]:
        p["generate_audio"] = bool(audio)
    return p


def clips_dir(P, cfg):
    """project.json clips_dir, else the old Seedance folder when the project already has it, else 03_CLIPS"""
    if cfg.get("clips_dir"):
        return os.path.join(P, cfg["clips_dir"])
    old = os.path.join(P, "03_CLIPS_SEEDANCE_480p")
    return old if os.path.isdir(old) else os.path.join(P, "03_CLIPS")


def sync_audio_dir(P):
    """padded per-shot voice for lip-sync (and the QA reference): old projects 02_AUDIO/_seedance, new 02_AUDIO/_sync"""
    old = os.path.join(P, "02_AUDIO", "_seedance")
    return old if os.path.isdir(old) else os.path.join(P, "02_AUDIO", "_sync")
