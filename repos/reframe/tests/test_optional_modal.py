"""The Modal deploy path is OPTIONAL and must not leak into the core library.

- importing core (`reframe`, `analyze_video`) must NOT import `modal`;
- the `modal=True` flag exists on the public functions;
- `CropPath` round-trips via to_dict/from_dict (used to ship results back from the GPU).
"""

import subprocess
import sys

from reframe import analyze_video, reframe_video
from reframe.types import CropPath


def test_core_import_does_not_pull_modal():
    """In a fresh process, importing reframe core must leave `modal` unimported —
    proves the optional boundary holds even when modal is installed."""
    code = (
        "import reframe; from reframe import analyze_video, reframe_video; "
        "import sys; assert 'modal' not in sys.modules, 'core import pulled modal'"
    )
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_modal_flag_present():
    assert "modal" in analyze_video.__code__.co_varnames
    assert "modal" in reframe_video.__code__.co_varnames


def test_croppath_round_trip():
    d = {
        "version": 1, "source": "s", "fps": 25.0, "width": 1920, "height": 1080,
        "target_aspect": [9, 16], "preset": "talking_head",
        "keyframes": [{"t": 0.0, "cx": 1.0, "cy": 2.0, "zoom": 1.5}],
    }
    cp = CropPath.from_dict(d)
    assert cp.width == 1920 and cp.target_aspect == (9, 16)
    assert cp.to_dict()["keyframes"][0]["zoom"] == 1.5
