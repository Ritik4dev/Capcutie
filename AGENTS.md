# AGENTS.md — AI Zero-Waste Onboarding (`Coffee — CapCut Studio`)

> **Token-Saving Protocol:** Do **NOT** read whole files (`capcut_studio_dock.py` is 7.6k lines, `capcut_draft_ops.py` is 5.9k lines). Read [`AI_QUICKSTART_STATE.json`](AI_QUICKSTART_STATE.json) + [`SYMBOL_MAP.md`](SYMBOL_MAP.md) first, jump to exact line ranges, edit, and run `tests/verify_studio.py`.

## 1. Fast Orientation
- **App:** `Coffee — CapCut Studio` (Windows PySide6 floating dock + offline CapCut 9.9 draft mutator).
- **Entrypoints:** `capcut_studio_dock.py` (GUI), `capcut_draft_ops.py` (draft JSON engine), `capcut_pipeline.py` (CLI).
- **Interpreters:**
  - Main venv: `.\.venv\Scripts\python.exe` (`pycapcut`, `PySide6`, `opencv-python`, `mediapipe`, `faster-whisper`, `rapidocr-onnxruntime`, `uiautomation`, `auto-editor`, `yt-dlp`).
  - Reframe venv: `.\.venv-reframe\Scripts\reframe.exe` (keep isolated).

## 2. Hard Invariants (Break These = Corrupted Drafts or Broken Env)
1. **CapCut 9.9 Dual-Mirror JSON:** Authoritative timeline lives in `Timelines/<main_timeline_id>/draft_content.json`, synced alongside root `draft_content.json`, `.bak`, `template-2.tmp`, `project.json`, `draft_meta_info.json`, and `root_meta_info.json`. Always read/write via `_load_draft_json()` + `_save_draft_json()` in `capcut_draft_ops.py`.
2. **Never Write Locked Drafts:** If `(draft_dir / ".locked").exists()`, wrap mutations in `run_with_safe_capcut_reload()` (sends `Ctrl+Alt+Q` to bounce CapCut to Home without closing `CapCut.exe` or Proton VPN, mutates disk, then reopens via thumbnail click).
3. **Time & Coordinate Units:**
   - Times are integer **microseconds** (`1_000_000` = 1s).
   - Canvas space: `X ∈ [-1.0, 1.0]` (left → right), `Y ∈ [-1.0, 1.0]` (bottom → top).
   - Non-uniform scaling (`KFTypeScaleX != KFTypeScaleY`) requires `seg["uniform_scale"] = {"on": False, "value": 1.0}`.
   - Rich-text `styles[].range` offsets **must** count UTF-16-LE code units (`len(text.encode("utf-16-le")) // 2`).
   - Segments on any single CapCut track **must never overlap** in time; multi-photo tracks allocate per-card tracks (`studio_fx_photo_<N>*`).
4. **Preset Parity Guard:** `CapCutStudioDock._gather_preset_config().keys()` must stay identical to `ops.STARTER_PRESETS["Talking Head Viral"].keys()`. Update `STARTER_PRESETS`, `presets/*.json`, `_gather_preset_config()`, and `_apply_preset_config()` together.
5. **No Package Downgrades:** Never install `librosa` or conflicting numpy versions into `.venv`.
6. **Windows PowerShell 5.1:** Use `;` instead of `&&` / `||`. Never open browsers or CapCut just to screenshot-verify; run headless verification and ask the user to visually inspect in CapCut. Never delete whole files without confirmation.

## 3. Standard Verification Command
```powershell
$env:QT_QPA_PLATFORM="offscreen"; .\.venv\Scripts\python.exe -u tests\verify_studio.py
```

## 4. Key Track Layer Stack (`render_index` bottom → top)
- `0`: Primary base video / `sfx_N` audio tracks
- `12000`: `studio_capcut_effects` (native CapCut `EffectSegment`)
- `12500`: `studio_claude_fx` (fast sliced MP4 overlay for shader/camera FX)
- `14000`: `studio_captions` (editable CapCut `TextSegment`s)
- `14050+`: `studio_fx_images` / `14200`: `studio_image_overlays`
- `14200+i` / `14250+i`: `studio_fx_photo_<N>_behind` & `studio_fx_photo_text_<N>_behind`
- `14500`: `subject_cutout_overlay` / `studio_fx_subject_cutout` (transparent `qtrle` `.mov` speaker cutout)
- `14600+i` / `14700+i`: `studio_fx_photo_<N>` / `studio_fx_photo_<N>_front`
- `14800+i`: `studio_fx_photo_text_<N>` / `studio_fx_photo_text_<N>_front`
- `14900`: `studio_fx_text` (main headline text)
