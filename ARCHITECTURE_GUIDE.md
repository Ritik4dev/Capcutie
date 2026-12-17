# Coffee / CapCut Studio — Complete Architecture Guide

**For a beginner. Every feature, every file, every path a video takes.**

Written on 9 December 2026 by reading the source code in
`C:\Users\ritik_kk99eyc\Downloads\asddf`.
Line numbers are from that date. If a number is off by a few lines, the
function name is still correct — search for the name.

---

## 0. How to read this document

Read chapters 1–8 first. They explain the one idea the whole app is built on.
After that you can jump to any tool chapter (13–22) on its own.

Each chapter has the same shape:

1. **What it does** — in normal words.
2. **Where it lives** — file and function.
3. **How the data moves** — step by step, with a diagram.
4. **What can go wrong** — the honest limits.

There is a glossary at the end (chapter 32) and a symptom → file table
(chapter 30). If you only want to fix bugs, read chapters 29 and 34.

> **Important honesty note:** this document describes what the code *does*.
> I did not run every button while writing it. Where something is only
> approximate (previews, OCR, effect proxies), the text says so.

---

## 1. What this app is

Coffee (window title: `Coffee — CapCut Studio`) is a **Windows desktop helper
for CapCut Desktop**.

It is not a video editor. It does not draw frames into a final video file.
It is a **remote control for CapCut's project files**.

You edit in CapCut. Coffee reads the project that CapCut saved, changes the
JSON inside it (adds caption clips, zoom keyframes, sound effects, masks),
writes it back, and asks CapCut to reload the project.

```
   YOU                  COFFEE                        CAPCUT
    │                     │                             │
    │  click a button     │                             │
    ├────────────────────►│                             │
    │                     │ 1. read draft_content.json  │
    │                     │ 2. change the JSON          │
    │                     │ 3. write it back (atomic)   │
    │                     │ 4. tell CapCut to reopen ──►│
    │                     │                             │ 5. shows result
    │◄────────────────────┴─────────────────────────────┤
```

That is the whole product. Everything else is a tool that produces a
different kind of JSON change.

**Why this matters for you:** when something "does not work", the question is
almost never "is the render broken?". The question is one of:

- Did Coffee write the right JSON?
- Did CapCut accept it?
- Did CapCut overwrite it because it was still open?
- Is the preview only a fake drawing (a proxy) that looks different from CapCut?

Keep those four questions in your head. They explain most bugs.

---

## 2. The one big idea: CapCut projects are folders of JSON

A CapCut project (called a **draft**) is a folder. On your machine:

```
C:\Users\<you>\AppData\Local\CapCut\User Data\Projects\com.lveditor.draft\
└── My Video 1\                     <-- one draft = one folder
    ├── draft_content.json          <-- THE timeline (root copy)
    ├── draft_meta_info.json        <-- name, duration, cover, timestamps
    ├── draft_settings              <-- plain text settings
    ├── draft_cover.jpg
    ├── .locked                     <-- exists while CapCut has it open
    ├── Timelines\
    │   ├── project.json            <-- says which timeline is "main"
    │   └── <timeline-id>\
    │       ├── draft_content.json  <-- THE timeline (real copy in 9.9+)
    │       ├── draft_content.json.bak
    │       └── template-2.tmp
    ├── Resources\                  <-- copied media, fonts, audio
    └── _studio_backups\            <-- Coffee's undo/redo snapshots
```

CapCut 9.9 keeps **two copies** of the timeline. The root copy and the
`Timelines/<id>/` copy. If they disagree, CapCut shows stale edits.
Coffee writes both (see chapter 7). This is the single most important
detail in the whole codebase.

### 2.1 What is inside `draft_content.json`

A simplified example:

```json
{
  "duration": 42000000,               // microseconds -> 42.0 s
  "canvas_config": { "width": 1080, "height": 1920, "ratio": "original" },
  "tracks": [
    {
      "id": "track-1",
      "type": "video",
      "segments": [
        {
          "id": "seg-1",
          "material_id": "mat-video-1",
          "target_timerange": { "start": 0, "duration": 42000000 },
          "source_timerange": { "start": 0, "duration": 42000000 },
          "clip": { "scale": { "x": 1.0, "y": 1.0 }, "transform": { "x": 0, "y": 0 } },
          "common_keyframes": []
        }
      ]
    },
    {
      "id": "track-2",
      "type": "text",
      "name": "studio_captions",
      "segments": [ /* text clips added by Coffee */ ]
    },
    {
      "id": "track-3",
      "type": "audio",
      "name": "sfx_1",
      "segments": [ /* sound effects added by Coffee */ ]
    }
  ],
  "materials": {
    "videos":  [ { "id": "mat-video-1", "path": "C:/.../clip.mp4", "duration": 42000000 } ],
    "texts":   [ /* one per caption clip */ ],
    "audios":  [ /* one per sound effect */ ],
    "speeds":  [],
    "canvases": [],
    "material_animations": [],
    "audio_fades": [],
    "video_effects": []
  }
}
```

Four rules make the rest of the code understandable:

1. **Time is in microseconds.** 1 second = 1,000,000. The code divides by
   `1_000_000` everywhere.
2. **A segment is a clip on a track.** It never contains pixels. It points to
   a material by `material_id`.
3. **A material is the real file or style.** Video path, text content, audio
   path, font, animation.
4. **Order matters.** Tracks stack. `render_index` and `track_render_index`
   decide what is on top. Text has a high base (`14000`) so it sits above
   video. Coffee normalises these on every save.

Once you accept these four rules, "adding a caption" is just: make a text
material, make a text segment that points to it, append the segment to a text
track, save.

---

## 3. The map of the system

```
┌──────────────────────────────────────────────────────────────────────┐
│                      capcut_studio_dock.py  (8,817 lines)            │
│                      The window you click.                           │
│  8 tabs: Auto-Editor | Reframe | Naifu Zoom | Claude FX | SFX Kit |   │
│          TS Caps | Ref Style | Assets & Auto                         │
│  Widgets: preview monitor, caption preview, curve graph, waveform    │
└───────────────┬──────────────────────────────────────────────────────┘
                │ calls Python functions directly (same process)
                ▼
┌──────────────────────────────────────────────────────────────────────┐
│                  capcut_draft_ops.py  (6,089 lines)                  │
│                  THE ENGINE.                                         │
│  find drafts · read/write JSON · snapshots · captions · SFX · zooms  │
│  reframe · fades · transitions · masks · effects · presets           │
└───┬──────────┬──────────┬──────────┬──────────┬──────────┬───────────┘
    │          │          │          │          │          │
    ▼          ▼          ▼          ▼          ▼          ▼
 pycapcut   studio_    naifu_     body_      sfx_       reference_
 (library)  preview.py zoom_port  tracker.py planner.py analyzer.py
            proxy       zoom math  MediaPipe  sound map  reel OCR
            renders
    │
    ▼
 CapCut draft JSON on disk  ──►  CapCut.exe reads it  ──►  you see video
```

Support modules on the side:

```
capcut_catalog.py      free CapCut effects/filters/masks/transitions (enum names)
capcut_automator.py    executes "recipe" step lists (filter, mask, speed, keyframe)
capcut_effect_library.py  44 guide recipes from youvilizer Markdown
capcut_tutorials.py    preview-first tutorials built from recipes
capcut_quick_bridge.py floating command palette inside CapCut
capcut_vpn_guard.py    starts/stops Proton VPN with CapCut
asset_analyzer.py      looks at an image/video/audio and plans where to put it
asset_library.py       stores analysed assets
preview_catalog.py     bakes thumbnail strips, brand/style memory, bookmarks
visual_widgets.py      custom Qt widgets (galleries, photo deck, timeline strip)
image_keying.py        chroma key and person cutout for images
effect_script_analyzer.py / effect_capability_map.py / effect_native_routes.py
                       decide which effects can really run in CapCut
```

External programs it drives:

| Program | Path | Used for |
|---|---|---|
| CapCut Desktop 9.9 | `%LOCALAPPDATA%\CapCut\Apps\CapCut.exe` | the editor itself |
| auto-editor | `.venv\Scripts\auto-editor.exe` | silence cutting |
| reframe | `.venv-reframe\Scripts\reframe.exe` | subject tracking crop |
| ffmpeg | on PATH (or imageio build) | decode/encode audio and proxy video |
| yt-dlp | `.venv\Scripts\yt-dlp.exe` | download reference reels |
| Proton VPN | installed app | region unlock (separate guard) |

Python libraries that matter:

