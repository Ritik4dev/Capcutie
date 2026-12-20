"""Hardware-accelerated 540p proxy & RAM audio/peak cache mirroring CapCut Performance Proxies.

Generates lightweight fast-seek H.264 proxies (Intel QSV hardware first with safe libx264
fallback) and pre-decodes float32 mono PCM + waveform peaks once per clip inside
``draft_dir/_studio_backups/proxies`` so interactive previewing never re-seeks raw 4K/1080p MP4s.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import hashlib
import os
import subprocess
import time
import uuid
import wave
from pathlib import Path
from typing import Any, Callable

import av
import numpy as np

import capcut_draft_ops as ops
from sfx_planner import SFXKitIndex


def draft_proxy_dir(draft_dir: Path) -> Path:
    """Return dedicated per-draft proxy cache folder inside _studio_backups."""
    pdir = ops._backup_dir(draft_dir) / "proxies"
    pdir.mkdir(parents=True, exist_ok=True)
    return pdir


def media_cache_key(media_path: Path, tag: str = "") -> str:
    """Stable short cache hash incorporating resolved path, file size, and mtime_ns."""
    p = Path(media_path).resolve()
    try:
        st = p.stat()
        sig = f"{str(p).lower()}|{st.st_size}|{st.st_mtime_ns}|{tag}"
    except OSError:
        sig = f"{str(p).lower()}|missing|{tag}"
    return hashlib.sha1(sig.encode("utf-8", errors="ignore")).hexdigest()[:12]


def probe_video_stream(media_path: Path) -> dict[str, Any]:
    """Read width, height, fps, duration, and codec cheaply using PyAV."""
    with av.open(str(media_path)) as container:
        vs = next((s for s in container.streams if s.type == "video"), None)
        if vs is None:
            raise RuntimeError(f"No video stream found in {media_path}")
        fps = float(vs.average_rate or vs.guessed_rate or 30.0)
        if vs.duration is not None and vs.time_base is not None:
            dur = float(vs.duration * vs.time_base)
        elif container.duration is not None:
            dur = float(container.duration) / float(av.time_base)
        else:
            dur = 0.0
        return {
            "width": int(vs.width or 0),
            "height": int(vs.height or 0),
            "fps": max(1.0, fps),
            "duration_sec": max(0.0, dur),
            "codec": str(vs.codec_context.name or ""),
        }


def _run_ffmpeg_proxy(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=False,
    )


def ensure_video_proxy(
    source_path: Path,
    cache_dir: Path,
    *,
    max_width: int = 540,
    gop: int = 8,
    fps_cap: float | None = 30.0,
    force_rebuild: bool = False,
    progress_cb: Callable[[str], None] | None = None,
) -> Path:
    """Build or reuse a fast-seek 540p H.264 editing proxy inside ``cache_dir``.

    Uses Intel QuickSync (``h264_qsv`` + ``d3d11va`` decode) when supported and falls back
    transparently to ``libx264 -preset ultrafast`` if hardware encoding fails on a clip.
    Original draft media paths are never modified.
    """
    src = Path(source_path)
    if not src.exists():
        raise FileNotFoundError(f"Source video not found: {src}")

    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    key = media_cache_key(src, tag=f"w{int(max_width)}_g{int(gop)}_f{int(fps_cap or 0)}")
    safe_stem = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in src.stem)[:32] or "clip"
    out_proxy = cache_dir / f"{safe_stem}_{key}_{int(max_width)}p.mp4"

    if out_proxy.exists() and out_proxy.stat().st_size > 1024 and not force_rebuild:
        return out_proxy

    info = probe_video_stream(src)
    src_w = max(2, int(info["width"] or max_width))
    eff_w = min(src_w, int(max_width))
    eff_w = max(64, (eff_w // 2) * 2)

    vf_parts = [f"scale={eff_w}:-2:flags=fast_bilinear"]
    if fps_cap and float(info["fps"]) > float(fps_cap) + 0.5:
        vf_parts.append(f"fps={float(fps_cap):.2f}")
    vf_arg = ",".join(vf_parts)

    tmp_out = out_proxy.with_name(f".{out_proxy.stem}.{uuid.uuid4().hex[:8]}.tmp.mp4")
    if tmp_out.exists():
        tmp_out.unlink()

    if progress_cb:
        progress_cb(f"Building {eff_w}p GPU proxy for {src.name}...")

    hw_cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-hwaccel", "d3d11va",
        "-i", str(src),
        "-vf", vf_arg,
        "-c:v", "h264_qsv",
        "-g", str(max(1, int(gop))),
        "-bf", "0",
        "-preset", "veryfast",
        "-an",
        str(tmp_out),
    ]
    proc = _run_ffmpeg_proxy(hw_cmd)

    if proc.returncode != 0 or not tmp_out.exists() or tmp_out.stat().st_size < 1024:
        if tmp_out.exists():
            tmp_out.unlink()
        if progress_cb:
            progress_cb(f"Building {eff_w}p fast proxy (CPU fallback) for {src.name}...")
        cpu_cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(src),
            "-vf", vf_arg,
            "-c:v", "libx264",
            "-preset", "ultrafast",
            "-crf", "24",
            "-g", str(max(1, int(gop))),
            "-bf", "0",
            "-pix_fmt", "yuv420p",
            "-an",
            str(tmp_out),
        ]
        proc_cpu = _run_ffmpeg_proxy(cpu_cmd)
        if proc_cpu.returncode != 0 or not tmp_out.exists():
            raise RuntimeError(f"Proxy generation failed for {src.name}:\n{proc_cpu.stderr or proc.stderr}")

    os.replace(tmp_out, out_proxy)
    return out_proxy


def _decode_audio_pyav(media_path: Path, sr: int = 22050) -> np.ndarray:
    """Decode audio track cleanly in memory via PyAV AudioResampler."""
    chunks: list[np.ndarray] = []
    with av.open(str(media_path)) as container:
        astream = next((s for s in container.streams if s.type == "audio"), None)
        if astream is None:
            return np.zeros(0, dtype=np.float32)
        resampler = av.AudioResampler(format="flt", layout="mono", rate=int(sr))
        for packet in container.demux(astream):
            for frame in packet.decode():
                resampled = resampler.resample(frame)
                if not isinstance(resampled, list):
                    resampled = [resampled]
                for rf in resampled:
                    arr = rf.to_ndarray()
                    if arr.ndim == 2:
                        arr = arr[0]
                    if arr.size > 0:
                        chunks.append(np.asarray(arr, dtype=np.float32))
        for rf in resampler.resample(None):
            arr = rf.to_ndarray()
            if arr.ndim == 2:
                arr = arr[0]
            if arr.size > 0:
                chunks.append(np.asarray(arr, dtype=np.float32))
    if not chunks:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(chunks).astype(np.float32, copy=False)


def _compute_peaks(pcm: np.ndarray, sr: int = 22050, peak_hz: int = 100) -> np.ndarray:
    if pcm.size == 0:
        return np.zeros(1, dtype=np.float32)
    hop = max(1, int(round(sr / max(10, peak_hz))))
    pad = (-len(pcm)) % hop
    arr = np.pad(pcm, (0, pad)) if pad else pcm
    blocks = np.abs(arr).reshape(-1, hop)
    return blocks.max(axis=1).astype(np.float32)


def ensure_audio_pcm_and_peaks(
    media_path: Path,
    cache_dir: Path,
    *,
    sr: int = 22050,
    force_rebuild: bool = False,
) -> tuple[np.ndarray, np.ndarray]:
    """Decode mono float32 PCM & 100Hz waveform peaks once and cache as .npy."""
    src = Path(media_path)
    if not src.exists():
        raise FileNotFoundError(f"Audio source not found: {src}")

    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    key = media_cache_key(src, tag=f"audio_sr{int(sr)}")
    safe_stem = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in src.stem)[:32] or "audio"
    pcm_path = cache_dir / f"{safe_stem}_{key}_pcm.npy"
    peaks_path = cache_dir / f"{safe_stem}_{key}_peaks.npy"

    if pcm_path.exists() and peaks_path.exists() and not force_rebuild:
        try:
            return np.load(pcm_path), np.load(peaks_path)
        except Exception:
            pass

    pcm = _decode_audio_pyav(src, sr=sr)
    peaks = _compute_peaks(pcm, sr=sr, peak_hz=100)
    tmp_pcm = pcm_path.with_name(f".{pcm_path.stem}.{uuid.uuid4().hex[:6]}.tmp.npy")
    tmp_pk = peaks_path.with_name(f".{peaks_path.stem}.{uuid.uuid4().hex[:6]}.tmp.npy")
    np.save(tmp_pcm, pcm)
    np.save(tmp_pk, peaks)
    os.replace(tmp_pcm, pcm_path)
    os.replace(tmp_pk, peaks_path)
    return pcm, peaks


def _read_wav_mono_f32(wav_path: Path, target_sr: int) -> np.ndarray:
    with wave.open(str(wav_path), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
        in_sr = wf.getframerate()
        n_ch = wf.getnchannels()
        sw = wf.getsampwidth()
    if sw == 2:
        arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif sw == 1:
        arr = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    else:
        return np.zeros(0, dtype=np.float32)
    if n_ch > 1 and arr.size >= n_ch:
        arr = arr.reshape(-1, n_ch).mean(axis=1)
    if in_sr != target_sr and arr.size > 1:
        new_n = max(1, int(round(arr.size * (target_sr / max(8000, in_sr)))))
        arr = np.interp(np.linspace(0, arr.size - 1, new_n), np.arange(arr.size), arr).astype(np.float32)
    return arr


def build_timeline_audio_mix(
    media_path: Path | None,
    segments: list[dict[str, Any]],
    cache_dir: Path,
    *,
    total_dur_sec: float,
    sfx_cues: list[dict[str, Any]] | None = None,
    sfx_dir: Path | None = None,
    audio_clips: list[dict[str, Any]] | None = None,
    sr: int = 22050,
) -> np.ndarray:
    """Assemble full timeline float32 PCM in RAM from cached source audio + SFX hits."""
    n_tot = max(1, int(round(max(0.25, float(total_dur_sec)) * sr)))
    out = np.zeros(n_tot, dtype=np.float32)

    if media_path and Path(media_path).exists():
        src_pcm, _ = ensure_audio_pcm_and_peaks(Path(media_path), cache_dir, sr=sr)
        if src_pcm.size > 0:
            segs = segments or [{
                "source_timerange": {"start": 0, "duration": int(round(total_dur_sec * 1_000_000))},
                "target_timerange": {"start": 0, "duration": int(round(total_dur_sec * 1_000_000))},
            }]
            for seg in segs:
                tr = seg.get("target_timerange") or {}
                sr_tr = seg.get("source_timerange") or tr
                tl0 = int(tr.get("start", 0)) / 1_000_000.0
                tdur = int(tr.get("duration", 0)) / 1_000_000.0
                if tdur <= 0.01:
                    continue
                s0 = int(sr_tr.get("start", 0)) / 1_000_000.0
                sdur = int(sr_tr.get("duration", 0)) / 1_000_000.0
                i0 = max(0, int(round(s0 * sr)))
                i1 = min(src_pcm.size, int(round((s0 + sdur) * sr)))
                if i1 <= i0:
                    continue
                chunk = src_pcm[i0:i1]
                tgt_n = max(1, int(round(tdur * sr)))
                if abs(tgt_n - chunk.size) > 2 and chunk.size > 1:
                    chunk = np.interp(np.linspace(0, chunk.size - 1, tgt_n), np.arange(chunk.size), chunk).astype(np.float32)
                d0 = max(0, int(round(tl0 * sr)))
                copy_n = min(chunk.size, n_tot - d0)
                if copy_n > 0:
                    vol_raw = seg.get("volume")
                    vol = 1.0 if vol_raw is None else float(vol_raw)
                    if vol > 0.0:
                        out[d0 : d0 + copy_n] += chunk[:copy_n] * vol

    if sfx_cues:
        eff_sfx_dir = Path(sfx_dir or ops.SFX_KIT_DIR)
        idx = SFXKitIndex(eff_sfx_dir) if eff_sfx_dir.exists() else None
        if idx is not None:
            for cue in sfx_cues:
                entry = idx.get(str(cue.get("sound_id", "")))
                if not entry:
                    continue
                wav_p = (eff_sfx_dir / entry["file"]).resolve()
                if not wav_p.exists():
                    continue
                arr = _read_wav_mono_f32(wav_p, sr)
                if arr.size == 0:
                    continue
                rate = max(0.5, min(2.0, float(cue.get("rate", 1.0))))
                if abs(rate - 1.0) > 0.03 and arr.size > 1:
                    new_len = max(1, int(round(arr.size / rate)))
                    arr = np.interp(np.linspace(0, arr.size - 1, new_len), np.arange(arr.size), arr).astype(np.float32)
                vol = max(0.05, min(1.8, float(cue.get("volume", 0.85))))
                d0 = max(0, int(round(float(cue.get("moment_sec", 0.0)) * sr)))
                copy_n = min(arr.size, n_tot - d0)
                if copy_n > 0:
                    out[d0 : d0 + copy_n] += arr[:copy_n] * vol

    if audio_clips:
        for clip in audio_clips:
            ap_str = str(clip.get("path") or "").strip()
            if not ap_str:
                continue
            ap = Path(ap_str)
            if not ap.exists():
                continue
            try:
                src_a = _read_wav_mono_f32(ap, sr) if ap.suffix.lower() == ".wav" else _decode_audio_pyav(ap, sr=sr)
            except Exception:
                continue
            if src_a.size == 0:
                continue
            tl0 = max(0.0, float(clip.get("tl_start_sec", 0.0)))
            tdur = max(0.02, float(clip.get("tl_dur_sec", float(src_a.size) / float(sr))))
            s0 = max(0.0, float(clip.get("src_start_sec", 0.0)))
            sdur = max(0.02, float(clip.get("src_dur_sec", tdur)))
            i0 = max(0, int(round(s0 * sr)))
            i1 = min(src_a.size, int(round((s0 + sdur) * sr)))
            if i1 <= i0:
                continue
            chunk = src_a[i0:i1]
            tgt_n = max(1, int(round(tdur * sr)))
            if abs(tgt_n - chunk.size) > 2 and chunk.size > 1:
                chunk = np.interp(np.linspace(0, chunk.size - 1, tgt_n), np.arange(chunk.size), chunk).astype(np.float32)
            vol = max(0.0, min(1.8, float(clip.get("volume", 0.85))))
            d0 = max(0, int(round(tl0 * sr)))
            copy_n = min(chunk.size, n_tot - d0)
            if copy_n > 0:
                out[d0 : d0 + copy_n] += chunk[:copy_n] * vol

    peak = float(np.max(np.abs(out))) if out.size else 1.0
    if peak > 0.98:
        out = np.tanh(out).astype(np.float32)
    return out


# ---------------------------------------------------------------------------
# Phase DK-1: Auto LRU Cache Pruner & Recycle-Safe Storage Cleaner
# ---------------------------------------------------------------------------

_CLEANABLE_BINARY_EXTS = {
    ".mp4",
    ".mov",
    ".mkv",
    ".avi",
    ".webm",
    ".m4v",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".bmp",
    ".wav",
    ".mp3",
    ".aac",
    ".m4a",
    ".tmp",
    ".cache",
}
_PROTECTED_DIR_NAMES = {".venv", ".venv-reframe", ".git", "input", "presets", "sfx-kit", "repos", "tests"}


def _is_under_protected_root(path: Path) -> bool:
    parts = {p.lower() for p in path.parts}
    return bool(parts & _PROTECTED_DIR_NAMES)


def _send_to_windows_recycle_bin(path: Path) -> bool:
    """Move a file to Windows Recycle Bin via SHFileOperationW (FOF_ALLOWUNDO)."""
    if os.name != "nt":
        return False
    try:
        class _SHFILEOPSTRUCTW(ctypes.Structure):
            _fields_ = [
                ("hwnd", wintypes.HWND),
                ("wFunc", ctypes.c_uint),
                ("pFrom", wintypes.LPCWSTR),
                ("pTo", wintypes.LPCWSTR),
                ("fFlags", ctypes.c_uint16),
                ("fAnyOperationsAborted", wintypes.BOOL),
                ("hNameMappings", ctypes.c_void_p),
                ("lpszProgressTitle", wintypes.LPCWSTR),
            ]

        FO_DELETE = 3
        FOF_SILENT = 0x0004
        FOF_NOCONFIRMATION = 0x0010
        FOF_ALLOWUNDO = 0x0040
        FOF_NOERRORUI = 0x0400

        op = _SHFILEOPSTRUCTW()
        op.hwnd = None
        op.wFunc = FO_DELETE
        op.pFrom = str(path.resolve()) + "\0\0"
        op.pTo = None
        op.fFlags = FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_SILENT | FOF_NOERRORUI
        res = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
        return res == 0 and not op.fAnyOperationsAborted and not path.exists()
    except Exception:
        return False


def _remove_file_safe(path: Path, *, use_recycle_bin: bool = True) -> bool:
    if not path.is_file() or _is_under_protected_root(path):
        return False
    if use_recycle_bin and _send_to_windows_recycle_bin(path):
        return True
    try:
        path.unlink(missing_ok=True)
        return not path.exists()
    except Exception:
        return False


def prune_proxy_and_preview_caches(
    workspace_root: Path | None = None,
    *,
    draft_roots: list[Path] | None = None,
    max_proxy_bytes: int = 2 * 1024 * 1024 * 1024,
    ttl_days: float = 14.0,
    keep_draft: Path | None = None,
    use_recycle_bin: bool = False,
) -> dict[str, Any]:
    """Auto-prune expired TTL and oldest LRU proxy/preview cache files while preserving keep_draft."""
    ws = Path(workspace_root) if workspace_root else Path(__file__).resolve().parent
    keep_resolved = Path(keep_draft).resolve() if keep_draft else None
    now = time.time()
    ttl_cutoff = now - max(0.0, float(ttl_days)) * 86400.0

    search_dirs: list[Path] = [ws / "_studio_cache"]
    for dr in draft_roots or []:
        dr_p = Path(dr)
        if dr_p.is_dir():
            for pdir in dr_p.glob("*/_studio_backups/proxies"):
                search_dirs.append(pdir)
            if (dr_p / "_studio_backups" / "proxies").is_dir():
                search_dirs.append(dr_p / "_studio_backups" / "proxies")

    entries: list[tuple[float, int, Path]] = []
    seen: set[Path] = set()
    for base in search_dirs:
        if not base.is_dir():
            continue
        for f in base.rglob("*"):
            if not f.is_file():
                continue
            rf = f.resolve()
            if rf in seen or _is_under_protected_root(rf):
                continue
            if keep_resolved is not None and (keep_resolved in rf.parents or rf == keep_resolved):
                continue
            seen.add(rf)
            try:
                st = rf.stat()
                entries.append((float(st.st_mtime), int(st.st_size), rf))
            except OSError:
                continue

    entries.sort(key=lambda item: item[0])  # oldest mtime first (LRU)
    removed = 0
    freed = 0
    survivors: list[tuple[float, int, Path]] = []
    for mtime, sz, rf in entries:
        if mtime < ttl_cutoff:
            if _remove_file_safe(rf, use_recycle_bin=use_recycle_bin):
                removed += 1
                freed += sz
                continue
        survivors.append((mtime, sz, rf))

    total_rem = sum(sz for _mt, sz, _p in survivors)
    limit = max(0, int(max_proxy_bytes))
    if total_rem > limit:
        for _mt, sz, rf in survivors:
            if total_rem <= limit:
                break
            if _remove_file_safe(rf, use_recycle_bin=use_recycle_bin):
                removed += 1
                freed += sz
                total_rem -= sz

    return {
        "removed_files": removed,
        "freed_bytes": freed,
        "freed_mb": round(freed / (1024.0 * 1024.0), 2),
        "remaining_bytes": max(0, total_rem),
    }


def _bucket_defs(ws: Path) -> list[dict[str, Any]]:
    return [
        {
            "id": "youvilizer_raw",
            "label": "Tutorial Raw Source Videos (youvilizer/CapCut/_raw)",
            "path": ws / "youvilizer" / "CapCut" / "_raw",
            "description": "Downloaded raw reference videos (notes & JSON scripts preserved).",
            "exts": _CLEANABLE_BINARY_EXTS,
            "default_checked": True,
        },
        {
            "id": "youvilizer_frames",
            "label": "Extracted Tutorial Frames (youvilizer/CapCut/_frames)",
            "path": ws / "youvilizer" / "CapCut" / "_frames",
            "description": "Cached PNG keyframe inspection screenshots from tutorial downloads.",
            "exts": {".png", ".jpg", ".jpeg", ".webp"},
            "default_checked": True,
        },
        {
            "id": "youvilizer_samples",
            "label": "Reference Video Pack (youvilizer/CapCut/Anmol_type)",
            "path": ws / "youvilizer" / "CapCut" / "Anmol_type",
            "description": "Bulk sample reel MP4/MOV clips (markdown notes kept untouched).",
            "exts": {".mp4", ".mov", ".mkv", ".webm", ".m4v"},
            "default_checked": False,
        },
        {
            "id": "output_renders",
            "label": "Temporary Rendered Exports (output/)",
            "path": ws / "output",
            "description": "Previously rendered intermediate MP4/PNG/WAV files in output/.",
            "exts": _CLEANABLE_BINARY_EXTS,
            "default_checked": False,
        },
        {
            "id": "studio_cache",
            "label": "Studio Preview & Waveform Cache (_studio_cache/)",
            "path": ws / "_studio_cache",
            "description": "Re-generatable proxy frames, loop previews, and decoded WAVs.",
            "exts": _CLEANABLE_BINARY_EXTS,
            "default_checked": True,
        },
    ]


def scan_storage_buckets(workspace_root: Path | None = None) -> list[dict[str, Any]]:
    """Measure cleanable disk footprint per workspace bucket without touching code, .venv, or input/."""
    ws = Path(workspace_root) if workspace_root else Path(__file__).resolve().parent
    out: list[dict[str, Any]] = []
    for spec in _bucket_defs(ws):
        bpath: Path = spec["path"]
        exts: set[str] = spec["exts"]
        files: list[Path] = []
        total_bytes = 0
        if bpath.is_dir():
            for f in bpath.rglob("*"):
                if not f.is_file() or _is_under_protected_root(f):
                    continue
                if f.suffix.lower() not in exts:
                    continue
                try:
                    total_bytes += int(f.stat().st_size)
                    files.append(f)
                except OSError:
                    continue
        files.sort(key=lambda p: p.stat().st_size if p.exists() else 0, reverse=True)
        out.append(
            {
                "id": spec["id"],
                "label": spec["label"],
                "path": str(bpath),
                "description": spec["description"],
                "file_count": len(files),
                "bytes": total_bytes,
                "mb": round(total_bytes / (1024.0 * 1024.0), 2),
                "sample_files": [p.name for p in files[:5]],
                "default_checked": bool(spec["default_checked"]),
            }
        )
    return out


def clean_storage_bucket(
    bucket_id: str,
    workspace_root: Path | None = None,
    *,
    use_recycle_bin: bool = True,
) -> dict[str, Any]:
    """Safely remove cleanable media files inside a whitelisted bucket (Recycle Bin on Windows)."""
    ws = Path(workspace_root) if workspace_root else Path(__file__).resolve().parent
    spec = next((b for b in _bucket_defs(ws) if b["id"] == bucket_id), None)
    if spec is None:
        raise ValueError(f"Unknown storage bucket: {bucket_id!r}")
    bpath: Path = spec["path"]
    exts: set[str] = spec["exts"]
    removed = 0
    freed = 0
    errors = 0
    if bpath.is_dir():
        for f in list(bpath.rglob("*")):
            if not f.is_file() or _is_under_protected_root(f):
                continue
            if f.suffix.lower() not in exts:
                continue
            try:
                sz = int(f.stat().st_size)
            except OSError:
                sz = 0
            if _remove_file_safe(f, use_recycle_bin=use_recycle_bin):
                removed += 1
                freed += sz
            else:
                errors += 1
    return {
        "bucket_id": bucket_id,
        "removed_files": removed,
        "freed_bytes": freed,
        "freed_mb": round(freed / (1024.0 * 1024.0), 2),
        "errors": errors,
    }
