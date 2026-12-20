"""Unified CapCut Video Automation Pipeline.

Chains:
  1. auto-editor                   -> cut silences/dead air
  2. vxnuaj/reframe                -> smart subject-tracking crop + zoom
  3. Vibha-Ramprakash/claude-video-effects -> 56 face-tracked viral effects
  4. harishwtf/naifu (ported)      -> native CapCut punch-in & camera-pull keyframes
  5. wyzowl/sfx-kit                -> sync-aligned WAV SFX tracks in CapCut
  6. faster-whisper + pycapcut     -> editable CapCut caption track (+ SRT for tscaps)
  7. CapCut Desktop (9.9+)         -> builds & registers draft in CapCut's Projects folder
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import time
import uuid
from pathlib import Path

import pycapcut as cc
from pycapcut import ClipSettings, KeyframeProperty, TextStyle, TrackType, trange

from naifu_zoom_port import build_capcut_zoom_keyframes, detect_zoom_moments
from sfx_planner import plan_sfx_cues

ROOT = Path(__file__).resolve().parent
VENV_PY = ROOT / ".venv" / "Scripts" / "python.exe"
VENV_AUTO_EDITOR = ROOT / ".venv" / "Scripts" / "auto-editor.exe"
VENV_REFRAME = ROOT / ".venv-reframe" / "Scripts" / "reframe.exe"
FX_SCRIPT = ROOT / "repos" / "claude-video-effects" / "scripts" / "fx.py"
WORDS_SCRIPT = ROOT / "repos" / "claude-video-effects" / "scripts" / "words.py"
SFX_KIT_DIR = ROOT / "repos" / "sfx-kit"

DEFAULT_CAPCUT_DRAFTS = Path(os.environ.get("LOCALAPPDATA", "")) / "CapCut" / "User Data" / "Projects" / "com.lveditor.draft"
DEFAULT_CAPCUT_EXE = Path(os.environ.get("LOCALAPPDATA", "")) / "CapCut" / "Apps" / "CapCut.exe"


def run_cmd(cmd: list[str], label: str) -> None:
    print(f"\n[{label}] $ {' '.join(cmd)}")
    proc = subprocess.run(cmd, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"{label} failed with exit code {proc.returncode}")


def probe_video(video_path: Path) -> tuple[int, int, float, float]:
    """Return (width, height, fps, duration_sec) using ffprobe."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height,r_frame_rate:format=duration",
        "-of",
        "json",
        str(video_path),
    ]
    out = subprocess.check_output(cmd, text=True)
    info = json.loads(out)
    stream = info["streams"][0]
    w, h = int(stream["width"]), int(stream["height"])
    rate_str = str(stream.get("r_frame_rate", "30/1"))
    if "/" in rate_str:
        num, den = rate_str.split("/", 1)
        fps = float(num) / float(den) if float(den) else 30.0
    else:
        fps = float(rate_str) if rate_str else 30.0
    dur = float((info.get("format") or {}).get("duration") or stream.get("duration") or 0.0)
    return w, h, fps, dur