| Library | Job |
|---|---|
| PySide6 | the window, buttons, timers, threads |
| pycapcut | builds CapCut JSON objects correctly (TextSegment, AudioSegment, …) |
| OpenCV (`cv2`) | read frames, draw previews, write proxy MP4 |
| Pillow (`PIL`) | draw captions and graphics in previews, fonts |
| faster-whisper | speech → word timestamps |
| RapidOCR | read text from reference frames |
| MediaPipe | face, hand and pose landmarks |
| numpy | all pixel and audio maths |
| uiautomation | click CapCut's own UI (Home button, draft card) |

---

## 4. The files, grouped by job

| Job | File | Size | Notes |
|---|---|---|---|
| Window + all buttons | `capcut_studio_dock.py` | 8.8k lines | one giant class, `CapCutStudioDock` |
| Draft editing engine | `capcut_draft_ops.py` | 6.1k lines | almost every real edit |
| Preview rendering | `studio_preview.py` | 1.3k lines | proxy video + WAV |
| Reel analysis | `reference_analyzer.py` | 1.6k lines | download, OCR, cuts, style sheet |
| SFX selection | `sfx_planner.py` | 482 lines | tone rules, speech ducking |
| Zoom maths | `naifu_zoom_port.py` | 510 lines | keyframe curves |
| Body tracking | `body_tracker.py` | 730 lines | anchors + cutout |
| Commands from text | `capcut_quick_bridge.py` | 899 lines | regex parser, not AI |
| Recipes | `capcut_automator.py` | 785 lines | filter/mask/speed/keyframe steps |
| CapCut asset names | `capcut_catalog.py` | 1.1k lines | 826 free assets |
| Thumbnails + memory | `preview_catalog.py` | 2.6k lines | strip cache, brand memory |
| Custom widgets | `visual_widgets.py` | 2.5k lines | galleries, photo deck |
| Image cutouts | `image_keying.py` | 344 lines | chroma key, person cutout |
| Asset planning | `asset_analyzer.py` | 1.3k lines | where to put an overlay |
| VPN | `capcut_vpn_guard.py` | 446 lines | separate process |
| CLI pipeline | `capcut_pipeline.py` | 490 lines | video in → draft out |
| Tests | `tests\verify_studio.py` | — | headless smoke test |

The two biggest files are the problem and the answer. `capcut_studio_dock.py`
holds the UI **and** a lot of logic. `capcut_draft_ops.py` holds the editing
**and** some UI-shaped helpers. That is why a small change often touches both.

---

## 5. The CapCut draft format, in beginner terms

Think of a draft as a **spreadsheet**:

- **Tracks** are rows.
- **Segments** are cells with a start time, a length, and a pointer.
- **Materials** are the photo album the pointers refer to.
- **Keyframes** are notes inside a cell that say "at 0.0 s scale is 1.0, at
  0.4 s scale is 1.3".

If you want a caption at 3.0–4.2 s, you add one cell to the text row, and one
entry to the "texts" album. Nothing else.

### 5.1 Why keyframes are the magic

CapCut does zoom, pan, shakiness and fades with keyframes, not with rendered
video. A keyframe list looks like this:

```json
"common_keyframes": [
  {
    "property_type": "KFTypeScaleX",
    "keyframe_list": [
      { "time_offset": 0,       "values": [1.0],  "curveType": "Line" },
      { "time_offset": 400000,  "values": [1.30], "curveType": "Line" }
    ]
  }
]
```

`time_offset` is relative to the **start of that segment**, not to the start of
the video. This detail causes many "zoom is at the wrong time" bugs.

### 5.2 Two time ranges on every segment

- `target_timerange` — where the clip sits **on the timeline**.
- `source_timerange` — which part of the **source file** it shows.

If you trim the start of a clip, `target.start` stays 0 and
`source.start` becomes bigger. Speed changes make the two durations differ.

`studio_preview.extract_timeline_slice()` contains the exact mapping code
(lines 261–333), and `capcut_draft_ops._timeline_to_source_sec()` (line 1943)
does it for zooms. If a preview shows the wrong moment, this mapping is the
first place to look.

### 5.3 The `.locked` file

When CapCut opens a draft, it creates `.locked`. If Coffee writes the JSON
while the draft is open, CapCut usually overwrites it from memory.

Coffee handles this in two ways:

- `is_draft_locked()` (line 483) checks the file.
- `run_with_safe_capcut_reload()` (line 353) sends CapCut **Home** through
  Windows UI automation, runs the edit, then reopens the draft.

This is why the app sometimes "blinks" CapCut. It is not a crash. It is the
safe path.

---

## 6. How Coffee finds and opens a draft

**File:** `capcut_draft_ops.py`

```
list_capcut_drafts()                      line 453
   └─ for each folder in com.lveditor.draft:
        _get_primary_timeline_json()      line 445
           └─ _get_main_timeline_dir()    line 423
                └─ read Timelines/project.json -> main_timeline_id
                   if Timelines/<id>/draft_content.json exists -> use it
                   else -> use <draft>/draft_content.json
        duration = json["duration"] / 1e6
        locked   = <draft>/.locked exists
```

The result is a `DraftInfo` object (line 415): name, path, modified time,
locked flag, duration. The dock shows these in the draft dropdown.

Opening a draft is **UI automation**, not a file command:

```
open_draft_in_capcut(name)                 line 268
   ├─ find the CapCut window with uiautomation
   ├─ switch to Home if needed
   ├─ find the draft card by name
   └─ click it
```

`switch_capcut_to_home()` (line 220) clicks CapCut's Back/Home control.
`quick_reload_draft()` (line 343) does "home → open" in about 2 s without
restarting CapCut.

**If CapCut updates its UI, these clicks break.** That is a known, permanent
fragility of UI automation. It is also why the app depends on CapCut 9.9.

---

## 7. How Coffee writes without destroying your work

This is the most important safety design in the app.

**File:** `capcut_draft_ops.py`

```
              ┌─────────────────────────────┐
click Apply ─►│ save_snapshot(draft,label)  │  copies JSON to
              │ line 575                    │  _studio_backups/undo/
              └──────────────┬──────────────┘
                             ▼
              ┌─────────────────────────────┐
              │ _load_draft_json()  line 674│  reads the PRIMARY timeline
              └──────────────┬──────────────┘
                             ▼
              ┌─────────────────────────────┐
              │ your edit function          │  adds tracks/segments/materials
              └──────────────┬──────────────┘
                             ▼
              ┌─────────────────────────────┐
              │ _gc_unreferenced_materials  │  drops orphan materials
              └──────────────┬──────────────┘
                             ▼
              ┌─────────────────────────────┐
              │ _save_draft_json()  line 693│
              └──────────────┬──────────────┘
                             ▼
   ┌─────────────────────────┴──────────────────────────┐
   ▼                         ▼                          ▼
 root draft_content.json   Timelines/<id>/...      .bak + template-2.tmp
 (atomic replace)          (atomic replace)        (only if they exist)
   └─────────────────────────┬──────────────────────────┘
                             ▼
        project.json update_time · draft_settings · draft_meta_info.json
                             ▼
                 open_draft_in_capcut() to show the result
```

Key details:

- **Atomic write** (`_atomic_write_text`, line 506): write a temp file, then
  `os.replace`. A crash cannot leave half a JSON file.
- **Duration is recalculated** from the last segment end on every save.
- **`render_index` is normalised** (`_normalize_render_indices`, line 678).
  Text gets `14000 + track index`, so captions stay above video.
- **Undo/redo** is folder-based: `undo_last_edit()` (line 597) moves the
  current state to `redo/` and restores the newest `undo/` snapshot.
  Maximum 25 snapshots (`_MAX_SNAPSHOTS`).
- **Snapshot scope:** it copies only the state files (timeline, meta,
  settings), not media. That keeps undo cheap.

### 7.1 The lock dance

`run_with_safe_capcut_reload(draft, edit_fn)` (line 353):

1. Is CapCut running?
2. Is this draft `.locked`, or is CapCut in the Edit screen?
3. If yes: click Home. Wait.
4. Run `edit_fn()`.
5. Reopen the draft.

If step 3 fails and the draft is locked, it raises a clear error instead of
corrupting the file. That is the correct behaviour.

---

## 8. Startup and the window shell

**File:** `capcut_studio_dock.py`

