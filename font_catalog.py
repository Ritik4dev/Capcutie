"""Unlimited Font Catalog (All System Fonts + On-Demand Google Fonts API Cache).

Discovers every installed `.ttf`/`.otf` in Windows System Fonts plus a curated
multi-category Google Fonts library and resolves/downloads `.ttf` files on demand
into `_studio_cache/fonts/` with clean offline fallback so Text layers & TS Captions
always render crisp vector glyphs and sync cleanly to CapCut drafts.
"""

from __future__ import annotations

import os
import re
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
FONT_CACHE_DIR = ROOT / "_studio_cache" / "fonts"

# Rich multi-category Google Fonts catalog (Sans, Serif, Display, Handwriting, Monospace)
GOOGLE_FONTS_CATALOG: tuple[tuple[str, str, str], ...] = (
    # Display / Short-form Viral Hooks
    ("Anton", "Display", "anton/Anton-Regular.ttf"),
    ("Bangers", "Display", "bangers/Bangers-Regular.ttf"),
    ("Bebas Neue", "Display", "bebasneue/BebasNeue-Regular.ttf"),
    ("Black Ops One", "Display", "blackopsone/BlackOpsOne-Regular.ttf"),
    ("Bungee", "Display", "bungee/Bungee-Regular.ttf"),
    ("Changa One", "Display", "changaone/ChangaOne-Regular.ttf"),
    ("Dela Gothic One", "Display", "delagothicone/DelaGothicOne-Regular.ttf"),
    ("Fugaz One", "Display", "fugazone/FugazOne-Regular.ttf"),
    ("Lilita One", "Display", "lilitaone/LilitaOne-Regular.ttf"),
    ("Luckiest Guy", "Display", "luckiestguy/LuckiestGuy-Regular.ttf"),
    ("Orbitron", "Display", "orbitron/static/Orbitron-Bold.ttf"),
    ("Oswald", "Display", "oswald/static/Oswald-Bold.ttf"),
    ("Passion One", "Display", "passionone/PassionOne-Bold.ttf"),
    ("Racing Sans One", "Display", "racingsansone/RacingSansOne-Regular.ttf"),
    ("Righteous", "Display", "righteous/Righteous-Regular.ttf"),
    ("Rubik Mono One", "Display", "rubikmonoone/RubikMonoOne-Regular.ttf"),
    ("Russo One", "Display", "russoone/RussoOne-Regular.ttf"),
    ("Staatliches", "Display", "staatliches/Staatliches-Regular.ttf"),
    ("Syne", "Display", "syne/static/Syne-ExtraBold.ttf"),
    ("Teko", "Display", "teko/static/Teko-Bold.ttf"),
    ("Titan One", "Display", "titanone/TitanOne-Regular.ttf"),
    ("Unbounded", "Display", "unbounded/static/Unbounded-Bold.ttf"),
    # Sans-Serif Modern UI / Editing
    ("Archive", "Sans", "archivo/static/Archivo-Bold.ttf"),
    ("DM Sans", "Sans", "dmsans/static/DMSans-Bold.ttf"),
    ("Figtree", "Sans", "figtree/static/Figtree-Bold.ttf"),
    ("Fredoka", "Sans", "fredoka/static/Fredoka-SemiBold.ttf"),
    ("Inter", "Sans", "inter/static/Inter_18pt-Bold.ttf"),
    ("Kanit", "Sans", "kanit/Kanit-Bold.ttf"),
    ("League Spartan", "Sans", "leaguespartan/static/LeagueSpartan-Bold.ttf"),
    ("Manrope", "Sans", "manrope/static/Manrope-Bold.ttf"),
    ("Montserrat", "Sans", "montserrat/static/Montserrat-ExtraBold.ttf"),
    ("Nunito", "Sans", "nunito/static/Nunito-Bold.ttf"),
    ("Outfit", "Sans", "outfit/static/Outfit-Bold.ttf"),
    ("Plus Jakarta Sans", "Sans", "plusjakartasans/static/PlusJakartaSans-Bold.ttf"),
    ("Poppins", "Sans", "poppins/Poppins-Bold.ttf"),
    ("Quicksand", "Sans", "quicksand/static/Quicksand-Bold.ttf"),
    ("Raleway", "Sans", "raleway/static/Raleway-Bold.ttf"),
    ("Roboto", "Sans", "roboto/static/Roboto-Bold.ttf"),
    ("Roboto Condensed", "Sans", "robotocondensed/static/RobotoCondensed-Bold.ttf"),
    ("Rubik", "Sans", "rubik/static/Rubik-Bold.ttf"),
    ("Space Grotesk", "Sans", "spacegrotesk/static/SpaceGrotesk-Bold.ttf"),
    ("Urbanist", "Sans", "urbanist/static/Urbanist-Bold.ttf"),
    ("Work Sans", "Sans", "worksans/static/WorkSans-Bold.ttf"),
    # Editorial Serif
    ("Abril Fatface", "Serif", "abrilfatface/AbrilFatface-Regular.ttf"),
    ("Bodoni Moda", "Serif", "bodonimoda/static/BodoniModa_18pt-Bold.ttf"),
    ("Cinzel", "Serif", "cinzel/static/Cinzel-Bold.ttf"),
    ("Cormorant Garamond", "Serif", "cormorantgaramond/CormorantGaramond-Bold.ttf"),
    ("DM Serif Display", "Serif", "dmserifdisplay/DMSerifDisplay-Regular.ttf"),
    ("Instrument Serif", "Serif", "instrumentserif/InstrumentSerif-Regular.ttf"),
    ("Libre Baskerville", "Serif", "librebaskerville/LibreBaskerville-Bold.ttf"),
    ("Lora", "Serif", "lora/static/Lora-Bold.ttf"),
    ("Merriweather", "Serif", "merriweather/Merriweather-Bold.ttf"),
    ("Playfair Display", "Serif", "playfairdisplay/static/PlayfairDisplay-Bold.ttf"),
    ("Prata", "Serif", "prata/Prata-Regular.ttf"),
    # Handwriting / Signature Script
    ("Alex Brush", "Handwriting", "alexbrush/AlexBrush-Regular.ttf"),
    ("Allura", "Handwriting", "allura/Allura-Regular.ttf"),
    ("Caveat", "Handwriting", "caveat/static/Caveat-Bold.ttf"),
    ("Dancing Script", "Handwriting", "dancingscript/static/DancingScript-Bold.ttf"),
    ("Great Vibes", "Handwriting", "greatvibes/GreatVibes-Regular.ttf"),
    ("Indie Flower", "Handwriting", "indieflower/IndieFlower-Regular.ttf"),
    ("Kalam", "Handwriting", "kalam/Kalam-Bold.ttf"),
    ("Lobster", "Handwriting", "lobster/Lobster-Regular.ttf"),
    ("Pacifico", "Handwriting", "pacifico/Pacifico-Regular.ttf"),
    ("Permanent Marker", "Handwriting", "permanentmarker/PermanentMarker-Regular.ttf"),
    ("Sacramento", "Handwriting", "sacramento/Sacramento-Regular.ttf"),
    ("Satisfy", "Handwriting", "satisfy/Satisfy-Regular.ttf"),
    ("Shadows Into Light", "Handwriting", "shadowsintolight/ShadowsIntoLight-Regular.ttf"),
    ("Yellowtail", "Handwriting", "yellowtail/Yellowtail-Regular.ttf"),
    # Monospace / Technical HUD
    ("Fira Code", "Monospace", "firacode/static/FiraCode-Bold.ttf"),
    ("IBM Plex Mono", "Monospace", "ibmplexmono/IBM Plex Mono-Bold.ttf"),
    ("JetBrains Mono", "Monospace", "jetbrainsmono/static/JetBrainsMono-Bold.ttf"),
    ("Roboto Mono", "Monospace", "robotomono/static/RobotoMono-Bold.ttf"),
    ("Source Code Pro", "Monospace", "sourcecodepro/static/SourceCodePro-Bold.ttf"),
    ("Space Mono", "Monospace", "spacemono/SpaceMono-Bold.ttf"),
)

