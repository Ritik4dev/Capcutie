"""Pure motion curves shared by the Python FX renderer and CapCut adapter.

Keep this module free of image, GUI, and CapCut dependencies so both paths can
evaluate identical timing and angle curves.
"""

from __future__ import annotations


def temporal_progress(progress: float, curve: str = "linear") -> float:
    """Map normalized effect time through a curve shared by preview and CapCut layers."""
    u = max(0.0, min(1.0, float(progress)))
    key = str(curve or "linear").strip().lower().replace("_", "-")
    if key in ("ease-in", "in"):
        return u * u
    if key in ("ease-out", "out"):
        return 1.0 - (1.0 - u) ** 2
    if key in ("smooth", "smoothstep", "ease-in-out"):
        return u * u * (3.0 - 2.0 * u)
    return u


def fan_build_curve(card_index: int, total_cards: int, local_time: float) -> tuple[float, float]:
    """Return (ease progress, angle degrees) for one fan-build card.

    The launch delay, 300 ms cubic ease-out, and -95..-62/+62 degree fan
    endpoints match the source Python effect. Coordinates and face geometry
    are deliberately handled by adapters because their source measurements
    differ and must not be silently treated as equivalent.
    """
    count = max(1, int(total_cards))
    index = max(0, min(count - 1, int(card_index)))
    t0 = 0.055 * index
    progress = max(0.0, min(1.0, (float(local_time) - t0) / 0.30))
    eased = 1.0 - (1.0 - progress) ** 3
    target_angle = -62.0 + 124.0 * index / max(1, count - 1)
    angle = -95.0 + (target_angle + 95.0) * eased
    return eased, angle
