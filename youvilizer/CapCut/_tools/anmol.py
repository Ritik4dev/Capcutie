#!/usr/bin/env python3
"""@Anmol_type pipeline: download (with captions) -> frames -> transcript digest.

    py -3 CapCut/_tools/anmol.py download
    py -3 CapCut/_tools/anmol.py frames
    py -3 CapCut/_tools/anmol.py transcript
    py -3 CapCut/_tools/anmol.py manifest
"""
import glob
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "Anmol_type")
RAW = os.path.join(BASE, "_raw")
META = os.path.join(BASE, "_meta")
FRAMES = os.path.join(BASE, "_frames")
SUB = os.path.join(META, "subs")
TX = os.path.join(META, "transcript")


def ids():
    out = []
    for line in open(os.path.join(META, "index.txt"), encoding="utf-8"):
        line = line.strip()
        if line:
            out.append(line.split("|")[0])
    return out


def download():
    os.makedirs(RAW, exist_ok=True)
    os.makedirs(SUB, exist_ok=True)
    for i, vid in enumerate(ids(), 1):
        media = [f for f in glob.glob(os.path.join(RAW, vid + ".*"))
                 if f.endswith((".mp4", ".mkv", ".webm"))]
        if media:
            print("[%d] skip %s" % (i, vid), flush=True)
            continue
        print("[%d] fetch %s" % (i, vid), flush=True)
        subprocess.run(
            [sys.executable, "-m", "yt_dlp",
             "-f", "135/136/18/bestvideo*/best",
             "--no-playlist", "--retries", "5", "--skip-download".replace("--skip-download", "--ignore-errors"), "--no-progress",
             "--write-auto-subs", "--sub-langs", "en-orig,en,hi",
             "--sub-format", "vtt", "--convert-subs", "vtt",
             "-o", os.path.join(RAW, "%(id)s.%(ext)s"),
             "https://www.youtube.com/watch?v=" + vid],
            capture_output=True, text=True)


def clean_vtt(path):
    """Turn a rolling auto-caption VTT into timestamped lines.

    Auto captions repeat the previous line in every cue, so each cue only
    contributes the words it adds; cues are merged into ~18-word lines.
    """
    text = open(path, encoding="utf-8", errors="ignore").read()
    cues = []
    cur = None
    for ln in text.splitlines():
        if "-->" in ln:
            try:
                start = ln.split(" --> ")[0].split(":")
                secs = int(start[0]) * 3600 + int(start[1]) * 60 + float(start[2].replace(",", "."))
            except Exception:
                secs = 0.0
            cur = [secs, []]
            cues.append(cur)
            continue
        if cur is None:
            continue
        ln = re.sub(r"<[^>]+>", "", ln).strip()
        if not ln or ln.startswith("WEBVTT") or ln.startswith("Kind:") or ln.startswith("Language:"):
            continue
        cur[1].append(ln)

    out = []
    prev = ""
    for secs, parts in cues:
        words = " ".join(parts)
        if not words:
            continue
        if prev and words == prev:
            continue
        if prev and words.startswith(prev):
            add = words[len(prev):].strip()
        else:
            add = words
        prev = words
        if not add:
            continue
        if out and out[-1][1].endswith(add):
            continue
        out.append([secs, add])

    # merge into readable lines with the time of their first word
    lines = []
    buf, t0, count = [], None, 0
    for secs, add in out:
        if t0 is None:
            t0 = secs
        buf.append(add)
        count += len(add.split())
        if count >= 18:
            lines.append("[%d:%02d] %s" % (int(t0) // 60, int(t0) % 60, " ".join(buf)))
            buf, t0, count = [], None, 0
    if buf:
        lines.append("[%d:%02d] %s" % (int(t0) // 60, int(t0) % 60, " ".join(buf)))
    return "\n".join(lines)


def transcript():
    os.makedirs(TX, exist_ok=True)
    for vid in ids():
        dest = os.path.join(TX, vid + ".txt")
        if os.path.exists(dest):
            continue
        subs = sorted(glob.glob(os.path.join(RAW, vid + "*.vtt")))
        if not subs:
            print("no subs", vid, flush=True)
            continue
        # prefer english
        subs.sort(key=lambda p: (0 if ".en" in os.path.basename(p) else 1, len(p)))
        body = clean_vtt(subs[0])
        title = ""
        for line in open(os.path.join(META, "index.txt"), encoding="utf-8"):
            if line.startswith(vid + "|"):
                title = line.split("|")[-1].strip()
        with open(dest, "w", encoding="utf-8") as fh:
            fh.write("# %s\n%s\n\n%s\n" % (vid, title, body))
        print("transcript", vid, len(body.split()), "words", flush=True)


def frames():
    os.makedirs(FRAMES, exist_ok=True)
    for vid in ids():
        files = glob.glob(os.path.join(RAW, vid + ".*"))
        files = [f for f in files if f.endswith((".mp4", ".mkv", ".webm"))]
        if not files:
            print("no video", vid, flush=True)
            continue
        outdir = os.path.join(FRAMES, vid)
        os.makedirs(outdir, exist_ok=True)
        if os.path.exists(os.path.join(outdir, "sheet_2.jpg")):
            continue
        src = files[0]
        dur = float(subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", src]).decode().strip() or 0)
        n = 18
        step = max(dur / float(n), 1.0)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src,
                        "-vf", "fps=1/%.3f,scale=420:-1,tile=3x6:padding=3:margin=3" % step,
                        "-frames:v", "1", "-q:v", "3",
                        os.path.join(outdir, "sheet_1.jpg")], capture_output=True)
        # a second, denser sheet for the middle third (where the build usually happens)
        mid = max(dur / 3.0, 1.0)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(mid), "-i", src,
                        "-vf", "fps=1/%.3f,scale=420:-1,tile=3x6:padding=3:margin=3" % (mid / 18.0),
                        "-frames:v", "1", "-q:v", "3",
                        os.path.join(outdir, "sheet_2.jpg")], capture_output=True)
        print("frames", vid, "%.0fs" % dur, flush=True)


def manifest():
    rows = []
    for line in open(os.path.join(META, "index.txt"), encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        vid, dur, title = (line.split("|") + ["", ""])[:3]
        files = glob.glob(os.path.join(RAW, vid + ".*"))
        video = [f for f in files if f.endswith((".mp4", ".mkv", ".webm"))]
        rows.append({
            "id": vid, "title": title, "duration": dur,
            "file": os.path.relpath(video[0], BASE) if video else "",
            "sheet1": "Anmol_type/_frames/%s/sheet_1.jpg" % vid,
            "sheet2": "Anmol_type/_frames/%s/sheet_2.jpg" % vid,
            "transcript": "Anmol_type/_meta/transcript/%s.txt" % vid,
            "words": len(open(os.path.join(TX, vid + ".txt"), encoding="utf-8").read().split())
            if os.path.exists(os.path.join(TX, vid + ".txt")) else 0,
        })
    json.dump(rows, open(os.path.join(META, "manifest.json"), "w", encoding="utf-8"),
              indent=1, ensure_ascii=False)
    print("manifest:", len(rows), "videos,", sum(1 for r in rows if r["file"]),
          "downloaded,", sum(1 for r in rows if r["words"]), "with transcript")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "download"
    {"download": download, "frames": frames, "transcript": transcript,
     "manifest": manifest}[cmd]()
