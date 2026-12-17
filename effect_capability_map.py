"""Evidence-based matching of Python FX operations to Coffee/CapCut paths.

This classifies capabilities and reports candidates; it does not mutate drafts
or claim visual equivalence. Each match retains recipe source-line evidence.
"""

from __future__ import annotations

import argparse
import json
from functools import lru_cache
from pathlib import Path
import re
import sys
from typing import Any

from effect_script_analyzer import DEFAULT_SCRIPT, analyze_file
from effect_native_routes import NATIVE_APPROXIMATE_FX_ROUTES


CAPABILITIES: dict[str, dict[str, Any]] = {
    "image_layer_transform": {
        "observed": ("image_or_raster_layer_candidate", "position_scale_rotation_alpha"),
        "project_path": "capcut_draft_ops.py: VideoSegment / editable photo layer keyframes",
        "support": "conditional",
        "gap": "Only when the placed image remains an independent source layer; layers already flattened or synthesized in c.img cannot be recovered.",
    },
    "text_layer": {
        "observed": ("text_drawing_candidate",),
        "project_path": "capcut_draft_ops.py: TextSegment caption and linked photo-text tracks",
        "support": "conditional",
        "gap": "Requires recoverable text, font, style, layout, and timing. Rasterized or procedurally drawn text stays a raster fallback.",
    },
    "generated_graphic": {
        "observed": ("generated_raster_graphic",),
        "project_path": "CapCut image overlay / VideoSegment; selected text primitives can use TextSegment",
        "support": "partial",
        "gap": "Python drawing primitives can be preserved as transparent raster layers, but are not automatically editable vector/shape objects.",
    },
    "keyframed_motion": {
        "observed": ("time_or_value_curve_helper", "procedural_animation_curve_candidate"),
        "project_path": "capcut_draft_ops.py: common_keyframes; effect_motion.py: shared validated curves",
        "support": "conditional",
        "gap": "A known property curve can be sampled to keyframes. Arbitrary Python easing, frame-dependent branches, and interpolation parity need per-rule comparison.",
    },
    "camera_transform": {
        "observed": ("whole_frame_camera_transform",),
        "project_path": "capcut_draft_ops.py: reframe/zoom keyframes on a base clip",
        "support": "partial",
        "gap": "Only maps cleanly when the camera operation targets the base clip. Python may warp an already composited frame and subject mask together.",
    },
    "mask_or_occlusion": {
        "observed": ("subject_occlusion_mode", "face_occlusion_guard", "alpha_composite"),
        "project_path": "capcut_automator.py:add_mask_to_video_clip; body_tracker.py: tracked qtrle subject-cutout overlay",
        "support": "partial",
        "gap": "Six mask types and subject-cutout tracks exist, but arbitrary c.m mattes, per-layer alpha gates, and face guard formulas are not equivalent by default.",
    },
    "pixel_processing": {
        "observed": ("pixel_or_raster_operation", "custom_pixel_processing_candidate"),
        "project_path": "repos/claude-video-effects/scripts/fx.py custom renderer",
        "support": "fallback",
        "gap": "OpenCV/NumPy operations alter pixels directly. A native filter/effect is only a candidate after semantic and frame-level matching; otherwise render/fallback is required.",
    },
    "asset_input": {
        "observed": ("image_asset_or_card_source",),
        "project_path": "CapCut VideoMaterial / ImageMaterial and existing asset import paths",
        "support": "conditional",
        "gap": "Input paths, generated assets, source dimensions, crop, and alpha must be resolved before the layer can be emitted.",
    },
}


def _normalize_title(value: str) -> str:
    value = re.sub(r"\s*\([^)]*\)", " ", str(value or ""))
    return " ".join(value.casefold().split())


@lru_cache(maxsize=1)
def _official_cache_snapshot() -> dict[str, Any]:
    """Read the project's local CapCut cache catalog once; never fetch network assets."""
    try:
        import capcut_catalog as catalog

        rows = catalog.load_official_capcut_catalog(limit_per_kind=2000)
        counts = {kind: len(items) for kind, items in rows.items()}
        titles = {
            _normalize_title(str(item.get("title", "")))
            for items in rows.values()
            for item in items
            if item.get("title")
        }
        return {"counts": counts, "titles": titles, "error": None}
    except Exception as exc:
        return {"counts": {}, "titles": set(), "error": type(exc).__name__}


