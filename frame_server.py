"""C-level PyAV Frame Server with bounded LRU RAM cache & sequential GOP lookahead.

Replaces slow ``cv2.VideoCapture.set(CAP_PROP_POS_MSEC)`` random keyframe seeks with
single-open PyAV decoding, sequential forward stepping inside the current GOP, and an
in-memory RGB24 LRU cache for sub-millisecond timeline scrubbing.
"""

from __future__ import annotations

from collections import OrderedDict
from pathlib import Path
import threading
from typing import Any

import av
import numpy as np


class FrameServer:
    """Thread-safe PyAV frame decoder with 180-frame LRU RAM cache."""

    def __init__(
        self,
        video_path: Path,
        *,
        max_cache_frames: int = 180,
        gop_step_limit: int = 24,
    ) -> None:
        self.video_path = Path(video_path)
        if not self.video_path.exists():
            raise FileNotFoundError(f"Video file not found: {self.video_path}")
        self.max_cache_frames = max(16, int(max_cache_frames))
        self.gop_step_limit = max(4, int(gop_step_limit))

        self._lock = threading.RLock()
        self._cache: OrderedDict[int, np.ndarray] = OrderedDict()
        self._container = av.open(str(self.video_path))
        self._stream = next((s for s in self._container.streams if s.type == "video"), None)
        if self._stream is None:
            self._container.close()
            raise RuntimeError(f"No video stream inside {self.video_path}")

        self._stream.thread_type = "AUTO"
        self.fps = float(self._stream.average_rate or self._stream.guessed_rate or 30.0)
        if self.fps <= 0.5:
            self.fps = 30.0
        self.width = int(self._stream.width or 540)
        self.height = int(self._stream.height or 960)
        self.time_base = self._stream.time_base
        if self._stream.duration is not None and self.time_base is not None:
            self.duration_sec = max(0.1, float(self._stream.duration * self.time_base))
        elif self._container.duration is not None:
            self.duration_sec = max(0.1, float(self._container.duration) / float(av.time_base))
        else:
            self.duration_sec = max(0.1, float(self._stream.frames or 30) / self.fps)

        self._decoder_iter = self._container.decode(self._stream)
        self._cursor_idx: int = -1
        self._last_frame: np.ndarray | None = None
        self._closed = False

    def time_to_index(self, sec: float) -> int:
        clamped = max(0.0, min(self.duration_sec, float(sec)))
        return max(0, int(round(clamped * self.fps)))

    def _put_cache(self, idx: int, rgb: np.ndarray) -> None:
        self._cache[idx] = rgb
        self._cache.move_to_end(idx)
        while len(self._cache) > self.max_cache_frames:
            self._cache.popitem(last=False)

    def _reset_iter_at_sec(self, target_sec: float) -> None:
        if self.time_base is not None and float(self.time_base) > 0:
            pts = max(0, int(target_sec / float(self.time_base)))
            self._container.seek(pts, stream=self._stream, backward=True, any_frame=False)
        else:
            self._container.seek(max(0, int(target_sec * float(av.time_base))), backward=True)
        self._decoder_iter = self._container.decode(self._stream)
        self._cursor_idx = -1

    def get_frame_by_index(self, target_idx: int) -> np.ndarray:
        """Return contiguous HxWx3 RGB uint8 numpy frame for ``target_idx``."""
        idx = max(0, int(target_idx))
        with self._lock:
            if self._closed:
                raise RuntimeError("FrameServer is already closed.")
            cached = self._cache.get(idx)
            if cached is not None:
                self._cache.move_to_end(idx)
                return cached

            if self._cursor_idx < 0 or idx < self._cursor_idx or (idx - self._cursor_idx) > self.gop_step_limit:
                target_sec = max(0.0, (idx / self.fps) - 0.02)
                self._reset_iter_at_sec(target_sec)

            chosen: np.ndarray | None = None
            for frame in self._decoder_iter:
                if frame.pts is not None and self.time_base is not None:
                    f_sec = float(frame.pts * self.time_base)
                    f_idx = max(0, int(round(f_sec * self.fps)))
                else:
                    f_idx = self._cursor_idx + 1
                self._cursor_idx = f_idx

                if abs(f_idx - idx) <= 3 or f_idx == idx:
                    arr = frame.to_ndarray(format="rgb24")
                    self._put_cache(f_idx, arr)
                    self._last_frame = arr
                    if f_idx >= idx:
                        chosen = arr
                        break
                elif f_idx > idx:
                    arr = frame.to_ndarray(format="rgb24")
                    self._put_cache(f_idx, arr)
                    self._last_frame = arr
                    chosen = arr
                    break

            if chosen is not None:
                self._put_cache(idx, chosen)
                return chosen
            if self._last_frame is not None:
                return self._last_frame
            return np.zeros((max(2, self.height), max(2, self.width), 3), dtype=np.uint8)

    def get_frame(self, sec: float) -> tuple[np.ndarray, int]:
        """Return ``(rgb_uint8_frame, frame_index)`` at source timestamp ``sec``."""
        idx = self.time_to_index(sec)
        return self.get_frame_by_index(idx), idx

    def cache_size(self) -> int:
        with self._lock:
            return len(self._cache)

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._closed = True
                try:
                    self._container.close()
                except Exception:
                    pass
                self._cache.clear()


def extract_slice_frames_pyav(
    media_path: Path,
    segments: list[dict[str, Any]],
    start_sec: float,
    duration_sec: float,
    *,
    max_width: int = 540,
    fps: float = 20.0,
    proxy_path: Path | None = None,
) -> list[np.ndarray]:
    """Fast C-level frame slice extraction via PyAV FrameServer (zero cv2 seeks)."""
    src = Path(proxy_path) if (proxy_path and Path(proxy_path).exists()) else Path(media_path)
    srv = FrameServer(src)
    n_frames = max(2, int(round(max(0.25, float(duration_sec)) * float(fps))))
    out: list[np.ndarray] = []
    segs = segments or []
    try:
        for i in range(n_frames):
            t_tl = float(start_sec) + i / float(fps)
            t_src = t_tl
            for seg in segs:
                tr = seg.get("target_timerange") or {}
                sr_tr = seg.get("source_timerange") or tr
                tl0 = int(tr.get("start", 0)) / 1_000_000.0
                tdur = int(tr.get("duration", 0)) / 1_000_000.0
                if tl0 <= t_tl <= tl0 + tdur + 1e-4:
                    sdur = int(sr_tr.get("duration", 0)) / 1_000_000.0
                    s0 = int(sr_tr.get("start", 0)) / 1_000_000.0
                    spd = (sdur / tdur) if tdur > 0 else 1.0
                    t_src = max(0.0, s0 + (t_tl - tl0) * spd)
                    break
            rgb, _ = srv.get_frame(t_src)
            if max_width and rgb.shape[1] > int(max_width):
                import cv2
                sc = float(max_width) / float(rgb.shape[1])
                nw = max(2, (int(round(rgb.shape[1] * sc)) // 2) * 2)
                nh = max(2, (int(round(rgb.shape[0] * sc)) // 2) * 2)
                rgb = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_AREA)
            out.append(rgb)
    finally:
        srv.close()
    return out
