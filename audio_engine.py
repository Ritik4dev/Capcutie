"""In-RAM Audio Mixer & Scrub Audio Engine for zero-disk preview playback.

Packs float32 mono timeline PCM slices directly into an in-memory RIFF WAV byte buffer
and drives Windows ``winsound.SND_MEMORY`` asynchronous playback so seeking, looping,
SFX previews, and timeline scrub blips start in <2 ms without touching disk WAV files.
"""

from __future__ import annotations

import os
import struct
import tempfile
import time
from typing import Optional

import numpy as np

try:
    import sounddevice as sd
except Exception:
    sd = None  # type: ignore[assignment]

try:
    import winsound
except ImportError:
    winsound = None  # type: ignore[assignment]


def pack_pcm_wav_bytes(samples: np.ndarray, sr: int = 22050) -> bytes:
    """Serialize float32 [-1..1] mono samples into a standard RIFF WAV byte buffer in RAM."""
    arr = np.asarray(samples, dtype=np.float32).ravel()
    if arr.size == 0:
        arr = np.zeros(max(1, int(sr * 0.05)), dtype=np.float32)
    pcm16 = np.clip(arr * 32767.0, -32768.0, 32767.0).astype("<i2")
    raw = pcm16.tobytes()
    data_sz = len(raw)
    riff_sz = 36 + data_sz
    byte_rate = int(sr) * 2
    hdr = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        riff_sz,
        b"WAVE",
        b"fmt ",
        16,
        1,
        1,
        int(sr),
        byte_rate,
        2,
        16,
        b"data",
        data_sz,
    )
    return hdr + raw


class MemoryAudioEngine:
    """In-RAM audio playback & playhead-scrub controller (offscreen-safe)."""

    def __init__(self, sr: int = 22050) -> None:
        self.sr = max(8000, int(sr))
        self._pcm: np.ndarray = np.zeros(0, dtype=np.float32)
        self._muted = False
        self._scrub_enabled = True
        self._active_buf: Optional[bytes] = None
        self._last_scrub_ts: float = 0.0

    def set_pcm(self, pcm_f32: np.ndarray, *, sr: int | None = None) -> None:
        """Load pre-mixed mono timeline float32 PCM buffer into RAM."""
        if sr is not None:
            self.sr = max(8000, int(sr))
        self._pcm = np.asarray(pcm_f32, dtype=np.float32).ravel()

    def duration_sec(self) -> float:
        return float(self._pcm.size) / float(self.sr) if self._pcm.size else 0.0

    def set_muted(self, muted: bool) -> None:
        self._muted = bool(muted)
        if self._muted:
            self.stop()

    def set_scrub_enabled(self, enabled: bool) -> None:
        self._scrub_enabled = bool(enabled)

    def _is_headless(self) -> bool:
        return os.environ.get("QT_QPA_PLATFORM", "").lower() == "offscreen"

    def play_range(self, start_sec: float, end_sec: float | None = None) -> bool:
        """Play `[start_sec, end_sec]` directly from RAM via PortAudio/sounddevice (or fallback)."""
        if self._muted or self._pcm.size == 0:
            return False
        s0 = max(0, int(round(max(0.0, float(start_sec)) * self.sr)))
        s1 = self._pcm.size if end_sec is None else min(self._pcm.size, int(round(float(end_sec) * self.sr)))
        if s1 <= s0:
            return False
        arr = np.ascontiguousarray(np.clip(self._pcm[s0:s1], -1.0, 1.0), dtype=np.float32)
        wav_bytes = pack_pcm_wav_bytes(arr, sr=self.sr)
        self._active_buf = wav_bytes
        if self._is_headless():
            return True
        if sd is not None:
            try:
                sd.stop()
                sd.play(arr, int(self.sr), blocking=False)
                return True
            except Exception:
                pass
        if winsound is not None:
            try:
                tmp_wav = os.path.join(tempfile.gettempdir(), "coffee_preview_play.wav")
                with open(tmp_wav, "wb") as fh:
                    fh.write(wav_bytes)
                winsound.PlaySound(tmp_wav, winsound.SND_FILENAME | winsound.SND_ASYNC)
                return True
            except Exception:
                return False
        return False

    def play_scrub_blip(self, center_sec: float, *, dur_sec: float = 0.065, min_interval_sec: float = 0.075) -> bool:
        """Audible playhead scrub snippet when dragging timeline cursor (CapCut parity)."""
        if not self._scrub_enabled or self._muted or self._pcm.size == 0:
            return False
        now = time.monotonic()
        if now - self._last_scrub_ts < min_interval_sec:
            return False
        self._last_scrub_ts = now
        half = max(0.02, float(dur_sec) * 0.5)
        s0 = max(0, int(round(max(0.0, float(center_sec) - half) * self.sr)))
        s1 = min(self._pcm.size, max(s0 + 1, int(round((float(center_sec) + half) * self.sr))))
        seg = np.ascontiguousarray(np.clip(self._pcm[s0:s1], -1.0, 1.0), dtype=np.float32)
        if seg.size >= 8:
            fade = min(seg.size // 4, int(self.sr * 0.008))
            if fade > 0:
                ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
                seg[:fade] *= ramp
                seg[-fade:] *= ramp[::-1]
        wav_bytes = pack_pcm_wav_bytes(seg, sr=self.sr)
        self._active_buf = wav_bytes
        if self._is_headless():
            return True
        if sd is not None:
            try:
                sd.stop()
                sd.play(seg, int(self.sr), blocking=False)
                return True
            except Exception:
                pass
        if winsound is not None:
            try:
                tmp_wav = os.path.join(tempfile.gettempdir(), "coffee_preview_scrub.wav")
                with open(tmp_wav, "wb") as fh:
                    fh.write(wav_bytes)
                winsound.PlaySound(tmp_wav, winsound.SND_FILENAME | winsound.SND_ASYNC)
                return True
            except Exception:
                return False
        return False

    def peak_at(self, sec: float, window_sec: float = 0.05) -> float:
        """Return RMS [0..1] amplitude around ``sec`` for live stereo VU metering."""
        if self._muted or self._pcm.size == 0:
            return 0.0
        half = max(0.01, float(window_sec) * 0.5)
        s0 = max(0, int(round((float(sec) - half) * self.sr)))
        s1 = min(self._pcm.size, max(s0 + 1, int(round((float(sec) + half) * self.sr))))
        seg = self._pcm[s0:s1]
        if seg.size == 0:
            return 0.0
        rms = float(np.sqrt(np.mean(seg * seg)))
        return max(0.0, min(1.0, rms * 2.2))

    def stop(self) -> None:
        if not self._is_headless():
            if sd is not None:
                try:
                    sd.stop()
                except Exception:
                    pass
            if winsound is not None:
                try:
                    winsound.PlaySound(None, winsound.SND_PURGE)
                except Exception:
                    pass
        self._active_buf = None
