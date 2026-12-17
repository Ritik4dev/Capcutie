# Coffee CapCut Studio — Editor Upgrade Progress Report

Updated: 2026-12-08
Workspace: `C:\Users\ritik_kk99eyc\Downloads\asddf`

## Current objective
Make applying Claude FX to a CapCut timeline substantially faster, then rebuild the Effects Studio around a visual editor workflow. Keep every step reviewable and resume-ready.

## Phase 1 — Claude FX apply performance

### Root cause found
The effect preview is quick because it renders a short, low-resolution preview. Applying to the timeline follows a different path:

1. The GUI calls `run_with_safe_capcut_reload()`. When CapCut has the draft open, it must go Home before disk edits and then reopen the draft. This is necessary to avoid CapCut overwriting external JSON edits; some of the perceived delay is this safe reload.
2. For non-native Claude FX, `apply_claude_effects_to_draft()` may extract and encode a source-video slice.
3. `repos/claude-video-effects/scripts/fx.py` previously ran MediaPipe selfie segmentation and face detection on every frame in the effect window, then decoded and rendered the whole output frame-by-frame and encoded it. Native CapCut effects are GPU timeline objects; this custom Python/OpenCV path is fundamentally more work than CapCut toggling a built-in effect.

### Change made in this pass
- FX tracking now samples at 6 fps by default and interpolates person masks and face anchors between analyzed frames. This cuts model/detector invocations substantially while retaining per-frame effect rendering.
- Timeline application now uses FFmpeg's `ultrafast` H.264 preset at the existing CRF and output dimensions. This prioritizes interactive turnaround without changing the configured resolution.
- The user-visible preview and CapCut reload safety path are unchanged.

### Files changed
- `repos/claude-video-effects/scripts/fx.py`
- `capcut_draft_ops.py`

### Limits / next performance step
This is an incremental speed fix, not a guarantee of 1–2 second application for arbitrary custom effects. The render still evaluates every output frame on CPU. CapCut's instant-feeling built-ins are native GPU effects; matching that responsiveness for custom effects needs a live low-resolution GPU preview and deferred/high-quality render, or converting particular effects to native CapCut layers. The GUI's safe Home/reopen bounce also has a real cost when a draft is open.

### Verification
- `py_compile` passed for the changed modules and the repository suite passed: `ALL_STUDIO_CHECKS_PASSED` (includes the FX still render and CapCut 9.9 mirror/editable-track checks).
- A real before/after timing still needs a representative local draft and should report source duration, effect window, resolution, whether CapCut was open, and total time split by reload / analysis / render / reopen.

## Inspiration site notes

- **Bloop templates** (`https://bloop.wtf/en/templates`): left-side searchable animation/template catalog; categories; project canvas; ratio presets; playback/scrubbing and zoom; export flow; gallery with filters. This suggests a searchable visual effect browser beside a persistent preview and timeline.
- **Dooicons** (`https://dooicons.vercel.app/`): use as an icon/emoji source candidate. Import must be preview-first, with attribution/source and license metadata retained.
- **Type Garden** (`https://type-garden.vercel.app/`) and **Moss Type** (`https://moss-type.vercel.app/`): customizable type/motion graphic inspiration. Recreate as editable text presets/templates rather than copying website source.
- **HoloSticker** (`https://www.holosticker.dev/`): sticker formation inspiration for a future sticker builder.
- **PNGimg** (`https://pngimg.com/`): transparent-image discovery candidate. Search results should show preview, source, and usage/license notes before import.

The text browser reader could inspect Bloop and PNGimg, but the other app-like sites require JavaScript and were not fully inspectable through that reader. These are interaction references, not a promise that the sites provide an MCP or a bulk-download API.

## Staged build plan

### Part 1 — Make apply measurably faster (active)
- Keep sampled tracking/interpolation and fast encoding.
- Add stage timings for safe reload, source extraction, tracking, effect rendering/encoding, draft save, and reopen.
- Benchmark low/medium/high durations and 1080/2160 outputs on a safe test draft.
- Use results to decide if a cached proxy or GPU preview is the next change; preserve the high-quality export path.

### Part 2 — Effects Studio layout and workflow (implemented)
- Left: search, categories, visual effect cards, animated previews, favorite/recent, queue.
- Right (required): persistent video preview above a draggable, zoomable multitrack timeline.
- Workflow: preview available effects → select effect → add photos/assets → edit parameters visually → apply as separate editable layers.
- Clicking a timeline layer selects it; dragging its left/right edge adjusts start/end; scrubbing updates preview immediately.
- Add undo/redo and visible progress/cancel for expensive background renders.

### Part 3 — Visual layer calibration
- Add direct-manipulation canvas handles for position, scale, rotation, crop, and anchor; reflect edits in the selected layer.
- Use track/layer types for FX overlays, images/stickers, captions, audio, and zooms; do not bake unrelated layers into one clip.
- Preserve CapCut's mirrored JSON save invariants and no-overlap-per-track rule.

### Part 4 — Image cutout and chroma key
- Per-image remove-background action with preview and reversible mask/refine controls.
- Optional object selection/refinement and edge cleanup.
- Chroma key controls: sample color, tolerance, spill suppression, feather/edge preview.
- Keep original asset and generated cutout linked so edits are reversible.

