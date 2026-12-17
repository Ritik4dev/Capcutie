"""Whole-recipe native CapCut routes for effects with an explicit mapping."""

from __future__ import annotations

from typing import Any


NATIVE_APPROXIMATE_FX_ROUTES: dict[str, dict[str, Any]] = {
    # The Python version ramps this grade and protects the face from its
    # vignette. The native layers are a useful editable approximation.
    "moody": {
        "filters": {"moody": "Moody Dark", "warm": "Warm Amber", "bw": "B&W 2"},
        "scene_effect": "Vignette",
        "parity": "approximate",
        "conditions": "Only route when this is the sole queued effect and editable CapCut layers are enabled.",
        "limitations": "Filter strength is static and native Vignette is not face-mask aware.",
    },
}


def resolve_native_approximate_fx_route(item: dict[str, Any]) -> dict[str, Any] | None:
    """Resolve an item's explicitly mapped native route against project enums."""
    fx_name = str(item.get("fx") or "").strip().lower()
    spec = NATIVE_APPROXIMATE_FX_ROUTES.get(fx_name)
    if not spec:
        return None
    grade = str(item.get("grade") or "moody").strip().lower()
    filter_name = spec["filters"].get(grade)
    if not filter_name:
        return None
    try:
        import capcut_catalog as catalog

        return {
            "filter_name": filter_name,
            "filter_enum": catalog.resolve_filter(filter_name),
            "scene_effect_name": spec["scene_effect"],
            "scene_effect_enum": catalog.resolve_scene_effect(spec["scene_effect"]),
            "parity": spec["parity"],
        }
    except (ImportError, ValueError):
        return None
