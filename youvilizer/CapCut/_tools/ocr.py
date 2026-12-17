#!/usr/bin/env python3
"""OCR the burned-in step captions + UI labels of every short.

For each video: sample frames every STEP seconds (max MAX_FRAMES), OCR each frame,
drop static UI chrome and low-confidence noise, dedupe, and write
_meta/ocr/<id>.txt as a compact timeline of the words that actually appear.

Run with Python 3.12 (rapidocr-onnxruntime is installed there):
    py -3.12 CapCut/_tools/ocr.py [bucket ...]
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
META = os.path.join(ROOT, "_meta")
RAW = os.path.join(ROOT, "_raw")
FRAMES = os.path.join(ROOT, "_frames")
OCR = os.path.join(META, "ocr")
DOCS = os.path.join(ROOT, "tutorials")

STEP = float(os.environ.get("OCR_STEP", 1.2))
MAX_FRAMES = int(os.environ.get("OCR_MAX_FRAMES", 26))
SCALE = os.environ.get("OCR_SCALE", "620")
MIN_CONF = 0.62


def video_path(vid):
    for f in os.listdir(RAW):
        if f.startswith(vid + "."):
            return os.path.join(RAW, f)
    return None


import re

TC = re.compile(r"\b\d{1,2}:\d{2}\b")
DUR = re.compile(r"\b\d+(\.\d+)?s\b")
NUM = re.compile(r"^[\d\s:/.+-]+$")


def norm(s):
    s = " ".join(s.split())
    s = TC.sub(" ", s)
    s = DUR.sub(" ", s)
    s = " ".join(s.split())
    return s.strip(" .•·-—|")


def ocr_video(engine, path, vid):
    tmp = tempfile.mkdtemp(prefix="ocr_")
    out = os.path.join(tmp, "f%03d.png")
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", path,
             "-vf", "fps=1/%.2f,scale=%s:-1" % (STEP, SCALE),
             "-frames:v", str(MAX_FRAMES), out],
            capture_output=True, check=False)
        files = sorted(f for f in os.listdir(tmp) if f.endswith(".png"))
        rows = []
        for i, f in enumerate(files):
            res, _ = engine(os.path.join(tmp, f))
            texts = []
            for box, txt, conf in (res or []):
                if conf is None or float(conf) < MIN_CONF:
                    continue
                t = norm(txt)
                if len(t) < 3 or NUM.match(t):
                    continue
                texts.append(t)
            rows.append((i * STEP, texts))
        return rows
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def condense(rows):
    """Drop chrome that appears in most frames, dedupe consecutive repeats."""
    counts = {}
    for _, texts in rows:
        for t in set(texts):
            counts[t] = counts.get(t, 0) + 1
    n = max(len(rows), 1)
    static = {t for t, c in counts.items() if c >= max(3, n * 0.75)}

    out = []
    seen = set()
    for t_s, texts in rows:
        keep = [t for t in texts if t not in static and t not in seen]
        if not keep:
            continue
        for k in keep:
            seen.add(k)
        out.append("%4.1f  %s" % (t_s, " | ".join(keep)))
    return out


def main():
    buckets = sys.argv[1:] or ["tutorial"]
    data = json.load(open(os.path.join(META, "manifest.json"), encoding="utf-8"))
    docs = os.listdir(DOCS) if os.path.isdir(DOCS) else []
    os.makedirs(OCR, exist_ok=True)
    todo = [r for r in data
            if r["bucket"] in buckets
            and not any(f.startswith(r["id"]) for f in docs)
            and os.path.exists(os.path.join(OCR, r["id"] + ".txt")) is False]
    if os.environ.get("OCR_REVERSE"):
        todo.reverse()
    print("videos to OCR:", len(todo), flush=True)

    from rapidocr_onnxruntime import RapidOCR
    engine = RapidOCR()

    for i, r in enumerate(todo, 1):
        vid = r["id"]
        p = video_path(vid)
        if not p:
            print("[%d/%d] missing file %s" % (i, len(todo), vid), flush=True)
            continue
        rows = ocr_video(engine, p, vid)
        lines = condense(rows)
        header = "%s | %s | %ss" % (vid, r["title"], int(r["duration"] or 0))
        with open(os.path.join(OCR, vid + ".txt"), "w", encoding="utf-8") as fh:
            fh.write(header + "\n" + "\n".join(lines) + "\n")
        print("[%d/%d] %s -> %d text rows" % (i, len(todo), vid, len(lines)), flush=True)


if __name__ == "__main__":
    main()
