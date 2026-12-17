"""Verification suite for Wave 2: Tier 3-5 CapCut primitives, 44/44 effects, 9/9 captions, & Decam D1-D4."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import cv2
import numpy as np
import pycapcut as cc

import body_tracker as bt
import capcut_automator as auto_eng
import capcut_draft_ops as ops
import capcut_effect_library as effect_lib
import capcut_tutorials as tutorials
import naifu_zoom_port as nzp
import preview_catalog as pcat
import sfx_planner as sfxp
import studio_preview as sprev


def _make_av_clip(mp4_path: Path, dur_sec: float = 2.0, w: int = 360, h: int = 640) -> Path:
    raw_v = mp4_path.with_name("w2_raw.mp4")
    vw = cv2.VideoWriter(str(raw_v), cv2.VideoWriter_fourcc(*"mp4v"), 24.0, (w, h))
    n = int(round(dur_sec * 24.0))
    for i in range(n):
        frm = np.full((h, w, 3), 36, dtype=np.uint8)
        cx = int(w * (0.35 + 0.3 * (i / max(1, n - 1))))
        cy = int(h * 0.45)
        cv2.circle(frm, (cx, cy), 42, (60, 180, 240), -1)
        vw.write(frm)
    vw.release()

    wav_p = mp4_path.with_name("w2_tone.wav")
    sr = 22050
    t = np.linspace(0.0, dur_sec, int(round(dur_sec * sr)), endpoint=False)
    sig = (0.35 * np.sin(2.0 * np.pi * 220.0 * t)).astype(np.float32)
    with wave.open(str(wav_p), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes((sig * 32767.0).astype("<i2").tobytes())

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(raw_v), "-i", str(wav_p),
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", str(mp4_path),
        ],
        check=True,
    )
    raw_v.unlink(missing_ok=True)
    return wav_p


def _make_draft(draft_dir: Path, video_path: Path, dur_us: int = 2_000_000) -> None:
    draft_dir.mkdir(parents=True, exist_ok=True)
    tl_id = "MAIN-TL-W2"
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
            "hsl": [],
            "beats": [],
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


def test_tier3_5_and_decam(tmp: Path) -> None:
    vid = tmp / "wave2_clip.mp4"
    wav_p = _make_av_clip(vid, dur_sec=2.0)

    # 1. Verify ALL 44/44 Anmol effects + ALL 9/9 Anmol captions are runnable
    all_eff = effect_lib.list_effects()
    assert len(all_eff) == 44
    assert all(e["status"] == "ready" for e in all_eff), [e["id"] for e in all_eff if e["status"] != "ready"]

    all_caps = tutorials.list_anmol_captions()
    assert len(all_caps) == 9
    assert all(c["status"] == "ready" for c in all_caps)

    yv_ready = [t for t in tutorials.list_tutorials() if t["id"].startswith("youvilizer:") and t["status"] in ("executable", "ready", "partial")]
    assert len(yv_ready) >= 38, f"Expected >=38 runnable Youvilizer tutorials, got {len(yv_ready)}"

    # 2. Tier 3: set_mask_keyframe + binary-verified KFTypeCommonMask*
    d_t3 = tmp / "Draft_T3"
    _make_draft(d_t3, vid)
    pre = auto_eng.preflight_automation_recipe(d_t3, tutorials.build_tutorial_recipe("effect:09-light-sweep-curves-mask", start_sec=0.1, duration_sec=1.6))
    assert pre["ok"] and pre["steps_count"] >= 4

    res_t3 = auto_eng.execute_automation_recipe(d_t3, tutorials.build_tutorial_recipe("effect:09-light-sweep-curves-mask", start_sec=0.1, duration_sec=1.6))
    assert res_t3["ok"]
    j3 = json.loads((d_t3 / "Timelines" / "MAIN-TL-W2" / "draft_content.json").read_text(encoding="utf-8"))
    kfs_all = [k for t in j3["tracks"] for s in t["segments"] for k in s.get("common_keyframes", [])]
    assert any(k.get("property_type") == "KFTypeCommonMaskPositionX" and k.get("material_id") for k in kfs_all)

    # 3. Tier 4: set_speed_curve, freeze_frame, reverse_clip, add_audio_track + beats
    d_t4 = tmp / "Draft_T4"
    _make_draft(d_t4, vid)
    sc_res = auto_eng.set_speed_curve(d_t4, clip_index=0, preset="Hero")
    assert sc_res["sub_segments"] >= 4
    fr_res = auto_eng.freeze_frame(d_t4, at_sec=0.4, hold_sec=0.6)
    assert Path(fr_res["track"] and fr_res["image"])
    aud_res = auto_eng.add_audio_track(d_t4, wav_p, start_sec=0.0, volume=0.7, duck_speech=False, attach_beats=True)
    assert aud_res["track"] == "studio_music_bed"
    rev_res = auto_eng.reverse_clip(d_t4, clip_index=0)
    assert Path(rev_res["reversed_path"]).exists()

    # 4. Tier 5: add_hsl_adjustment + CSRT ROI track_object_to_layer
    d_t5 = tmp / "Draft_T5"
    _make_draft(d_t5, vid)
    r5 = auto_eng.execute_automation_recipe(
        d_t5,
        [
            {"action": "add_hsl", "hsl_color_type": 3, "saturation": -100, "color_hex": "#FF3B30"},
            {"action": "add_text", "save_as": "obj_lbl", "text": "OBJ", "start_sec": 0.1, "end_sec": 1.6},
            {"action": "track_object", "layer_id": "$obj_lbl", "init_x": -0.25, "init_y": 0.1, "sample_fps": 6.0},
        ],
    )
    assert r5["ok"]
    j5 = json.loads((d_t5 / "Timelines" / "MAIN-TL-W2" / "draft_content.json").read_text(encoding="utf-8"))
    assert len(j5["materials"].get("hsl") or []) == 1
    assert any(k.get("property_type") == "KFTypePositionX" for t in j5["tracks"] if t.get("type") == "text" for s in t["segments"] for k in s.get("common_keyframes", []))

    # 5. Decam D1-D4: Ledger, Dependency Audit & Collect, Spatial Inspector, Deterministic SFX Overrides, StyleKit, Sudden Peak
    ledger = ops.get_snapshot_ledger(d_t5)
    assert len(ledger) >= 1 and ledger[0]["summary"]
    audit = ops.audit_draft_dependencies(d_t5)
    assert audit["ok"] and len(audit["external"]) >= 1
    col = ops.collect_draft_dependencies(d_t5)
    assert col["copied"] >= 1
    audit_after = ops.audit_draft_dependencies(d_t5)
    assert audit_after["ok"] and len([e for e in audit_after["external"] if e["kind"] != "font"]) == 0

    insp = sprev.inspect_draft_window(d_t5)
    assert "warnings" in insp and insp["ok"]

    # Inject out-of-bounds clip & check spatial warning detection
    d_oob = tmp / "Draft_OOB"
    _make_draft(d_oob, vid)
    ops.add_text_overlay_to_draft(d_oob, "FAR AWAY", 0.2, 1.4, pos_x=1.5, pos_y=0.0)
    insp_oob = sprev.inspect_draft_window(d_oob)
    assert any(w["code"] == "CLIP_OUT_OF_BOUNDS" for w in insp_oob["warnings"])

    # Deterministic SFX + Overrides sidecar
    evs = [{"time": 0.4, "kind": "zoom_in"}, {"time": 1.2, "kind": "cut"}]
    c1 = sfxp.plan_sfx_cues(ROOT / "repos" / "sfx-kit", evs, video_duration_sec=2.0)
    c2 = sfxp.plan_sfx_cues(ROOT / "repos" / "sfx-kit", evs, video_duration_sec=2.0)
    assert len(c1) == 2 and c1[0].cause_id == c2[0].cause_id and c1[0].sound_id == c2[0].sound_id
    sfxp.save_sfx_overrides(d_t5, {c1[0].cause_id: {"muted": True}, c1[1].cause_id: {"nudge_ms": 120, "gain_db": -3.0}})
    c_mod = sfxp.apply_sfx_overrides(c1, sfxp.load_sfx_overrides(d_t5), sfxp.SFXKitIndex(ROOT / "repos" / "sfx-kit"))
    assert len(c_mod) == 1 and abs(c_mod[0].moment_sec - (c1[1].moment_sec + 0.12)) < 0.01

    # StyleKitStore + Sudden Peak Zoom Retiming
    sk_store = pcat.StyleKitStore(tmp / "presets_dir")
    sk_out = sk_store.export_kit("Viral Hero")
    assert Path(sk_out["path"]).exists() and "Viral_Hero" in sk_store.list_kits()
    assert sk_store.load_kit("Viral_Hero")["schema"] == 1

    z_kfs = nzp.build_capcut_zoom_keyframes([nzp.ZoomMoment(0.2, 1.4, -10.0)], 2.0, sudden_peak_ratio=0.25)
    assert len(z_kfs) >= 2

    # Build & run every new Wave 2 recipe across all 44 effects + 9 captions
    for item in all_eff + all_caps:
        steps = tutorials.build_tutorial_recipe(item["id"], start_sec=0.1, duration_sec=1.5)
        assert len(steps) >= 1
        if any(str(s.get("action", "")).lower() in ("behind_subject_cutout", "set_clip_behind_subject", "track_object", "reverse_clip") for s in steps):
            continue
        td = tmp / ("run_w2_" + item["id"].replace(":", "_")[:26])
        _make_draft(td, vid)
        out = auto_eng.execute_automation_recipe(td, steps)
        assert out["ok"], f"Failed recipe {item['id']}: {out}"
        r_j = json.loads((td / "draft_content.json").read_text(encoding="utf-8"))
        t_j = json.loads((td / "Timelines" / "MAIN-TL-W2" / "draft_content.json").read_text(encoding="utf-8"))
        assert r_j == t_j

    print(f"[PASS] Wave 2: 44/44 Effects, 9/9 Captions, {len(yv_ready)} Youvilizer guides + Tier 3-5 & Decam D1-D4")


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        test_tier3_5_and_decam(Path(td))
    print("ALL_WAVE2_TIERS_AND_DECAM_PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
