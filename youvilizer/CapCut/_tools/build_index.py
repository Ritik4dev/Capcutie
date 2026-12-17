#!/usr/bin/env python3
"""Build CapCut/README.md — full channel index + status of every breakdown doc."""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
META = os.path.join(ROOT, "_meta")
DOCS = os.path.join(ROOT, "tutorials")

data = json.load(open(os.path.join(META, "manifest.json"), encoding="utf-8"))
docs = {}
if os.path.isdir(DOCS):
    for f in os.listdir(DOCS):
        if f.endswith(".md"):
            docs[f] = "tutorials/" + f


def doc_for(vid):
    for f, rel in docs.items():
        if f.startswith(vid):
            return rel
    return None


def clean(t):
    t = re.sub(r"#\S+", "", t)
    t = re.sub(r"\s+", " ", t).strip() or "(untitled)"
    return t.replace("|", "/")


groups = [
    ("tutorial", "Tutorial videos (he explains the steps)"),
    ("demo", "Demo / effect showcases"),
    ("other", "Other CapCut-related clips"),
    ("ai-prompt", "AI / prompt videos (not CapCut UI tutorials)"),
    ("not-capcut", "Not editing content (travel, festival, hashtag posts)"),
]

lines = []
lines.append("# CapCut Tutorial Library — @Reelmastery-4K shorts\n")
total = len(data)
dl = sum(1 for r in data if r.get("file"))
analyzed = sum(1 for r in data if doc_for(r["id"]))
lines.append("Source channel: [@Reelmastery-4K](https://www.youtube.com/@Reelmastery-4K/shorts) · "
             "Shorts indexed: **%d** · downloaded locally: **%d** · written breakdowns: **%d**\n"
             % (total, dl, analyzed))
lines.append("""## What is in here

| Folder | Contents |
|---|---|
| `tutorials/` | One written breakdown per video: what the effect is, the timeline layout, click-by-click steps (real button / panel names), settings values, timing map, common mistakes |
| `_raw/` | The downloaded short itself (`<videoID>.<ext>`) |
| `_frames/<videoID>/` | 12-frame contact sheet (`sheet_1.jpg`) + final-look thumbnail used for the analysis |
| `_meta/manifest.json` | Machine-readable list: id, title, bucket, duration, file, sheet |
| `_meta/index.csv` | Same as CSV |
| `_tools/` | The pipeline: `pipeline.py` (classify → download → frames), `next_batch.py`, `build_index.py` |

Re-run or extend: `py -3 CapCut/_tools/pipeline.py download` then `frames`, then
`py -3 CapCut/_tools/build_index.py`.

## How to read a breakdown

Each file follows the same shape so you can copy a project by following it top to bottom:
source link → what the effect is → assets → timeline blueprint → numbered steps → settings
table → traps. Panel names are the ones on screen in CapCut mobile (Cutout, Chroma key,
Mask, Splice, Graphs, Arrange layers…).

""")

for key, label in groups:
    rows = [r for r in data if r["bucket"] == key]
    lines.append("### %s (%d)\n" % (label, len(rows)))
    if key in ("not-capcut", "ai-prompt"):
        for r in rows:
            lines.append("- [%s](https://www.youtube.com/shorts/%s) — `%s`"
                         % (clean(r["title"]), r["id"], r["id"]))
        lines.append("")
        continue
    lines.append("| # | Video | Length | Breakdown | Frame sheet |")
    lines.append("|---|---|---|---|---|")
    for i, r in enumerate(rows, 1):
        d = doc_for(r["id"])
        link = "[%s](%s)" % (clean(r["title"])[:70], d) if d else "— (queued)"
        sheet = "`_frames/%s/sheet_1.jpg`" % r["id"] if r.get("sheet") else "—"
        lines.append("| %d | [%s](https://www.youtube.com/shorts/%s) | %ss | %s | %s |"
                     % (i, clean(r["title"])[:70], r["id"],
                        int(r["duration"] or 0), link, sheet))
    lines.append("")

lines.append("""## Method / limits

- Videos were downloaded with `yt-dlp` at up to 1080p; the frame analysis is based on a
  12-frame contact sheet per short plus the burned-in English step captions the creator
  overlays on every tutorial.
- The channel's narration is Hindi and YouTube exposes **no captions** for these shorts, so
  steps are reconstructed from the on-screen UI and captions, not from a transcript.
- Where a slider value is not legible in the frames, the file says so and gives the usual
  CapCut default instead of inventing a number.
- All clips and breakdowns are for personal study of the channel's own work. Credit the
  creator (@Reelmastery-4K) if you reuse the techniques or footage.
""")

open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8").write("\n".join(lines))
print("README.md written | videos:", total, "| downloaded:", dl, "| docs:", analyzed)
