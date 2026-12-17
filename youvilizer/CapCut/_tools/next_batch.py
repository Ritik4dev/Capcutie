#!/usr/bin/env python3
"""List videos that still need an analysis doc for the next batch."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
META = os.path.join(ROOT, "_meta")
DOCS = os.path.join(ROOT, "tutorials")

n = int(sys.argv[1]) if len(sys.argv) > 1 else 8
bucket = sys.argv[2] if len(sys.argv) > 2 else None

data = json.load(open(os.path.join(META, "manifest.json"), encoding="utf-8"))
docs = os.listdir(DOCS) if os.path.isdir(DOCS) else []
done = set(r["id"] for r in data if any(f.startswith(r["id"]) for f in docs))

order = {"tutorial": 0, "demo": 1, "other": 2, "ai-prompt": 3, "not-capcut": 4}
todo = [r for r in data
        if r.get("sheet") and r["id"] not in done
        and (bucket is None or r["bucket"] == bucket)]
todo.sort(key=lambda r: (order.get(r["bucket"], 9), -len(r["title"])))
for r in todo[:n]:
    print("%s|%s|%ss|%s" % (r["id"], r["bucket"], int(r["duration"] or 0), r["title"]))
print("--- remaining with sheets:", len(todo), "| docs written:", len(done))
