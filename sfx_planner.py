"""Plan and sync sound effects from wyzowl/sfx-kit onto video timeline events."""

from __future__ import annotations

import json
import math
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

CUSTOM_SFX_CONFIG = Path.home() / ".capcut_studio_presets" / "custom_sfx_folders.json"
CUSTOM_AUDIO_EXTS = {".wav", ".mp3", ".m4a", ".aac", ".ogg", ".flac"}


DEFAULT_SFX_MAP: dict[str, str] = {
    # Timeline & TS Caps editorial events (grounded in tscaps-editor + sfx-kit)
    "camera_pull": "whoosh-slow-soft",
    "zoom_in": "move-zoom-in",
    "zoom_out": "move-zoom-out",
    "cut": "swish-soft",
    "transition": "whoosh-fast-soft",
    "caption_pop": "pop-small-in",
    "caption_key_reveal": "click-tap-soft",
    "caption_slide": "whoosh-fast-soft",
    "caption_slam": "impact-light-firm",
    "caption_typing": "keyboard-typing-steady-short",
    "riser_build": "riser-1s-soft",
    # All 56 claude-video-effects mapped to exact sfx-kit sounds
    "effect:apple-toggles": "click-toggle-on-medium",
    "effect:backdrop-word": "impact-medium-soft",
    "effect:broll-split": "money-card-tap",
    "effect:carousel-spin": "move-spin",
    "effect:check-pills": "click-snap-medium",
    "effect:checklist": "notification-success-soft",
    "effect:comment-box": "keyboard-typing-steady-short",
    "effect:confetti-slam": "celebration-popper",
    "effect:countdown-flip": "time-countdown",
    "effect:cover-star": "shimmer-short-soft",
    "effect:crayon-write": "writing-marker-draw",
    "effect:dot-reveal": "appear-materialise",
    "effect:fan-build": "foley-card-slide",
    "effect:fire-word": "cinematic-drum-big",
    "effect:glass-widgets": "pop-medium-in",
    "effect:glitter-spotlight": "shimmer-medium-bright",
    "effect:headline-box": "impact-light-firm",
    "effect:headline-wall": "impact-medium-firm",
    "effect:huge-strike": "writing-marker-draw",
    "effect:knockout-text": "impact-heavy-soft",
    "effect:lean-in": "move-zoom-in",
    "effect:led-sign": "digital-power-up",
    "effect:lineup": "foley-card-slide",
    "effect:liquid-glass-graph": "data-countup-medium",
    "effect:locked-on": "digital-scan-clear",
    "effect:logo-pop": "pop-medium-in",
    "effect:match-cut": "mechanical-shutter-light",
    "effect:messages": "notification-message-in-soft",
    "effect:moody": "whoosh-slow-soft",
    "effect:noise": "foley-paper-touch",
    "effect:orbit": "move-spin",
    "effect:over-the-shoulder-zoom": "data-chart-reveal",
    "effect:pastel-word": "pop-small-in",
    "effect:pause-point": "click-snap-medium",
    "effect:phone-fan": "swipe-fast-soft",
    "effect:place-in-grid": "pop-small-in",
    "effect:profile-wall": "data-countup-short",
    "effect:rabbit-hole": "whoosh-medium-soft",
    "effect:red-collage": "props-paper-slide" if False else "foley-paper-slide",
    "effect:reel-frame": "click-clip-medium",
    "effect:reject-stamp": "impact-heavy-hard",
    "effect:scribble": "writing-scribble",
    "effect:select-resize": "transform-stretch",
    "effect:shortcut-rain": "keyboard-letter-medium",
    "effect:slow-push": "whoosh-slow-soft",
    "effect:speed-ramp": "whoosh-fast-medium",
    "effect:split-headline": "swish-medium",
    "effect:spotlight": "boom-hit-soft",
    "effect:swipe": "swipe-fast-soft",
    "effect:tap": "click-tap-medium",
    "effect:tape-label": "props-tape",
    "effect:the-bill": "writing-pen-write",
    "effect:tier-list": "tone-step-1",
    "effect:timeline": "props-page-turn",
    "effect:todo": "writing-pen-tick",
    "effect:uninstall": "digital-glitch-clear",
    "effect:wave-trim": "props-scissors",
}