def _availability_for_title(title: str) -> str:
    snapshot = _official_cache_snapshot()
    if snapshot["error"]:
        return "cache_read_error"
    if not any(snapshot["counts"].values()):
        return "unknown_empty_local_cache"
    return "exact_title_in_local_cache" if _normalize_title(title) in snapshot["titles"] else "not_found_in_local_cache"


def _native_visual_candidates(recipe: dict[str, Any]) -> list[dict[str, Any]]:
    """Find name/operation lookalikes in the project's free enum catalog.

    This only surfaces candidates. It is intentionally separate from the
    semantic capability matches, because an effect name does not prove parity.
    """
    try:
        import capcut_catalog as catalog

        scene = [name for name, _ in catalog.list_all_free_scene_effects()]
        filters = [name for name, _ in catalog.list_all_free_filters()]
    except Exception as exc:
        return [{"status": "catalog_unavailable", "reason": str(exc), "apply_allowed": False}]

    output: list[dict[str, Any]] = []
    for call in recipe.get("call_sites", []):
        name = str(call.get("name", ""))
        expr = str(call.get("expression", ""))
        kind: str | None = None
        catalog_names: list[str] = []
        basis = ""
        rationale = ""

        if name in {"cv2.GaussianBlur", "ImageFilter.GaussianBlur"}:
            kind, catalog_names, basis = "scene_effect", scene, "blur"
            rationale = "Python Gaussian blur radius/kernel behavior differs from the named CapCut effect parameters."
        elif name == "grade":
            lowered = expr.casefold()
            if "'bw'" in lowered or '"bw"' in lowered:
                kind, catalog_names, basis = "filter", filters, "b&w"
                rationale = "Candidate monochrome look; Python grade math and filter curve are not proven equivalent."
            elif "'warm'" in lowered or '"warm"' in lowered:
                kind, catalog_names, basis = "filter", filters, "warm"
                rationale = "Candidate warm look; RGB gain/offset behavior must be compared against the filter."
            elif "'moody'" in lowered or '"moody"' in lowered:
                kind, catalog_names, basis = "filter", filters, "moody"
                rationale = "Candidate mood look; Python shadows/contrast behavior is custom and may differ."
        elif name == "vignette":
            kind, catalog_names, basis = "scene_effect", scene, "vignette"
            rationale = "Python vignette is face-mask aware; native vignette parameter and subject protection differ."

        if not kind:
            continue
        matches = [label for label in catalog_names if basis in label.casefold()]
        if basis == "blur":
            # Keep generic blur candidates first; motion blur, transition blur,
            # and directional blur are semantically different operations.
            matches.sort(key=lambda label: (
                0 if label.split(" (", 1)[0].strip().casefold() == "blur" else 1,
                any(token in label.split(" (", 1)[0].strip().casefold() for token in ("motion", "diagonal", "open")),
                label.casefold(),
            ))
        matches = matches[:5]
        if not matches:
            continue
        output.append({
            "source_operation": name,
            "source_line": int(call.get("line", 0)),
            "source_expression": expr,
            "catalog_type": kind,
            "candidates": matches,
            "status": "visual_candidate_only",
            "parity": "not_established",
            "availability": {
                "candidates": [
                    {"title": label, "status": _availability_for_title(label)}
                    for label in matches
                ],
                "scope": "exact title lookup in local CapCut cache snapshot",
            },
            "rationale": rationale,
            "apply_allowed": False,
        })
    return output