```
python capcut_studio_dock.py
   └─ main()                                line 8798
        ├─ _acquire_dock_mutex()            line 8768   one copy only
        │    (if a copy exists -> _focus_existing_dock)
        ├─ QApplication
        ├─ dock = CapCutStudioDock()        line 1239
        │    ├─ frameless, always-on-top window
        │    ├─ _build_ui()                 line 1365
        │    │    ├─ title bar, draft picker, preset picker
        │    │    ├─ tool buttons from TOOLS (line 1228)
        │    │    ├─ QStackedWidget with 8 pages
        │    │    └─ Studio Monitor (LiveVideoPlayerWidget)
        │    ├─ _init_tray()                system tray icon
        │    ├─ _init_quick_bridge()        right-click palette inside CapCut
        │    ├─ _refresh_drafts()           fill dropdown
        │    ├─ _load_static_libraries()    fonts, presets, SFX, effects
        │    ├─ _anchor_window()            snap next to CapCut
        │    └─ QTimer every 1500 ms -> _on_poll_tick()
        └─ app.exec()
```

The 8 tools (`TOOLS`, line 1228):

1. `Auto-Editor`
2. `Reframe`
3. `Naifu Zoom`
4. `Claude FX` (Effects Studio)
5. `SFX Kit`
6. `TS Caps` (captions)
7. `Ref Style` (Reference Studio)
8. `Assets & Auto`

Each tool is a page builder: `_build_auto_editor_page()` line 1616,
`_build_reframe_page()` 1841, `_build_naifu_page()` 1979,
`_build_effects_page()` 2223, `_build_sfx_page()` 2750,
`_build_tscaps_page()` 2921, `_build_reference_page()` 3439,
`_build_assets_page()` 3772.

### 8.1 Threads

The UI must not freeze during a 10-minute analysis. The app uses:

- `TaskWorker` (line 1186): a `QThread` that runs one function and emits
  `finished` / `error`. Started by `_run_async()` (line 4536).
- `PollWorker` (line 1206): checks whether CapCut is running and which window
  is in front, every 1.5 s.

There is **one** active worker at a time (`self._active_worker`). If you click
two heavy buttons quickly, the second may be ignored or queued depending on
the guard in that handler. This is a common source of "nothing happened".

### 8.2 The Studio Monitor

`LiveVideoPlayerWidget` (line 936) is not a video player in the normal sense.

- It receives an **MP4 of pre-rendered frames** and a **WAV**.
- It opens the MP4 with OpenCV, decodes every frame once into a list of
  `QPixmap` objects (`load_video`, line 1071).
- A `QTimer` advances one frame at a time (`_on_tick`, line 1136).
- Audio is played with `winsound.PlaySound(..., SND_ASYNC)`.
- Scrub, loop and mute are implemented by hand.

**Consequence:** preview length is limited to 5/10/15 s because decoding more
frames into RAM is expensive. Audio cannot be paused mid-file; it can only be
stopped. This is why the audio sometimes runs slightly ahead of the picture.

---

## 9. Path A: importing a new video (making a draft)

There are **two** ways a video gets into this app. Beginners usually miss
this, so read both.

### 9.1 The button

On the Auto-Editor page, the **New Draft** button calls
`_create_draft_dialog()` (dock line 4571). It asks for a video file and a
draft name, then runs `ops.create_draft_from_video(src, name)` in a worker.

### 9.2 The function

**File:** `capcut_draft_ops.py`, `create_draft_from_video()` line 840.

```
video file (mp4/mov/...)
   │
   ▼
1. cc.VideoMaterial(video_path)      read width, height, duration
2. cc.DraftFolder(...).create_draft(name, w, h, 30 fps)
      -> creates the draft folder and the root draft_content.json
3. add a video track named "main_video"
4. add one VideoSegment from 0 to the full duration
5. save the project
6. make Timelines/<UUID>/ and copy draft_content.json into it
7. write Timelines/project.json with main_timeline_id = <UUID>
8. write draft_meta_info.json + root_meta_info.json
9. return the draft path
```

It does **not** re-encode or move the video. The draft points at the file you
picked. If you later move or delete that file, CapCut shows a missing-media
placeholder. This is normal CapCut behaviour, not a Coffee bug.

### 9.3 The CLI path

`capcut_pipeline.py` does the same job from a terminal:

```
python capcut_pipeline.py input\clip.mp4 --open-capcut
   └─ probe_video()            ffprobe the size and duration
   └─ transcribe_words()       faster-whisper
   └─ build_capcut_draft()     pycapcut objects -> JSON
   └─ register_capcut_draft()  add to root_meta_info.json
   └─ launch CapCut / open the draft
```

This path is the cleanest way to test the engine without the GUI.

---

## 10. Path B: the normal path (an existing draft)

Most users never press New Draft. They:

1. Edit in CapCut.
2. Save/return Home (CapCut writes the JSON).
3. Pick the draft in Coffee's dropdown (`_refresh_drafts`, line 4240).
4. Press a tool button.

Every tool then does the same three things:

```
self._require_draft()          dock line 4564  -> path or error popup
ops.<tool_function>(path, ...)                  the real edit
self.status_label.setText(...)                  tell the user
```

This is why the draft picker is the most important control in the app.
If the wrong draft is selected, every tool edits the wrong project. There is
no confirmation dialog for that.

---

## 11. How the video actually reaches CapCut

No streaming, no API, no plugin. CapCut reads its own folder.

```
original video (anywhere on disk)
        │  path stored in draft JSON
        ▼
CapCut process opens the path when you open the draft
        │
        ▼
CapCut decodes and displays it

Coffee's preview does NOT use CapCut. It opens the same file with OpenCV.
```

Consequences:

- Coffee and CapCut can show slightly different colours (different decoders).
- A preview can work while CapCut shows a missing file, and the reverse.
- Nothing is "sent" to CapCut. The file is already shared.

---

## 12. The preview engine

**File:** `studio_preview.py`

There is one common pipeline, then a per-tool painter.

```
preview button
   │
   ▼
extract_timeline_slice(draft, start, duration)      line 261
   ├─ get_primary_video_info()          real source file + segments
   ├─ for each output frame at 20 fps:
   │     map timeline time -> source time (handles cuts and speed)
   │     read frame with cv2, resize to max 480 px wide
   │     write to MP4 (codec mp4v)
   ├─ decode audio slice at 22,050 Hz -> WAV
   └─ return (mp4, wav, real_duration)
   │
   ▼
render_<tool>_preview(...)             draws the effect on top
   ├─ render_auto_editor_preview()     line 346
   ├─ render_reframe_preview()         line 429
   ├─ render_zoom_preview()            line 519
   ├─ render_claude_fx_preview()       line 621
   ├─ render_sfx_preview()             line 677
   ├─ render_captions_preview()        line 767
   ├─ render_draft_timeline_preview()  line 954
   ├─ render_asset_placements_preview()line 1003
   ├─ render_clone_preview()           line 1072
   └─ render_automator_preview()       line 1160
   │
   ▼
LiveVideoPlayerWidget.load_video(mp4, wav, title)
```

### 12.1 What is real and what is fake

| In the preview | Real? |
|---|---|
| Source frames | Real frames from your video |
| Cuts, speed changes | Real timeline mapping |
| Caption text, colour, size, timing | Real values, drawn with Pillow |
| Caption font | Real font file, but Pillow's shaping differs from CapCut |
| CapCut native effects | **Fake** — `_apply_proxy_look()` (line 1111) |
| Masks, filters | Approximate OpenCV versions |
| 3D behind-subject | Composite of a MediaPipe cutout |
| Final encode | **Not** CapCut's encoder |

So the preview answers "is the timing and layout roughly right?", not "is this
exactly what CapCut will render?"

The caption preview uses the same normalisation and the same font file as the
real apply. That makes it the most trustworthy of the previews.

### 12.2 Why 5/10/15 seconds

`load_video()` decodes every frame to a `QPixmap` and keeps them in RAM.
A 15 s clip at 20 fps is 300 images. More than that becomes slow and heavy.
The three lengths are a compromise, not a technical limit of CapCut.

---

## 13. Auto-Editor

**Purpose:** remove silence, filler words, and add fades/transitions.

**Files:** `capcut_draft_ops.py` (`run_auto_editor_cut` line 1213,
`detect_filler_words` line 1649, `cut_source_intervals_in_draft` line 1688,
`split_video_at_pauses` line 1188), plus `auto-editor.exe`.

### 13.1 Silence cutting

```
run_auto_editor_cut(draft, margin="0.2s", threshold="auto")
   │
   ├─ get the primary video file
   ├─ threshold: "auto" -> _compute_adaptive_threshold_pct(media)
   │             (samples the audio, picks a noise floor)
   ├─ run:  auto-editor.exe <video> --edit audio:threshold=NN%
   │                    --margin 0.2s --export v3 -o auto_editor_last.v3
   ├─ parse the v3 file: list of kept source intervals
   ├─ rebuild the video track:
   │     one CapCut segment per kept interval
   │     correct source_timerange and target_timerange
   │     speed/material references preserved
   ├─ save removed gaps to _studio_backups/auto_editor_gaps.json
   └─ write the draft
```