# TS Caps Tone Profiles (per tscaps-editor/references/direction.md & sound.md)
TONE_PROFILES: dict[str, dict[str, object]] = {
    "Tender": {
        "max_per_30s": 0,
        "min_gap_sec": 3.0,
        "palette": (),
        "caption_sfx": False,
        "cut_sfx": False,
    },
    "Clean": {
        "max_per_30s": 2,
        "min_gap_sec": 2.2,
        "palette": ("swish-medium", "click-tap-soft", "whoosh-fast-soft"),
        "caption_sfx": False,
        "cut_sfx": False,
    },
    "Casual": {
        "max_per_30s": 3,
        "min_gap_sec": 2.0,
        "palette": ("swish-soft", "whoosh-medium-soft", "click-tap-medium", "pop-small-in"),
        "caption_sfx": True,
        "cut_sfx": False,
    },
    "Bold": {
        "max_per_30s": 4,
        "min_gap_sec": 2.0,
        "palette": ("swish-hard", "whoosh-fast-medium", "click-button-medium", "impact-light-firm", "move-zoom-in"),
        "caption_sfx": True,
        "cut_sfx": False,
    },
    "Playful": {
        "max_per_30s": 5,
        "min_gap_sec": 2.0,
        "palette": ("swish-medium", "whoosh-fast-soft", "click-tap-medium", "pop-medium-in", "tone-ding-mid"),
        "caption_sfx": True,
        "cut_sfx": False,
    },
}

SPEECH_SAFE_SUBSTITUTES: dict[str, str] = {
    "whoosh-fast-hard": "whoosh-fast-soft",
    "whoosh-medium-hard": "whoosh-medium-soft",
    "boom-hit-strong": "pop-medium-in",
    "boom-hit-medium": "pop-small-in",
    "impact-deep-hard": "impact-light-soft",
    "impact-heavy-hard": "impact-light-firm",
    "cinematic-drum-big": "impact-medium-soft",
}


@dataclass(frozen=True)
class PlannedSFX:
    """A single sound effect cue ready for CapCut audio track placement."""

    sound_id: str
    wav_path: Path
    moment_sec: float
    start_sec: float
    trim_start_sec: float
    duration_sec: float
    volume_linear: float
    reason: str
    playback_rate: float = 1.0
    fade_in_ms: int = 0
    fade_out_ms: int = 0


def _probe_audio_duration(path: Path) -> float:
    if path.suffix.lower() == ".wav":
        try:
            with wave.open(str(path), "rb") as wf:
                sr = wf.getframerate() or 44100
                return round(max(0.05, wf.getnframes() / float(sr)), 3)
        except Exception:
            pass
    try:
        proc = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
            capture_output=True,
            text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return round(max(0.05, float(proc.stdout.strip())), 3)
    except Exception:
        pass
    return 1.0


def ensure_wav_for_playback(path: Path, cache_dir: Path | None = None) -> Path:
    """Return a PCM WAV path directly if already .wav, or transcode .mp3/.m4a/.ogg to cached WAV."""
    p = Path(path)
    if p.suffix.lower() == ".wav" or not p.exists():
        return p
    cdir = Path(cache_dir) if cache_dir is not None else (Path(__file__).resolve().parent / "_studio_cache" / "sfx_wav")
    cdir.mkdir(parents=True, exist_ok=True)
    safe_key = f"{abs(hash(str(p.resolve()))) & 0xFFFFFFFF:08x}_{p.stem[:32]}.wav"
    out_wav = cdir / safe_key
    if out_wav.exists() and out_wav.stat().st_mtime >= p.stat().st_mtime:
        return out_wav
    try:
        proc = subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(p), "-acodec", "pcm_s16le", "-ar", "44100", str(out_wav)],
            capture_output=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            check=False,
        )
        if proc.returncode == 0 and out_wav.exists():
            return out_wav
    except Exception:
        pass
    return p


