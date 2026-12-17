#!/usr/bin/env python3
"""OCR the Anmol_type contact sheets (burned-in captions + panel names).

    py -3.12 CapCut/_tools/anmol_ocr.py [ids...]

Writes Anmol_type/_meta/ocr/<id>.txt as "t<x> <text>" lines, deduped and confidence-filtered.
"""
import glob
import os
import sys

from rapidocr_onnxruntime import RapidOCR

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "Anmol_type")
FRAMES = os.path.join(BASE, "_frames")
OUT = os.path.join(BASE, "_meta", "ocr")

engine = RapidOCR()


def read(path):
    res, _ = engine(path)
    rows = []
    for box, text, conf in (res or []):
        if conf < 0.55:
            continue
        text = text.strip()
        if len(text) < 2 or text.isdigit():
            continue
        y = min(p[1] for p in box)
        rows.append((round(y / 10.0), text))
    return sorted(rows)


def main():
    os.makedirs(OUT, exist_ok=True)
    ids = sys.argv[1:]
    if not ids:
        ids = [os.path.basename(os.path.dirname(p)) for p in sorted(glob.glob(os.path.join(FRAMES, "*", "sheet_1.jpg")))]
    for vid in ids:
        dest = os.path.join(OUT, vid + ".txt")
        if os.path.exists(dest):
            continue
        lines = []
        for sheet in sorted(glob.glob(os.path.join(FRAMES, vid, "sheet*.jpg"))):
            for t, text in read(sheet):
                lines.append("t%03d  %s" % (t, text))
        seen, keep = set(), []
        for ln in lines:
            key = ln.split("  ", 1)[-1].lower()
            if key in seen:
                continue
            seen.add(key)
            keep.append(ln)
        with open(dest, "w", encoding="utf-8") as fh:
            fh.write("# %s\n%s\n" % (vid, "\n".join(keep)))
        print("ocr", vid, len(keep), "lines", flush=True)


if __name__ == "__main__":
    main()
