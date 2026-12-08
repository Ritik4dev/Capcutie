# Optional Modal Support — Plan

> **Status: ALL PACKAGE PHASES DONE (A-D).** Branch `feat/modal-support`. reframe is now a
> clean installable package with optional Modal GPU support:
> - `pip install "reframe[modal,ml,asd]"` → `reframe deploy-modal` deploys to your workspace;
> - `analyze_video(file, modal=True)` / `reframe_video(..., modal=True)` run on the GPU and
>   return a `CropPath`; or call the HTTP `/analyze` endpoint;
> - the image is fully **derived** (deps from the `[ml]`/`[asd]` extras, weights from the ASD
>   backend config) and runs your **local** reframe source (released or edited);
> - `modal` is out of core deps (optional extra only); 3 import-isolation tests pass.
>
> **Verified on a T4:** 391 keyframes (identical to local MPS), ~90s incl cold start.
> Not part of this package work (separate): the GPU batching rewrite, and wiring the
> comet-editor orchestrator's `COSMOS_REFRAME_URL` to the Modal endpoint.

## Goal

Let a user serve reframe's `analyze` pipeline on a serverless GPU with one install + one
deploy:

```bash
pip install "reframe[modal,ml]"
modal token new
modal deploy -m reframe.deploy.modal_app      # prints a GPU /analyze endpoint URL
```

…while everyone who *doesn't* want Modal is completely unaffected — core install, imports,
and the public API stay identical. Modal is just one optional deployment target.

## Why this shape (and why it's mostly additive, not a rewrite)

- **reframe core is a vendor-agnostic library** (`video -> crop path`). It must stay that
  way — no core module should import `modal`.
- Modal is **one** deployment target (alongside the Cloud Run service, local runs, etc.).
  It belongs behind an **optional extra**, reached only when a user explicitly deploys it.
- We're about to GPU-optimize the detectors (batch S3FD/YOLO — see
  `comet-editor/docs/REFRAME_GPU_PORT.md` Phases 2-4, executed in *this* package). Serving
  from the package lets the Modal app deploy from **local source** during that work — edit a
  detector, `modal deploy`, done; no "cut a release per iteration." Serving and optimized
  code version together.

So this is **almost entirely additive**: a new optional module + a pyproject extra + docs.
The core (`analyze_video`, `get_backend`, the detectors) is *reused unchanged*. The only GPU
rewrites happen separately, in the detector/asd code, tracked by the GPU-port plan.

## Invariants

- `import modal` appears **only** in `reframe/deploy/modal_app.py`, which is reached only
  under the `[modal]` extra. Core modules and tests never import it.
- **The analyze contract is fixed** (matches the existing Cloud Run service so any consumer
  just swaps a URL): `POST /analyze {source_url, start_sec, duration_sec, target_aspect,
  preset, asd}` → crop-path JSON; plus `GET /health`.
- The `lr-asd` backend needs the **LR-ASD repo + S3FD weights**, which are *not* pip deps —
  the Modal **image** clones LR-ASD (+ the `np.int->int` patch) and bakes `sfd_face.pth`.
- **Do NOT name the submodule `modal`** — it would shadow the `modal` package on import.
  Use `reframe/deploy/`.

## Target structure (files added / changed)

- `pyproject.toml` — add `[project.optional-dependencies] modal = ["modal"]` (mirrors the
  existing `ml` extra). Optionally an `all = [...]` convenience.
- **NEW** `src/reframe/deploy/__init__.py`
- **NEW** `src/reframe/deploy/modal_app.py` — the Modal `App`, the image recipe, and an
  `@modal.asgi_app()` FastAPI app (`/health`, `/analyze`) that reuses `analyze_video` +
  `get_backend`. (Port the prototype that was written then removed in
  `comet-editor/apps/agents/reframe/modal_app.py`.)
- **NEW (optional)** `src/reframe/deploy/image.py` — an image-builder helper that bakes the
  ml deps + LR-ASD + weights, parameterized by ASD backend.
- `README.md` — document the extra + deploy command + customization.
- **NEW** `tests/test_optional_modal.py` — assert core imports with no `modal` installed;
  assert the deploy module import-guards cleanly.
- (Optional) `src/reframe/cli.py` — a `reframe deploy-modal` subcommand wrapping `modal deploy`.

## How a user uses it ("if desired")

- `pip install "reframe[modal,ml]"` → `modal token new` → `modal deploy -m reframe.deploy.modal_app`.
- Prints the GPU `/analyze` URL; point any consumer (e.g. the cosmos orchestrator's
  `COSMOS_REFRAME_URL`) at it.
- **Customization:** `from reframe.deploy.modal_app import app, image` and tweak `gpu`,
  `scaledown_window`, batch size, etc., or build your own `App` from the provided `image`.

## Dev loop (the key reason it lives in the package)

- For development the image is built from **local package source** (Modal
  `add_local_python_source("reframe")` / mount), overriding any pip-installed `reframe`. So
  editing the detector (Phase 2-4 batching) and running `modal deploy` serves the edited code
  immediately — **no git tag per change.**
- For prod/reproducibility a flag pins `reframe @ git+...@<tag>` instead of local source.

---

## Phases & todos

