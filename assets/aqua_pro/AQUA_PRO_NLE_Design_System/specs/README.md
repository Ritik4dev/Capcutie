# AQUA PRO • NLE STUDIO — Complete UI/UX & Engineering Asset Pack

## 1. Architecture Overview (Premiere-Style Docked Grid)
- **Zero Wasted Space:** Edge-to-edge multi-panel NLE workspace (`1920x1080` baseline) with no floating bottom notches.
- **Top Utility Bar (`44px`):** `File / Edit / Clip / Sequence / Marker / Graphics`, `Undo`, `Redo`, `Selection`, `Ripple Edit`, `Razor Cut`, `Slip`, `Keyframe Diamond`, `Snap`, `Magnet`, Workspace Switcher (`Editing | Effects | AI Booster | Audio | Color | Export`), live timecode (`00:14:23:12`), and `Export`.
- **Left Docked AI Booster (`320px`):** Six compact tabs (`Presets`, `Reel Ripper`, `Captions`, `SFX`, `Clip Cutting`, `Refresh Style`) plus global toggles (`Beat-Sync 128 BPM`, `Style Ingestion`).
- **Center-Left Effect Controls (`672px × 504px`):** Real keyframe diamond tracks (`Position`, `Scale`, `Rotation`, `Anchor Point`, `Opacity`) and interactive Bezier `Speed Graph`.
- **Center-Right Program Monitor (`876px × 504px`):** Preview stage with `1/2` resolution toggle, `Fit`, `Safe` guides, transport controls, and stereo `dB` audio meters.
- **Bottom Multi-Track Timeline (`1552px × 432px`):** `CC` Caption track, `V1–V3` Video tracks (`Ripple Cut`, `Cross Dissolve`), and `A1–A3` Audio/SFX tracks with volume keyframe envelopes.

## 2. 2×2 Liquid Color-Inversion Swap Mechanic
- Located inside the `Presets` and `Captions` 2×2 grids (`components/LiquidPresetGrid.tsx`).
- Inactive cards sit in frosted porcelain (`#EEF2F6`) with dark slate typography.
- On click, the obsidian-cobalt liquid pool (`layoutId="liquid-inversion-pool"`) transitions into the selected card using spring physics (`stiffness: 420, damping: 28, mass: 0.8`), inverting the card's background and typography while displacing the light rim outward.

## 3. Included Files
- `tokens/design-tokens.json` — Exact hex colors, gradients, typography, and layout dimensions.
- `tokens/aqua-pro-theme.css` — Ready-to-use CSS variables and glassmorphism utility classes.
- `components/LiquidPresetGrid.tsx` — Production React + Framer Motion component with SVG gooey filter.
- `svg_icons/` — Clean vector icons (`razor-cut.svg`, `keyframe-diamond.svg`, `reel-ripper.svg`, `sfx-waveform.svg`, `magnet-snap.svg`).
