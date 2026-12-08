"""Serve the reframe analyze pipeline on a Modal GPU (optional).

Two entry points on one deployed app:
- `web` (`@modal.asgi_app`): the HTTP service — `GET /health`, `POST /analyze
  {source_url, start_sec, duration_sec, target_aspect, preset, asd}` -> crop-path JSON.
  For service consumers (point a URL at `/analyze`).
- `analyze_remote` (`@app.function`): the programmatic GPU entry that
  `reframe.analyze_video(..., modal=True)` calls via `Function.from_name(...).remote()`.

    pip install "reframe[modal,ml,asd]"
    modal token new
    modal deploy -m reframe.deploy.modal_app

The image (see image.py) runs the LOCAL reframe source, so a released install runs that
release and an edited checkout runs your edits.

Import-safety: at module scope this imports only `modal` + `reframe.deploy.image`
(itself modal-only). The heavy deps (reframe pipeline, torch, fastapi) are imported INSIDE
the container functions, and `import reframe` never pulls modal.
"""

import modal

from .image import LRASD_REPO, build_image

app = modal.App("reframe", image=build_image("lr-asd"))


@app.function(gpu="T4", timeout=900, scaledown_window=180, max_containers=5)
def analyze_remote(
    video: bytes,
    preset: str = "talking_head",
    aspect=(9, 16),
    use_face: bool = True,
    asd: str | None = "lr-asd",
    overrides: dict | None = None,
) -> dict:
    """Programmatic GPU entry: run the analyze pipeline on the T4 and return the crop
    dict. Called by `reframe.analyze_video(..., modal=True)` via
    `modal.Function.from_name("reframe", "analyze_remote").remote(...)`."""
    import os
    import sys
    import tempfile

    from reframe import analyze_video, get_backend

    repo = os.environ.get("LRASD_REPO", LRASD_REPO)
    backend = get_backend(asd, repo_path=repo, python_exe=sys.executable, offline=True) if asd else None
    fd, seg = tempfile.mkstemp(suffix=".mp4")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(video)
        cp = analyze_video(
            seg, preset=preset, aspect=tuple(aspect), use_face=use_face,
            asd_backend=backend, overrides=overrides,
        )
    finally:
        os.unlink(seg)
    return cp.to_dict()


@app.function(
    gpu="T4",
    timeout=900,
    scaledown_window=180,   # keep the GPU warm 3 min after the last clip (burst-friendly)
    max_containers=5,        # default 1 input/container -> each clip gets the whole T4
)
@modal.asgi_app()
def web():
    """The reframe analyze service: GET /health, POST /analyze."""
    import logging
    import os
    import subprocess
    import sys
    import tempfile
    import time

    from fastapi import FastAPI, HTTPException
    from pydantic import BaseModel
    from reframe import analyze_video, get_backend

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    log = logging.getLogger("reframe-modal")

    api = FastAPI(title="reframe (modal)")
    lrasd_repo = os.environ.get("LRASD_REPO", LRASD_REPO)

    class AnalyzeRequest(BaseModel):
        source_url: str
        start_sec: float = 0.0
        duration_sec: float | None = None
        target_aspect: list[int] = [9, 16]
        preset: str = "talking_head"
        asd: str | None = "lr-asd"

    @api.get("/health")
    def health() -> dict:
        import torch

        return {"ok": True, "lrasd_repo": lrasd_repo, "cuda": torch.cuda.is_available()}

    @api.post("/analyze")
    def analyze(req: AnalyzeRequest) -> dict:
        t0 = time.time()
        dur = f"{req.duration_sec:.1f}s" if req.duration_sec is not None else "to-end"
        log.info(
            "analyze start | aspect=%s preset=%s asd=%s start=%.1fs dur=%s",
            req.target_aspect, req.preset, req.asd, req.start_sec, dur,
        )

        backend = None
        if req.asd:
            backend = get_backend(
                req.asd, repo_path=lrasd_repo, python_exe=sys.executable, offline=True
            )

        with tempfile.TemporaryDirectory() as tmp:
            seg = os.path.join(tmp, "segment.mp4")
            cmd = ["ffmpeg", "-y", "-ss", str(req.start_sec), "-i", req.source_url]
            if req.duration_sec is not None:
                cmd += ["-t", str(req.duration_sec)]
            cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac",
                    seg, "-loglevel", "error"]
            log.info("trimming source segment (ffmpeg)...")
            t_trim = time.time()
            try:
                subprocess.run(cmd, check=True, capture_output=True, text=True)
            except subprocess.CalledProcessError as e:
                log.error("trim failed: %s", e.stderr[-1000:])
                raise HTTPException(502, f"could not fetch/trim source: {e.stderr[-1000:]}")
            log.info("trim done in %.1fs | running analyze...", time.time() - t_trim)

            t_an = time.time()
            try:
                path = analyze_video(
                    seg, preset=req.preset, aspect=tuple(req.target_aspect), asd_backend=backend
                )
            except Exception as e:
                log.exception("analyze failed")
                raise HTTPException(500, f"analyze failed: {type(e).__name__}: {e}")
            log.info("analyze done in %.1fs", time.time() - t_an)

        out = path.to_dict()
        out["elapsed_sec"] = round(time.time() - t0, 2)
        log.info("analyze complete | %d keyframes | total %.1fs",
                 len(out.get("keyframes", [])), out["elapsed_sec"])
        return out

    return api