_SYS_CACHE: list[dict[str, str]] | None = None


def list_system_fonts() -> list[dict[str, str]]:
    """Scan local Windows + cached fonts into sorted entries."""
    global _SYS_CACHE
    if _SYS_CACHE is not None:
        return list(_SYS_CACHE)
    entries: list[dict[str, str]] = []
    seen_names: set[str] = set()
    roots = [
        Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts",
        Path.home() / "AppData" / "Local" / "Microsoft" / "Windows" / "Fonts",
        FONT_CACHE_DIR,
    ]
    for folder in roots:
        if not folder.exists():
            continue
        for ext in ("*.ttf", "*.otf"):
            for fp in folder.glob(ext):
                stem = fp.stem.replace("_", " ").replace("-", " ").strip()
                key = stem.lower()
                if key in seen_names:
                    continue
                seen_names.add(key)
                cat = "Local" if folder != FONT_CACHE_DIR else "Cached"
                entries.append(
                    {
                        "family": stem,
                        "category": cat,
                        "source": "local",
                        "path": str(fp),
                        "rel_url": "",
                    }
                )
    entries.sort(key=lambda e: e["family"].lower())
    _SYS_CACHE = entries
    return list(entries)


def list_all_fonts(query: str = "", category: str = "All") -> list[dict[str, str]]:
    """Return unified list of local system fonts + Google Fonts API catalog."""
    q = query.strip().lower()
    cat = category.strip()
    local = list_system_fonts()
    local_by_key = {e["family"].lower(): e["path"] for e in local}

    out: list[dict[str, str]] = []
    used: set[str] = set()

    for fam, gcat, rel in GOOGLE_FONTS_CATALOG:
        if cat not in ("", "All", "Google Fonts") and gcat.lower() != cat.lower():
            continue
        if q and q not in fam.lower() and q not in gcat.lower():
            continue
        cached_file = FONT_CACHE_DIR / f"{fam.replace(' ', '_')}.ttf"
        resolved = str(cached_file) if cached_file.exists() else local_by_key.get(fam.lower(), "")
        out.append(
            {
                "family": fam,
                "category": gcat,
                "source": "cached" if cached_file.exists() else "google",
                "path": resolved,
                "rel_url": rel,
            }
        )
        used.add(fam.lower())

    if cat in ("", "All", "Local", "System"):
        for e in local:
            if e["family"].lower() in used:
                continue
            if q and q not in e["family"].lower():
                continue
            out.append(dict(e))

    # Dynamic arbitrary Google Font lookup when user searches a custom font name not in static catalog
    if q and not any(q == x["family"].lower() for x in out) and cat in ("", "All", "Google Fonts"):
        custom_title = query.strip().title()
        cached_file = FONT_CACHE_DIR / f"{custom_title.replace(' ', '_')}.ttf"
        out.insert(
            0,
            {
                "family": custom_title,
                "category": "Google Query",
                "source": "cached" if cached_file.exists() else "google",
                "path": str(cached_file) if cached_file.exists() else "",
                "rel_url": "",
            },
        )
    return out


