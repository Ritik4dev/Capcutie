"""One-pick edit presets: caption look + text animation + CapCut transition + SFX.

Pick a preset id and the app writes all four layers into the CapCut draft:

    from edit_presets import apply_preset
    apply_preset(Path("output/draft"), "viral-hook-punch", srt=Path("captions.srt"))

What one preset contains (see edit_presets.json):
  captions   -> CAPTION_PRESETS look, optional @viewcci font pair, size, y, keyframe animation
  transition -> a real CapCut transition name and length
  sfx        -> real sound ids from repos/sfx-kit, placed on the cuts, the start and the end

Command line (run from the app root, use .venv python for --apply/--check):
    python edit_presets.py                          list presets
    python edit_presets.py --check                  check every name against the app
    python edit_presets.py --plan <id> --draft DIR  show the plan, write nothing
    python edit_presets.py --apply <id> --draft DIR [--srt FILE]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
PRESETS_PATH = ROOT / "edit_presets.json"


def load_presets(path: Path | None = None) -> dict[str, Any]:
    with open(path or PRESETS_PATH, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    data.setdefault("presets", [])
    return data


def list_presets() -> list[dict[str, Any]]:
    return load_presets()["presets"]


def get_preset(preset_id: str) -> dict[str, Any]:
    for preset in list_presets():
        if preset["id"] == preset_id:
            return preset
    known = ", ".join(p["id"] for p in list_presets())
    raise KeyError(f"Unknown edit preset {preset_id!r}. Known: {known}")


# ---------------------------------------------------------------------------
# draft reading (read only, nothing is written here)
# ---------------------------------------------------------------------------

def _cut_times(draft_dir: Path) -> tuple[list[float], float]:
    """Return (cut start times in seconds, draft duration in seconds)."""
    import capcut_draft_ops as ops

    info = ops.get_primary_video_info(draft_dir)
    data = ops._load_draft_json(draft_dir)
    segs = data["tracks"][info["track_index"]]["segments"]
    starts: list[float] = []
    for seg in segs[1:]:
        tr = seg.get("target_timerange") or {}
        starts.append(int(tr.get("start", 0)) / 1_000_000)
    dur_us = int(data.get("duration") or 0)
    if dur_us <= 0 and segs:
        last = (segs[-1].get("target_timerange") or {})
        dur_us = int(last.get("start", 0)) + int(last.get("duration", 0))
    return starts, dur_us / 1_000_000


def _sfx_cues(preset: dict[str, Any], cuts: list[float], duration_sec: float, every: int) -> list[dict[str, Any]]:
    """Turn the preset's sound rules into CapCut SFX cues at real times."""
    sfx = preset.get("sfx") or {}
    out: list[dict[str, Any]] = []
    for i, cut in enumerate(cuts):
        if every > 1 and i % every != 0:
            continue
        for row in sfx.get("on_cut", []):
            out.append({
                "sound_id": row["sound_id"],
                "moment_sec": round(cut, 3),
                "volume": float(row.get("volume", 0.8)),
            })
    for row in sfx.get("on_start", []):
        out.append({"sound_id": row["sound_id"], "moment_sec": 0.0, "volume": float(row.get("volume", 0.8))})
    for row in sfx.get("on_end", []):
        out.append({
            "sound_id": row["sound_id"],
            "moment_sec": round(max(0.0, duration_sec - 0.35), 3),
            "volume": float(row.get("volume", 0.8)),
        })
    out.sort(key=lambda c: c["moment_sec"])
    return out


def plan_preset(draft_dir: Path, preset_id: str) -> dict[str, Any]:
    """Describe what apply_preset would do. Writes nothing."""
    preset = get_preset(preset_id)
    cuts, duration_sec = _cut_times(draft_dir)
    every = int((preset.get("transition") or {}).get("every", 1) or 1)
    trans = preset.get("transition") or {}
    return {
        "preset": preset["id"],
        "label": preset["label"],
        "draft": str(draft_dir),
        "duration_sec": round(duration_sec, 2),
        "cuts": [round(c, 2) for c in cuts],
        "caption_preset": (preset.get("captions") or {}).get("preset"),
        "font_template": (preset.get("captions") or {}).get("font_template"),
        "transition": trans.get("name"),
        "transition_duration_ms": trans.get("duration_ms", 0),
        "transition_cuts": len([i for i in range(len(cuts)) if every <= 1 or i % every == 0]),
        "sfx_cues": _sfx_cues(preset, cuts, duration_sec, every),
    }


# ---------------------------------------------------------------------------
# apply
# ---------------------------------------------------------------------------

