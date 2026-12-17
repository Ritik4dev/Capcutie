# Effect Translator Architecture

## Goal

Coffee is an extension that prepares edits for CapCut. It is not a replacement timeline editor. The translator should keep recipes editable when CapCut has a matching native feature or when a recipe can be represented as ordinary layers and keyframes. Keep the current renderer as a fallback for effects that cannot be represented faithfully.

## What the current Python effect code does

`repos/claude-video-effects/scripts/fx.py` registers recipes through `@effect(name, description)`. The current source contains **56 registered recipes** (the module header's “45 starter effects” count is stale). Each recipe is a frame callback: the render loop sets its local time and invokes the callback on active frames.

Apply routing is hybrid: effect families already represented by editable photo/text segments remain native CapCut layers. Other recipes render through `fx.py` as a `studio_claude_fx` video overlay. Fast Apply now defaults to the same 480px/20fps proxy profile as animated preview and renders only the queued effect window; 1080p/2160p source-rate fallback remains selectable. The original base material is preserved unless the explicit `replace_base=True` path is requested.

The first whole-recipe native route is standalone `moody`: it creates an editable CapCut grade filter (`Moody Dark`, or `Warm Amber` / `B&W 2` when that `grade` option is explicitly selected) plus a native `Vignette` effect on separate tracks. This is an **approximation**: Python ramps the grade and protects the tracked face in its vignette, while these native layers use static/filter resource behavior. The route runs only for a one-item editable plan, so no full-frame Python overlay can hide or double it. Unsupported grade choices and mixed plans stay on the Python renderer.

The helpers carry different meanings, and the analyzer must not conflate them:

| Code pattern | What the code establishes | Possible CapCut representation |
| --- | --- | --- |
| `place(...)` | Places a PIL/raster layer and passes position, scale, rotation, alpha, and optional mask flags to compositing | Image or text layer plus transform/opacity keyframes, only if the source layer can be isolated |
| `comp(...)` | Alpha-composites a layer onto `c.img`; `behind` gates alpha with `c.m`; `guard` applies a face-region mask | Overlay layer plus a mask/cutout track; mask coordinate behavior needs parity validation |
| `camera(...)`, `face_cam(...)` | Warps the whole accumulated frame and subject mask with OpenCV | Transform keyframes on the base clip when the recipe is only a camera move; otherwise a group/nested composition is needed |
| `ImageDraw`, `text_img`, `rrect`, `shadowed` | Creates raster text, shapes, tiles, and shadows | Native text/shape layer if its parameters can be recovered; otherwise a raster overlay |
| `cv2`, `np`, `grade`, image math | Changes pixels or constructs full-frame images | Usually a custom raster/shader operation; not automatically a CapCut effect |
| `c.lt`, `e.d`, easing helpers | Makes output depend on local effect time; recipes are evaluated every rendered frame | A sampled curve can become keyframes only after exact property, easing, and time units are known |

An observed call is evidence about the source, not proof that CapCut has an equivalent. `place` does not by itself prove an editable image exists: its argument may have been generated, transformed, or combined with other pixels earlier in the recipe.

## Current project capabilities

- `effect_script_analyzer.py` now parses recipes without importing or executing the effect script. It reports recipe registration, source lines, direct call sites, nested helper call sites, control flow, referenced `c`/`e` attributes, and conservative semantic tags. Recognized `place` / `comp` / `camera` calls emit candidate nodes with original argument expressions and line provenance. These are `not_translated`; the parser has not evaluated them or produced CapCut instructions.
- `capcut_draft_ops.py` already creates native CapCut image/text segments with position, scale, rotation, alpha, and keyframes for supported card recipes.
- `effect_capability_map.py` matches analyzer semantics to project CapCut pathways and reports source lines, support class, known gaps, and a conservative per-recipe disposition. It never writes draft instructions.
- `capcut_automator.py` and `capcut_draft_ops.py` add some native CapCut effects and text animations. `capcut_catalog.py` has enum resolution, a stylesheet matcher, and a local installed-effect preview reader.
- The custom `fx.py` path currently evaluates Python callbacks per frame and composites their result into a video. That output is flattened. It is the visual reference and fallback, not a source from which independent layers can reliably be recovered.

### Recipe and capability inventory (2026-12-08)

The static scan found **56 recipes and 1,427 direct AST call sites**. These are code operations, not 1,427 unique editor features. Operation observations include 64 `place` calls (position/scale/rotation/alpha candidates), 17 `comp` calls, 1 direct `camera` call, and 10 `face_cam` calls. Semantic tags across call sites include 213 time/value-curve helper calls, 129 generated raster-graphic calls, 105 custom pixel-processing calls, 64 place/layer candidates, 58 text-drawing calls, 36 subject-occlusion flags, and 30 face-guard flags. Tags can overlap on one call.

The local PyCapCut enum inventory reports 254 character effects, 1,583 scene effects, 454 filters, 6 masks, 1,137 transitions, 182 text intros, 81 text loop animations, 100 text outros, and 11 keyframe properties. These are installed-package enum entries, **not** proof that an effect is installed, unlocked, available to this account, or compatible with a recipe. The local installed-resource preview catalog is a separate, changeable snapshot.

The project's curated free-enum wrapper resolves 314 scene effects, 123 character effects, 112 filters, 6 masks, and 151 transitions. These resolved choices are candidates from project tables, still not proof of current account/device availability. At apply time, check the installed-resource catalog and keep the fallback if unavailable.

This machine's read-only `ressdk_db` cache scan returned 0 video effects, filters, transitions, and text animations. Therefore availability for all matched candidates is **unknown** on this machine; an empty cache must not be reported as an effect being unavailable. The matcher records cache counts and labels each title `unknown_empty_local_cache` in this case.

| Python operation family | Coffee/CapCut path | Current classification | Constraint before translation |
| --- | --- | --- | --- |
| Isolated `place` image + transform | CapCut image/video layer and common keyframes | Conditional editable layer | Prove the image is still an independent asset; recover crop, geometry, alpha, and timing. |
| Text drawing | CapCut `TextSegment` when semantic text/style is recoverable | Conditional editable text | Raster text or unknown PIL layout stays raster; do not infer editable copy from pixels. |
| Shapes, shadows, generated cards | Transparent raster overlay; selected text may split to `TextSegment` | Partial | Python drawing primitives are not automatically native editable vector shapes. |
| Time/easing helpers | Sample curve values into keyframes | Conditional | Validate property, units, easing, bounds, and interpolated preview for each rule. |
| `camera` / `face_cam` | Base-clip transform/reframe keyframes | Partial | Python may warp an already-composited frame and its mask, rather than just the base clip. |
| `comp`, `behind`, `guard`, subject matte | CapCut masks or Coffee tracked qtrle subject-cutout track | Partial | Arbitrary per-pixel mattes and face-guard arithmetic are not equivalent to a generic mask. |
| OpenCV/NumPy image math, blur, grade, warp | Candidate match to installed effects/filters, else custom renderer | Fallback by default | Similar names/previews do not establish equivalence. Match parameters and compare frames. |

The capability matcher classifies 32 recipes as requiring custom-renderer fallback, 21 as layer-translation candidates requiring explicit rule validation, and 3 as unmapped. The standalone `moody` route is an additional recipe-level approximation, not a certified native-exact translation. Match reusable primitives in order: isolated image transform, editable text recovery, curve-to-keyframe evaluation, mask/occlusion, then pixel-operation matching.

The operation-level matcher now reports 12 name/operation lookalikes from current source call sites: 4 OpenCV Gaussian-blur calls, 1 PIL Gaussian-blur call, 4 `grade(...)` calls with recognized monochrome/warm/mood defaults, and 3 face-aware `vignette(...)` calls. It surfaces relevant free catalog candidates such as `Blur`, B&W filters, and `Vignette`, with source line/expression evidence. All are `visual_candidate_only` with `apply_allowed=false`; the blur kernels, color math, and mask-aware vignette are not assumed to match the native resources.

CapCut's overview describes keyframes, masks, transform, blend, adjustment, and speed curve; its keyframe guide gives position, opacity, scale, and rotation as animatable examples. Those sources establish feature categories, not draft-adapter support or recipe parity: [CapCut editing overview](https://www.capcut.com/resource/how-to-use-capcut), [CapCut keyframe animation](https://www.capcut.com/tools/keyframe-animation).

### First parity audit: `fan-build`

`effect_motion.py` now provides a pure shared `fan_build_curve()` used by both `fx.py` and `_sample_card_fx_motion`: launch delay, 300 ms cubic ease-out, fan angle progression, and rotation direction are shared. The editable path also uses the renderer's 13-card default and accepts 13 cards. These changes remove timing/angle/default-count drift.

The geometry is still not equivalent. Python uses `px=c.fx`, `py=c.fy + c.fw*0.1`, and `R=c.fw*2.15` in renderer pixels, while the editable path uses normalized tracker anchors, `R=max(0.42, head_ry*2.1)`, and its own vertical factor. The tracker does not preserve the renderer's exact face-width measurement. Keep `fan-build` classified as approximate/unverified until both adapters consume a canonical face geometry and sampled output positions/scales/alpha/depth are compared. Subject masking/occlusion must also be checked separately.

CapCut's own guidance documents its effect and text libraries and keyframing workflow, but the sources reviewed do not document a supported Python API that translates arbitrary scripts into native effects. Treat draft-writing and cache inspection as versioned adapters; check native effect availability at apply time because CapCut notes that its cloud effect library can change.

## Target architecture

```text
Reference video / user recipe
            |
            v
Static Python AST analyzer ----> source map + evidence + unknowns
            |                              |
            v                              v
Validated recipe rules ----------> versioned Effect IR
                                       /          \
                                      v            v
                         live preview evaluator   CapCut adapter
                                      |            |
                                      +-------> editable draft
                                                   |
                         unsupported nodes ------> custom-render fallback
```

### Effect IR

The versioned intermediate representation (IR) is the shared contract. It should contain:

- Recipe ID, source-script hash, parser/rule version, and provenance for every emitted node.
- Layers with stable IDs and types: base clip, image/video asset, caption, generated text, shape, audio cue, camera/group, mask, or custom raster.
- Timeline range in microseconds; keyframes with property name, normalized coordinates where applicable, value, interpolation/easing, and source line/rule that produced them.
- Compositing order, alpha, mask/subject relation, and asset references.
- Per-node translation status: `native_exact`, `native_approximation`, `custom_fallback`, or `unmapped`. An approximation must include a rationale and must never be presented as exact parity.

Preview and apply both evaluate the IR. The preview must use the same keyframe evaluator as the CapCut adapter. That is the parity boundary: compare preview frame values against generated draft keyframes at selected times before marking a rule as verified.

### Analyzer and translator boundary

1. **Static inventory (implemented):** Parse Python AST only. Identify registered functions, line ranges, calls, literal arguments, known attributes, nested helpers, and recognized code patterns. Never execute a source file during analysis.
2. **Rule library:** Add explicit rule objects for known idioms such as `place`, `comp`, `camera`, and documented text/image helpers. Each rule includes preconditions, output IR node, source locations, tests/fixtures, and unsupported cases.
3. **Recipe translation:** Translate only when all material operations are covered by rules. If an unknown operation changes pixels or control flow, mark the recipe partially translatable and route it through the existing renderer unless the user chooses an approximation.
4. **CapCut effect matching:** Match the IR's semantic intent against installed native effects, filters, transitions, masks, and text animations. Return candidate, availability, compatibility, and rationale. Prefer exact native matches, then editable layers, then custom fallback.
5. **Shared preview and draft adapters:** Render the IR in the extension's preview, then write the same transforms to CapCut 9.9 using the existing mirrored-save functions and safe reload for locked drafts.
6. **Reference-video styles:** Store style-sheet outputs as semantic recipe/IR inputs, not as code snippets. The AI can choose validated rules and assets, while each emitted layer records its source, timing, and mapping evidence.

## CapCut match policy

The existing catalog already provides a starting point for character/scene effects, filters, transitions, masks, and native text animation enums. Reuse those maps, but do not select a native effect on name similarity alone. A match needs compatible behavior, target layer, time range, available parameter set, and effect availability. Preserve the user-selected Python recipe when no verified native match exists.

The installed-resource catalog can be used to present currently available names/previews. It is a local snapshot, not a guarantee that the effect will remain available or that another CapCut account/version can use it. Draft adapters must report missing/unavailable effects and retain the custom renderer fallback.

## Known disadvantages and controls

| Risk | Control |
| --- | --- |
| Static analysis cannot infer arbitrary runtime values or image semantics | Report AST facts with line citations; do not guess a translation |
| Python can synthesize a single raster frame with many operations | Keep the original renderer as fallback; only translate verified separable layers |
| Two implementations drift visually | Use one IR evaluator for preview and CapCut output; parity fixtures gate each rule |
| CapCut enums, assets, and cache schemas change | Version adapters; resolve/check availability at apply time; never assume cached IDs are portable |
| A native effect looks similar but behaves differently | Mark it as an approximation, show rationale, and preserve original recipe/fallback |
| Style sheets overfit one reference | Store explicit rule scope and source evidence; make each style mapping reviewable |

## Running the current analyzer

```powershell
.\.venv\Scripts\python.exe effect_script_analyzer.py --effect orbit
.\.venv\Scripts\python.exe effect_script_analyzer.py --json-out .\claude_fx_manifest.json
```

The JSON manifest is an audit artifact, not something that may be applied to a draft. Translation remains unimplemented until a rule emits a validated Effect IR node.
