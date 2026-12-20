"""Coffee — CapCut Studio Universal AI CLI & Control Bus (`coffee_cli.py`).

Allows any external AI agent, automation script, or power user to inspect drafts,
transcribe audio (including Hinglish), add multi-line captions, place FX with
relativity scaling & compound grouping, trigger any of 202 tutorial recipes,
edit layer properties/keyframes/masks, undo/redo, and export MP4 — all via
deterministic JSON-returning subcommands.

Usage:
  .\\.venv\\Scripts\\python.exe coffee_cli.py --describe-ai
  .\\.venv\\Scripts\\python.exe coffee_cli.py inspect-draft --draft "<path>"
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import body_tracker as bt
import capcut_automator as auto_eng
import capcut_draft_ops as ops
import capcut_tutorials as tutorials
import studio_preview as sprev

AI_SCHEMA: dict[str, Any] = {
    "app": "Coffee — CapCut Studio",
    "version": "3.0.0",
    "cli": "coffee_cli.py",
    "python_interpreter": r".\.venv\Scripts\python.exe",
    "invariants": [
        "Always read/write CapCut drafts through capcut_draft_ops._load_draft_json/_save_draft_json.",
        "Never mutate a .locked draft directly while CapCut holds it open; pass --auto-reload or close draft.",
        "Canvas coordinates: X in [-1.0, 1.0] (left->right), Y in [-1.0, 1.0] (bottom->top).",
        "Multi-layer FX (orbit, fan-build, carousel-spin, noise) are grouped as Compound FX in _studio_backups/compounds.json.",
    ],
    "commands": {
        "list-drafts": {"args": ["--drafts-root"], "desc": "List CapCut & standalone drafts with paths and duration."},
        "create-draft": {"args": ["--video", "--name", "--drafts-root"], "desc": "Create a new standalone or CapCut draft from a video file."},
        "inspect-draft": {"args": ["--draft"], "desc": "Inspect tracks, duration, editable layers, and compound FX groups."},
        "transcribe": {"args": ["--draft", "--language (auto|hinglish|hi|en|es)", "--max-words", "--max-dur", "--pause-gap"], "desc": "Transcribe draft audio with faster-whisper into SRT cues."},
        "apply-captions": {"args": ["--draft", "--preset", "--srt", "--lines (1..3)", "--language", "--body-mode", "--apply-all"], "desc": "Apply editable animated TS Captions (1-3 lines/cue, Hinglish, body tracking) to draft."},
        "add-text": {"args": ["--draft", "--text", "--start", "--end", "--x", "--y", "--size", "--color", "--border-color", "--glow-color"], "desc": "Insert an editable CapCut TextSegment onto the timeline."},
        "analyze-target": {"args": ["--video", "--time", "--target x,y"], "desc": "Compute face/subject frame relativity ratio & target coordinates at a timestamp."},
        "apply-fx": {"args": ["--draft", "--fx", "--start", "--end", "--text", "--target x,y", "--relativity-auto", "--master-size", "--time-scale", "--keep-existing"], "desc": "Apply editable Compound FX (orbit, fan-build, carousel-spin, zoom, glow, etc.)."},
        "apply-sfx": {"args": ["--draft", "--sound-id", "--time", "--volume"], "desc": "Place a WAV sound effect cue on a dedicated audio track."},
        "list-tutorials": {"args": ["--query", "--runnable-only"], "desc": "Search all 202 CapCut & @Anmol_type & Youvilizer tutorial recipes."},
        "apply-tutorial": {"args": ["--draft", "--id", "--start", "--duration"], "desc": "Execute a tutorial automation recipe on the target draft."},
        "edit-layer": {"args": ["--draft", "--segment-id", "--patch-json"], "desc": "Mutate transform, text, font, stroke/glow, alpha, timing of a layer."},
        "keyframe": {"args": ["--draft", "--prop (MaskFeather|x|y|uniform_scale|rotation|alpha)", "--points-json", "--segment-id"], "desc": "Write keyframe curve points onto a segment."},
        "undo": {"args": ["--draft"], "desc": "Undo last mutation snapshot (including compounds.json)."},
        "redo": {"args": ["--draft"], "desc": "Redo undone snapshot."},
        "export": {"args": ["--draft", "--out", "--width", "--height", "--fps"], "desc": "Render and export composited MP4 via TimelineScene."},
    },
}


def _wrap_mutation(draft: Path, fn, *, auto_reload: bool = False):
    if auto_reload:
        return ops.run_with_safe_capcut_reload(draft, fn, auto_reload=True)
    return fn()


def _parse_xy(raw: str | None) -> tuple[float, float] | None:
    if not raw or "," not in raw:
        return None
    parts = [p.strip() for p in raw.split(",", 1)]
    return (float(parts[0]), float(parts[1]))


def run_cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="coffee_cli.py", description="Coffee — CapCut Studio Universal AI Control Bus")
    parser.add_argument("--describe-ai", action="store_true", help="Print full machine-readable JSON tool schema and exit")
    sub = parser.add_subparsers(dest="cmd")

    p_ld = sub.add_parser("list-drafts")
    p_ld.add_argument("--drafts-root", default="")

    p_cd = sub.add_parser("create-draft")
    p_cd.add_argument("--video", required=True)
    p_cd.add_argument("--name", required=True)
    p_cd.add_argument("--drafts-root", default="")

    p_id = sub.add_parser("inspect-draft")
    p_id.add_argument("--draft", required=True)

    p_tr = sub.add_parser("transcribe")
    p_tr.add_argument("--draft", required=True)
    p_tr.add_argument("--language", default="auto")
    p_tr.add_argument("--max-words", type=int, default=3)
    p_tr.add_argument("--max-dur", type=float, default=1.8)
    p_tr.add_argument("--pause-gap", type=float, default=0.35)

    p_ac = sub.add_parser("apply-captions")
    p_ac.add_argument("--draft", required=True)
    p_ac.add_argument("--preset", default="TS Hormozi Bold")
    p_ac.add_argument("--srt", default="")
    p_ac.add_argument("--lines", type=int, default=1)
    p_ac.add_argument("--language", default="auto")
    p_ac.add_argument("--body-mode", default="standard_overlay")
    p_ac.add_argument("--apply-all", action="store_true", default=True)
    p_ac.add_argument("--auto-reload", action="store_true")

    p_at = sub.add_parser("add-text")
    p_at.add_argument("--draft", required=True)
    p_at.add_argument("--text", required=True)
    p_at.add_argument("--start", type=float, default=0.0)
    p_at.add_argument("--end", type=float, default=3.0)
    p_at.add_argument("--x", type=float, default=0.0)
    p_at.add_argument("--y", type=float, default=0.0)
    p_at.add_argument("--size", type=float, default=10.5)
    p_at.add_argument("--color", default="#FFFFFF")
    p_at.add_argument("--border-color", default="#0F0F0F")
    p_at.add_argument("--glow-color", default="")
    p_at.add_argument("--auto-reload", action="store_true")

    p_rel = sub.add_parser("analyze-target")
    p_rel.add_argument("--video", required=True)
    p_rel.add_argument("--time", type=float, default=0.0)
    p_rel.add_argument("--target", default="0.0,0.15")

    p_fx = sub.add_parser("apply-fx")
    p_fx.add_argument("--draft", required=True)
    p_fx.add_argument("--fx", default="orbit")
    p_fx.add_argument("--start", type=float, default=1.0)
    p_fx.add_argument("--end", type=float, default=4.0)
    p_fx.add_argument("--text", default="")
    p_fx.add_argument("--target", default="")
    p_fx.add_argument("--relativity-auto", action="store_true")
    p_fx.add_argument("--master-size", type=float, default=1.0)
    p_fx.add_argument("--time-scale", type=float, default=1.0)
    p_fx.add_argument("--keep-existing", action="store_true")
    p_fx.add_argument("--auto-reload", action="store_true")

    p_sfx = sub.add_parser("apply-sfx")
    p_sfx.add_argument("--draft", required=True)
    p_sfx.add_argument("--sound-id", required=True)
    p_sfx.add_argument("--time", type=float, default=0.5)
    p_sfx.add_argument("--volume", type=float, default=0.8)
    p_sfx.add_argument("--auto-reload", action="store_true")

    p_lt = sub.add_parser("list-tutorials")
    p_lt.add_argument("--query", default="")
    p_lt.add_argument("--runnable-only", action="store_true")

    p_atut = sub.add_parser("apply-tutorial")
    p_atut.add_argument("--draft", required=True)
    p_atut.add_argument("--id", required=True)
    p_atut.add_argument("--start", type=float, default=0.0)
    p_atut.add_argument("--duration", type=float, default=3.0)
    p_atut.add_argument("--auto-reload", action="store_true")

    p_el = sub.add_parser("edit-layer")
    p_el.add_argument("--draft", required=True)
    p_el.add_argument("--segment-id", required=True)
    p_el.add_argument("--patch-json", required=True)

    p_kf = sub.add_parser("keyframe")
    p_kf.add_argument("--draft", required=True)
    p_kf.add_argument("--prop", required=True)
    p_kf.add_argument("--points-json", required=True)
    p_kf.add_argument("--segment-id", default="")

    p_un = sub.add_parser("undo")
    p_un.add_argument("--draft", required=True)

    p_re = sub.add_parser("redo")
    p_re.add_argument("--draft", required=True)

    p_ex = sub.add_parser("export")
    p_ex.add_argument("--draft", required=True)
    p_ex.add_argument("--out", required=True)
    p_ex.add_argument("--width", type=int, default=1080)
    p_ex.add_argument("--height", type=int, default=0)
    p_ex.add_argument("--fps", type=float, default=30.0)

    args = parser.parse_args(argv)
    if args.describe_ai:
        print(json.dumps({"ok": True, "schema": AI_SCHEMA}, indent=2))
        return 0
    if not args.cmd:
        parser.print_help()
        return 2

    try:
        out: dict[str, Any] = {"ok": True, "cmd": args.cmd}
        if args.cmd == "list-drafts":
            root = Path(args.drafts_root) if args.drafts_root else ops.CAPCUT_DRAFTS_DIR
            drafts = ops.list_capcut_drafts(root)
            out["drafts"] = [{"name": d.name, "path": str(d.path), "duration_sec": getattr(d, "duration_sec", 0.0)} for d in drafts]
        elif args.cmd == "create-draft":
            root = Path(args.drafts_root) if args.drafts_root else ops.CAPCUT_DRAFTS_DIR
            dp = ops.create_draft_from_video(Path(args.video), args.name, drafts_root=root)
            out["draft"] = str(dp)
        elif args.cmd == "inspect-draft":
            dp = Path(args.draft)
            data = ops._load_draft_json(dp)
            tracks_summary = [
                {
                    "name": t.get("name"),
                    "type": t.get("type"),
                    "segment_count": len(t.get("segments") or []),
                    "segments": [
                        {
                            "id": s.get("id") or s.get("segment_id"),
                            "start_sec": round(float((s.get("target_timerange") or {}).get("start", 0)) / 1_000_000.0, 3),
                            "end_sec": round(
                                (float((s.get("target_timerange") or {}).get("start", 0)) + float((s.get("target_timerange") or {}).get("duration", 0))) / 1_000_000.0,
                                3,
                            ),
                        }
                        for s in (t.get("segments") or [])
                    ],
                }
                for t in (data.get("tracks") or [])
            ]
            out["duration_sec"] = round(float(data.get("duration", 0)) / 1_000_000.0, 3)
            out["tracks"] = tracks_summary
            out["compounds"] = ops.load_compound_fx_groups(dp)
        elif args.cmd == "transcribe":
            dp = Path(args.draft)
            cues, srt_p = ops.transcribe_to_srt_cues(
                dp,
                max_words=args.max_words,
                max_dur_sec=args.max_dur,
                pause_gap_sec=args.pause_gap,
                language=args.language,
            )
            out["count"] = len(cues)
            out["srt_path"] = str(srt_p)
            out["cues"] = [{"index": c.index, "start_sec": c.start_sec, "end_sec": c.end_sec, "text": c.text} for c in cues]
        elif args.cmd == "apply-captions":
            dp = Path(args.draft)
            if args.srt and Path(args.srt).exists():
                cues = ops.parse_srt_text(Path(args.srt).read_text(encoding="utf-8"))
            else:
                cues, _ = ops.transcribe_to_srt_cues(dp, language=args.language)
            cnt = _wrap_mutation(
                dp,
                lambda: ops.apply_captions_to_draft(
                    dp,
                    cues,
                    args.preset,
                    body_engagement=args.body_mode,
                    lines_per_cue=args.lines,
                    apply_to_all=bool(args.apply_all),
                ),
                auto_reload=args.auto_reload,
            )
            out["applied_cues"] = cnt
        elif args.cmd == "add-text":
            dp = Path(args.draft)
            res = _wrap_mutation(
                dp,
                lambda: ops.add_text_overlay_to_draft(
                    dp,
                    args.text,
                    args.start,
                    args.end,
                    pos_x=args.x,
                    pos_y=args.y,
                    size=args.size,
                    color_hex=args.color,
                    border_hex=args.border_color,
                    glow_color_hex=args.glow_color or None,
                ),
                auto_reload=args.auto_reload,
            )
            out["result"] = res
        elif args.cmd == "analyze-target":
            xy = _parse_xy(args.target)
            out["relativity"] = bt.analyze_frame_relativity(Path(args.video), time_sec=args.time, target_norm=xy)
        elif args.cmd == "apply-fx":
            dp = Path(args.draft)
            item: dict[str, Any] = {
                "fx": args.fx,
                "start": args.start,
                "end": args.end,
                "master_size": args.master_size,
                "time_scale": args.time_scale,
            }
            if args.text:
                item["text"] = args.text
            xy = _parse_xy(args.target)
            if xy is not None:
                item["target_anchor"] = list(xy)
            if args.relativity_auto:
                info = ops.get_primary_video_info(dp)
                if info.get("media_path") and Path(info["media_path"]).exists():
                    rel = bt.analyze_frame_relativity(Path(info["media_path"]), time_sec=args.start, target_norm=xy)
                    item["relativity_scale"] = rel.get("relativity_scale", 1.0)
                    out["relativity"] = rel
            mp4 = _wrap_mutation(
                dp,
                lambda: ops.apply_claude_effects_to_draft(
                    dp,
                    [item],
                    replace_existing=not bool(args.keep_existing),
                ),
                auto_reload=args.auto_reload,
            )
            out["output"] = str(mp4)
            out["compounds"] = ops.load_compound_fx_groups(dp)
        elif args.cmd == "apply-sfx":
            dp = Path(args.draft)
            n = _wrap_mutation(
                dp,
                lambda: ops.add_sfx_cues_to_draft(
                    dp,
                    [{"sound_id": args.sound_id, "moment_sec": args.time, "volume": args.volume}],
                    replace_existing=False,
                ),
                auto_reload=args.auto_reload,
            )
            out["placed"] = n
        elif args.cmd == "list-tutorials":
            q = args.query.strip().lower()
            items = []
            for t in tutorials.list_tutorials():
                st = str(t.get("status") or "executable")
                if args.runnable_only and st in ("manual", "reference-only"):
                    continue
                if q and q not in f"{t.get('id','')} {t.get('title','')} {t.get('source','')}".lower():
                    continue
                items.append({"id": t.get("id"), "title": t.get("title"), "status": st, "source": t.get("source")})
            out["count"] = len(items)
            out["tutorials"] = items
        elif args.cmd == "apply-tutorial":
            dp = Path(args.draft)
            recipe = tutorials.build_tutorial_recipe(args.id, start_sec=args.start, duration_sec=args.duration)
            res = _wrap_mutation(
                dp,
                lambda: auto_eng.execute_automation_recipe(dp, recipe),
                auto_reload=args.auto_reload,
            )
            out["result"] = res
        elif args.cmd == "edit-layer":
            dp = Path(args.draft)
            patch = json.loads(args.patch_json)
            out["layer"] = ops.update_draft_layer_properties(dp, args.segment_id, patch, save_undo=True)
        elif args.cmd == "keyframe":
            dp = Path(args.draft)
            pts = [(int(p[0]), float(p[1])) for p in json.loads(args.points_json)]
            sid = args.segment_id or None
            if args.prop.strip().lower() == "maskfeather":
                out["result"] = auto_eng.set_mask_keyframe(dp, 0, pts, layer_id=sid)
            else:
                out["result"] = auto_eng.set_clip_transform_keyframe(dp, 0, args.prop, pts, layer_id=sid)
        elif args.cmd == "undo":
            lbl, uc, rc = ops.undo_last_edit(Path(args.draft))
            out.update({"restored": lbl, "undo_count": uc, "redo_count": rc})
        elif args.cmd == "redo":
            lbl, uc, rc = ops.redo_last_edit(Path(args.draft))
            out.update({"redone": lbl, "undo_count": uc, "redo_count": rc})
        elif args.cmd == "export":
            dp = Path(args.draft)
            res_p = sprev.export_draft_to_mp4(
                dp,
                Path(args.out),
                width=args.width or None,
                height=args.height or None,
                fps=args.fps,
            )
            out["mp4"] = str(res_p)

        print(json.dumps(out, indent=2, default=str))
        return 0
    except Exception as exc:
        print(json.dumps({"ok": False, "cmd": args.cmd, "error": str(exc)}, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(run_cli())