Each removed gap is stored as a `DeletedSilenceGap` (line 964) so
`restore_silence_gap()` (line 1370) can put it back.

### 13.2 Pause splitting

`split_video_at_pauses()` finds quiet points **inside** kept clips and splits
the segment there. This gives more cut points for transitions and zooms.
It does not delete anything.

### 13.3 Filler words

```
detect_filler_words()
   ├─ faster-whisper -> words with timestamps
   ├─ map source words onto timeline positions (_map_source_words_to_timeline)
   ├─ match a filler list ("um", "uh", "like", ...)
   └─ return FillerHit list

cut_checked_fillers()
   └─ cut_source_intervals_in_draft()  removes the matched audio/video ranges
```

The mapping step exists because after silence cuts, timeline time ≠ source
time. If fillers land in the wrong place, this mapping is the bug.

### 13.4 Fades and transitions

- `apply_audio_fades()` line 1477 adds `AudioFade` material entries.
- `apply_transitions_to_cuts()` line 2255 adds a `Transition` to each cut.
- Transition names come from `pycapcut.TransitionType`; the UI lists them
  through `list_transition_names()` line 2250.

---

## 14. Reframe (subject tracking crop)

**Purpose:** turn landscape footage into 9:16 (or another ratio) that follows
the speaker.

**Files:** `capcut_draft_ops.py` (`apply_reframe_keyframes` line 1787),
external `reframe.exe` in `.venv-reframe`.

```
apply_reframe_keyframes(draft, aspect="9:16", preset="talking_head")
   │
   ├─ find the source video
   ├─ run:  reframe.exe <video> --preset talking_head --aspect 9:16
   │                    --set min_zoom=... --set max_zoom=...
   │                    -o _studio_backups/reframe_crop.json
   ├─ read keyframes: [{t, cx, cy, zoom}, ...]
   ├─ convert crop centre -> CapCut position values
   ├─ for each video segment:
   │     map keyframe time (source) -> segment-local time
   │     skip points closer than sample_interval (default 0.25 s)
   │     keep "snap" points that jump at a cut
   │     write 3 keyframe lists:
   │         KFTypePositionX, KFTypePositionY, KFTypeScaleX
   │     with the selected curve profile
   ├─ save reframe_state.json (fit scale per segment)
   └─ write draft
```

Why three properties and not one: CapCut has no single "crop" keyframe.
Position + scale together simulate a moving crop window.

`clear_reframe_keyframes()` (line 5792) removes only these four properties,
keeping other keyframes intact.

---

## 15. Naifu Zoom (punch-ins)

**Purpose:** add short zoom punches on loud words, caption keywords or every
N seconds, with smooth speed curves.

**Files:** `naifu_zoom_port.py`, `capcut_draft_ops.py`
(`apply_naifu_zooms` line 2063, `scan_naifu_zooms` line 2004,
`list_draft_zoom_targets` line 2195).

### 15.1 Finding moments

- **Audio:** decode PCM, compute loudness, pick peaks -> `detect_zoom_moments`.
- **Captions:** `detect_caption_zoom_moments` matches keywords, numbers or
  ALL-CAPS words in the cue list.
- **Manual:** click in the preview (`pointPicked`) or draw a box
  (`zoomBoxPicked`), or use the timeline target list.

### 15.2 Building keyframes

```
ZoomMoment(start, end, peak_db, words, move_style)
        │
        ▼
build_capcut_zoom_keyframes(moments, total_duration, amount_pct, ...)
   for each moment:
     hold before -> ramp up -> hold -> optional pull back
     amount = amount_pct (+ escalation for repeated punches)
     x/y focus from face track or manual point
     -> list of (time, scale, pos_x, pos_y)
        │
        ▼
build_capcut_curved_kf_list(property, points, curve_profile)
     converts points to CapCut keyframes with easing curves
        │
        ▼
apply_naifu_zooms() writes them into the video segment(s)
```

`CURVE_PROFILES` in `naifu_zoom_port.py` maps friendly names to CapCut curve
values and speed presets: `Ease In-Out`, `Snap Out (Smooth Settle)`,
`Slow Start (Whip In)`, `Whip (Steep Snappy)`, `Linear`.

Director modes (`DIRECTOR_MODES` in the dock) pick *when* to move:
Smart Director, Whip Overshoot, Slow Creep Push, Stair Escalation, Classic Punch.

`studio_preview.eval_curve_profile()` mirrors the easing maths. If the preview
curve looks different from CapCut, these two implementations have drifted.

---

## 16. Captions (TS Caps) — the biggest tool

**Purpose:** transcribe, split into short lines, style them, and write real
editable CapCut text clips.

**Files:** `capcut_draft_ops.py`, `body_tracker.py`, `studio_preview.py`.

### 16.1 The five stages

```
1. GET TEXT
   ├─ faster-whisper via transcribe_to_srt_cues()      line 4087
   ├─ load an .srt file                                 parse_srt_file
   └─ read the table you edited in the UI               _collect_table_cues
        │
        ▼
2. SHAPE CUES
   words_to_srt_cues()        group words into short lines
   resegment_cues()           re-split by max words / max seconds
   _normalize_non_overlapping_cues()   no two cues overlap
   _expand_word_by_word()     one cue per word (optional)
        │
        ▼
3. BUILD STYLE
   CAPTION_PRESETS[name] -> colour, border, background, shadow, font size
   overrides from the UI  -> colour, y position, size, font, border, glow
   highlight rules        -> keywords, numbers, capitals
        │
        ▼
4. BUILD SEGMENTS  (apply_captions_to_draft, line 5012)
   for each cue:
     TextSegment(text, font, style, border, shadow, background,
                 target time, animation in/out)
     keyframes for pop/bounce, optional body-tracking anchor
     material animation refs (intro/outro/loop)
   put them on a text track named "studio_captions"
        │
        ▼
5. SAVE
   snapshot "before_captions" -> write dual JSON -> optionally reopen CapCut
```

### 16.2 What a caption really is in the draft

- **Track:** type `text`, name `studio_captions`.
- **Segment:** target time, `material_id`, `clip.transform` (x, y), scale,
  `common_keyframes` for the pop, `extra_material_refs` for anims/fades.
- **Material:** `materials.texts[]` with `content` (rich-text JSON), font
  path, size, colours, border, shadow, background.

Rich text is stored as JSON with style spans. That is how one word can be red
and bigger inside one caption line. `_build_inline_content_styles()` (line 4736)
builds those spans.

### 16.3 Word-by-word and highlights

- `word_by_word=True` expands each cue into one cue per word, timed evenly.
  Fast, but it can look mechanical and can collide with speech rhythm.
- Inline highlights keep one line and style only the matching word.
  This matches modern reels better.
- `highlight_scale_mult` (default 1.18) makes the highlighted word bigger.

### 16.4 Body engagement

`body_tracker.py` tracks face, hands and pose with MediaPipe, then computes an
anchor for each caption. Modes include `above_head`, `head_arc`,
`mouth_origin`, `hand_origin`, `face_side`, `chest_torso` and
`standard_overlay`, with a fallback (`empty_space`, etc.) when no face is
found.

`build_body_tracked_caption_kfs()` (line 452) writes position keyframes so the
caption follows the person. This is real motion, not a fixed offset.

**Cost:** tracking every frame is slow. The preview uses 6 fps sampling.

### 16.5 Cloning a caption style from a template draft

`list_template_text_clips()` (line 4159) reads another CapCut draft, finds its
text clips, and reports whether each has motion.
`apply_cloned_template_captions()` (line 4472) copies the real text material,
font, animation and keyframes from that clip onto your cues.

This is the most faithful way to copy a style, because CapCut itself created
the original.

---

## 17. The caption presets table

**File:** `capcut_draft_ops.py`, `CAPTION_PRESETS` (search the name).

Each preset is a dictionary:

```python
"TS Pop Bold (White + Black Stroke)": {
    "color": (1.0, 1.0, 1.0),
    "border_color": (0, 0, 0),
    "border_width": 52.0,
    "bg_color": None,
    "font_size": 8.5,
    "y_pos": -0.52,
    "animation": "pop-in",
    ...
}
```

The UI shows preset names in `cap_preset`. Overrides from the controls are
passed as function arguments; they win over the preset.

**Adding a preset:** add an entry here, then expose it in the dock combo if it
is not automatic. Keep the key names identical, because `_gather_preset_config`
and `_apply_preset_config` rely on them.

---

## 18. SFX Kit