def match_recipe_capabilities(recipe: dict[str, Any]) -> dict[str, Any]:
    """Return conservative capability matches with source lines and caveats."""
    observed_at: dict[str, set[int]] = {}
    for call in recipe.get("call_sites", []):
        for semantic in call.get("semantics", []):
            observed_at.setdefault(semantic, set()).add(int(call.get("line", 0)))

    matches: list[dict[str, Any]] = []
    for capability_id, spec in CAPABILITIES.items():
        observed = [tag for tag in spec["observed"] if tag in observed_at]
        if not observed:
            continue
        matches.append({
            "capability": capability_id,
            "observed_semantics": observed,
            "source_lines": sorted({line for tag in observed for line in observed_at[tag] if line > 0}),
            "project_path": spec["project_path"],
            "support": spec["support"],
            "gap": spec["gap"],
            "visual_parity": "not_established",
        })

    tags = set(observed_at)
    has_pixels = bool(tags & {"pixel_or_raster_operation", "custom_pixel_processing_candidate"})
    has_draw = bool(tags & {"generated_raster_graphic", "text_drawing_candidate"})
    route_spec = NATIVE_APPROXIMATE_FX_ROUTES.get(str(recipe.get("name") or "").casefold())
    whole_recipe_route = None
    if route_spec:
        whole_recipe_route = {
            "status": "native_approximation",
            "filters_by_grade": dict(route_spec["filters"]),
            "scene_effect": route_spec["scene_effect"],
            "conditions": route_spec["conditions"],
            "limitations": route_spec["limitations"],
            "visual_parity": "not_established",
        }
    if has_pixels:
        disposition = "custom_renderer_fallback_required"
    elif has_draw or matches:
        disposition = "layer_translation_candidate_requires_rule_validation"
    else:
        disposition = "unmapped"
    return {
        "recipe": recipe.get("name"),
        "source_location": recipe.get("source_location"),
        "observed_semantics": sorted(tags),
        "capability_matches": matches,
        "native_visual_candidates": _native_visual_candidates(recipe),
        "whole_recipe_native_route": whole_recipe_route,
        "disposition": disposition,
        "draft_mutation_allowed": False,
    }


def build_capability_report(script: Path = DEFAULT_SCRIPT, selected: str | None = None) -> dict[str, Any]:
    manifest = analyze_file(script)
    recipes = manifest["recipes"]
    if selected:
        recipes = [r for r in recipes if str(r.get("name", "")).casefold() == selected.casefold()]
        if not recipes:
            raise ValueError(f"No registered effect named {selected!r}")
    return {
        "schema_version": "coffee.effect-capability-report.v1",
        "source": manifest["source"],
        "capability_registry": CAPABILITIES,
        "native_approximate_routes": NATIVE_APPROXIMATE_FX_ROUTES,
        "local_resource_cache": {
            "counts": _official_cache_snapshot()["counts"],
            "status": "read_error" if _official_cache_snapshot()["error"] else (
                "empty" if not any(_official_cache_snapshot()["counts"].values()) else "loaded"
            ),
            "note": "Read-only local snapshot. Empty means availability is unknown, not absent; cache titles are checked by exact normalized title only.",
        },
        "recipes": [match_recipe_capabilities(recipe) for recipe in recipes],
        "note": "Matches are source-evidenced candidates, not proof of native equivalence and not draft instructions.",
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", nargs="?", type=Path, default=DEFAULT_SCRIPT)
    parser.add_argument("--effect", help="report one registered effect")
    parser.add_argument("--json-out", type=Path, help="write a JSON capability report")
    args = parser.parse_args()
    report = build_capability_report(args.script, args.effect)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{report['source']['name']} | {len(report['recipes'])} recipe(s) | capability candidates only")
    for recipe in report["recipes"]:
        print(f"\n{recipe['recipe']} — {recipe['disposition']}")
        route = recipe.get("whole_recipe_native_route")
        if route:
            print(
                "  whole-recipe native route: "
                f"{', '.join(route['filters_by_grade'].values())} + {route['scene_effect']} "
                f"({route['status']}; parity not established)"
            )
        for match in recipe["capability_matches"]:
            lines = ",".join(map(str, match["source_lines"]))
            print(f"  {match['capability']}: {match['support']} (fx.py:{lines})")
        for match in recipe["native_visual_candidates"]:
            availability = sorted({
                item["status"]
                for item in match.get("availability", {}).get("candidates", [])
            })
            print(
                f"  native candidate: {', '.join(match.get('candidates', []))} "
                f"({match.get('status')}; availability={','.join(availability) or 'unknown'}; "
                "not parity-verified)"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