def _load_custom_folders_cfg(cfg_path: Path | None = None) -> list[str]:
    p = cfg_path or CUSTOM_SFX_CONFIG
    if not p.exists():
        return []
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            return [str(x) for x in raw if str(x).strip()]
    except Exception:
        pass
    return []


def list_custom_sfx_folders(cfg_path: Path | None = None) -> list[str]:
    return [f for f in _load_custom_folders_cfg(cfg_path) if Path(f).is_dir()]


def add_custom_sfx_folder(folder: Path, cfg_path: Path | None = None) -> list[str]:
    p = cfg_path or CUSTOM_SFX_CONFIG
    p.parent.mkdir(parents=True, exist_ok=True)
    resolved = str(Path(folder).resolve())
    cur = _load_custom_folders_cfg(p)
    if resolved not in cur:
        cur.append(resolved)
    p.write_text(json.dumps(cur, indent=2), encoding="utf-8")
    return cur


def remove_custom_sfx_folder(folder: Path, cfg_path: Path | None = None) -> list[str]:
    p = cfg_path or CUSTOM_SFX_CONFIG
    resolved = str(Path(folder).resolve())
    cur = [f for f in _load_custom_folders_cfg(p) if f != resolved]
    if p.parent.exists():
        p.write_text(json.dumps(cur, indent=2), encoding="utf-8")
    return cur


def _scan_custom_sfx_folder(folder: Path) -> list[dict]:
    out: list[dict] = []
    if not folder.is_dir():
        return out
    root_name = folder.name
    for f in sorted(folder.rglob("*")):
        if not f.is_file() or f.suffix.lower() not in CUSTOM_AUDIO_EXTS:
            continue
        rel = f.relative_to(folder)
        sub_cat = rel.parent.name if rel.parent != Path(".") else root_name
        cat_name = f"trendy/{sub_cat.lower()}"
        low = f.stem.lower()
        tags = ["trendy", "custom", sub_cat.lower()]
        for kw in ("whoosh", "riser", "boom", "hit", "pop", "click", "swipe", "glitch", "cash", "bass", "ding", "meme", "snap", "drop"):
            if kw in low:
                tags.append(kw)
        dur = _probe_audio_duration(f)
        sid = f"custom:{sub_cat.lower()}/{f.stem}"
        out.append(
            {
                "id": sid,
                "file": str(f.resolve()),
                "abs_path": str(f.resolve()),
                "category": cat_name,
                "duration": dur,
                "description": f"Trendy Custom SFX ({sub_cat}) — {f.name}",
                "tags": tags,
                "sync": {"at": 0.05 if any(k in low for k in ("whoosh", "riser", "swipe")) else 0.0, "meets": "instant"},
                "timing": {"onset": 0.0, "body_end": dur},
                "under_voiceover_db": -3.0,
                "is_custom": True,
            }
        )
    return out