**Purpose:** place sound effects on the timeline, in time with cuts, zooms and
caption pops, without covering speech.

**Files:** `sfx_planner.py`, `capcut_draft_ops.py`
(`add_sfx_cues_to_draft` line 3397, `auto_score_sfx_for_draft` line 3665,
`list_draft_timeline_events` line 3533).

### 18.1 The library

`repos/sfx-kit` contains 320 CC0 WAV files plus `sounds.json`. Each entry has
an id, file path, duration, a `sync.at` point (the hit moment inside the
sound), and a `timing` block (onset, body end).

`SFXKitIndex` (line 278) loads it. `resolve_audio_path()` finds the real file.
Custom folders can be added from the UI; their config is stored per user.

### 18.2 Choosing sounds

Three inputs:

1. **Events** — `list_draft_timeline_events()` finds cuts, zooms and caption
   changes in the current draft.
2. **Tone** — `TONE_PROFILES` (line 91): Tender, Clean, Casual, Bold, Playful.
   Each sets a maximum per 30 s, a minimum gap, a palette and whether caption
   or cut sounds are allowed.
3. **Speech** — `_speech_intervals_for_draft()` finds where the voice is.

`plan_sfx_cues()` (line 350) combines them, then:

- caps the count per 30 s,
- enforces the minimum gap,
- avoids speech unless the sound is speech-safe,
- picks the exact sound from the palette.

### 18.3 Writing the clips

`add_sfx_cues_to_draft(cues)`:

```
for each cue:
  find its sound
  convert to WAV if needed (ensure_wav_for_playback)
  compute start so that the sound's sync point lands on the moment
     raw_start = moment - sync_at
     if raw_start < 0 -> trim the start of the sound
  volume: requested volume × ducking dB if it overlaps speech
  create AudioSegment with source range, speed, volume
  add fade in/out material
  put it on the first sfx_ track that is free at that time
     else create sfx_2, sfx_3, ...
  append material + segment
```

**Ducking:** `db_to_linear(entry["under_voiceover_db"])`, usually −4 dB.
That is why SFX sit under the voice instead of blasting over it.

### 18.4 Sync to zooms

`auto_sync_sfx_to_zooms()` (dock line 6402) takes the zoom moments already in
the draft and places a `move-zoom-in` style sound at each one. This is the
fastest way to make a cut feel intentional.

---

## 19. Effects Studio (Claude FX)

**Purpose:** 56 procedural effects from `repos/claude-video-effects`, plus
native CapCut effects, filters, masks and speed changes.

**Files:** `capcut_draft_ops.py` (`apply_claude_effects_to_draft` line 2966,
`add_native_capcut_effect_to_draft` line 2395),
`repos/claude-video-effects/scripts/fx.py`, `capcut_automator.py`.

### 19.1 Two delivery routes

Not every effect can be a native CapCut layer. The code decides per effect
(`CARD_EDITABLE_FX`, `effect_native_routes.py`):

```
                    ┌── editable route ──────────────────────────┐
 effect queued ────►│ native CapCut filter / mask / effect /     │
                    │ text layer, or a photo deck with keyframes │
                    └────────────────────────────────────────────┘
                    ┌── rendered route ──────────────────────────┐
                    │ fx.py renders frames (proxy or full size), │
                    │ Coffee puts the render on an overlay track │
                    └────────────────────────────────────────────┘
```

Editable is better: you can still change it in CapCut. Rendered is a baked
video layer: it looks right but you cannot tweak it inside CapCut.

### 19.2 The photo deck

`PhotoDeckEditorWidget` (in `visual_widgets.py`) lets you add photos, reorder
them, label them, and choose a motion. On apply, each photo becomes a keyframed
CapCut clip named `studio_fx_photo_<N>`, with optional text
`studio_fx_photo_text_<N>`.

If "behind person" is on, `_attach_subject_cutout_to_data()` (line 4961) adds
a cutout layer named `studio_fx_subject_cutout`, so the photos appear behind
the speaker.

### 19.3 Native CapCut assets

`add_native_capcut_effect_to_draft()` resolves a friendly name to a real enum
through `capcut_catalog.resolve_effect()` and writes an `EffectSegment` on an
effect track named `studio_capcut_effects`.

`clear_native_capcut_effects()` (line 2446) removes face/scene effects.
`clear_claude_effects_from_draft()` (line 2554) removes Coffee-made layers.

---

## 20. Effect library and tutorials

**Purpose:** turn the 44 Markdown effect guides in
`youvilizer/CapCut/Anmol_type/effects` into one-click actions.

**Files:** `capcut_effect_library.py`, `capcut_tutorials.py`,
`capcut_automator.py`.

### 20.1 The honesty rule

Only **10 of 44** guides have a real recipe. The rest are listed as
`(manual)` and never touch the draft. This is deliberate: the app must not
claim to do something it cannot.

A guide with a recipe looks like this (from `_SPECS`):

```python
"10-spotlight-mask-text": {
    "status": "partial",
    "look": "circle",
    "runs": "applies a soft Circle mask to video clip 0",
    "manual": "the text layer and its animated reveal stay manual",
    "steps": [
        {"action": "add_mask", "clip_index": 0,
         "mask_type_name": "Circle", "size": 0.52, "feather": 0.3}
    ]
}
```

### 20.2 From recipe to draft

```
click an effect in the gallery
   ├─ build_effect_recipe(id, start, duration)  replaces @start/@end
   ├─ preview_automation_recipe() -> proxy preview
   └─ Apply button -> execute_automation_recipe()
```

`execute_automation_recipe()` (`capcut_automator.py`, line 719) is a
**dispatcher**. Each step has an `action`:

| action | function |
|---|---|
| `add_filter` | `add_filter_to_draft()` line 141 |
| `add_mask` | `add_mask_to_video_clip()` line 185 |
| `set_speed` | `set_clip_speed()` line 273 |
| `add_keyframe` / transform | `set_clip_transform_keyframe()` line 324 |
| `behind_subject_cutout` | `set_clip_behind_subject()` line 368 |
| `add_effect` | `_add_any_native_effect()` line 400 |

The recipe language is small on purpose. It is data, not code, so a bad guide
cannot execute arbitrary Python.

### 20.3 Tutorials

The same recipes drive the tutorial picker. `build_tutorial_recipe()`
(`capcut_tutorials.py` line 148) reads a guide, produces steps, and
`preview_automation_recipe()` renders a still or short proxy. Apply is the
same dispatcher.

---

### 20.4 This playlist, and why most tutorials are not automated

The "Capcut Editing" playlist by Zeven 7 has 16 public videos (18 entries, one
duplicate). It is broken down video by video, with the real build steps and the
app coverage for each, in **`PLAYLIST_Zeven7_COVERAGE.md`**.

The short version:

- Only `H6nWHe0D36I` ("7 CapCut Effects") was ever ingested. It produced 9
  local guides, and 3 of them have a recipe.
- The other 15 videos have no local guide.
- 13 of the 16 have transcripts; 2 (Smooth Text Animations, 7 Tricks) returned
  HTTP 429 and are reference-only.

The library counts:

| Item | Count |
|---|---|
| Effect guides | 44 (10 with a recipe) |
| Caption / reference guides | 16 |
| Tutorial Markdown files | 146 |
| Videos with extracted frames | 35 |
| Videos from this playlist with frames | 1 |

Why the gap: the recipe engine can write captions, SFX, zooms, filters, one
static mask, image overlays, constant speed, transitions and single-property
keyframes. Most Zeven 7 tutorials are built from duplicated layers, compound
clips, shapes, mask keyframes and hand-shaped Bezier curves. The app has no
action for any of those. That is a product boundary, not a bug in one button.

The coverage document has two parts. Part I breaks down the videos. Part II
is the layer capability model: every layer type, its properties, keyframes,
masks and effects, with the exact draft write path and a phased build order
(text, shape, keyframes, mask keyframes, effect parameters, duplicate +
compound, audio, adjustment).

## 21. Reference Studio (Ref Style)

**Purpose:** download a reel, measure its style, save that style, and apply
it to your draft.

**File:** `reference_analyzer.py` (plus apply functions in
`capcut_draft_ops.py`).

### 21.1 Step 1 — get the video

`download_reference_video()` (line 1208) runs `yt-dlp` into `work/`.
The UI flow: `_download_reference_from_url()` (dock 7185) →
`_browse_reference_video()` (7176) → `_analyze_reference_video()` (7278).

### 21.2 Step 2 — deep analysis

`analyze_reference_video()` (line 546):

