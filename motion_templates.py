"""Original Coffee motion templates assembled from existing Coffee effects."""

from __future__ import annotations


MOTION_TEMPLATES: tuple[dict[str, str], ...] = (
    {
        "id": "orbit_showcase",
        "label": "Orbit Showcase",
        "effect": "orbit",
        "description": "Circle a set of images around the subject, with cards passing behind and in front.",
    },
    {
        "id": "layered_reveal",
        "label": "Layered Reveal",
        "effect": "fan-build",
        "description": "Reveal a deck of image cards one by one, then hold the finished composition.",
    },
    {
        "id": "rotating_media_deck",
        "label": "Rotating Media Deck",
        "effect": "carousel-spin",
        "description": "Bring a set of image cards through a rotating carousel and settle on a hero card.",
    },
    {
        "id": "split_story",
        "label": "Split Story",
        "effect": "broll-split",
        "description": "Show supporting media in a framed panel while the original video remains visible.",
    },
    {
        "id": "stacked_moments",
        "label": "Stacked Moments",
        "effect": "noise",
        "description": "Build a layered stack of image cards around the speaker over time.",
    },
    {
        "id": "phone_feature",
        "label": "Phone Feature",
        "effect": "phone-fan",
        "description": "Present a set of image cards in a phone-shaped fan composition.",
    },
)


def get_motion_templates() -> list[dict[str, str]]:
    """Return fresh dictionaries so UI metadata edits cannot mutate the catalog."""
    return [dict(item) for item in MOTION_TEMPLATES]
