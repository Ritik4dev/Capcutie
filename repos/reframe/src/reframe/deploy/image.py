"""Build the Modal image for the reframe analyze pipeline (optional; needs `[modal]`).

Everything is DERIVED from the installed package, so the deployed GPU matches local:
- **deps** come from reframe's own `[ml]` + `[asd]` extras (no hardcoded list);
- **weights** come from the ASD backend's `weights` config (single source of truth);
- the reframe **code** is the LOCAL installed source (`add_local_python_source`), so a
  released install runs that release and an *edited* checkout runs your edits — the GPU
  always runs exactly the reframe you have, no version pin, no release/tag dance.

`import modal` happens here (under the `[modal]` extra); core never imports this.
"""

import modal

LRASD_REPO = "/opt/LR-ASD"

# ASD backend name -> (git clone URL, repo path in the image). Weights are NOT here —
# they're read from the backend's own config (get_backend(name).weights), the one
# source of truth, so this never drifts from what the runner expects.
_ASD_REPOS = {
    "lr-asd": ("https://github.com/Junhua-Liao/LR-ASD.git", LRASD_REPO),
}


def _extra_deps(extras: tuple[str, ...] = ("ml", "asd")) -> list[str]:
    """Dependency specs declared by reframe's given extras (matches the installed
    version's metadata), minus torch — torch is installed explicitly so Modal provides
    the CUDA build. Requires the installed metadata to be current (a fresh
    `pip install reframe[...]`; for an editable checkout, reinstall after editing extras)."""
    import importlib.metadata as md

    try:
        reqs = md.requires("reframe") or []
    except md.PackageNotFoundError:
        # build_image() also runs when the deployed CONTAINER re-imports this module to
        # load the functions. There reframe is a source mount (no installed metadata) and
        # the image is already built, so the dep list is irrelevant — return empty. Only
        # the deploy-time call (metadata present) actually populates the image deps.
        return []

    out: list[str] = []
    for req in reqs:
        spec, _, marker = req.partition(";")
        if not any(f'extra == "{e}"' in marker or f"extra == '{e}'" in marker for e in extras):
            continue
        dep = spec.strip()
        if not dep or dep.lower().startswith("torch"):
            continue
        # headless container: use the GUI-less opencv build (the `ml` extra ships the
        # desktop `opencv-python`, which needs X libs that aren't in a Modal image).
        if dep.startswith("opencv-python") and "headless" not in dep:
            dep = dep.replace("opencv-python", "opencv-python-headless", 1)
        out.append(dep)
    return out


def build_image(asd: str = "lr-asd") -> modal.Image:
    """Modal image: CUDA torch + reframe's `[ml]`/`[asd]` deps + the ASD repo & weights
    baked, with the LOCAL reframe source mounted on top (so the GPU runs your code)."""
    from ..asd.backends import get_backend

    if asd not in _ASD_REPOS:
        raise ValueError(f"no Modal image recipe for asd backend '{asd}' (have {sorted(_ASD_REPOS)})")
    clone_url, repo = _ASD_REPOS[asd]
    weights = get_backend(asd).weights  # [{path, gdrive, label, arg}, ...] — source of truth
    gdowns = [f"gdown {w['gdrive']} -O {repo}/{w['path']}" for w in weights]

    return (
        modal.Image.debian_slim(python_version="3.12")
        .apt_install("git", "ffmpeg", "libgl1", "libglib2.0-0")
        .pip_install("torch", "gdown", "fastapi[standard]", *_extra_deps())
        .run_commands(
            f"git clone --depth 1 {clone_url} {repo}",
            # np.int was removed in numpy>=1.24; the vendored S3FD still uses it.
            f"sed -i 's/\\.astype(np\\.int)/.astype(int)/' {repo}/model/faceDetector/s3fd/box_utils.py",
            *gdowns,
            "python -c \"from ultralytics import YOLO; YOLO('yolo11n.pt')\"",
        )
        .env({"LRASD_REPO": repo, "PYTHONWARNINGS": "ignore::UserWarning"})
        # Force the LOCAL reframe (released OR edited) onto the GPU — last layer so code
        # edits don't bust the cached deps layer.
        .add_local_python_source("reframe")
    )