```
open video with OpenCV
   │
   ├─ audio: decode PCM 16 kHz
   │     _detect_audio_transients()      line 148
   │        ├─ find energy peaks (hits, pops, whooshes)
   │        └─ fingerprint against the local SFX spectral index
   │           -> names the likely sound used
   │
   ├─ video: _detect_cuts_and_transitions()  line 215
   │     frame-difference -> cut list
   │     white flash / dissolve detection
   │
   ├─ frames: sample at sample_fps (default 10; the reel run used 4)
   │     for each sampled frame:
   │        RapidOCR -> text + box + rotation
   │        Haar cascade -> face box
   │        MediaPipe -> hand point
   │        luminance / colour of the text area
   │        caption motion (size change between frames)
   │
   ├─ group OCR results into caption events (same text = one event)
   ├─ measure: font size, y position, colours, border, glow,
   │           enter duration, overshoot, easing, word count
   ├─ classify body engagement (caption relative to face)
   ├─ group cuts and sounds into observations
   └─ build the style sheet
```

The output is a big dictionary (`schema_version: 3`) with these sections:

| section | what it holds |
|---|---|
| `duration_sec`, `resolution` | basic facts |
| `caption_style` | font, size, colours, border, glow, animation, timing |
| `body_engagement` | mode, fallback, anchor offsets |
| `sfx_rules` | tone, palette, which sound for which event, lock offset |
| `transition_rules` | cuts per minute, dominant transition |
| `observations` | the evidence log (up to 120 rows) |
| `master_preset` | sub-styles + motion timeline + topic slots |
| `capcut_native_effects` | recommended built-in effect/filter |

Attached to the sheet: `build_master_reel_preset()` (line 1288) splits the
video into **sub-styles** (for example: hook, list, punchline), each with its
own caption look, zoom beats and graphic slots.

### 21.3 Step 3 — correct and save

OCR is not perfect. The inspector (`_populate_reference_inspector`, dock 7312)
shows every field so you can fix colours, size and timing by hand
(`_gather_edited_ref_sheet`, 7367). `save_reference_style()` (line 53)
writes `~/.capcut_studio_presets/references/<name>.ref.json`.

### 21.4 Step 4 — apply

Two apply paths exist, and this confuses people:

```
A) Apply Ref Style to Draft       _apply_selected_reference_to_draft()  dock 7535
   -> apply_reference_stylesheet()  ops 5334
   captions + native effect + SFX

B) Apply Master Reel Preset       _apply_master_reel_preset()  dock 7241
   -> apply_master_reel_preset_to_draft()  ops 5457
   captions with per-section overrides
   + up to 8 zoom beats
   + topic graphic slots
   + SFX
```

`apply_reference_stylesheet()` transcribes your draft if no cues are given,
then calls `apply_captions_to_draft()` with the measured values. It also
places the recommended native effect and the SFX rules.

`apply_master_reel_preset_to_draft()` first calls
`remap_master_preset_for_topic()` (line 1501). That function renames the
topic in slot text, or swaps slot images from a folder you choose, then
applies each sub-style as per-cue overrides.

### 21.5 What it cannot do

The reel's **artwork** is not generated. A grid title card, glass cards, key
PNGs and icon tiles must be made by hand and dropped into the topic slots.
The analyzer can tell you where they sat and how long they showed. It cannot
redraw them.

---

## 22. Assets & Auto

This page has three unrelated tools.

### 22.1 Smart Assets

**File:** `asset_analyzer.py`

```
analyse an image / video / audio
   ├─ _inspect_image(): size, alpha, dominant colour, OCR text
   ├─ _inspect_video(): duration, fps, sound
   ├─ _inspect_audio(): duration, loudness
   └─ analyze_asset(): one record

plan_asset_placements()
   ├─ score_screen_zones(): find empty areas in the frame
   ├─ find_open_screen_zone(): pick the best box
   ├─ match the asset's text to a caption cue (_pick_sync_cue)
   ├─ choose duration and entrance animation
   └─ return a placement plan (start, end, x, y, scale, animation)

apply_planned_assets_to_draft()
   └─ insert image/video overlays + audio, with entrance keyframes
```

This is the closest thing to automatic graphic placement. It still relies on
simple rules, not design understanding.

### 22.2 The Auto tab (recipes + brand memory)

- `run_automation_recipe_dialog()` (dock 7774) runs a recipe JSON.
- `BrandMemoryStore` (in `preview_catalog.py`) records the styles you use
  (colours, fonts, effects) and produces a signature.
- The **Auto-Edit in My Learned Style** button applies that signature.

### 22.3 Quick Command Bridge

**File:** `capcut_quick_bridge.py`

A floating palette that appears over CapCut on right-click/hotkey.

```
type: "zoom 125% at 3s warm filter"
   │
   ▼
parse_prompt_to_recipe()          line 142
   split into clauses
   match keywords with regex and small lookup tables
   -> [{"action": "add_zoom", ...}, {"action": "add_filter", ...}]
   │
   ▼
execute_automation_recipe()
```

**It is not an AI.** It is a deterministic keyword parser. If your wording is
not in its tables, nothing happens. This is by design: no network calls, no
surprises.

### 22.4 VPN guard

`capcut_vpn_guard.py` is a separate program. It watches for `CapCut.exe`,
connects Proton VPN before launch (via UI automation), and disconnects when
CapCut closes. It has its own mutex and log.

---

## 23. Presets

**Purpose:** save a full set of tool settings and reload them later.

**Files:** `capcut_draft_ops.py` (`save_studio_preset` line 6071,
`list_studio_presets` 6066, `load_studio_preset` 6079), the dock's
`_gather_preset_config()` (4375) and `_apply_preset_config()` (4441).

```
Save:
   every UI control -> dict  (_gather_preset_config)
   -> <app>/presets/<name>.json

Load:
   presets/<name>.json -> dict
   -> _apply_preset_config() sets each control
   -> _sync_dependent_controls() + _update_caption_preview()
```

A preset contains **settings only**. It is not a draft and not a style sheet.
`presets/Reels vs Carousels.json` is an example built from the analysed reel.

The weak point: the key names must match between the gather function, the
apply function, the JSON files and `STARTER_PRESETS`. A typo means a setting
silently does not load. `tests/verify_studio.py` checks this parity.
---

## 24. Background removal and image cutouts

Two different jobs share the word "cutout".

### 24.1 Chroma key (still images)

**File:** `image_keying.py`, `chroma_key_bgra()` line 15.

```
sample a colour from the image
   │
   ├─ distance of every pixel from that colour
   ├─ alpha = smooth ramp between tolerance and tolerance+softness
   ├─ feather the alpha with a small Gaussian blur
   ├─ spill suppression: pull edge pixels toward grey
   └─ return BGRA (colour + alpha)
```

The dialog (`ChromaKeyDialog`, line 146) shows a live preview and sliders for
tolerance, softness, feather and spill. Nothing is saved until you accept.

### 24.2 Person cutout (still images)

`remove_person_background_bgra()` (line 48) runs the local MediaPipe
`selfie_segmenter.tflite` model from
`repos/claude-video-effects/models/`. It keeps the person, drops the
background, feathers the edge and returns BGRA.

### 24.3 Person cutout (video, for "behind person")

`body_tracker.render_subject_cutout_overlay()` (line 594) does the same for
every frame of a video and writes a **.mov with alpha** (QuickTime `qtrle`,
ARGB). CapCut can read that file as an overlay.

That overlay is what `_attach_subject_cutout_to_data()` puts behind the photo
deck. It is a real rendered file, so it is slow and large, but it looks correct
in CapCut without any plugin.

**Limit:** segmentation is per frame and has no temporal smoothing. Fast
motion can flicker at the edges.

---

## 25. Body tracking

**File:** `body_tracker.py`

```
track_subject_anchors(media, segments, sample_fps=...)
   for each sampled frame:
     MediaPipe face landmarks  -> face box / eyes / mouth
     MediaPipe hand landmarks  -> index finger tip
     MediaPipe pose landmarks  -> shoulders / chest
     store SubjectAnchorSample(t, face, hand, pose, confidence)
```

`_sample_anchor_at()` (line 412) interpolates between samples for any time.

`build_body_tracked_caption_kfs()` (line 452) turns an anchor + a mode into
CapCut position keyframes:

| mode | caption sits |
|---|---|
| `above_head` | over the head, follows bobbing |
| `head_arc` | on an arc around the head |
| `mouth_origin` | near the mouth, for reaction words |
| `hand_origin` | follows the hand |
| `face_side` | beside the cheek |
| `chest_torso` | on the chest |
| `standard_overlay` | fixed position |
| fallback | `empty_space`, etc., when no face is found |

Sampling is deliberately sparse. Full-frame rate MediaPipe on a 60 fps vertical
video is too slow for a desktop tool.

