"""Guided, preview-first CapCut tutorials built from Coffee's existing operations."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import capcut_catalog as catalog
import capcut_effect_library as effect_lib
import capcut_draft_ops as ops
import studio_preview as sprev
from naifu_zoom_port import ZoomMoment


_YOUVILIZER_TUTORIALS_DIR = Path(__file__).resolve().parent / "youvilizer" / "CapCut" / "tutorials"
_ANMOL_CAPTIONS_DIR = Path(__file__).resolve().parent / "youvilizer" / "CapCut" / "Anmol_type" / "captions"
_YOUVILIZER_PARTIAL_GUIDES = {
    "iPjhEfa5rXY-mask-editing-basics": {
        "operation": "circle_mask",
        "description": (
            "PARTIAL AUTOMATION: previews and applies the guide's static Circle mask operation "
            "to the first video clip. The guide's other mask shapes, text animation, and "
            "keyframed reveal remain manual in CapCut."
        ),
        "preview_note": (
            "Approximate source-footage Circle-mask proxy for the first video clip; "
            "position/feather may differ from CapCut. This executes only the static mask step."
        ),
    },
    "tDVyUFOvyAE-cinematic-06x-vibes": {
        "operation": "slow_speed",
        "description": (
            "PARTIAL AUTOMATION: applies the guide's 0.6x speed setting to the first video clip. "
            "Other clips, music, trimming, and color grading remain manual in CapCut."
        ),
        "preview_note": (
            "Approximate constant-speed source-footage proxy for the first video clip; "
            "CapCut timing and optical-flow behavior may differ."
        ),
    },
    "yqjYDmU8dQw-mini-vlog-tutorial": {
        "operation": "fast_speed",
        "description": (
            "PARTIAL AUTOMATION: applies the guide's 2.0x speed setting to the first video clip. "
            "Other clips, beat cuts, music, SFX, and title cards remain manual in CapCut."
        ),
        "preview_note": (
            "Approximate constant-speed source-footage proxy for the first video clip; "
            "the full beat-synced montage is not previewed."
        ),
    },
}

_TUTORIALS: tuple[dict[str, str], ...] = (
    {
        "id": "punch-in-emphasis",
        "title": "Punch-in emphasis",
        "description": "Add a short, eased punch-in to the current preview range. The zoom remains editable as CapCut keyframes.",
        "preview_note": "Coffee source-footage motion proxy, not a full timeline render; confirm framing in CapCut.",
    },
    {
        "id": "soft-grain-film",
        "title": "Soft-grain film look",
        "description": "Add CapCut's Soft Grain filter across the current preview range.",
        "preview_note": "Approximate source-footage filter proxy, not a full timeline render; CapCut's native filter can differ.",
    },
    {
        "id": "circle-spotlight",
        "title": "Circle spotlight mask",
        "description": "Apply a circular mask to video clip 0. Adjust its exact position and feathering in CapCut.",
        "preview_note": "Approximate source-footage mask proxy, not a full timeline render; confirm placement and feathering in CapCut.",
    },
)


def _load_youvilizer_tier_pack() -> dict[str, dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    for p in (effect_lib.TIER_PACK_PATH, effect_lib.TIER3_5_PACK_PATH):
        if p.exists():
            try:
                raw = json.loads(p.read_text(encoding="utf-8"))
                merged.update(dict(raw.get("youvilizer_tutorials") or {}))
            except Exception:
                pass
    return merged


def _load_anmol_captions_pack() -> dict[str, dict[str, Any]]:
    if not effect_lib.TIER3_5_PACK_PATH.exists():
        return {}
    try:
        raw = json.loads(effect_lib.TIER3_5_PACK_PATH.read_text(encoding="utf-8"))
        return dict(raw.get("anmol_captions") or {})
    except Exception:
        return {}


def _read_markdown_title(path: Path) -> str:
    content = path.read_text(encoding="utf-8-sig")
    m = re.search(r"(?m)^#\s+(.+?)\s*$", content)
    return m.group(1).strip() if m else path.stem


def list_anmol_captions() -> list[dict[str, str]]:
    """Return executable Anmol_type caption presets backed by tutorials_recipes/tier3_5_pack.json."""
    if not _ANMOL_CAPTIONS_DIR.is_dir():
        return []
    pack = _load_anmol_captions_pack()
    out: list[dict[str, str]] = []
    for p in sorted(_ANMOL_CAPTIONS_DIR.glob("*.md"), key=lambda x: x.name.casefold()):
        spec = pack.get(p.stem)
        title = _read_markdown_title(p)
        status = str(spec.get("status", "ready")) if spec else "reference-only"
        desc = str(spec.get("note", "")) if spec else "Reference caption guide."
        out.append({
            "id": f"caption:{p.stem}",
            "title": f"[CAPTION] {title}",
            "status": status,
            "description": desc,
            "preview_note": "Multi-layer caption preset proxy; inspect timing in CapCut.",
            "source": str(p),
        })
    return out


def _read_youvilizer_tutorial(stem: str) -> dict[str, str]:
    if not stem or Path(stem).name != stem:
        raise ValueError(f"Invalid Youvilizer tutorial id: {stem!r}")
    path = _YOUVILIZER_TUTORIALS_DIR / f"{stem}.md"
    if not path.is_file():
        raise ValueError(f"Youvilizer tutorial not found: {stem!r}")
    content = path.read_text(encoding="utf-8-sig")
    title_match = re.search(r"(?m)^#\s+(.+?)\s*$", content)
    if not title_match:
        raise ValueError(f"Youvilizer tutorial has no Markdown title: {path.name}")
    title = title_match.group(1).strip()

    summary_match = re.search(
        r"(?ms)^##\s+(?:What it does|What it is|Effect)\s*\n(.*?)(?=^##\s|\Z)",
        content,
    )
    summary = ""
    if summary_match:
        summary = " ".join(
            re.sub(r"[`*_#]", "", line).strip()
            for line in summary_match.group(1).splitlines()
            if line.strip()
        )[:360]

    tier_pack = _load_youvilizer_tier_pack()
    if stem in tier_pack:
        spec = tier_pack[stem]
        status = str(spec.get("status", "executable"))
        note = str(spec.get("note", "Tier 0-2 automated CapCut recipe."))
        return {
            "id": f"youvilizer:{stem}",
            "title": f"[RECIPE] {title}",
            "status": status,
            "description": " ".join(part for part in (note, summary) if part),
            "preview_note": "Multi-step Coffee recipe proxy; confirm fine timing & styling inside CapCut.",
            "source": str(path),
        }

    partial = _YOUVILIZER_PARTIAL_GUIDES.get(stem)
    if partial:
        return {
            "id": f"youvilizer:{stem}",
            "title": f"[PARTIAL] {title}",
            "status": "partial",
            "description": " ".join(part for part in (partial["description"], summary) if part),
            "preview_note": partial["preview_note"],
            "source": str(path),
        }
    return {
        "id": f"youvilizer:{stem}",
        "title": f"[REFERENCE ONLY] {title}",
        "status": "reference-only",
        "description": (
            "REFERENCE ONLY: Coffee has no validated complete preview/apply recipe for this "
            "guide yet. No tutorial steps will be applied. " + summary
        ).strip(),
        "preview_note": "No automated preview/apply route is registered for this guide.",
        "source": str(path),
    }


def list_tutorials() -> list[dict[str, str]]:
    """Return built-in lessons plus every local Youvilizer Markdown breakdown."""
    if not _YOUVILIZER_TUTORIALS_DIR.is_dir():
        raise FileNotFoundError(f"Youvilizer tutorial library not found: {_YOUVILIZER_TUTORIALS_DIR}")
    builtins = [dict(item, status="executable") for item in _TUTORIALS]
    effects = effect_lib.list_effects()
    captions = list_anmol_captions()
    youvilizer = [
        _read_youvilizer_tutorial(path.stem)
        for path in sorted(_YOUVILIZER_TUTORIALS_DIR.glob("*.md"), key=lambda item: item.name.casefold())
    ]
    return builtins + effects + captions + youvilizer


def get_tutorial(tutorial_id: str) -> dict[str, str]:
    for item in _TUTORIALS:
        if item["id"] == tutorial_id:
            return dict(item, status="executable")
    if str(tutorial_id).startswith("effect:"):
        return effect_lib.get_effect(str(tutorial_id))
    if str(tutorial_id).startswith("caption:"):
        for c in list_anmol_captions():
            if c["id"] == tutorial_id:
                return c
        raise ValueError(f"Unknown Anmol caption preset: {tutorial_id!r}")
    if str(tutorial_id).startswith("youvilizer:"):
        stem = str(tutorial_id).split(":", 1)[1]
        return _read_youvilizer_tutorial(stem)
    raise ValueError(f"Unknown CapCut tutorial: {tutorial_id!r}")


def build_tutorial_recipe(
    tutorial_id: str,
    *,
    start_sec: float,
    duration_sec: float,
) -> list[dict[str, Any]]:
    """Build a bounded recipe for the selected timeline preview window."""
    start = max(0.0, float(start_sec))
    duration = float(duration_sec)
    if duration < 0.6:
        raise ValueError("Tutorial preview duration must be at least 0.6 seconds.")
    end = start + duration
    tutorial_id = str(tutorial_id or "").strip()

    if tutorial_id == "punch-in-emphasis":
        moment_start = start + min(0.45, duration * 0.15)
        moment_end = min(end - 0.1, moment_start + min(1.8, duration * 0.55))
        if moment_end <= moment_start:
            raise ValueError("The selected preview window is too short for a punch-in.")
        return [
            {
                "action": "zoom",
                "moments": [
                    {
                        "start": round(moment_start, 3),
                        "end": round(moment_end, 3),
                        "words": "tutorial emphasis",
                        "move_style": "punch",
                        "target_kind": "tutorial",
                    }
                ],
                "amount_pct": 118.0,
                "ramp_sec": min(0.35, (moment_end - moment_start) * 0.25),
                "curve_profile": "Ease In-Out",
                "axis_mode": "Uniform (X+Y)",
                "camera_pull": False,
                "director_mode": "punch",
            }
        ]

    if tutorial_id == "soft-grain-film":
        return [
            {
                "action": "add_filter",
                "filter_name": "Soft Grain",
                "start_sec": round(start, 3),
                "end_sec": round(end, 3),
                "intensity": 0.65,
            }
        ]

    if tutorial_id == "circle-spotlight":
        return [
            {
                "action": "add_mask",
                "clip_index": 0,
                "mask_type_name": "Circle",
                "center_x": 0.0,
                "center_y": 0.0,
                "size": 0.58,
                "feather": 0.12,
            }
        ]

    if tutorial_id.startswith("effect:"):
        return effect_lib.build_effect_recipe(
            tutorial_id,
            start_sec=start,
            duration_sec=duration,
        )

    if tutorial_id.startswith("caption:"):
        stem = tutorial_id.split(":", 1)[1]
        cpack = _load_anmol_captions_pack()
        if stem in cpack:
            return effect_lib._materialize(cpack[stem]["steps"], start, end)
        raise ValueError(f"Caption preset {tutorial_id!r} has no runnable steps.")

    if tutorial_id.startswith("youvilizer:"):
        guide = get_tutorial(tutorial_id)
        stem = guide["id"].split(":", 1)[1]
        tier_pack = _load_youvilizer_tier_pack()
        if stem in tier_pack:
            return effect_lib._materialize(tier_pack[stem]["steps"], start, end)
        if guide["status"] == "partial" and guide["id"].endswith("iPjhEfa5rXY-mask-editing-basics"):
            return [
                {
                    "action": "add_mask",
                    "clip_index": 0,
                    "mask_type_name": "Circle",
                    "center_x": 0.0,
                    "center_y": 0.0,
                    "size": 0.58,
                    "feather": 0.18,
                    "execution_note": (
                        "Partial tutorial execution: applies only a static Circle mask to the "
                        "first video clip; layered masks, text, and animated reveals remain manual."
                    ),
                }
            ]
        if guide["status"] == "partial" and guide["id"].endswith("tDVyUFOvyAE-cinematic-06x-vibes"):
            return [
                {
                    "action": "set_speed",
                    "clip_index": 0,
                    "speed": 0.6,
                    "execution_note": (
                        "Partial tutorial execution: applies 0.6x speed to the first video clip only; "
                        "the guide's other clips, music, and grading remain manual."
                    ),
                }
            ]
        if guide["status"] == "partial" and guide["id"].endswith("yqjYDmU8dQw-mini-vlog-tutorial"):
            return [
                {
                    "action": "set_speed",
                    "clip_index": 0,
                    "speed": 2.0,
                    "execution_note": (
                        "Partial tutorial execution: applies 2.0x speed to the first video clip only; "
                        "the guide's beat sync, music, SFX, and titles remain manual."
                    ),
                }
            ]
        raise ValueError(
            f"{guide['title']} is reference-only in Coffee: no complete, validated "
            "preview/apply mapping exists. No draft changes were made."
        )

    raise ValueError(f"Unknown CapCut tutorial: {tutorial_id!r}")


def preview_automation_recipe(
    draft_dir: Path,
    recipe: list[dict[str, Any]],
    *,
    start_sec: float,
    duration_sec: float,
) -> tuple[Path, Path, str]:
    """Render a non-mutating Coffee proxy for the previewable tutorial operations."""
    if not recipe:
        raise ValueError("The tutorial recipe has no steps.")

    sound_steps = [step for step in recipe if str(step.get("action", "")).lower() == "add_sfx"]
    visual_recipe = [step for step in recipe if step not in sound_steps]
    if not visual_recipe:
        raise ValueError("This recipe has only sound steps, so there is nothing visual to preview.")
    zoom_steps = [step for step in visual_recipe if str(step.get("action", "")).lower() == "zoom"]
    speed_steps = [step for step in visual_recipe if str(step.get("action", "")).lower() == "set_speed"]
    effect_steps = [step for step in visual_recipe if str(step.get("action", "")).lower() == "add_effect"]
    visual_steps = [step for step in visual_recipe if str(step.get("action", "")).lower() in ("add_filter", "add_mask")]
    if speed_steps:
        if len(speed_steps) != 1 or len(visual_recipe) != 1:
            raise ValueError("Speed previews currently require a single constant-speed step.")
        step = speed_steps[0]
        speed = float(step.get("speed", 1.0))
        if not 0.25 <= speed <= 4.0:
            raise ValueError("Speed preview supports values from 0.25x to 4.0x.")
        clip_index = int(step.get("clip_index", 0))
        info = ops.get_primary_video_info(draft_dir)
        segments = info.get("segments") or []
        if clip_index < 0 or clip_index >= len(segments):
            raise ValueError(f"Speed preview clip {clip_index} does not exist in the draft.")
        target_range = segments[clip_index].get("target_timerange") or {}
        clip_start = int(target_range.get("start", 0)) / 1_000_000.0
        clip_end = clip_start + int(target_range.get("duration", 0)) / 1_000_000.0
        preview_end = float(start_sec) + float(duration_sec)
        if float(start_sec) < clip_start or preview_end > clip_end:
            raise ValueError(
                f"Speed preview range must stay inside video clip {clip_index} "
                f"({clip_start:.2f}s–{clip_end:.2f}s) because applying speed affects that whole clip."
            )
        video, audio = sprev.render_automator_preview(
            draft_dir,
            start_sec=start_sec,
            duration_sec=duration_sec,
            speed=speed,
        )
        notes = [
            "Approximate constant-speed source-footage proxy",
            str(step.get("execution_note") or ""),
        ]
        return video, audio, "; ".join(note for note in notes if note) + "; confirm timing in CapCut."
    if effect_steps:
        if len(effect_steps) != 1 or len(visual_recipe) != 1:
            raise ValueError("Effect previews currently need one effect step on its own.")
        step = effect_steps[0]
        eff_name = str(step.get("effect_key") or step.get("effect") or step.get("name") or "")
        if not eff_name:
            raise ValueError("The effect step is missing its effect name.")
        catalog.resolve_effect(eff_name)
        video, audio = sprev.render_automator_preview(
            draft_dir,
            start_sec=start_sec,
            duration_sec=duration_sec,
            effect_name=eff_name,
        )
        notes = [f"Approximate {eff_name} proxy of your footage, not a full timeline render"]
        if sound_steps:
            notes.append("the sound step is applied but not previewed")
        notes.extend(
            str(item["execution_note"]) for item in recipe if item.get("execution_note")
        )
        return video, audio, "; ".join(notes) + "; confirm in CapCut."

    if zoom_steps and (len(zoom_steps) != 1 or len(visual_recipe) != 1):
        raise ValueError("Zoom previews currently require a single zoom step.")
    if zoom_steps:
        step = zoom_steps[0]
        moments = [
            ZoomMoment(
                start=float(moment["start"]),
                end=float(moment["end"]),
                peak_db=float(moment.get("peak_db", -12.0)),
                words=str(moment.get("words", "")),
                move_style=str(moment.get("move_style", "punch")),
                focus_x=moment.get("focus_x"),
                focus_y=moment.get("focus_y"),
                pan_end_x=moment.get("pan_end_x"),
                pan_end_y=moment.get("pan_end_y"),
                target_kind=str(moment.get("target_kind", "tutorial")),
            )
            for moment in step.get("moments", [])
        ]
        if not moments:
            raise ValueError("A zoom tutorial needs at least one explicit moment to preview.")
        if not any(moment.end > start_sec and moment.start < start_sec + duration_sec for moment in moments):
            raise ValueError("The zoom moment does not overlap the selected preview range.")
        video, audio = sprev.render_zoom_preview(
            draft_dir,
            start_sec=start_sec,
            duration_sec=duration_sec,
            zoom_amount=float(step.get("amount_pct", 118.0)),
            curve_profile=str(step.get("curve_profile", "Ease In-Out")),
            axis_mode=str(step.get("axis_mode", "Uniform (X+Y)")),
            focus_x=float(step.get("focus_x", 0.0)),
            focus_y=float(step.get("focus_y", 0.1)),
            ramp_sec=float(step.get("ramp_sec", 0.35)),
            moments=moments,
        )
        return video, audio, "Coffee source-footage motion proxy, not a full timeline render; confirm framing in CapCut."

    tier02_actions = {
        "add_text", "add_shape", "add_image_layer", "add_image_overlay", "add_overlay_image",
        "set_blend_mode", "set_chroma_key", "duplicate_layer", "create_compound",
        "behind_subject_cutout", "set_clip_behind_subject", "set_keyframe",
        "set_mask_keyframe", "set_speed_curve", "freeze_frame", "reverse_clip",
        "add_audio_track", "add_hsl", "add_hsl_adjustment", "track_object",
    }
    supported_preview_actions = tier02_actions | {"add_filter", "add_mask", "add_effect", "set_speed", "zoom"}
    if any(str(s.get("action", "")).lower() in tier02_actions for s in visual_recipe):
        unknown_acts = sorted({
            str(s.get("action") or "(missing action)")
            for s in visual_recipe
            if str(s.get("action", "")).lower() not in supported_preview_actions
        })
        if unknown_acts:
            raise ValueError(
                "Coffee does not have a preview adapter for: "
                + ", ".join(unknown_acts)
                + ". No draft changes were made."
            )
        video, audio = sprev.render_recipe_preview(
            draft_dir,
            recipe,
            start_sec=start_sec,
            duration_sec=duration_sec,
        )
        return video, audio, "Multi-step Tier 0-2 recipe proxy; confirm fine timing & styling inside CapCut."

    if len(visual_steps) != len(visual_recipe):
        unsupported = sorted(
            {
                str(step.get("action") or "(missing action)")
                for step in visual_recipe
                if step not in visual_steps
            }
        )
        raise ValueError(
            "Coffee does not have a preview adapter for: "
            + ", ".join(unsupported)
            + ". No draft changes were made."
        )

    filters = [step for step in visual_steps if str(step.get("action", "")).lower() == "add_filter"]
    masks = [step for step in visual_steps if str(step.get("action", "")).lower() == "add_mask"]
    if len(filters) > 1 or len(masks) > 1:
        raise ValueError("Preview supports at most one filter and one mask in a tutorial recipe.")
    if any(int(step.get("clip_index", 0)) != 0 for step in masks):
        raise ValueError("The current mask preview supports video clip 0 only.")

    preview_end = float(start_sec) + float(duration_sec)
    for step in masks:
        info = ops.get_primary_video_info(draft_dir)
        clip_index = int(step.get("clip_index", 0))
        segments = info.get("segments") or []
        if clip_index < 0 or clip_index >= len(segments):
            raise ValueError(f"Mask preview clip {clip_index} does not exist in the draft.")
        target_range = segments[clip_index].get("target_timerange") or {}
        clip_start = int(target_range.get("start", 0)) / 1_000_000.0
        clip_end = clip_start + int(target_range.get("duration", 0)) / 1_000_000.0
        if float(start_sec) < clip_start or preview_end > clip_end:
            raise ValueError(
                f"Mask preview range must stay inside video clip {clip_index} "
                f"({clip_start:.2f}s–{clip_end:.2f}s) because applying a mask affects that whole clip."
            )

    for step in filters:
        step_start = float(step.get("start_sec", 0.0))
        step_end = float(step.get("end_sec", preview_end))
        if step_start > float(start_sec) or step_end < preview_end:
            raise ValueError(
                "Filter preview requires the selected preview window to be fully inside the filter's time range."
            )

    filter_name = None
    if filters:
        filter_name = str(filters[0].get("filter_name") or filters[0].get("filter") or filters[0].get("name") or "")
        if not filter_name:
            raise ValueError("The filter step is missing its filter name.")
        catalog.resolve_filter(filter_name)
    mask_name = None
    if masks:
        mask_name = str(masks[0].get("mask_type_name") or masks[0].get("mask_type") or masks[0].get("mask") or "")
        if not mask_name:
            raise ValueError("The mask step is missing its mask name.")
        catalog.resolve_mask(mask_name)

    video, audio = sprev.render_automator_preview(
        draft_dir,
        start_sec=start_sec,
        duration_sec=duration_sec,
        filter_name=filter_name,
        filter_intensity=float(filters[0].get("intensity", 0.65)) if filters else 0.65,
        mask_name=mask_name,
    )
    notes = []
    if filters:
        notes.append("Approximate filter proxy")
    if masks:
        notes.append("approximate mask proxy")
    notes.extend(
        str(step["execution_note"])
        for step in recipe
        if step.get("execution_note")
    )
    return video, audio, "; ".join(notes) + "; source-footage proxy, not a full timeline render; confirm in CapCut."


__all__ = [
    "build_tutorial_recipe",
    "get_tutorial",
    "list_tutorials",
    "preview_automation_recipe",
]