class SFXKitIndex:
    """Lookup index over wyzowl/sfx-kit + user-imported Trendy Custom SFX folders."""

    def __init__(
        self,
        kit_dir: Path,
        *,
        include_custom: bool = True,
        include_legacy: bool = True,
        extra_folders: list[Path] | None = None,
        cfg_path: Path | None = None,
    ) -> None:
        self.kit_dir = Path(kit_dir)
        self.sounds: dict[str, dict] = {}
        if include_legacy:
            sounds_file = self.kit_dir / "sounds.json"
            if not sounds_file.exists():
                raise FileNotFoundError(f"SFX Kit metadata not found: {sounds_file}")
            data = json.loads(sounds_file.read_text(encoding="utf-8"))
            for s in data.get("sounds", []):
                cpy = dict(s)
                cpy["abs_path"] = str((self.kit_dir / s["file"]).resolve())
                cpy["is_custom"] = False
                self.sounds[s["id"]] = cpy
        if include_custom:
            folders = [Path(p) for p in list_custom_sfx_folders(cfg_path)]
            if extra_folders:
                folders.extend(Path(p) for p in extra_folders)
            for fld in folders:
                for entry in _scan_custom_sfx_folder(fld):
                    self.sounds[entry["id"]] = entry

    def resolve_audio_path(self, entry: dict) -> Path:
        if entry.get("abs_path"):
            return Path(str(entry["abs_path"]))
        return (self.kit_dir / str(entry.get("file", ""))).resolve()

    def get(self, sound_id: str) -> dict | None:
        return self.sounds.get(sound_id)

    def resolve_for_event(self, event_kind: str) -> dict | None:
        """Resolve an event kind (e.g. 'zoom_in', 'effect:orbit') to a sound entry."""
        sound_id = DEFAULT_SFX_MAP.get(event_kind)
        if not sound_id and event_kind.startswith("effect:"):
            sound_id = "whoosh-fast-soft"
        if not sound_id:
            return None
        return self.sounds.get(sound_id)


def db_to_linear(db: float) -> float:
    """Convert dB gain to linear multiplier (0 dB -> 1.0)."""
    return float(10.0 ** (db / 20.0))


def _intervals_overlap_speech(
    a: float, b: float, speech_intervals: list[tuple[float, float]] | None
) -> bool:
    if speech_intervals is None:
        return True  # assume active speech when caller gave no VAD/word map
    return any(b > s0 and a < s1 for s0, s1 in speech_intervals)


def _move_peak_offset_ratio(curve: str | None) -> float:
    c = (curve or "").lower()
    if "snap out" in c or "ease out" in c or "out" in c and "in" not in c:
        return 0.25
    if "slow start" in c or "ease in" in c and "out" not in c:
        return 0.75
    return 0.50