---

## 26. CapCut catalogue and pycapcut

**File:** `capcut_catalog.py`

CapCut's Python binding (`pycapcut`) exposes effect names as big Python enums
with Chinese labels. This module:

1. Lists only **free** members (`_is_free_member`, line 643).
2. Adds English display names (`_TEXT_INTRO_EN`, `_FRIENDLY_*`).
3. Resolves a user string to a real enum (`resolve_enum_member`, line 685).
4. Recommends a bundle from a reference style
   (`recommend_capcut_bundle_from_stylesheet`, line 948).
5. Can read the official CapCut catalogue database and covers
   (`load_official_capcut_catalog`, line 995).

The README claims **826 free assets**. That number comes from these lists.

**Why this file matters:** every native effect, filter, mask and transition
you apply must be a valid enum member. If CapCut renames or removes one, the
apply fails. The resolver is the single place to fix that.

---

## 27. Threads, timers, and why the UI sometimes ignores you

| Mechanism | Where | Job |
|---|---|---|
| `TaskWorker` (QThread) | dock 1186 | run one long function off the UI thread |
| `PollWorker` (QThread) | dock 1206 | check CapCut process / foreground window |
| `QTimer` 1500 ms | dock 1290s | `_on_poll_tick()` refresh state |
| `QTimer` scrub | dock 1250s | debounce timeline scrubbing |
| `LiveVideoPlayerWidget._play_timer` | dock 956 | advance preview frames |
| `_run_async()` | dock 4536 | start a worker, guard against double start |

Rules that follow from this design:

- Only one long task runs at a time. A second click while busy usually
  returns early or shows "already running".
- Long tasks cannot update the UI directly. They call `progress_cb`, which
  marshals text to the status label.
- A worker exception is caught and shown in a message box. If you close that
  box too fast, the error is gone. Check the console or
  `work/studio_dock.log`.

---

## 28. Error handling: what actually happens when something fails

The code uses three patterns:

1. **Hard fail with a message** — the correct pattern. Examples:
   `_require_draft()`, missing source video, `auto-editor` non-zero exit,
   draft locked and cannot go Home.
2. **Snapshot then fail** — the draft stays valid because the write is atomic.
3. **`except Exception: pass`** — used in many optional steps (native effect
   placement, some introspection). This keeps a batch running, but it also
   hides real failures. If a feature "does nothing", look for a swallowed
   exception first.

Global crash log: `main()` writes a traceback to `work/studio_dock.log`.

---

## 29. The honest weak points (why it feels broken)

These are real design problems I found in the code. They are not opinions
about style.

### 29.1 It depends on CapCut 9.9 and Windows UI automation

Opening a draft, going Home and focusing the window are done by clicking
CapCut's UI (`uiautomation`). CapCut 10.x, a new theme, or a different language
can break these clicks.

**Fix direction:** prefer file-level reload. Detect the draft path, tell the
user to press Home, and verify with `.locked` instead of blind clicking.
Add a version check at startup and refuse to run on untested versions.

### 29.2 The preview is not the render

Native effects are drawn by `_apply_proxy_look()`, a rough OpenCV imitation.
Text is drawn by Pillow, not by CapCut. Animations are approximated.

**Fix direction:** label every preview "approximate". For native effects, show
CapCut's own official preview image/GIF (the catalogue already has cover
lookups) instead of a fake filter.

### 29.3 Two apply paths for the same style sheet

`apply_reference_stylesheet()` and `apply_master_reel_preset_to_draft()` both
apply captions and SFX, with different defaults and different summaries.

**Fix direction:** one function with flags. The master path should call the
base path once, not twice.

### 29.4 Track names are used as identity

The code finds its own tracks by name: `studio_captions`, `sfx_*`,
`studio_capcut_effects`, `studio_topic_assets`.

If a user renames a track in CapCut, Coffee may create a duplicate, or delete
the wrong thing. If CapCut itself ever uses the same name, the same problem.

**Fix direction:** store a small registry file per draft
(`_studio_backups/coffee_tracks.json`) mapping purpose → track id. Use ids for
delete and replace.

### 29.5 Magic numbers everywhere

`render_index` 14000 for text, 12000 for effects, 14120 for topic assets.
SFX volume 0.85. 4 dB ducking. 25 snapshots. These are not configurable and
not documented in the UI.

**Fix direction:** put them in one `constants.py` with names and short
comments.

### 29.6 Preset keys can silently drift

`_gather_preset_config()`, `_apply_preset_config()`, `presets/*.json` and
`STARTER_PRESETS` must agree on every key. There is no schema version.

**Fix direction:** add `"schema": 2`, validate on load, and warn about unknown
or missing keys instead of ignoring them.

### 29.7 The reference analyser is slow and can be wrong

OCR every sampled frame, MediaPipe on frames, spectral matching on audio.
A 42 s reel took about 710 s at 4 fps. At the default 10 fps it is slower.
OCR picks the largest text, which can be a logo instead of a caption, and
colours can be read from a glow instead of the glyphs.

**Fix direction:** two-pass analysis (coarse scan to find caption regions,
then dense scan only there), a confidence column in the inspector, and a
"re-read this caption" button.

### 29.8 Master preset needs caption events

`build_master_reel_preset(sheet, caption_events=...)` reconstructs sub-styles
from observations when `caption_events` is empty. The result is plausible, not
measured.

**Fix direction:** mark synthetic sections in the JSON
(`"source": "inferred"`), and show that badge in the UI.

### 29.9 The artwork is not generated

No text-to-image, no layout engine for cards, grids or icon tiles. The topic
slots accept your own PNGs.

**Fix direction:** add a simple card renderer with Pillow (solid background,
font, padding). That covers most "glass card" and "title card" needs without
an image model.

### 29.10 Silent failures

Many `except Exception: pass` blocks. A finished batch can report success while
three optional steps did nothing.

**Fix direction:** collect warnings in the summary dict and show them in the
result dialog. Never swallow without recording.

### 29.11 Monolithic files and duplicated logic

8,817 lines in the dock, 6,089 in the engine. The same normalisation and
caption-building code is called from several places. The dock contains logic
that belongs in the engine (for example `_validate_hex_inputs`,
`_build_fx_item_from_ui`).

**Fix direction:** split the dock into one module per tab (`ui/auto_editor.py`,
`ui/captions.py`, ...), keep only wiring in the main window. Move all data
decisions into `capcut_draft_ops.py`.

### 29.12 Time-unit and time-space bugs are easy

Microseconds vs seconds, source time vs timeline time, segment-local keyframe
time. Most "zoom/caption at the wrong moment" bugs come from here.

**Fix direction:** use one `Timecode` helper and never do raw `/ 1_000_000`
outside it. Add unit tests with a draft that has a trim and a speed change.

### 29.13 Concurrency with CapCut

Even with the Home bounce, CapCut can write its in-memory state after Coffee
writes. The app cannot fully prevent this.

**Fix direction:** after every write, verify the file's mtime and content hash
after reopening. If CapCut overwrote it, tell the user and offer to re-apply.

### 29.14 Test coverage is a smoke test

`tests/verify_studio.py` checks imports, preset parity and a few headless
operations. It does not check that CapCut renders the result.

**Fix direction:** keep a set of tiny golden drafts and compare JSON before and
after each tool. That catches structural regressions without opening CapCut.

---

## 30. Symptom → where to look

| Symptom | Most likely cause | File / function |
|---|---|---|
| Button does nothing | worker busy, or exception swallowed | `_run_async`, status label, `work/studio_dock.log` |
| Edit vanishes after reopening | CapCut was open and overwrote it | `run_with_safe_capcut_reload`, `.locked` |
| Captions at wrong time | cue timing or source/timeline mapping | `apply_captions_to_draft`, `_map_source_words_to_timeline` |
| Zoom at wrong time | keyframe offset is segment-local | `build_capcut_zoom_keyframes` |
| Zoom looks different in CapCut | preview easing differs | `naifu_zoom_port` vs `studio_preview.eval_curve_profile` |
| Caption font wrong | font file not resolved | `_resolve_capcut_font_path`, `_populate_font_combos` |
| Captions below video / hidden | render_index order | `_normalize_render_indices` |
| SFX too loud / quiet | ducking and volume | `add_sfx_cues_to_draft`, `TONE_PROFILES` |
| SFX at wrong beat | `sync.at` offset | `sounds.json`, `sync_at` maths |
| Preview audio drifts | winsound, no clock sync | `LiveVideoPlayerWidget._on_tick` |
| Preview shows wrong frame | source/target mapping | `extract_timeline_slice` |
| Reframe jerky | sample interval, snap detection | `apply_reframe_keyframes` |
| Auto-editor cut too much | threshold | `_compute_adaptive_threshold_pct` |
| Filler removed in wrong place | timeline mapping after cuts | `_map_source_words_to_timeline` |
| Reference colours wrong | OCR/glow sampling | `analyze_reference_video`, `_classify_roi_visual_style` |
| Reference analysis very slow | sample_fps too high | `_analyze_reference_video` (dock 7278) |
| Preset does not load a field | key drift | `_gather_preset_config` / `_apply_preset_config` |
| Effect says manual | no recipe | `capcut_effect_library._SPECS` |
| Native effect fails | enum renamed | `capcut_catalog.resolve_effect` |
| CapCut will not reopen | UI automation failed | `open_draft_in_capcut`, `switch_capcut_to_home` |
| "Draft is locked" error | Home click failed | `run_with_safe_capcut_reload` |
| Cutout edges flicker | no temporal smoothing | `render_subject_cutout_overlay` |
| Quick prompt ignored | wording not in parser | `parse_prompt_to_recipe` |
| VPN does not connect | button label changed | `capcut_vpn_guard._click_button_matching` |