### Part 5 — Tracking and zoom tools
- Context-menu “Track” action for a selected layer: face/head, hand, or user-drawn point; show tracking path and allow corrections.
- Caption/object context menu → “Add zoom”: create a separate zoom layer centered on that target, with editable zoom-in/out strength, duration, easing, and target position.
- Preview zoom changes while scrubbing; write native keyframes to the draft.

### Part 6 — Reusable style memory
- Allow saving a default animation/effect preset per asset class or selected item (e.g., popup, icon, caption, sound cue).
- A new matching item can suggest the saved preset; user can preview and accept/decline.
- Store rule scope, effect parameters, strength, version, and source asset; allow edit/delete and avoid silently applying a style to unrelated items.

### Part 7 — Asset/template libraries
- Build an internal template format from independently implemented recipes inspired by Bloop's visible patterns: cover-flow, orbit, grid zoom, fan, masonry, spiral, wave, flip wall, vortex, clothesline, and related layouts.
- Add the Type Garden/Moss Type editable typography and HoloSticker formation ideas as optional recipe packs.
- Add Dooicons/PNGimg-style search/import only after a preview card shows the asset, source, dimensions, transparency, and license/usage note. Avoid bulk copying website code or assets without permission.
- Evaluate an image-search provider or user-opened Chrome workflow. Pinterest/Google access should be an explicit browse-and-preview step, with imports limited to assets the user chooses.

### Part 8 — Search/export/finishing
- Optional integrated asset search with source attribution and preview-first import.
- Export settings and progress clearly separated from interactive preview quality.
- Polish accessibility, keyboard shortcuts, empty/loading/error states, and project recovery.

## Continuation prompt for another AI

> Continue in `C:\Users\ritik_kk99eyc\Downloads\asddf`. Read `AI_QUICKSTART_STATE.json` and `SYMBOL_MAP.md` first; do not read the large GUI/draft files wholesale. Read this report. Part 1's FX renderer samples tracking at 6 fps and interpolates masks/face anchors, with FFmpeg `ultrafast` encoding; Part 2 has the left effect gallery/settings pane, persistent right preview, and effects timeline with scrubbing, draggable ranges, zoom, and Fit. Part 3A headline transforms and Part 3B selected-photo transforms use canvas handles; photo edits persist as offsets on the selected editable CapCut card track. Photo calibration runs on a clean source proxy, samples face/head anchors for the selected effect interval, and animates the separate photo overlay along the same sampled card motion used by the CapCut layer. `tests/verify_studio.py` passes. The calibration view still omits the other rendered effect layers and foreground subject occlusion. Preserve CapCut 9.9 mirrored JSON invariants; use `_load_draft_json()` / `_save_draft_json()` and `run_with_safe_capcut_reload()` for locked drafts. Update this report as work progresses.

## Current status
- Root cause identified.
- First performance change implemented.
- Verification passed; real timing benchmark still pending.
- Part 2 visual workbench and Part 3A/3B direct calibration are implemented and verified. Selected-photo calibration now follows sampled face/head motion while playing and scrubbing. Full effect composition and foreground occlusion remain follow-up work.
- Effect translation architecture documented. A non-executing Python AST analyzer reports source-located evidence for the 56 currently registered effect recipes; it emits analysis-only candidates, not CapCut draft mutations. The validated scene IR and native-effect matcher are not yet implemented.




## Part 2 — Effects Studio visual workbench (implemented)

- Replaced the full-width, vertically stacked Effects Studio with a horizontal workbench: effect gallery/settings on the left; a dedicated, always-expanded video monitor and timeline on the right.
- Added a purpose-built effects lane with selectable clips, timeline scrubbing, body dragging to move a clip, and left/right edge dragging to adjust its range. Range edits update the effect timing controls and the queued plan.
- Added timeline zoom in/out and Fit controls. Selecting a queued effect focuses the timeline around its range so short clips remain grabbable on long drafts.
- Effect video previews and saved-draft previews now load in the Effects Studio's right-side monitor; timeline scrubbing seeks within the currently loaded preview window.
- Applied the user's requested quieter neutral charcoal styling for this workbench, with subdued selection colors.

### Part 2 files
- `capcut_studio_dock.py`
- `visual_widgets.py`

### Part 2 verification
- Python compilation passed.
- `tests/verify_studio.py` passed: `ALL_STUDIO_CHECKS_PASSED` (including offscreen PySide6 UI initialization and preset parity).
- The app was not opened for a screenshot pass, per project instructions. Please inspect the Effects Studio workspace in Coffee and CapCut before we proceed to direct manipulation on the preview canvas.

### Next implementation slice
Part 3A headline calibration and Part 3B trajectory-aware photo calibration are implemented. Next: show the surrounding effect layers and subject occlusion in photo calibration, then object tracking and caption-targeted zoom controls.



## Part 3A — Direct headline calibration (implemented)