def plan_sfx_cues(
    kit_dir: Path,
    events: Iterable[dict],
    *,
    video_duration_sec: float,
    min_gap_sec: float = 0.35,
    base_volume: float = 0.85,
    speech_intervals: list[tuple[float, float]] | None = None,
    tone: str | None = None,
    max_total_cues: int | None = None,
) -> list[PlannedSFX]:
    """Convert timeline events into synced SFX cues using sfx-kit + tscaps-editor rules.

    Follows GUIDE.md & tscaps-editor/sound.md:
      - `start = moment - sync.at / rate` (adjusting `move-peak` for ease curve)
      - Speech-aware ducking (`under_voiceover_db` only when body overlaps speech)
      - Substitutes softer sibling when `avoid_for` warns `'On top of speech'`
      - Adds short edge fades on trimmed cues and respects editorial Tone budgets
    """
    index = SFXKitIndex(kit_dir)
    if tone and tone in TONE_PROFILES:
        prof = TONE_PROFILES[tone]
        max_30 = int(prof["max_per_30s"])
        if max_30 <= 0:
            return []
        min_gap_sec = max(min_gap_sec, float(prof["min_gap_sec"]))
        if max_total_cues is None:
            max_total_cues = max(1, int(video_duration_sec * max_30 / 30.0))

    candidates: list[tuple[int, PlannedSFX, bool]] = []

    for ev in sorted(events, key=lambda e: float(e["time"])):
        moment = float(ev["time"])
        kind = str(ev["kind"])
        if moment < 0.0 or moment > video_duration_sec:
            continue
        if tone and video_duration_sec > 4.0 and moment > video_duration_sec - 1.5 and kind not in ("riser_build",):
            continue

        override_id = ev.get("sound_id")
        entry = index.get(str(override_id)) if override_id else index.resolve_for_event(kind)
        if not entry:
            continue

        sync_meta = entry.get("sync", {})
        sync_meets = str(sync_meta.get("meets", "instant"))
        span_sec = ev.get("span_sec")
        if sync_meets == "move-peak" and span_sec:
            moment = min(video_duration_sec, moment + float(span_sec) * _move_peak_offset_ratio(ev.get("curve")))

        # Check speech overlap on [timing.onset, timing.body_end] around planned placement
        raw_sync_at = float(sync_meta["at"])
        timing = entry.get("timing", {})
        onset_t = max(0.0, moment - raw_sync_at + float(timing.get("onset", 0.0)))
        body_end_t = max(onset_t, moment - raw_sync_at + float(timing.get("body_end", entry["duration"])))
        overlaps_speech = _intervals_overlap_speech(onset_t, body_end_t, speech_intervals)

        avoid_list = [str(a) for a in entry.get("avoid_for", [])]
        if overlaps_speech and any(a.startswith("On top of speech") for a in avoid_list):
            sub_id = SPEECH_SAFE_SUBSTITUTES.get(entry["id"])
            if sub_id and index.get(sub_id):
                entry = index.get(sub_id)
                sync_meta = entry.get("sync", {})
                raw_sync_at = float(sync_meta["at"])

        # Optional rate fitting within adapt.rate (never stretch tuned/fixed sounds [1, 1])
        rate = 1.0
        target_span = ev.get("span_sec")
        sound_span = entry.get("span_seconds")
        adapt_range = (entry.get("adapt") or {}).get("rate", [1.0, 1.0])
        if target_span and sound_span and float(target_span) > 0.05 and len(adapt_range) == 2:
            r_min, r_max = float(adapt_range[0]), float(adapt_range[1])
            if r_max > r_min + 1e-4:
                rate = max(r_min, min(r_max, float(sound_span) / float(target_span)))

        wav_path = index.resolve_audio_path(entry)
        if not wav_path.exists():
            continue

        eff_sync_at = raw_sync_at / rate
        eff_file_dur = float(entry["duration"]) / rate
        raw_start = moment - eff_sync_at
        trim_s = round(max(0.0, -raw_start), 3)
        start_s = round(max(0.0, raw_start), 3)
        usable_dur = eff_file_dur - trim_s
        remaining = float(video_duration_sec) - start_s
        dur_s = math.floor(min(usable_dur, remaining) * 1000.0) / 1000.0
        if dur_s <= 0.05:
            continue

        fade_in_ms = 18 if trim_s > 0.015 else 0
        fade_out_ms = 35 if dur_s < usable_dur - 0.04 else 0

        under_db = float(entry.get("under_voiceover_db", -4.0)) if overlaps_speech else 0.0
        if base_volume <= 0.0:
            vol = 0.0
        else:
            vol = max(0.05, min(1.5, float(base_volume) * db_to_linear(under_db)))

        priority = int(ev.get("priority", 2 if kind.startswith("effect:") else (1 if "caption" in kind or "zoom" in kind else 0)))
        allow_tight_riser = bool(ev.get("is_hit_after_riser", False))
        candidates.append(
            (
                priority,
                PlannedSFX(
                    sound_id=entry["id"],
                    wav_path=wav_path,
                    moment_sec=round(moment, 3),
                    start_sec=start_s,
                    trim_start_sec=trim_s,
                    duration_sec=dur_s,
                    volume_linear=round(vol, 3),
                    reason=str(ev.get("reason", kind)),
                    playback_rate=round(rate, 3),
                    fade_in_ms=fade_in_ms,
                    fade_out_ms=fade_out_ms,
                ),
                allow_tight_riser,
            )
        )

    candidates.sort(key=lambda item: (item[1].start_sec, -item[0], item[1].moment_sec))
    planned: list[PlannedSFX] = []
    last_placed_start = -1e9
    for _prio, cue, allow_tight in candidates:
        if not allow_tight and cue.start_sec - last_placed_start < min_gap_sec:
            continue
        planned.append(cue)
        last_placed_start = cue.start_sec
        if max_total_cues is not None and len(planned) >= max_total_cues:
            break

    return planned