def fetch_google_font_ttf(family_name: str, *, timeout: float = 8.0) -> Path | None:
    """Download a Google Font `.ttf` via Google Fonts CSS2 API (with GitHub mirror fallback) into _studio_cache/fonts."""
    clean = str(family_name or "").strip()
    if not clean:
        return None
    FONT_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    target = FONT_CACHE_DIR / f"{clean.replace(' ', '_')}.ttf"
    if target.exists() and target.stat().st_size > 4096:
        return target

    # 1. Google Fonts CSS2 API with legacy User-Agent returns direct .ttf URLs
    css_url = f"https://fonts.googleapis.com/css2?family={urllib.parse.quote_plus(clean)}:wght@400;700&display=swap"
    req = urllib.request.Request(
        css_url,
        headers={"User-Agent": "Mozilla/4.0 (compatible; MSIE 8.0; Windows NT 6.1)"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            css_txt = resp.read().decode("utf-8", errors="ignore")
        urls = re.findall(r"url\((https://[^)]+\.(?:ttf|otf))\)", css_txt)
        if urls:
            dl_url = urls[-1]  # prefer heavier weight (700) when available
            dl_req = urllib.request.Request(dl_url, headers={"User-Agent": "CoffeeStudio/1.0"})
            with urllib.request.urlopen(dl_req, timeout=timeout) as fresp:
                blob = fresp.read()
            if len(blob) > 4096:
                target.write_bytes(blob)
                return target
    except Exception:
        pass

    # 2. Direct google/fonts GitHub ofl/ fallback if listed in catalog
    rel = next((r for f, _c, r in GOOGLE_FONTS_CATALOG if f.lower() == clean.lower()), "")
    if rel:
        gh_url = f"https://raw.githubusercontent.com/google/fonts/main/ofl/{urllib.parse.quote(rel)}"
        try:
            dl_req = urllib.request.Request(gh_url, headers={"User-Agent": "CoffeeStudio/1.0"})
            with urllib.request.urlopen(dl_req, timeout=timeout) as fresp:
                blob = fresp.read()
            if len(blob) > 4096:
                target.write_bytes(blob)
                return target
        except Exception:
            pass
    return None