- The Effects preview now draws the headline as its own editable overlay over the effect video (the preview renderer suppresses only that headline, so it is not doubled).
- Drag the headline body to move it; use the lower-right handle to resize; use the top handle to rotate. Values are stored as normalized CapCut coordinates plus scale and rotation.
- The chosen transform is saved in the queued effect plan and used to configure the native editable CapCut TextSegment on apply. If a user has disabled editable text but changes the headline transform, apply still saves that headline as a separate text layer so the visual calibration is preserved; this does not force all photo layers to become editable.
- Per-photo labels remain in the effect render when the editable headline is suppressed.

### Part 3A verification
- Python compilation passed.
- `tests/verify_studio.py` passed: `ALL_STUDIO_CHECKS_PASSED`, including the effect render, mirrored draft and offscreen GUI checks.
- No screenshot pass was done in CapCut. Please visually inspect the handles and saved text placement when running Coffee/CapCut.

### Part 3B — Image/card layer calibration (implemented, first pass)
- Each photo card has an **Edit on preview** action. It extracts a clean source-footage proxy for that effect's range and draws the selected photo as a separate canvas layer, avoiding the flattened-photo duplicate while editing.
- The selected photo uses the same move, scale, and rotation handles as the headline. Its transform is stored by card index in the queued effect plan. During preview playback and scrubbing, it follows the card recipe's sampled position, scale, rotation, opacity, and nearest tracked face/head anchor.
- Applying the effect adds the transform delta to that card's sampled motion path and writes it into native CapCut photo keyframes. A calibrated photo remains editable even if the editable-photo toggle was off or the item was set to baked delivery.
- Limitation: the calibration view shows the source clip plus the selected card's animated layer. It does not yet reproduce other cards, photo labels, subject cutout/occlusion, or the rest of the effect composition while dragging. The applied CapCut layer keeps its generated animation with the chosen offset/scale/rotation applied.

### Part 3B verification
- Python compilation passed.
- `tests/verify_studio.py` passed: `ALL_STUDIO_CHECKS_PASSED` (draft mirror and editable layer checks plus offscreen UI initialization).
- No CapCut screenshot pass was done; inspect the card calibration view and saved animation in Coffee/CapCut.

## Effect translator — analyzer foundation
- Added `effect_script_analyzer.py`: parses `@effect` registrations without importing or executing `fx.py`, records the raw-byte source hash, function/helper/control-flow locations, direct call expressions, and `not_translated` candidate nodes with original parameter expressions for `place`, `comp`, `camera`, and `face_cam`.
- Current scan found 56 registered recipes (the `fx.py` module header still says “45 starter effects”). Each recipe is evaluated per frame by the custom renderer; many use raster drawing, NumPy/OpenCV pixel operations, and mask-based compositing, so not all can map to native CapCut controls.
- Added `EFFECT_TRANSLATOR_ARCHITECTURE.md` with the shared IR, precision policy, CapCut matching/fallback strategy, and risks.
- Status: analysis only. No recipe is yet converted automatically, and the analyzer output cannot be applied to a draft.
- First parity audit found a concrete divergence in `fan-build`. `effect_motion.py` now shares the launch/easing/angle curve across the Python renderer and editable CapCut sampler, aligns the editable rotation direction, and aligns the default card count at 13. Face center/radius and masking remain different, so the recipe is still approximate/unverified.
- Shared-curve checks passed for the initial launch, an eased intermediate sample, and the final card angle. The effect CLI also lists all 56 recipes with the new shared module import, and the full required verification suite passed after these changes.
- Verification on 2026-12-08: the required `tests/verify_studio.py` suite passed (`ALL_STUDIO_CHECKS_PASSED`), including Python compilation, `fx.py` still generation, CapCut 9.9 mirror/editable photo-text checks, offscreen UI initialization, and preset-key parity. Runtime emitted LiteRT/TFLite informational and warning logs; they did not fail the checks.
- Next implementation gate: preserve the exact face-width measurement in tracker anchors or define an explicit calibrated conversion to the renderer's face geometry. Then compare key frames for position, scale, rotation, alpha, and depth. Keep `fan-build` marked approximate/unverified until every supported input passes; retain the Python renderer fallback for mask/occlusion behavior that cannot be represented by CapCut layers.
- Do not treat the current AST candidate nodes as translated scene instructions. The analyzer stays non-executing and analysis-only until a rule has preconditions, emitted IR, parity fixtures, and a CapCut adapter using the mirrored-save path.

