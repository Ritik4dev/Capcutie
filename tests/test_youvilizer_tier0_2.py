"""Verification suite for Tier 0-2 Youvilizer & Anmol executable primitives and recipes."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import cv2
import numpy as np
import pycapcut as cc

import capcut_automator as auto_eng
import capcut_draft_ops as ops
import capcut_effect_library as effect_lib
import capcut_tutorials as tutorials
import shape_renderer as shapes


def _make_sample_video(path: Path, frames: int = 60, w: int = 360, h: int = 640) -> None:
    vw = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 24.0, (w, h))
    for _ in range(frames):
        frm = np.full((h, w, 3), 40, dtype=np.uint8)
        cv2.circle(frm, (w // 2, int(h * 0.35)), 48, (180, 150, 130), -1)
        vw.write(frm)
    vw.release()


def _make_draft(draft_dir: Path, video_path: Path, dur_us: int = 2_500_000) -> None:
    draft_dir.mkdir(parents=True, exist_ok=True)
    tl_id = "MAIN-TL-T02"
    tl_dir = draft_dir / "Timelines" / tl_id
    tl_dir.mkdir(parents=True, exist_ok=True)
    vmat = cc.VideoMaterial(str(video_path))
    vseg = cc.VideoSegment(vmat, cc.trange(0, dur_us))
    data = {
        "canvas_config": {"width": 360, "height": 640, "ratio": "original"},
        "duration": dur_us,
        "materials": {
            "videos": [vmat.export_json()],
            "speeds": [vseg.speed.export_json()],
            "texts": [],
            "material_animations": [],
            "video_effects": [],
            "effects": [],
            "masks": [],
            "common_mask": [],
            "mix_modes": [],
            "chromas": [],
            "drafts": [],
            "audios": [],
        },
        "tracks": [{
            "id": "track_main", "name": "", "type": "video",
            "attribute": 0, "flag": 0, "is_default_name": True,
            "segments": [vseg.export_json()],
        }],
    }
    raw = json.dumps(data)
    (draft_dir / "draft_content.json").write_text(raw, encoding="utf-8")
    (draft_dir / "draft_info.json").write_text(raw, encoding="utf-8")
    (tl_dir / "draft_content.json").write_text(raw, encoding="utf-8")
    (draft_dir / "Timelines" / "project.json").write_text(
        json.dumps({"main_timeline_id": tl_id, "timelines": [{"id": tl_id, "is_marked_delete": False}]}),
        encoding="utf-8",
    )


def test_tier0_2_primitives_and_recipes(tmp: Path) -> None:
    vid = tmp / "clip.mp4"
    _make_sample_video(vid)

    # 1. Parametric Pillow shapes cache cleanly
    sdir = tmp / "shapes"
    ring_p = shapes.render_shape_png(sdir, shape="ring", progress_deg=240.0, stroke_hex="#38BDF8", shadow_alpha=0.4)
    pill_p = shapes.render_shape_png(sdir, shape="pill", fill_hex="#18181B", stroke_hex="#FFD60A")
    assert ring_p.exists() and pill_p.exists()

    # 2. Compound + Chroma + Blend + Duplicate + Mask + Rebound execution on a draft
    d_comp = tmp / "DraftCompound"
    _make_draft(d_comp, vid)
    recipe = [
        {"action": "add_shape", "save_as": "card", "shape": "rounded_rect", "fill_hex": "#00FF00", "start_sec": 0.2, "end_sec": 1.8},
        {"action": "add_text", "save_as": "lbl", "text": "TIER 2", "start_sec": 0.2, "end_sec": 1.8, "color_hex": "#FFFFFF"},
        {"action": "duplicate_layer", "save_as": "lbl2", "layer_id": "$lbl", "time_offset_sec": 0.1, "alpha": 0.5},
        {"action": "create_compound", "save_as": "grp", "layer_ids": ["$card", "$lbl", "$lbl2"], "name": "Group Test"},
        {"action": "set_chroma_key", "layer_id": "$grp", "color_hex": "#00FF00", "intensity": 30.0},
        {"action": "set_blend_mode", "layer_id": "$grp", "blend_mode": "Screen"},
        {"action": "add_mask", "layer_id": "$grp", "mask_type_name": "Circle", "feather": 0.15, "round_corner": 0.2},
        {"action": "set_keyframe", "layer_id": "$grp", "property_type": "scale", "points": [[0, 0.8], [300000, 1.0]], "rebound": True},
    ]
    res = auto_eng.execute_automation_recipe(d_comp, recipe)
    assert res["ok"] and res["completed_steps"] == len(recipe)

    root_d = json.loads((d_comp / "draft_content.json").read_text(encoding="utf-8"))
    tl_d = json.loads((d_comp / "Timelines" / "MAIN-TL-T02" / "draft_content.json").read_text(encoding="utf-8"))
    assert root_d == tl_d
    mats = tl_d["materials"]
    assert len(mats.get("drafts") or []) == 1
    assert len(mats.get("chromas") or []) == 1
    assert len(mats.get("mix_modes") or []) == 1
    assert len(mats.get("common_mask") or []) == 1

    # 3. Verify EVERY ready/executable effect & youvilizer recipe builds valid steps & non-cutout ones execute cleanly
    eff_ready = [e for e in effect_lib.list_effects() if e["status"] in ("ready", "partial")]
    yv_ready = [t for t in tutorials.list_tutorials() if t["id"].startswith("youvilizer:") and t["status"] in ("executable", "ready", "partial")]
    assert len(eff_ready) >= 28, f"Expected >=28 runnable effects, got {len(eff_ready)}"
    assert len(yv_ready) >= 18, f"Expected >=18 runnable youvilizer tutorials, got {len(yv_ready)}"

    # Test preview + apply on a multi-step effect recipe without corrupting draft on preview
    preview_draft = tmp / "DraftPreviewEffect"
    _make_draft(preview_draft, vid)
    eff_steps = tutorials.build_tutorial_recipe("effect:13-timer-ring-countdown", start_sec=0.1, duration_sec=1.8)
    before_bytes = (preview_draft / "draft_content.json").read_bytes()
    pmp4, pwav, pnote = tutorials.preview_automation_recipe(preview_draft, eff_steps, start_sec=0.1, duration_sec=1.8)
    assert pmp4.exists() and pwav.exists() and "Tier 0-2" in pnote
    assert (preview_draft / "draft_content.json").read_bytes() == before_bytes
    eff_apply = auto_eng.execute_automation_recipe(preview_draft, eff_steps)
    assert eff_apply["ok"] and eff_apply["completed_steps"] == len(eff_steps)

    # Verify a non-cutout batch across all new recipes
    for item in eff_ready + yv_ready:
        steps = tutorials.build_tutorial_recipe(item["id"], start_sec=0.1, duration_sec=1.6)
        assert isinstance(steps, list) and len(steps) >= 1
        if any(str(s.get("action", "")).lower() in ("behind_subject_cutout", "set_clip_behind_subject") for s in steps):
            continue
        td = tmp / ("run_" + item["id"].replace(":", "_").replace("/", "_")[:28])
        _make_draft(td, vid)
        out = auto_eng.execute_automation_recipe(td, steps)
        assert out["ok"], f"Recipe failed for {item['id']}: {out}"
        # Check no segment overlap per track & byte mirror sync
        r_j = json.loads((td / "draft_content.json").read_text(encoding="utf-8"))
        t_j = json.loads((td / "Timelines" / "MAIN-TL-T02" / "draft_content.json").read_text(encoding="utf-8"))
        assert r_j == t_j
        for trk in t_j.get("tracks") or []:
            segs = sorted(trk.get("segments") or [], key=lambda s: int((s.get("target_timerange") or {}).get("start", 0)))
            for a, b in zip(segs, segs[1:]):
                sa = int((a.get("target_timerange") or {}).get("start", 0)) + int((a.get("target_timerange") or {}).get("duration", 0))
                sb = int((b.get("target_timerange") or {}).get("start", 0))
                assert sa <= sb + 1, f"Overlap on track {trk.get('name')} for {item['id']}: {sa} > {sb}"

    print(f"[PASS] Verified Tier 0-2 primitives, {len(eff_ready)} effects, {len(yv_ready)} Youvilizer tutorials")


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        test_tier0_2_primitives_and_recipes(Path(td))
    print("ALL_YOUVILIZER_TIER0_2_PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