### Phase A — optional extra + module skeleton
**Description.** Stand up the optional `[modal]` extra and `reframe/deploy/modal_app.py` with
the image recipe + the `/health` + `/analyze` ASGI app, reusing the existing pipeline. This is
the prototype we wrote in comet-editor, relocated into the package and import-isolated.

- [x] `pyproject.toml`: add `[project.optional-dependencies] modal = ["modal"]`.
  (Note: `uv add modal` ALSO put `modal` in core `dependencies` — pending decision to move it
  back to extra-only.)
- [x] `src/reframe/deploy/__init__.py` (docstring marker).
- [x] `src/reframe/deploy/modal_app.py`:
  - module scope imports **only** `modal`;
  - `image = modal.Image.debian_slim(python_version="3.12").apt_install("git","ffmpeg",
    "libgl1","libglib2.0-0").pip_install("torch", <ml deps>, "python_speech_features",
    "gdown", "fastapi[standard]").run_commands(clone LR-ASD, sed np.int->int, gdown
    sfd_face.pth, bake yolo).env({LRASD_REPO, PYTHONWARNINGS=ignore::UserWarning})`;
  - `app = modal.App("reframe", image=image)`;
  - `@app.function(gpu="T4", timeout=900, scaledown_window=180, max_containers=5)` +
    `@modal.asgi_app()` returning a FastAPI app with `GET /health` and `POST /analyze`
    (body = the existing `AnalyzeRequest`; calls `analyze_video(... asd_backend=get_backend(
    "lr-asd", repo_path=LRASD_REPO, python_exe=sys.executable, offline=True))`);
  - reframe / fastapi / torch imported **inside** the container function (deploy-time safe).
- [x] `python -m py_compile` + confirm module scope import is only `modal`. (Verified; core has
  no `import modal`.) **Deployed + T4 confirmed live (`/health` -> `cuda:true`); full analyze
  benchmark pending.**

### Phase B — local-source (force local version) — DONE
**Decision:** force the LOCAL version always — no pinned toggle. The GPU runs whatever
reframe you have (released OR edited), which is least-surprise and covers every install type.

- [x] Build the image from local source: `image.add_local_python_source("reframe")` (last
  layer). Verified: the deployed GPU ran the local source (`Created mount PythonPackage:reframe`).
- [x] ~~Prod pinned toggle~~ — **decided against**: forcing local always is the chosen behavior.
- [x] Documented in `image.py` / `modal_app.py` docstrings + the README Modal section.

### Phase C — image-builder, derived from the package — DONE
**Description.** Single source of truth: deps from reframe's `[ml]`/`[asd]` extras (metadata),
weights from the ASD backend's `weights` config — nothing hardcoded.

- [x] `src/reframe/deploy/image.py: build_image(asd="lr-asd")` — derives deps via
  `_extra_deps()` (reads `importlib.metadata.requires`, swaps opencv->headless, drops torch
  so Modal's CUDA build wins) and bakes weights from `get_backend(asd).weights`. Guarded so the
  container re-import (no installed metadata) doesn't crash.
- [x] Parameterized by backend via `_ASD_REPOS` (lr-asd wired; talknet slots in the same way).

### Phase D — UX, docs, tests — DONE
- [x] `README.md`: "deploy on a gpu (modal, optional)" section (install extra, `reframe
  deploy-modal`, `modal=True` flag, HTTP option, library-in-your-own-Modal-app note).
- [x] `cli.py`: `reframe deploy-modal` subcommand wrapping `modal deploy -m reframe.deploy.modal_app`.
- [x] `tests/test_optional_modal.py`: core import doesn't pull `modal` (subprocess check), the
  `modal=True` flag exists, `CropPath` round-trips. **3 pass.**

---

## Open questions

- **Weights: bake into the image vs a Modal Volume.** Baking (gdown at build) is simplest but
  makes a large image; a Volume caches the 90MB S3FD weight + yolo across builds and speeds
  cold builds. Start baked; consider a Volume if image size/build time hurts.
- **Subprocess vs in-process ASD on Modal.** Keep `SubprocessASDBackend` for now; the GPU-port
  Phase 4 (in-process + single decode) changes this and is tracked separately.
- ~~**Also expose a non-HTTP entry?**~~ **DONE** — `analyze_remote` (`@app.function`) + the
  `analyze_video(..., modal=True)` / `reframe_video(..., modal=True)` flags call it via
  `modal.Function.from_name("reframe", "analyze_remote").remote(...)`. Local file is sent as
  bytes; ASD backend reconstructed on the GPU from `asd_backend.name`. (Ergonomics note: using
  `modal=True` with lr-asd still wants an `asd_backend` object just for its `.name` — a future
  `asd="lr-asd"` string param would be cleaner.)
- **Module name.** `reframe/deploy/modal_app.py` (chosen) — never `reframe/modal/` (shadows the
  `modal` package).

## Relationship to the GPU optimization

This plan covers **only** the optional-Modal-support structure. The GPU throughput rewrites
(batch S3FD/YOLO, decode-once) live in the detector/asd code and are tracked in
`comet-editor/docs/REFRAME_GPU_PORT.md` (Phases 2-4). The Modal app just serves whatever the
package computes — the two are orthogonal; this restructure exists so the optimized code can be
deployed and benchmarked on a GPU from local source.