### Latest execution — effects timeline layer visibility
- Confirmed the Effects Studio already has the requested left controls and a persistent right-side monitor/timeline; this was present before this execution slice.
- Fixed a concrete timeline limitation: queued effects previously painted on top of one another in one `EFFECTS` row, hiding overlaps and making separate queued items hard to pick.
- Each queued effect now has a labeled `FX 1`, `FX 2`, … lane with its own draggable range. Clicking/dragging a lane selects and edits the corresponding plan item. The widget grows with the plan (up to its current 390px cap) so more layers are visible without enlarging an empty plan.
- Changed: `visual_widgets.py` (`EffectTimelineWidget`).
- Verification for this latest UI change: `git diff --check` passed (only Git's expected Windows line-ending notices). The full project verification suite was not rerun in this slice.
- Not complete: this is a queued-effects editing timeline, not yet a full CapCut-equivalent timeline for every applied image/audio/native/rendered layer. Object tracking, caption-targeted zoom, keyframe editing, background removal, chroma key, asset libraries/import, template recreation, per-object remembered presets, and large batches of native recipe routes remain planned work. The links in the brief are design/source references; no third-party assets have been bulk copied.

### Performance truth / handoff
- Fast Apply is the default 480px/20fps proxy path over only the affected time window; unsupported recipes render as a separate overlay so the source track is preserved. The renderer still processes output frames on CPU. This improves turnaround but does not guarantee CapCut-like 1–2 second application.
- A representative real-draft timing breakdown has not been captured. Measure safe reload, proxy extraction, optional tracking, Python frame render/encode, draft save, and reopen separately before claiming a speedup amount. CapCut's locked-draft Home/reopen safety sequence remains required when the app owns the draft.
- Do not mark the broad editor upgrade complete based on the timeline-lane fix.

### Latest execution — per-effect face anchoring and target zoom
- Each queued effect lane now has a right-click action to anchor/clear its target at the detected face/head. This is per-effect; the existing global Face-Track setting remains the default for items without an override.
- The anchor uses the nearest detected face sample to the effect midpoint, then stores the normalized target in the effect plan. This is a stable target anchor, not continuous keyframed motion tracking. Recipes that call the Python renderer's `face_cam()` continue to use its own sampled face tracking.
- Main timeline → right-click → `Zoom to Clip (Pan+Out)` now checks for an active caption or graphic at the cursor and builds a target-directed zoom for that item. If no item is active it retains the previous selected-target fallback. The zoom remains editable in the existing Zoom tool before apply.
- The Effects Studio monitor also forwards its drag-to-zoom box to the zoom tool: the box center sets focus, box size sets zoom strength, and the current monitor frame maps to a timeline time. This makes the existing visual zoom calibration reachable while working in Effects Studio.
- Changed: `visual_widgets.py`, `capcut_studio_dock.py`, `capcut_draft_ops.py`.
- Python compilation passed for `visual_widgets.py`, `capcut_studio_dock.py`, and `capcut_draft_ops.py`; `git diff --check` passed (Git emitted only expected CRLF notices). The required full `tests/verify_studio.py` suite has not been rerun in this slice.
- Remaining from the brief: continuous user-correctable body/point tracking for arbitrary layers; context-menu default effects automatically matched to imported asset classes; per-object cutouts/refinement; asset/template catalogs and preview-first import; full multi-type CapCut-like layer timeline; further native route matching and measured end-to-end FX timing.

### Next queued implementation slice
- Implement preview-first asset/template libraries and import flows. Continue toward a full applied-layer timeline, object-specific cutouts/refinement, and continuous user-correctable tracking. Use the new timing readout on a representative draft before stating a measured speedup.

### Latest execution — reusable effect style memory
- Added `EffectStyleMemoryStore`, persisted separately at `.capcut_studio_presets/effect_style_memory.json`, with one explicit default per General, Caption, Popup, Sticker, and Icon/emoji class. It does not modify the existing brand-memory file/schema.
- Effects Studio now has **Save current style**, **Use saved style**, and **Clear** controls. The saved recipe includes text/color/options, card speed/size and delivery settings, behind-person choice, and headline transform. Timing and source image paths are intentionally excluded so a saved style can be reused on a new item without reusing an old asset or time range.
- Applying a remembered style is user-triggered and leaves the user able to preview/edit before adding it to the queue. Automatic asset classification and automatic attachment at import are not implemented yet.
- Python compilation passed for `preview_catalog.py`, `visual_widgets.py`, `capcut_studio_dock.py`, and `capcut_draft_ops.py`; `git diff --check` passed (CRLF notices only). Full studio suite has not been rerun.

### Latest execution — effect apply stage timing
- `run_with_safe_capcut_reload()` can now report CapCut Home-switch, draft-reopen, and total safe-edit/reload time through its optional progress callback.
- The Claude FX apply path reports face analysis, source slice preparation, Python effect render/encode, snapshot + mirrored draft save, apply total excluding CapCut reload, and safe edit/reload total separately. Other callers are unaffected because the callback is optional.
- Effects Studio forwards the same progress callback through both the safe reload wrapper and the apply engine. This gives an actual per-project breakdown in the existing status/progress UI on the next apply.
- Python compilation passed for `preview_catalog.py`, `capcut_draft_ops.py`, `visual_widgets.py`, and `capcut_studio_dock.py`; `git diff --check` passed (CRLF notices only). Full studio suite has not been rerun.

### Latest execution — constrain face analysis to the FX window
- Found an additional apply cost: with Face-Track enabled, `apply_claude_effects_to_draft()` previously called `track_subject_anchors()` over the full draft even for a short effect. That could run MediaPipe/face detection on many unrelated frames before the renderer began.
- The apply path now passes separate effect-plan windows (start/end with a 0.25s margin) into the existing tracker. Sparse multi-effect plans skip the gaps too, while the tracker/model is initialized only once. Analyzed frame count now scales with active effect durations instead of the full source duration.
- The stage timer reports the remaining face-analysis cost. This change targets the avoidable full-draft scan, but an actual speedup number is pending a representative draft benchmark; model startup, Python rendering, encoding, and CapCut reload still contribute.
- Python compilation passed for `preview_catalog.py`, `body_tracker.py`, `visual_widgets.py`, `capcut_studio_dock.py`, and `capcut_draft_ops.py`; `git diff --check` passed (Git emitted expected CRLF notices). The full studio suite was not rerun.

### Latest execution — still-image cutout and chroma key
- Added a Smart Assets action to remove a person background using the repository's local `selfie_segmenter.tflite` model. This is foreground-person segmentation; arbitrary object selection and manual matte refinement are not implemented.
- Added a chroma-key dialog with original and checkerboard transparency previews. Click the source to sample a color, tune tolerance/edge softness/feather/spill cleanup, and save a separate PNG. The original image is never overwritten.
- Both flows save under `output/keyed_assets/`, register the transparent image into the Smart Assets bin, invalidate stale placement plans, and let the user run asset analysis before applying it to the draft.
- Changed: `image_keying.py`, `capcut_studio_dock.py`, `AI_QUICKSTART_STATE.json`, `SYMBOL_MAP.md`.
- Verification: Python compilation passed for `image_keying.py` and `capcut_studio_dock.py`; `git diff --check` passed (CRLF notices only); the Impeccable detector returned no findings for those files. The full studio suite has not been rerun.

### Capability matching inventory
- Added `effect_capability_map.py`, which maps observed recipe semantics to actual project pathways and reports source lines, support class, caveats, and fallback disposition. It is audit output only; draft mutation is disabled.
- Inventory: 56 recipes / 1,427 direct AST calls; 64 `place`, 17 `comp`, 1 `camera`, 10 `face_cam`; 32 recipes require the custom renderer, 21 are layer-translation candidates needing rule validation, 3 are unmapped.
- Installed PyCapCut enum inventory includes 254 character effects, 1,583 scene effects, 454 filters, 6 masks, 1,137 transitions, text-animation enums, and 11 keyframe properties. Enum membership does not prove local availability or compatibility; use the local CapCut cache catalog for availability.
- See `EFFECT_TRANSLATOR_ARCHITECTURE.md` for the operation-family matrix, mapped project paths, and sequencing for reusable primitive matching.
- Added local enum lookalike candidates for 12 sourced operations: OpenCV/PIL Gaussian blur (5 sites), recognized `grade()` modes (4 sites), and face-aware vignette (3 sites). All candidates carry source expressions and stay `visual_candidate_only` with application disabled pending parity comparisons and installed-resource availability checks.
- Added exact-title checks against the local CapCut resource-cache snapshot. The current machine returns zero cached items in all four categories, so availability is correctly reported as unknown rather than unavailable. No network resources are fetched by the matcher.

### Fast hybrid FX apply
- Root cause: animated preview renders a 480px, 20fps proxy; Apply previously rendered the fallback at the selected 1080p/2160p and source frame rate. If the effect covered 82% or more of the draft, the default path rendered the full source and replaced the base video material, making the operation especially slow.
- Added a default-on `Fast Apply (preview profile)` control. Baked fallbacks now use the same timeline-aware proxy extraction as animated preview (480px, 20fps), skip unused proxy audio extraction, render only the effect time window, and append the result as `studio_claude_fx` overlay. The original base material stays intact. Existing editable photo/text layers continue to be written natively.
- Turning Fast Apply off keeps the 1080p/2160p quality choice and source-rate window render. `replace_base=True` remains the explicit full-source replacement route.
- This lowers pixel/frame work substantially, but the baked overlay will have preview-profile resolution. Native CapCut layers remain full resolution.
- Verification: `tests/verify_studio.py` passed. An isolated temporary-draft smoke run confirmed the source material path stayed unchanged and a 480px/20fps `studio_claude_fx` overlay was written.

### Latest execution — preview-first Smart Assets browser
- Replaced immediate multi-file import with a searchable local-folder browser. The user can inspect an image thumbnail, the first video frame, or audio file details, select multiple files, and explicitly confirm import.
- The imported Smart Assets bin is now a compact icon grid with thumbnails for still images, so imported graphics can be identified visually.
- Added a source/license reminder field for local files, Dooicons, PNGimg, or another source; the selected label is kept in the imported asset item's tooltip. No remote asset is scraped or silently downloaded.
- Changed: `asset_library.py`, `capcut_studio_dock.py`, `AI_QUICKSTART_STATE.json`, and `SYMBOL_MAP.md`.
- Limits: this is a local asset picker, not yet an online catalog connector; audio playback preview is not included; folder search is non-recursive. The existing asset analysis still runs after explicit import. Imported videos/audio remain filename tiles; video frame previews are available in the picker before import.
- Verification for this slice: `asset_library.py` and `capcut_studio_dock.py` compile; `git diff --check` passed; Impeccable detector returned no findings. Full project verification was not run in this slice.

### Priority integrations — Bloop templates, then Dooicons
- Bloop's current terms prohibit using its templates/assets as inputs to develop a competing product, so Coffee does not scrape, import, or reproduce their actual gallery items. Built a distinct **Coffee Templates** gallery from six existing Coffee multi-image recipes (Orbit Showcase, Layered Reveal, Rotating Media Deck, Split Story, Stacked Moments, Phone Feature). Search/hover previews use Coffee's own effect strips; selecting a tile loads its recipe and double-click queues it for editing/apply.
- Bloop currently offers a searchable community gallery, media-driven compositions, motion settings and formats; Coffee's gallery is an original local template composer, not a full Bloop-equivalent service. It uses Coffee's photo deck, 2–10 photo validation, start/end range, motion pace/speed/size, visual preview and effects timeline. Coffee templates now pass card ratio, Fill/Fit, transparent/charcoal/light/accent backing, corner radius, accent outline width, and shadow settings through the Python renderer; those controls are saved in reusable effect-style memory. Motion pace and Linear/Ease In/Ease Out/Smooth curves are shared by baked preview and keyframed photo motion while keeping the timeline range fixed. Non-default card appearance automatically selects the rendered track and labels that choice in the queue, because current native photo layers cannot express those card styles. Output canvas format conversion and per-card style variation remain unimplemented. Bloop's own terms are at https://bloop.wtf/en/terms.
- Dooicons' site could not be fetched by the in-session web reader and its reuse license could not be verified. Added an **Open Dooicons** action that launches the user's default browser only on click. User-downloaded SVG/PNG assets can then be previewed locally. SVG files render in the picker and are converted to transparent PNG copies on explicit import; the original remains untouched. Non-local sources require checking an explicit rights confirmation before import, and provenance is stored in the asset-bin tooltip.
- Changed: `motion_templates.py`, `asset_library.py`, `capcut_studio_dock.py`, `AI_QUICKSTART_STATE.json`, and `SYMBOL_MAP.md`.
- Not included: Dooicons' library is not fetched or bulk bundled. The icon site's commercial/reuse rights remain unverified, and the current workflow requires the user to visit, download, and check the terms for each selected asset.
- Verification for this slice: Python compilation passed for `motion_templates.py`, `asset_library.py`, and `capcut_studio_dock.py`; `AI_QUICKSTART_STATE.json` parsed; `git diff --check` passed; Impeccable detector returned no findings. Full studio verification has not been run.

### Latest continuation — recursive assets and audio audition
- The local asset picker now has an opt-in **Include subfolders** switch; off remains the fast direct-folder default.
- Added explicit audio audition controls. WAV starts immediately; compressed audio is converted to the existing cached PCM WAV format on a worker thread before playback. Selecting another item or closing/accepting the dialog stops playback.
- Changed: `asset_library.py`, `AI_QUICKSTART_STATE.json`, and `SYMBOL_MAP.md`.
- Verification for this continuation: Python compilation, state JSON parsing, and diff check passed after these later changes. Audio playback has not been manually auditioned in the running desktop app.

### Latest continuation — Coffee template card controls
- Added editable card shape and presentation controls to the Photo FX card panel: 9:16, 1:1, 4:3 or 16:9 card ratio; Fill/Fit; transparent, charcoal, light or accent backing for Fit; corner roundness; accent outline width; and shadow toggle. Added a Slow/Normal/Fast motion pace and Linear/Ease In/Ease Out/Smooth timing curves that carry through both Python-rendered output and native card keyframes.
- The controls are included in each queued card effect's renderer options and in saved style memory. The Python card compositor reads these options at preview/apply render time. `card_ratio` affects cards only; it does not change the CapCut draft's canvas aspect ratio. Non-default card style choices automatically use the rendered video track, since current native CapCut photo segments cannot reproduce these crop/backing/border/shadow controls.
- Curated the Coffee Templates gallery to recipes that accept and render user media cards.
- Changed: `repos/claude-video-effects/scripts/fx.py`, `capcut_studio_dock.py`, `motion_templates.py`, `AI_QUICKSTART_STATE.json`.
- Verification: Python compilation, state JSON parsing, and diff review passed; the full effect render suite is not claimed for this change.

### Latest continuation — applied draft layer overview
- Added an **Applied Draft Layers** tab beside the queued-effects timeline in Effects Studio. It paints the current draft's actual track names/types and every segment span on a shared time ruler, with a visible playhead and vertical scrolling for large stacks.
- Clicking a layer row seeks the Effects Studio timeline/start controls and reports the selected track/segment. The view is read-only; it does not yet drag, trim, reorder, hide, lock, or mutate draft tracks.
- The list refreshes from `_load_draft_json()` with the main timeline strip and respects the project's mirrored JSON read path.
- Changed: `visual_widgets.py`, `capcut_studio_dock.py`, `AI_QUICKSTART_STATE.json`, and `SYMBOL_MAP.md`.
- Verification: Python compilation, state JSON parsing, and `git diff --check` passed; the UI detector returned no findings. The full suite and live UI have not been run.

## Remaining work — ordered continuation checklist
1. **Complete the Smart Assets browser:** manually audition WAV and compressed audio in the desktop app; test recursive browsing/import with representative local files.
2. **Coffee template work:** add per-card media replacement/drop-in and improve motion controls. Output canvas format conversion and generic motion curves need a supported draft/renderer path before adding UI controls. Do not ingest Bloop's protected gallery templates or assets.
3. **Dooicons:** confirm the vendor's license and catalog/API contract; then decide if a live searchable catalog can be embedded. Until verified, keep the user driven browser-download + local-preview route; do not ship a bundled icon pack.
4. **Visual applied-layer timeline:** first read-only track overview is implemented. Add per-layer move/trim handles, visibility/lock, range editing, and preview-synced selection. Any mutation must use the mirrored-save path and reject per-track overlaps.
5. **Direct manipulation:** let users select an object in the monitor and adjust position/scale/rotation visually, with stored keyframes and clear hit-testing. Extend beyond current headline/card calibration.
6. **Tracking:** continuous user-correctable point/body tracking for arbitrary visual layers. Current face/head anchor is one midpoint target; it is not arbitrary-object motion tracking.
7. **Context actions and style memory:** right-click objects/layers for attachable effect/animation presets; expand the current explicit style memory into opt-in, class-aware remembered defaults. Never silently reuse old media paths or timings.
8. **Zoom, caption and attached sound:** object/caption-directed zoom with visible in/out handles and strength controls; support assigning sound effects to an object so the sound follows its timing; keep changes previewable before draft mutation.
9. **Effect translation coverage:** continue validating native CapCut layer routes against the Python renderer. Keep uncertain mappings and masks on the baked fallback until visual parity is measured.
10. **Performance measurement:** capture a representative draft's safe reload, extraction, analysis, Python render/encode, draft save and reopen timings. Current proxy apply improves pixel/frame work but does not establish a 1–2 second guarantee.
11. **Advanced image tools:** arbitrary object selection and manual matte refinement are still missing; current cutout removes a person using the local segmentation model, and chroma key handles sampled backgrounds.

This checklist is the continuation handoff; the broad upgrade is still in progress.

### First native recipe layer route
- Added standalone `moody` delivery as separate editable CapCut layers: a grade filter (`Moody Dark`, `Warm Amber`, or `B&W 2` selected by its `grade` option) plus native `Vignette` effect. It uses this route only when it is the only queued effect and editable layers are enabled; mixed plans remain rendered to avoid the baked full-frame overlay hiding or duplicating the native operation.
- This route is explicitly approximate: the Python grade is animated and the Python vignette protects the tracked face; CapCut filter/effect layers do not reproduce those details exactly. The local resource cache is empty, so current-account availability remains unknown.
- Both layers use separate unique tracks so their segments do not overlap on a track. `clear_claude_effects_from_draft()` and replace-existing cleanup remove these native tracks.
- A temporary synthetic-draft smoke run confirmed the base clip remained unchanged and both native tracks were written without launching CapCut.
- The route registry lives in `effect_native_routes.py` and is also exposed in `effect_capability_map.py` reports so the analyzer and apply path use one mapping definition.
- Final verification: `tests/verify_studio.py` passed after the shared-registry refactor, and a temporary native-route smoke run confirmed separate filter/effect material tracks with no Python video render.

## Authoritative audit — 2026-12-08

This section supersedes older “remaining” bullets above when they conflict. Older entries are retained as execution history. The user asked for the full feature list to be checked and for the app to remain safe to run.

### Stability and apply speed
- **Verified now:** `$env:QT_QPA_PLATFORM="offscreen"; .\.venv\Scripts\python.exe -u tests\verify_studio.py` completed with exit code 0 and `ALL_STUDIO_CHECKS_PASSED`. The final checks include offscreen PySide6 UI initialization, `PhotoDeckEditor`, and starter-preset key parity. Earlier suite output also reported Python compilation and supporting module checks passing.
- **Implemented:** fast proxy-profile FX apply (480px/20fps), only rendering the effect window, sparse tracking analysis, faster FFmpeg encoding, separate rendered overlay tracks, and stage timing reports. One standalone Moody route can use native CapCut grade/vignette layers.
- **Still unmeasured:** no representative user-draft benchmark currently proves a 1–2 second apply. Safe CapCut Home/reopen, model startup, Python frame rendering, and draft writes still take time. Do not claim instant full-quality rendering.

### Feature checklist from the conversation

| Requested area | Current status | Remaining work / limitation |
| --- | --- | --- |
| Effects gallery and visual workspace | **Implemented, first pass** | Coffee-native gallery and left controls with right-side monitor/timeline. Needs live visual inspection by the user; this environment's rule is headless-only. |
| Bloop-inspired templates | **Partial** | Six original Coffee multi-photo recipes and card controls exist. No Bloop assets/templates copied. Missing broader recipe set, per-card style variety, output canvas-ratio conversion, and full gallery parity. Current Bloop terms expressly bar using its service/templates/assets/outputs to develop a competing product; use independent implementations of general editing ideas only. |
| Dooicons / emoji / illustration library | **Partial** | User-opened browser and preview-first local SVG/PNG import exist. Site could not be inspected by the web reader; license/API status is unverified. No embedded searchable catalog or bundled library. |
| Type Garden / Moss Type | **Not implemented** | References were not inspectable in the text reader (Type Garden requires JavaScript; Moss Type unavailable). No customizable kinetic typography pack yet. |
| HoloSticker | **Not implemented** | No sticker-formation editor yet. |
| PNGimg | **Partial source workflow only** | Local picker can preview/import user-downloaded assets and record a source/license reminder. No site search integration; verify each asset's terms before use. |
| Google/Pinterest search and image downloader | **Not implemented** | No integrated search, Chrome session bridge, or downloader. Keep user-selected, preview-first import as the safe fallback. |
| Smart Assets (images/video/audio/SVG) | **Implemented, needs manual UX check** | Local searchable picker supports optional recursion, image/video/SVG preview, SVG-to-PNG import, and worker-based audio audition. Manual desktop audition/import has not been performed. |
| Remove background / chroma key | **Partial** | Person segmentation and sampled-color chroma key create separate transparent PNGs with preview. Arbitrary object selection, brush refinement, and reversible editable matte are absent. |
| Applied draft layer timeline | **Partial** | Actual tracks and spans are visible and selectable; view is read-only. Move/trim/reorder/hide/lock are absent. |
| Visual layer calibration | **Partial** | Headline and selected photo can be moved/scaled/rotated; photo transform follows sampled card motion. Arbitrary image/sticker/effect/caption hit-testing and full composition/occlusion preview are absent. |
| Tracking | **Partial** | Face/head anchor and sampled tracking paths exist in select render flows. No continuous user-correctable arbitrary point/body tracking path for any layer. |
| Effect layers and timeline duration handles | **Partial** | Queued effect lanes have draggable ranges; editable photo/text and rendered FX are separate draft layers. The applied-draft timeline has no range handles, and many Python effects remain baked overlays. |
| Right-click tracking/effect attachment | **Partial** | FX lane has face/head anchor action; caption/graphic-directed zoom and explicit style memory exist. General right-click on any preview object/layer to attach effects is absent. |
| Zoom target and strength | **Partial** | Caption/graphic target and monitor drag-box can create editable zoom plans. No universal object context-menu, visual in/out handles, or complete visual strength controls on the applied layer. |
| Sound effects attached to objects | **Not implemented as object behavior** | SFX planning/placement exists, but attaching a default sound to a visual object so it follows later object timing is not implemented. |
| Remembered styles | **Partial** | Explicit per-class defaults for General/Caption/Popup/Sticker/Icon can be saved, used, cleared. Automatic asset classification and opt-in suggestions on import are absent. |
| Python effect analyzer/translator | **Foundation only** | Non-executing AST inventory and conservative capability matcher cover the effect scripts. Only a limited approximate native route is enabled; no general validated scene IR/translator. |
| CapCut effects/animations reuse | **Partial inventory** | Local PyCapCut enums and cache lookup candidates are inventoried. Enum presence is not proof of installed/compatible effect; cache is empty, and only the Moody route is enabled. |
| Instant preview vs render | **Improved, not instant** | Proxy apply aligns with preview scale/rate and bypasses full-source replacement by default. Python rendering and safe reload remain costs; no timing benchmark. |

### Site-reference check
- Bloop's public gallery currently exposes search, animation choices (including Cover Flow, Orbit, Masonry, Spiral, Wave, Flip Wall, Vortex and Clothesline), aspect ratios, a scrubber/preview, zoom, export, and a community gallery. Coffee currently implements six independent media-card recipes, not that full set. See [Bloop gallery](https://bloop.wtf/en/templates).
- Bloop's current terms prohibit using its service, templates, outputs, or asset libraries as input to develop a competing product. See [Bloop Terms, sections 7–9](https://bloop.wtf/en/terms). Coffee's templates must remain independently authored; this is a licensing constraint, not a reason to stop building equivalent general-purpose editing capabilities.
- Dooicons, Moss Type, and HoloSticker could not be verified through the web reader in this audit. Type Garden returned a JavaScript-only shell. PNGimg exposes a searchable catalog, but its posted license is CC BY-NC 4.0: noncommercial use only, with attribution conditions. Coffee does not integrate its catalog; do not assume its images are cleared for commercial exports. See [PNGimg](https://pngimg.com/) and [PNGimg license](https://pngimg.com/license).

### Safe next execution order
1. Ask the user to open Coffee and manually verify the new Effects Studio and Smart Assets flows (offscreen suite cannot validate visual usability or audio devices).
2. Benchmark FX apply on a representative disposable/test draft and record reload, analysis, render, save, and reopen timings before tuning further.
3. Add non-destructive applied-layer move/trim with overlap checks and mirrored save path; do not edit locked drafts outside the safe reload wrapper.
4. Extend visual transforms/tracking to arbitrary visual layers, then add style suggestions as explicit opt-in.
5. Implement independently authored template recipes and editable typography/sticker tools; integrate external catalogs only after their usage terms and stable APIs are verified.
6. Treat universal translation, arbitrary-object matte refinement, object-attached SFX, online image search/download, and a complete CapCut-like applied timeline as separate projects, each with focused verification.

### Next-AI handoff
Read `AI_QUICKSTART_STATE.json`, `SYMBOL_MAP.md`, this report's authoritative audit, and `AGENTS.md`. Do not scan the large GUI or draft engine wholesale. Current stability suite passed on 2026-12-08, but that does not certify every new interactive path. Continue with item 1 or 2 above; update this audit after each implementation and rerun `tests/verify_studio.py` after code changes. Preserve mirrored CapCut draft writes, locked-draft safe reload, microsecond timing, and no-overlap-per-track invariants.