def apply_preset(
    draft_dir: Path,
    preset_id: str,
    *,
    srt: Path | None = None,
    cues: list[Any] | None = None,
    do_captions: bool = True,
    do_transitions: bool = True,
    do_sfx: bool = True,
) -> dict[str, Any]:
    """Apply one preset to a CapCut draft and return a report of what was written.

    Captions need text: pass `srt=` or `cues=`. Without text the caption step is
    skipped and reported, the transition and SFX still apply.
    """
    import capcut_draft_ops as ops

    preset = get_preset(preset_id)
    draft_dir = Path(draft_dir)
    report: dict[str, Any] = {"preset": preset_id, "captions": 0, "transition": 0, "sfx": 0, "skipped": []}

    # 1) captions: look + font pair + animation
    cap = preset.get("captions") or {}
    cap_cues = list(cues) if cues else None
    if cap_cues is None and srt is not None:
        cap_cues = ops.parse_srt_file(Path(srt))
    if not do_captions:
        report["skipped"].append("captions (turned off)")
    elif not cap_cues:
        report["skipped"].append("captions (no text: pass --srt or cues=)")
    else:
        kwargs: dict[str, Any] = {
            "override_size": cap.get("size"),
            "override_y": cap.get("y"),
            "override_kf_anim": cap.get("kf_anim"),
            "native_intro": cap.get("native_intro"),
            "highlight_color_hex": cap.get("highlight_color_hex"),
            "word_by_word": bool(cap.get("word_by_word", False)),
        }
        tpl_id = cap.get("font_template")
        if tpl_id:
            from font_templates import apply_template

            fonts = apply_template(tpl_id)
            if fonts["font_file"]:
                kwargs["override_font_path"] = fonts["font_file"]
            if fonts["highlight_font_file"]:
                kwargs["highlight_font_path"] = fonts["highlight_font_file"]
            if fonts["missing"]:
                report["skipped"].append(f"font fallback for {fonts['missing']}")
        report["captions"] = ops.apply_captions_to_draft(draft_dir, cap_cues, cap["preset"], **kwargs)

    # 2) transition on the cuts
    trans = preset.get("transition") or {}
    name = trans.get("name")
    every = int(trans.get("every", 1) or 1)
    if not do_transitions:
        report["skipped"].append("transition (turned off)")
    elif name:
        cuts, _duration = _cut_times(draft_dir)
        idx = [i for i in range(len(cuts)) if every <= 1 or i % every == 0]
        report["transition"] = ops.apply_transitions_to_cuts(
            draft_dir, name, int(trans.get("duration_ms", 300)), clip_indices=idx
        )
    else:
        # a null transition means "hard cut": clear any transition on the draft
        cuts, _duration = _cut_times(draft_dir)
        idx = [i for i in range(len(cuts)) if every <= 1 or i % every == 0]
        report["transition"] = ops.apply_transitions_to_cuts(draft_dir, None, clip_indices=idx)

    # 3) SFX on the cuts, start and end
    if not do_sfx:
        report["skipped"].append("sfx (turned off)")
    else:
        cuts, duration_sec = _cut_times(draft_dir)
        cue_rows = _sfx_cues(preset, cuts, duration_sec, every)
        if cue_rows:
            report["sfx"] = ops.add_sfx_cues_to_draft(draft_dir, cue_rows, replace_existing=True)
    return report


# ---------------------------------------------------------------------------
# check (no draft needed)
# ---------------------------------------------------------------------------

def check() -> list[str]:
    """Check every preset name against the app's real lists. Return the problems."""
    import capcut_catalog
    import capcut_draft_ops as ops
    import font_templates
    from sfx_planner import SFXKitIndex

    problems: list[str] = []
    transitions = set(ops.list_transition_names())
    captions = set(ops.CAPTION_PRESETS)
    templates = {t["id"] for t in font_templates.list_templates()}
    kit = SFXKitIndex(ops.SFX_KIT_DIR)

    for preset in list_presets():
        pid = preset["id"]
        cap = preset.get("captions") or {}
        if cap.get("preset") not in captions:
            problems.append(f"{pid}: caption preset {cap.get('preset')!r} not in CAPTION_PRESETS")
        tpl = cap.get("font_template")
        if tpl and tpl not in templates:
            problems.append(f"{pid}: font template {tpl!r} not in font_templates.json")
        nat = cap.get("native_intro")
        if nat:
            try:
                capcut_catalog.resolve_text_intro(nat)
            except Exception:
                problems.append(f"{pid}: text intro {nat!r} not in CapCut TextIntro")
        name = (preset.get("transition") or {}).get("name")
        if name and name not in transitions:
            problems.append(f"{pid}: transition {name!r} not in CapCut TransitionType")
        for where in ("on_cut", "on_start", "on_end"):
            for row in (preset.get("sfx") or {}).get(where, []):
                if kit.get(row["sound_id"]) is None:
                    problems.append(f"{pid}: sound {row['sound_id']!r} ({where}) not in sfx-kit")
    return problems


def _main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="One-pick edit presets: captions + transition + SFX.")
    ap.add_argument("--check", action="store_true", help="check all names against the app")
    ap.add_argument("--plan", metavar="PRESET", help="show the plan for a preset and a draft")
    ap.add_argument("--apply", metavar="PRESET", help="apply a preset to a draft")
    ap.add_argument("--draft", metavar="DIR", help="CapCut draft folder")
    ap.add_argument("--srt", metavar="FILE", help="caption text for the caption step")
    args = ap.parse_args(argv)

    if args.check:
        problems = check()
        for row in list_presets():
            print(f"{row['id']:<20} {row['label']}")
        print(f"\n{len(list_presets())} presets, {len(problems)} problem(s)")
        for p in problems:
            print("  ! " + p)
        return 1 if problems else 0

    if args.plan or args.apply:
        pid = args.plan or args.apply
        if not args.draft:
            ap.error("--draft is required with --plan/--apply")
        draft = Path(args.draft)
        if args.plan:
            print(json.dumps(plan_preset(draft, pid), indent=2, ensure_ascii=False))
            return 0
        report = apply_preset(draft, pid, srt=Path(args.srt) if args.srt else None)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    for row in list_presets():
        print(f"{row['id']:<20} {row['label']}")
        print(f"{'':<20} text: {row['captions']['preset']} | font: {row['captions']['font_template']}"
              f" | cut: {row['transition']['name'] or 'hard cut'}")
        print(f"{'':<20} for:  {row['use_for']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))