def transcribe_words(video_path: Path, work_dir: Path, model: str = "base", language: str = "auto") -> list[dict]:
    """Transcribe word-level timestamps using faster-whisper on FFmpeg-decoded PCM audio."""
    import numpy as np
    from faster_whisper import WhisperModel

    print(f"\n[Transcribe] Running Whisper ({model}, lang={language}) on {video_path.name}...")
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(video_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-f",
        "s16le",
        "pipe:1",
    ]
    proc = subprocess.run(cmd, capture_output=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg audio extraction failed for Whisper: {proc.stderr.decode(errors='ignore')}")

    audio = np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    if audio.size == 0:
        return []

    whisper = WhisperModel(model, device="cpu", compute_type="int8")
    lang_norm = str(language or "auto").strip().lower()
    tr_kw: dict = {"word_timestamps": True, "vad_filter": True}
    if lang_norm == "hinglish":
        tr_kw["language"] = "en"
        tr_kw["initial_prompt"] = (
            "Namaste dosto, aaj hum seekhenge how to edit viral reels fast. "
            "Dekho ye trick aur step by step follow karo."
        )
    elif lang_norm not in ("", "auto", "auto detect"):
        tr_kw["language"] = lang_norm
    segs, _ = whisper.transcribe(audio, **tr_kw)
    words = [
        {"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)}
        for s in segs
        for w in (s.words or [])
        if w.word.strip()
    ]

    words_json = work_dir / f"{video_path.stem}.words.json"
    words_json.write_text(json.dumps(words, indent=2), encoding="utf-8")
    video_path.with_suffix(".words.json").write_text(json.dumps(words, indent=2), encoding="utf-8")
    print(f"[Transcribe] Saved {len(words)} words to {words_json}")
    return words


def words_to_srt(words: list[dict], srt_path: Path, max_words: int = 3, max_dur_sec: float = 1.6) -> Path:
    """Group word timestamps into punchy short-form SRT caption cues."""

    def fmt_ts(sec: float) -> str:
        ms = max(0, int(round(sec * 1000)))
        h, rem = divmod(ms, 3_600_000)
        m, rem = divmod(rem, 60_000)
        s, ms = divmod(rem, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    cues: list[tuple[float, float, str]] = []
    buf: list[dict] = []

    for w in words:
        if not buf:
            buf.append(w)
            continue
        gap = float(w["s"]) - float(buf[-1]["e"])
        span = float(w["e"]) - float(buf[0]["s"])
        if len(buf) >= max_words or gap > 0.35 or span > max_dur_sec:
            cues.append((float(buf[0]["s"]), float(buf[-1]["e"]), " ".join(x["w"] for x in buf)))
            buf = [w]
        else:
            buf.append(w)
    if buf:
        cues.append((float(buf[0]["s"]), float(buf[-1]["e"]), " ".join(x["w"] for x in buf)))

    lines: list[str] = []
    prev_end = 0.0
    for idx, (s, e, txt) in enumerate(cues):
        next_s = cues[idx + 1][0] if idx + 1 < len(cues) else float("inf")
        start = max(s, prev_end)
        end = max(e, start + 0.08)
        if next_s < end and next_s > start + 0.04:
            end = next_s
        if end <= start:
            end = start + 0.08
        prev_end = end
        lines.append(f"{idx + 1}\n{fmt_ts(start)} --> {fmt_ts(end)}\n{txt}\n")

    srt_path.write_text("\n".join(lines), encoding="utf-8")
    return srt_path


def parse_effects_arg(effects_arg: str | None, plan_file: Path | None) -> tuple[list[dict], Path | None]:
    """Build or load a claude-video-effects plan.json."""
    if plan_file:
        data = json.loads(plan_file.read_text(encoding="utf-8"))
        return data.get("effects", []), plan_file
    if not effects_arg:
        return [], None

    # Format: "orbit@2.0-5.0,spotlight@6.0-9.0:CLAUDE"
    items: list[dict] = []
    for token in effects_arg.split(","):
        token = token.strip()
        if not token:
            continue
        text = None
        if ":" in token:
            token, text = token.split(":", 1)
        if "@" not in token:
            raise ValueError(f"Invalid effect spec '{token}'. Expected name@start-end[:TEXT]")
        name, span = token.split("@", 1)
        start_s, end_s = span.split("-", 1)
        entry: dict = {"fx": name.strip(), "start": float(start_s), "end": float(end_s)}
        if text:
            entry["text"] = text.strip()
        items.append(entry)
    return items, None


def register_capcut_draft(drafts_root: Path, draft_name: str, duration_us: int) -> None:
    """Sync draft_meta_info.json and root_meta_info.json so CapCut 9.9+ lists the draft cleanly."""
    draft_dir = drafts_root / draft_name
    meta_path = draft_dir / "draft_meta_info.json"
    now_us = int(time.time() * 1_000_000)
    draft_id = str(uuid.uuid4()).upper()
    fold_str = str(draft_dir).replace("\\", "/")
    root_str = str(drafts_root).replace("\\", "/")

    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        draft_id = meta.get("draft_id") or draft_id
        meta["draft_id"] = draft_id
        meta["draft_name"] = draft_name
        meta["draft_fold_path"] = fold_str
        meta["draft_root_path"] = root_str
        meta["tm_draft_create"] = meta.get("tm_draft_create") or now_us
        meta["tm_draft_modified"] = now_us
        meta["tm_duration"] = duration_us
        meta_path.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")

    root_meta_path = drafts_root / "root_meta_info.json"
    if not root_meta_path.exists():
        return
    root_meta = json.loads(root_meta_path.read_text(encoding="utf-8"))
    store = [e for e in root_meta.get("all_draft_store", []) if e.get("draft_name") != draft_name]
    store.insert(
        0,
        {
            "cloud_draft_cover": False,
            "cloud_draft_sync": False,
            "draft_cloud_last_action_download": False,
            "draft_cloud_purchase_info": "",
            "draft_cloud_template_id": "",
            "draft_cloud_tutorial_info": "",
            "draft_cloud_videocut_purchase_info": "",
            "draft_cover": f"{fold_str}\\draft_cover.jpg",
            "draft_fold_path": fold_str,
            "draft_id": draft_id,
            "draft_is_ai_shorts": False,
            "draft_is_cloud_temp_draft": False,
            "draft_is_infinite_canvas_draft": False,
            "draft_is_invisible": False,
            "draft_is_pippit_draft": False,
            "draft_is_web_article_video": False,
            "draft_json_file": f"{fold_str}\\draft_content.json",
            "draft_name": draft_name,
            "draft_new_version": "",
            "draft_root_path": root_str,
            "draft_timeline_materials_size": 0,
            "draft_type": "",
            "draft_web_article_video_enter_from": "",
            "pippit_avatar_url": "",
            "pippit_extra_info": "",
            "pippit_id": "",
            "pippit_user_name": "",
            "streaming_edit_draft_ready": True,
            "tm_draft_cloud_completed": "",
            "tm_draft_cloud_entry_id": -1,
            "tm_draft_cloud_modified": 0,
            "tm_draft_cloud_parent_entry_id": -1,
            "tm_draft_cloud_space_id": -1,
            "tm_draft_cloud_user_id": -1,
            "tm_draft_create": now_us,
            "tm_draft_modified": now_us,
            "tm_draft_removed": 0,
            "tm_duration": duration_us,
        },
    )
    root_meta["all_draft_store"] = store
    root_meta["draft_ids"] = max(int(root_meta.get("draft_ids", 0)), len(store))
    root_meta_path.write_text(json.dumps(root_meta, ensure_ascii=False), encoding="utf-8")


def build_capcut_draft(
    *,
    video_path: Path,
    draft_name: str,
    drafts_root: Path,
    width: int,
    height: int,
    fps: float,
    duration_sec: float,
    zoom_keyframes: list,
    sfx_cues: list,
    srt_path: Path | None,
) -> Path:
    """Create a multi-track CapCut draft with video, zoom keyframes, SFX tracks, and captions."""
    drafts_root.mkdir(parents=True, exist_ok=True)
    folder = cc.DraftFolder(str(drafts_root))
    script = folder.create_draft(draft_name, width, height, int(round(fps)), allow_replace=True)

    vmat = cc.VideoMaterial(str(video_path))
    dur_us = min(int(round(duration_sec * 1_000_000)), vmat.duration)
    script.add_track(TrackType.video, "main_video")
    vseg = cc.VideoSegment(vmat, trange(0, dur_us))

    for kf in zoom_keyframes:
        offset_us = int(round(kf.time_sec * 1_000_000))
        if 0 <= offset_us <= dur_us:
            vseg.add_keyframe(KeyframeProperty.scale_x, offset_us, float(kf.scale_x))
            vseg.add_keyframe(KeyframeProperty.scale_y, offset_us, float(kf.scale_y))
            if abs(float(kf.pos_x)) > 1e-6:
                vseg.add_keyframe(KeyframeProperty.position_x, offset_us, float(kf.pos_x))
            if abs(float(kf.pos_y)) > 1e-6:
                vseg.add_keyframe(KeyframeProperty.position_y, offset_us, float(kf.pos_y))

    script.add_segment(vseg, "main_video")

    # Pack SFX onto non-overlapping audio tracks automatically.
    track_ends: list[int] = []
    for cue in sfx_cues:
        start_us = int(round(cue.start_sec * 1_000_000))
        trim_us = int(round(cue.trim_start_sec * 1_000_000))
        cue_dur_us = int(round(cue.duration_sec * 1_000_000))
        amat = cc.AudioMaterial(str(cue.wav_path))
        max_avail = max(0, amat.duration - trim_us)
        cue_dur_us = min(cue_dur_us, dur_us - start_us, max_avail)
        if cue_dur_us <= 20_000 or start_us >= dur_us:
            continue

        track_idx = None
        for idx, end_us in enumerate(track_ends):
            if start_us >= end_us + 10_000:
                track_idx = idx
                break
        if track_idx is None:
            track_idx = len(track_ends)
            track_ends.append(0)
            script.add_track(TrackType.audio, f"sfx_{track_idx + 1}")

        aseg = cc.AudioSegment(
            amat,
            trange(start_us, cue_dur_us),
            source_timerange=trange(trim_us, cue_dur_us),
            volume=cue.volume_linear,
        )
        script.add_segment(aseg, f"sfx_{track_idx + 1}")
        track_ends[track_idx] = start_us + cue_dur_us

    if srt_path and srt_path.exists() and srt_path.stat().st_size > 0:
        script.import_srt(
            str(srt_path),
            track_name="studio_captions",
            text_style=TextStyle(size=7.0, bold=True, align=1, auto_wrapping=True, max_line_width=0.82),
            clip_settings=ClipSettings(transform_y=-0.55),
        )

    script.save()
    register_capcut_draft(drafts_root, draft_name, dur_us)
    return drafts_root / draft_name


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run auto-editor + reframe + claude-video-effects + naifu zooms + sfx-kit + captions into CapCut.")
    p.add_argument("video", help="Path to source video file")
    p.add_argument("--draft-name", default=None, help="CapCut draft name (default: <video_stem>_auto)")
    p.add_argument("--drafts-dir", default=str(DEFAULT_CAPCUT_DRAFTS), help="CapCut drafts root folder")
    p.add_argument("--aspect", default="9:16", help="Target aspect ratio for reframe (default: 9:16)")
    p.add_argument("--margin", default="0.15s", help="auto-editor silence margin (default: 0.15s)")
    p.add_argument("--no-cut", action="store_true", help="Skip auto-editor silence cutting")
    p.add_argument("--no-reframe", action="store_true", help="Skip vxnuaj/reframe crop & subject tracking")
    p.add_argument("--force-reframe", action="store_true", help="Run reframe even if video is already vertical")
    p.add_argument("--effects", default=None, help="Inline effects plan: e.g. 'orbit@1.5-4.0,spotlight@5.0-7.5:CLAUDE'")
    p.add_argument("--effects-plan", default=None, help="Path to claude-video-effects plan JSON")
    p.add_argument("--no-zoom", action="store_true", help="Skip naifu punch-in zoom keyframes")
    p.add_argument("--zoom-sensitivity", choices=["low", "medium", "high"], default="medium")
    p.add_argument("--zoom-amount", type=float, default=115.0, help="Punch-in scale percent (default: 115)")
    p.add_argument("--no-camera-pull", action="store_true", help="Disable intro camera pull-out")
    p.add_argument("--no-sfx", action="store_true", help="Skip wyzowl/sfx-kit placement")
    p.add_argument("--no-captions", action="store_true", help="Skip Whisper SRT captions in CapCut")
    p.add_argument("--whisper-model", default="base", help="Whisper model size (tiny, base, small, medium)")
    p.add_argument("--open-capcut", action="store_true", help="Launch CapCut Desktop after building the draft")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    src = Path(args.video).resolve()
    if not src.exists():
        raise FileNotFoundError(f"Input video not found: {src}")

    draft_name = args.draft_name or f"{src.stem}_auto"
    work_dir = ROOT / "work" / draft_name
    out_dir = ROOT / "output" / draft_name
    work_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    current = src

    # 1. Silence cut via auto-editor
    if not args.no_cut:
        cut_out = work_dir / "01_cut.mp4"
        run_cmd([str(VENV_AUTO_EDITOR), str(current), "--margin", args.margin, "-o", str(cut_out)], "auto-editor")
        current = cut_out

    # 2. Reframe via vxnuaj/reframe (when landscape or forced)
    w, h, _, _ = probe_video(current)
    aw, ah = (int(x) for x in args.aspect.split(":"))
    aspect_mismatch = abs((w / h) - (aw / ah)) > 0.08
    if not args.no_reframe and (args.force_reframe or aspect_mismatch):
        crop_json = work_dir / "crop_path.json"
        reframed_out = work_dir / "02_reframed.mp4"
        run_cmd(
            [
                str(VENV_REFRAME),
                str(current),
                "--preset",
                "talking_head",
                "--aspect",
                args.aspect,
                "-o",
                str(crop_json),
                "--render",
                str(reframed_out),
            ],
            "reframe",
        )
        current = reframed_out

    # 3. Transcribe once with Whisper (used by claude-video-effects, naifu zoom, and captions)
    words: list[dict] = []
    if not args.no_captions or not args.no_zoom:
        words = transcribe_words(current, work_dir, model=args.whisper_model)

    # 4. Vibha Ramprakash claude-video-effects
    effects_list, plan_path = parse_effects_arg(args.effects, Path(args.effects_plan) if args.effects_plan else None)
    if effects_list:
        if plan_path is None:
            plan_path = work_dir / "effects_plan.json"
            plan_path.write_text(json.dumps({"effects": effects_list}, indent=2), encoding="utf-8")
        fx_out = work_dir / "03_effects.mp4"
        run_cmd([str(VENV_PY), str(FX_SCRIPT), "--plan", str(plan_path), str(current), str(fx_out)], "claude-video-effects")
        current = fx_out

    # Copy final processed video to output/ so CapCut references a stable file outside temp work
    final_media = out_dir / f"{draft_name}_media.mp4"
    shutil.copy2(current, final_media)
    if words:
        final_media.with_suffix(".words.json").write_text(json.dumps(words, indent=2), encoding="utf-8")
    w, h, fps, dur_sec = probe_video(final_media)

    # 5. Naifu punch-in & zoom-out keyframes -> CapCut native keyframes
    zoom_kfs = []
    if not args.no_zoom:
        moments, _ = detect_zoom_moments(str(final_media), words=words, sensitivity=args.zoom_sensitivity)
        zoom_kfs = build_capcut_zoom_keyframes(
            moments,
            dur_sec,
            amount_pct=args.zoom_amount,
            camera_pull=not args.no_camera_pull,
        )
        print(f"\n[naifu-zoom] Generated {len(zoom_kfs)} CapCut scale keyframes across {len(moments)} punch-in window(s).")

    # 6. Wyzowl sfx-kit sync planner
    sfx_cues = []
    if not args.no_sfx:
        events: list[dict] = []
        for kf in zoom_kfs:
            if kf.event_kind:
                events.append({"time": kf.time_sec, "kind": kf.event_kind, "reason": kf.event_kind})
        for eff in effects_list:
            events.append({"time": float(eff["start"]), "kind": f"effect:{eff['fx']}", "reason": eff["fx"]})

        sfx_cues = plan_sfx_cues(SFX_KIT_DIR, events, video_duration_sec=dur_sec)
        print(f"[sfx-kit] Planned {len(sfx_cues)} synced WAV cues.")

    # 7. Captions SRT (for CapCut + optional tscaps)
    srt_path: Path | None = None
    if not args.no_captions and words:
        srt_path = out_dir / f"{draft_name}.srt"
        words_to_srt(words, srt_path)
        print(f"[captions] Wrote SRT to {srt_path}")

    # 8. Build & register CapCut draft
    draft_dir = build_capcut_draft(
        video_path=final_media,
        draft_name=draft_name,
        drafts_root=Path(args.drafts_dir),
        width=w,
        height=h,
        fps=fps,
        duration_sec=dur_sec,
        zoom_keyframes=zoom_kfs,
        sfx_cues=sfx_cues,
        srt_path=srt_path,
    )
    print(f"\n[CapCut] Draft created: {draft_dir}")

    if args.open_capcut and DEFAULT_CAPCUT_EXE.exists():
        print(f"[CapCut] Launching {DEFAULT_CAPCUT_EXE}...")
        subprocess.Popen([str(DEFAULT_CAPCUT_EXE)], start_new_session=True)


if __name__ == "__main__":
    main()