---

## 31. One full click, traced end to end

Example: **Apply Editable Captions to CapCut**.

```
1. You pick a draft
   dock _refresh_drafts()              line 4240
     -> ops.list_capcut_drafts()       line 453

2. You press "Apply Editable Captions"
   dock _apply_captions()              line 6885
     - validate hex colours            _validate_hex_inputs  4685
     - collect cues                   _collect_table_cues    6473
     - gather every control into kwargs
     - _run_async(...)                 line 4536
         -> TaskWorker.run()           line 1198

3. Worker calls the engine
   ops.apply_captions_to_draft(...)    line 5012
     - save_snapshot("before_captions")
     - load the primary timeline JSON
     - remove old "studio_captions" track
     - expand or normalise cues
     - build TextMaterial + TextSegment per cue
     - optional body tracking -> position keyframes
     - optional native intro/outro/loop
     - append the new text track
     - gc unused materials
     - _save_draft_json()              line 693
         - normalise render indices
         - recalculate duration
         - atomic write root + Timelines/<id> + mirrors
         - update project.json, draft_settings, metadata

4. Worker finishes
   dock reloads the saved draft preview (optional)
   status label shows the count

5. You open CapCut
   CapCut reads the new JSON and shows editable text clips
```

If step 3 fails, the snapshot is still there. Use the Undo button in the
header (`_undo_last_snapshot`, line 4588).

---

## 32. Glossary

| Term | Meaning here |
|---|---|
| **Draft** | A CapCut project folder |
| **Timeline** | The tracks and segments inside a draft |
| **Segment** | One clip on a track, with times and a material pointer |
| **Material** | The real file/style a segment points to |
| **Keyframe** | A value at a time; CapCut interpolates between them |
| **Cue** | One caption line with start and end time (`SRTCue`) |
| **Recipe** | A list of small edit steps (JSON), executed by the automator |
| **Style sheet** | The measured description of a reference video |
| **Master preset** | Sub-styles + motion beats + graphic slots from a style sheet |
| **Profile preset** | Saved UI settings, not a draft |
| **Proxy** | A small, approximate render used for preview |
| **Locked** | CapCut has the draft open (`.locked` exists) |
| **Render index** | Stacking order; higher is on top |
| **Ducking** | Lowering SFX volume while speech plays |
| **Anchor** | A tracked point on the body (face, hand, chest) |
| **Snapshot** | A copy of the draft state for undo |

---

## 33. Function index (the ones you will actually touch)

| Function | File | Line |
|---|---|---|
| `main` | capcut_studio_dock.py | 8798 |
| `CapCutStudioDock._build_ui` | capcut_studio_dock.py | 1365 |
| `_gather_preset_config` | capcut_studio_dock.py | 4375 |
| `_apply_preset_config` | capcut_studio_dock.py | 4441 |
| `_run_full_stack` | capcut_studio_dock.py | 4706 |
| `_apply_captions` | capcut_studio_dock.py | 6885 |
| `_analyze_reference_video` | capcut_studio_dock.py | 7278 |
| `_apply_master_reel_preset` | capcut_studio_dock.py | 7241 |
| `_apply_selected_reference_to_draft` | capcut_studio_dock.py | 7535 |
| `list_capcut_drafts` | capcut_draft_ops.py | 453 |
| `_load_draft_json` / `_save_draft_json` | capcut_draft_ops.py | 674 / 693 |
| `run_with_safe_capcut_reload` | capcut_draft_ops.py | 353 |
| `create_draft_from_video` | capcut_draft_ops.py | 840 |
| `run_auto_editor_cut` | capcut_draft_ops.py | 1213 |
| `apply_reframe_keyframes` | capcut_draft_ops.py | 1787 |
| `apply_naifu_zooms` | capcut_draft_ops.py | 2063 |
| `apply_captions_to_draft` | capcut_draft_ops.py | 5012 |
| `add_sfx_cues_to_draft` | capcut_draft_ops.py | 3397 |
| `apply_claude_effects_to_draft` | capcut_draft_ops.py | 2966 |
| `apply_reference_stylesheet` | capcut_draft_ops.py | 5334 |
| `apply_master_reel_preset_to_draft` | capcut_draft_ops.py | 5457 |
| `analyze_reference_video` | reference_analyzer.py | 546 |
| `build_master_reel_preset` | reference_analyzer.py | 1288 |
| `extract_timeline_slice` | studio_preview.py | 261 |
| `render_captions_preview` | studio_preview.py | 767 |
| `plan_sfx_cues` | sfx_planner.py | 350 |
| `track_subject_anchors` | body_tracker.py | 141 |
| `execute_automation_recipe` | capcut_automator.py | 719 |
| `parse_prompt_to_recipe` | capcut_quick_bridge.py | 142 |
| `build_effect_recipe` | capcut_effect_library.py | 298 |

---

## 34. If I were fixing this, in this order

1. **Make failure visible.** Replace `except Exception: pass` with a warnings
   list that the result dialog shows. You cannot fix what you cannot see.
2. **Add a hard write guard.** Before any write: if the draft is locked and
   Home fails, stop. Do not write. Tell the user which draft and what to do.
3. **One apply path.** Merge `apply_reference_stylesheet` and
   `apply_master_reel_preset_to_draft` into one function with flags. Remove the
   double caption pass.
4. **Track identity.** Write a per-draft registry of Coffee track ids. Stop
   matching by name.
5. **Golden-draft tests.** One small draft with a trim, a speed change and two
   captions. Run every tool headless and diff the JSON. This catches most
   regressions in seconds.
6. **Honest preview labels.** Mark native-effect previews as approximate, and
   use CapCut's official cover images where possible.
7. **Preset schema.** Add a version and validate on load.
8. **Split the dock.** One module per tab. Move logic down into the engine.
9. **Version check.** Refuse to run on untested CapCut versions with a clear
   message, instead of failing halfway.
10. **Artwork renderer.** A Pillow card/title generator would remove the
    biggest remaining manual step in the reference workflow.

---

## Appendix A — How to run and check the app

```
# start the window
launch_capcut_studio.bat
# or
.venv\Scripts\python.exe capcut_studio_dock.py

# headless smoke test
set QT_QPA_PLATFORM=offscreen
.venv\Scripts\python.exe -u tests\verify_studio.py

# CLI: video -> draft
.venv\Scripts\python.exe capcut_pipeline.py input\myclip.mp4 --open-capcut
```

Paths you may need:

| What | Where |
|---|---|
| Drafts | `%LOCALAPPDATA%\CapCut\User Data\Projects\com.lveditor.draft` |
| Style sheets | `%USERPROFILE%\.capcut_studio_presets\references` |
| Profile presets | `<app>\presets` |
| Undo snapshots | `<draft>\_studio_backups\undo` |
| Reframe state | `<draft>\_studio_backups\reframe_state.json` |
| Auto-editor gaps | `<draft>\_studio_backups\auto_editor_gaps.json` |
| Preview cache | inside the draft, `_studio_cache` / preview cache folder |
| Crash log | `<app>\work\studio_dock.log` |

## Appendix B — What this document did not verify

- I did not open the GUI and click every control while writing this.
- I did not open CapCut and confirm the rendered result of each tool.
- Some line numbers may move if the files change after 9 Dec 2026.
- Behaviour of third-party binaries (auto-editor, reframe, yt-dlp, ffmpeg)
  is described from how the app calls them, not from testing each version.

Everything else — file names, function names, data shapes, track names,
paths, and the order of operations — comes from reading the source.
