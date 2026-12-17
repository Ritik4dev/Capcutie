#!/usr/bin/env python3
"""Reelmastery-4K shorts -> CapCut tutorial library pipeline.

Stages:
  classify  : read _meta/shorts_raw.txt, bucket videos, write _meta/manifest.json
  download  : fetch all CapCut-bucket shorts into _raw/
  frames    : build a 12-frame contact sheet per video into _frames/<id>/
  manifest  : write _meta/manifest.json + _meta/index.csv
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
META = os.path.join(ROOT, "_meta")
RAW = os.path.join(ROOT, "_raw")
FRAMES = os.path.join(ROOT, "_frames")

CAPCUT_RE = re.compile(
    r"capcut|tutorial|transition|keyframe|key frame|mask|text|blur|intro|effect|"
    r"editing|edit\b|overlay|velocity|carousel|chroma|green ?screen|color grading|"
    r"colour|beat sync|cutout|freeze|speed ramp|motion|zoom|logo reveal|"
    r"kinetic typography|sfx|opacity|airplane|photo|reel",
    re.I,
)
TUTORIAL_RE = re.compile(
    r"how to|kaise|tutorial|step[- ]by[- ]step|ep[ .:]?\d|beginner|master|"
    r"explain|learn|tips|tricks|guide|lesson|part \d|series",
    re.I,
)
NOT_CAPCUT_RE = re.compile(
    r"jagannath|rathayatra|rath yatra|independence day|ganesh|ganapati|janmashtami|"
    r"krishna edit|sunset|sea |beach|deer|wildlife|tatasteel|rrb alp|panchayat|"
    r"saiyaara|travel|nature|ncc|train|puri|15august|bappamorya|godslove",
    re.I,
)
AI_PROMPT_RE = re.compile(r"prompt|google ?flow|chatgpt|ai photo|ai video|ai kids|ai baby|ai bike|ai dance|ai pari", re.I)


def load_raw():
    rows = []
    with open(os.path.join(META, "shorts_raw.txt"), encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if "|" not in line:
                continue
            vid, title = line.split("|", 1)
            rows.append({"id": vid.strip(), "title": title.strip()})
    return rows


def slugify(title, maxlen=60):
    t = re.sub(r"#\S+", " ", title)
    t = re.sub(r"[^\w\s-]", "", t, flags=re.UNICODE)
    t = re.sub(r"\s+", "-", t.strip()).strip("-").lower()
    return (t or "untitled")[:maxlen].strip("-")


def classify():
    os.makedirs(META, exist_ok=True)
    out = []
    for row in load_raw():
        title = row["title"]
        starts_hash = title.strip().startswith("#")
        if NOT_CAPCUT_RE.search(title) or starts_hash or len(title) < 6:
            bucket = "not-capcut"
        elif AI_PROMPT_RE.search(title):
            bucket = "ai-prompt"
        elif TUTORIAL_RE.search(title):
            bucket = "tutorial"
        elif CAPCUT_RE.search(title):
            bucket = "demo"
        else:
            bucket = "other"
        row["bucket"] = bucket
        row["slug"] = slugify(title)
        row["sheet"] = ""
        row["duration"] = None
        out.append(row)
    with open(os.path.join(META, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    counts = {}
    for r in out:
        counts[r["bucket"]] = counts.get(r["bucket"], 0) + 1
    print("classified:", counts, "total", len(out))


def manifest():
    path = os.path.join(META, "manifest.json")
    data = json.load(open(path, encoding="utf-8"))
    for r in data:
        vid = r["id"]
        existing = [f for f in os.listdir(RAW) if f.startswith(vid + ".")] if os.path.isdir(RAW) else []
        r["file"] = os.path.join("_raw", existing[0]) if existing else ""
        sheet_dir = os.path.join(FRAMES, vid)
        r["sheet"] = ""
        if os.path.isdir(sheet_dir):
            pngs = sorted(f for f in os.listdir(sheet_dir) if f.startswith("sheet"))
            if pngs:
                r["sheet"] = "_frames/%s/%s" % (vid, pngs[0])
        if r["file"] and r["duration"] is None:
            try:
                r["duration"] = float(subprocess.check_output(
                    ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                     "-of", "default=nw=1:nk=1", os.path.join(ROOT, r["file"])]
                ).decode().strip())
            except Exception:
                pass
    json.dump(data, open(path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    with open(os.path.join(META, "index.csv"), "w", encoding="utf-8") as fh:
        fh.write("id,bucket,duration,slug,title,sheet\n")
        for r in data:
            fh.write('%s,%s,%s,%s,"%s",%s\n' % (
                r["id"], r["bucket"], r["duration"], r["slug"],
                r["title"].replace('"', "'"), r["sheet"]))
    done = sum(1 for r in data if r["file"])
    sheets = sum(1 for r in data if r["sheet"])
    print("manifest ok | videos downloaded:", done, "| sheets:", sheets)


def download(which=("tutorial", "demo", "other")):
    data = json.load(open(os.path.join(META, "manifest.json"), encoding="utf-8"))
    ids = [r["id"] for r in data if r["bucket"] in which]
    os.makedirs(RAW, exist_ok=True)
    tmpl = os.path.join(RAW, "%(id)s.%(ext)s")
    for i, vid in enumerate(ids, 1):
        exists = [f for f in os.listdir(RAW) if f.startswith(vid + ".")]
        if exists:
            print("[%d/%d] skip %s" % (i, len(ids), vid), flush=True)
            continue
        print("[%d/%d] fetch %s" % (i, len(ids), vid), flush=True)
        cmd = [sys.executable, "-m", "yt_dlp",
               "-f", "bv*[height<=1080]+ba/b[height<=1080]",
               "--no-playlist", "--retries", "5", "--no-progress",
               "--sleep-requests", "0.4", "--sleep-interval", "0.2",
               "-o", tmpl, "https://www.youtube.com/shorts/" + vid]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            print("   FAIL", r.stderr.strip().splitlines()[-1:] or "", flush=True)


def frames():
    data = json.load(open(os.path.join(META, "manifest.json"), encoding="utf-8"))
    todo = [r for r in data if r["bucket"] in ("tutorial", "demo", "other")]
    for i, r in enumerate(todo, 1):
        vid = r["id"]
        files = [f for f in os.listdir(RAW) if f.startswith(vid + ".")] if os.path.isdir(RAW) else []
        if not files:
            print("[%d/%d] no file %s" % (i, len(todo), vid), flush=True)
            continue
        outdir = os.path.join(FRAMES, vid)
        os.makedirs(outdir, exist_ok=True)
        if os.path.exists(os.path.join(outdir, "sheet_1.jpg")):
            print("[%d/%d] sheet exists %s" % (i, len(todo), vid), flush=True)
            continue
        src = os.path.join(RAW, files[0])
        try:
            dur = float(subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=nw=1:nk=1", src]).decode().strip())
        except Exception:
            dur = 0.0
        step = max(dur / 12.0, 1.0)
        vf = ("fps=1/%.3f,scale=340:-1,tile=3x4:padding=4:margin=4" % step)
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vf", vf,
               "-frames:v", "1", "-q:v", "3", os.path.join(outdir, "sheet_1.jpg")]
        subprocess.run(cmd, capture_output=True)
        # a couple of wide single frames for the "final look"
        mode = "thumb"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(max(dur - 0.6, 0)),
                        "-i", src, "-frames:v", "1", "-vf", "scale=420:-1", "-q:v", "3",
                        os.path.join(outdir, mode + ".jpg")], capture_output=True)
        print("[%d/%d] sheet %s (%.1fs)" % (i, len(todo), vid, dur), flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "classify"
    if cmd == "classify":
        classify(); manifest()
    elif cmd == "download":
        download(tuple(sys.argv[2:]) or ("tutorial", "demo", "other"))
    elif cmd == "frames":
        frames(); manifest()
    elif cmd == "manifest":
        manifest()
    else:
        print(__doc__)
