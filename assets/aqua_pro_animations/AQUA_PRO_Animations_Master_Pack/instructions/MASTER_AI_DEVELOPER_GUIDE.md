# AQUA PRO • COMPLETE LIVE UI ANIMATION MASTER PACK (PARTS 1, 2 & 3)

## Integration Rules for Your AI Developer
1. **Zero Layout Geometry Changes:** Mount every component directly inside your existing Premiere-style docked NLE containers without adding floating bottom docks or altering panel dimensions.
2. **Theme-Neutral Styling:** Components use translucent dark/light glass and neutral utility tokens so your color system controls all brand hues automatically.
3. **Untouched Original Reference Media:** Every original reference video and image is included inside `reference_media/` in each part folder so your AI can inspect exact timing curves directly.

---

## PART 1 — Core Section & Status Transitions (`part1_core_transitions/`)
- **`SmoothSectionSwitcher`** (`reference_media/switiching_sections.jpg`):
  - **Mount:** Top navigation strip of the left **AI Booster & Preset Vault** dock (`Presets`, `Reel Ripper`, `Captions`, `SFX`, `Clip Cutting`, `Refresh Style`).
  - **Behavior:** Spring-gliding active pill (`layoutId="nle-active-section-pill"`, `stiffness: 420, damping: 32, mass: 0.8`) with an emerald active dot.
- **`PrismaticAIStatusCapsule`** (`reference_media/thinking_status_capsule.mp4`):
  - **Mount:** Top header bar (`AI Engine` status pill) and **Reel Ripper** extraction status pill.
  - **Behavior:** Smooth internal chromatic light sweep with blur-dissolve label transitions.
- **2×2 Liquid Color-Inversion Swap** (`reference_media/liquid_color_inversion_swap.mp4`):
  - **Mount:** Inside the `Presets` and `Captions` `2×2` grids—clicking a preset inverts the selected card into the active liquid pool while displacing the resting fill outward.

---

## PART 2 — Precision Tick-Wave Ruler, Sliders & Panel Transitions (`part2_precision_sliders_and_rulers/`)
- **`AcousticTickRulerSlider`** (`reference_media/acoustic_tick_ruler_slider.mp4`):
  - **Mount:** **Effect Controls** (`Rotation`, `Speed Ramp`, `Beat Interval`) and **Clip Cutting** (`Minimum Clip Length`).
  - **Behavior:** Fixed center vertical needle, black pill readout (`01`–`30`) with vertical digit roll, and Gaussian bell-curve tick wave (`height = 8 + 14 * exp(-dist^2 / 18)`).
- **`NLEControlSlidersKit`** (`reference_media/control_sliders_kit.jpg`):
  - **Mount:** **Effect Controls**, **Refresh Style**, and **Export** popover (`Blend Intensity`, `LUT Hue Shift`, `White Balance`, `Aspect Ratio 1:1 / 16:9 / 9:16`, `Background Erase hidden/visible`, `Export Format mp4/mov/gif`).
- **`SmoothPanelTransitionWrapper`** (`reference_media/smooth_panel_transitions.mp4`):
  - **Mount:** Wraps panel content views (`Presets`, `Captions`, `SFX`, `Clip Cutting`, `Refresh Style`) for `240ms` cubic-bezier `[0.22, 1, 0.36, 1]` micro-scale and vertical slide transitions.

---

## PART 3 — 16-State Animated Micro-Icons & Tactile Controls (`part3_micro_state_icons_and_tactile_controls/`)
- **`AIActivityMicroIcon`** (`reference_media/16_state_micro_icons.mp4`):
  - **Mount:** Inline next to AI actions across your editor (`Thinking`, `Searching`, `Reading`, `Planning`, `Calculating`, `Listening`, `Uploading`, `Summarizing`, `Coding`, `Checking`).
  - **Behavior:** Exact minimalist black squircle (`#161719`) micro-animations (3-dot wave, 4×4 scanning radar grid, 5-bar symmetric equalizer, rotating upload progress ring, checklist auto-tick, and animated checkmark completion).
- **`FrostedPerforatedToggle`** (`reference_media/frosted_perforated_toggle.jpg`):
  - **Mount:** Feature switches (`Beat-Sync 128 BPM`, `Auto-Transcribe AI`, `Auto-Ducking SFX`, `Ripple Edit Timeline`).
  - **Behavior:** Spring-animated (`stiffness: 450, damping: 28`) frosted glass thumb cap with a `3×5` micro-dimpled grip array sliding over an internal illuminated track.
- **`ChromaticPrismPillButton`** (`reference_media/chromatic_prism_ring_button.jpg` + `reference_media/chromatic_prism_ring_motion.mp4`):
  - **Mount:** Primary high-craft triggers (`Extract Style`, `Apply Preset`, `Render & Share`).
  - **Behavior:** Dark smoked-glass pill featuring a circular icon orb ringed by a `360°` rotating conic-gradient chromatic dispersion halo on hover.
