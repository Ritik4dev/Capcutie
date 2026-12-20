"""Backend operations for editing CapCut Desktop drafts directly from the Studio Dock."""

from __future__ import annotations

import ctypes
import ctypes.wintypes
import json
import math
import os
import re
import shutil
import subprocess
import time
import uuid
import zipfile
from copy import deepcopy
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import pycapcut as cc
from pycapcut import (
    ClipSettings,
    EffectSegment,
    FontType,
    KeyframeProperty,
    TextBackground,
    TextBorder,
    TextIntro,
    TextLoopAnim,
    TextOutro,
    TextSegment,
    TextShadow,
    TextStyle,
    TransitionType,
    VideoCharacterEffectType,
    VideoSceneEffectType,
    trange,
)
from pycapcut.keyframe import KeyframeList
from pycapcut.segment import AudioFade
from pycapcut.video_segment import Transition

from naifu_zoom_port import (
    CURVE_PROFILES,
    ZoomKeyframe,
    ZoomMoment,
    build_capcut_curved_kf_list,
    build_capcut_zoom_keyframes,
    compute_rms_from_pcm,
    detect_caption_zoom_moments,
    detect_zoom_moments,
)
from body_tracker import (
    build_body_tracked_caption_kfs,
    render_subject_cutout_overlay,
    track_subject_anchors,
)
from sfx_planner import DEFAULT_SFX_MAP, SFXKitIndex, TONE_PROFILES, db_to_linear, plan_sfx_cues
from effect_motion import fan_build_curve, temporal_progress
from effect_native_routes import resolve_native_approximate_fx_route

ROOT = Path(__file__).resolve().parent
VENV_PY = ROOT / ".venv" / "Scripts" / "python.exe"
VENV_AUTO_EDITOR = ROOT / ".venv" / "Scripts" / "auto-editor.exe"
VENV_REFRAME = ROOT / ".venv-reframe" / "Scripts" / "reframe.exe"
FX_SCRIPT = ROOT / "repos" / "claude-video-effects" / "scripts" / "fx.py"
SFX_KIT_DIR = ROOT / "repos" / "sfx-kit"

CAPCUT_DRAFTS_DIR = (
    Path(os.environ.get("LOCALAPPDATA", ""))
    / "CapCut"
    / "User Data"
    / "Projects"
    / "com.lveditor.draft"
)
COFFEE_LOCAL_DRAFTS_DIR = ROOT / "projects"
CAPCUT_EXE = Path(os.environ.get("LOCALAPPDATA", "")) / "CapCut" / "Apps" / "CapCut.exe"


# ---------------------------------------------------------------------------
# Windows CapCut window & process helpers
# ---------------------------------------------------------------------------

def is_capcut_running() -> bool:
    """Return True if CapCut.exe is currently running."""
    proc = subprocess.run(
        ["tasklist", "/FI", "IMAGENAME eq CapCut.exe", "/NH"],
        capture_output=True,
        text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=False,
    )
    return "capcut.exe" in (proc.stdout or "").lower()


def get_capcut_window_rect() -> tuple[int, int, int, int] | None:
    """Return (left, top, right, bottom) of the visible non-minimized CapCut window, or None."""
    user32 = ctypes.windll.user32
    found: list[tuple[int, int, int, int]] = []

    EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.wintypes.HWND, ctypes.wintypes.LPARAM)

    def _cb(hwnd: int, _lparam: int) -> bool:
        if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        title = buf.value
        if "CapCut" in title and "Studio Dock" not in title:
            rect = ctypes.wintypes.RECT()
            if user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                w = rect.right - rect.left
                h = rect.bottom - rect.top
                if w > 300 and h > 200 and rect.left > -30000 and rect.top > -30000:
                    found.append((rect.left, rect.top, rect.right, rect.bottom))
                    return False
        return True

    user32.EnumWindows(EnumWindowsProc(_cb), 0)
    return found[0] if found else None


def launch_capcut() -> bool:
    """Launch CapCut Desktop if installed."""
    if not CAPCUT_EXE.exists():
        return False
    subprocess.Popen([str(CAPCUT_EXE)], start_new_session=True)
    return True


def restart_capcut() -> bool:
    """Hard-restart CapCut Desktop (fallback only)."""
    if is_capcut_running():
        subprocess.run(["taskkill", "/IM", "CapCut.exe"], capture_output=True, check=False)
        for _ in range(25):
            if not is_capcut_running():
                break
            time.sleep(0.2)
    return launch_capcut()


def _find_capcut_uia_window():
    """Return (WindowControl, status) preferring 'home'/'edit' over transient popups."""
    import uiautomation as auto

    fallback_other = None
    for win in auto.GetRootControl().GetChildren():
        try:
            name = (win.Name or "").strip()
            cls = (win.ClassName or "").lower()
        except Exception:
            continue
        if "capcut" not in name.lower() or "studio dock" in name.lower():
            continue
        if "homepage" in cls:
            return win, "home"
        if "mainwindow" in cls:
            return win, "edit"
        if fallback_other is None:
            fallback_other = win
    return (fallback_other, "other") if fallback_other is not None else (None, "none")


def _wait_for_unlock(draft_dir: Path | None, deadline: float) -> bool:
    if draft_dir is None:
        return True
    while time.time() < deadline:
        if not (draft_dir / ".locked").exists():
            return True
        time.sleep(0.2)
    return not (draft_dir / ".locked").exists()


def _focus_win_hwnd(win) -> None:
    try:
        hwnd = int(win.NativeWindowHandle or 0)
        if hwnd:
            user32 = ctypes.windll.user32
            if user32.IsIconic(hwnd):
                user32.ShowWindow(hwnd, 9)  # SW_RESTORE
            user32.AllowSetForegroundWindow(-1)
            user32.SetForegroundWindow(hwnd)
    except Exception:
        pass
    try:
        win.SetFocus()
    except Exception:
        pass


def _click_capcut_menu_back_to_home(win) -> bool:
    """Click CapCut 9.9's top-left 'Menu' -> 'Back to home' item as UIA fallback."""
    try:
        menu_btn = win.TextControl(searchDepth=8, Name="Menu")
        if not menu_btn.Exists(0.3):
            menu_btn = win.ButtonControl(searchDepth=8, Name="Menu")
        if menu_btn.Exists(0.3):
            parent = menu_btn.GetParentControl() or menu_btn
            parent.Click(simulateMove=False)
            time.sleep(0.35)
            for label in ("Back to home page", "Back to homepage", "Back to Home", "Home"):
                item = win.TextControl(searchDepth=10, Name=label)
                if item.Exists(0.25):
                    (item.GetParentControl() or item).Click(simulateMove=False)
                    return True
    except Exception:
        pass
    try:
        btn = win.GroupControl(searchDepth=3, ClassName="TitleBarButton", foundIndex=3)
        if btn.Exists(0.25):
            btn.Click(simulateMove=False)
            return True
    except Exception:
        pass
    return False


def switch_capcut_to_home(draft_dir: Path | None = None, timeout_sec: float = 8.0) -> bool:
    """Close the open CapCut 9.9 timeline editor back to Home without exiting CapCut.exe."""
    import uiautomation as auto

    deadline = time.time() + timeout_sec
    with auto.UIAutomationInitializerInThread():
        win, status = _find_capcut_uia_window()
        if not win:
            return draft_dir is not None and not is_draft_locked(draft_dir)
        if status == "home":
            return _wait_for_unlock(draft_dir, deadline)

        # Primary: CapCut 9.9's universal returnDraftPage hotkey (Ctrl+Alt+Q)
        sent_hotkey = False
        try:
            _focus_win_hwnd(win)
            time.sleep(0.15)
            win.SendKeys("{Ctrl}{Alt}q", waitTime=0.15)
            sent_hotkey = True
        except Exception:
            pass

        # Wait until BOTH .locked disappears AND Home window is active so cards finish rendering
        hotkey_deadline = min(deadline, time.time() + (2.8 if sent_hotkey else 0.2))
        while time.time() < hotkey_deadline:
            _, st = _find_capcut_uia_window()
            locked = draft_dir is not None and (draft_dir / ".locked").exists()
            if not locked and st == "home":
                time.sleep(0.55)
                return True
            time.sleep(0.2)

        _focus_win_hwnd(win)
        _click_capcut_menu_back_to_home(win)

        while time.time() < deadline:
            _, st = _find_capcut_uia_window()
            locked = draft_dir is not None and (draft_dir / ".locked").exists()
            if not locked and st == "home":
                time.sleep(0.55)
                return True
            if not locked and draft_dir is not None and time.time() > deadline - 0.8:
                time.sleep(0.45)
                return True
            time.sleep(0.25)
    return False


def open_draft_in_capcut(draft_name: str, timeout_sec: float = 12.0, draft_dir: Path | None = None) -> bool:
    """Click/double-click a draft card on CapCut's Home screen and verify it actually re-enters the timeline."""
    import uiautomation as auto

    target_dir = draft_dir if draft_dir is not None else (CAPCUT_DRAFTS_DIR / draft_name)

    def _entered_editor() -> bool:
        if target_dir.exists() and (target_dir / ".locked").exists():
            return True
        _, st_now = _find_capcut_uia_window()
        return st_now == "edit"

    with auto.UIAutomationInitializerInThread():
        deadline = time.time() + timeout_sec
        attempt = 0
        while time.time() < deadline:
            if attempt > 0 and _entered_editor():
                return True
            win, status = _find_capcut_uia_window()
            if win and status in ("home", "other"):
                def _match_desc(ctrl, _depth):
                    try:
                        desc = str(ctrl.GetPropertyValue(30159) or "")
                        return desc == f"HomePageDraftTitle:{draft_name}"
                    except Exception:
                        return False

                title_ctrl = win.TextControl(searchDepth=10, Compare=_match_desc)
                if not title_ctrl.Exists(0.45):
                    title_ctrl = win.TextControl(searchDepth=12, Name=draft_name)

                if title_ctrl.Exists(0.45):
                    _focus_win_hwnd(win)
                    time.sleep(0.12)
                    parent = title_ctrl.GetParentControl() or title_ctrl
                    # Click thumbnail cover above the title text on Home cards (avoid triggering inline rename on label)
                    try:
                        rect = title_ctrl.BoundingRectangle
                        cx = int((rect.left + rect.right) / 2)
                        cy = max(110, int(rect.top) - 52)
                        if attempt % 2 == 0:
                            auto.Click(cx, cy)
                        else:
                            auto.DoubleClick(cx, cy)
                    except Exception:
                        try:
                            if attempt % 2 == 0:
                                parent.Click(simulateMove=False)
                            else:
                                parent.DoubleClick(simulateMove=False)
                        except Exception:
                            pass

                    # Verify project actually unlocked & opened into timeline
                    verify_end = min(deadline, time.time() + 1.8)
                    while time.time() < verify_end:
                        if _entered_editor():
                            return True
                        time.sleep(0.25)

                    # Final fallback on stubborn card focus: click parent & press Enter
                    if attempt >= 1:
                        try:
                            parent.Click(simulateMove=False)
                            time.sleep(0.1)
                            win.SendKeys("{Enter}", waitTime=0.1)
                        except Exception:
                            pass
                attempt += 1
            elif status == "edit":
                return True
            time.sleep(0.3)
    return _entered_editor()


def quick_reload_draft(draft_dir: Path) -> bool:
    """Reload a draft inside the running CapCut window in ~2s (zero CapCut.exe restart)."""
    if not is_capcut_running():
        return launch_capcut()
    if is_draft_locked(draft_dir):
        if not switch_capcut_to_home(draft_dir):
            return False
    return open_draft_in_capcut(draft_dir.name, draft_dir=draft_dir)


def run_with_safe_capcut_reload(
    draft_dir: Path,
    edit_fn,
    *,
    auto_reload: bool = True,
    progress_cb: Any = None,
):
    """Run an edit safely: never overwrite a live editor timeline; bounce to Home, edit, and reopen."""
    total_started = time.perf_counter()
    cap_running = is_capcut_running()
    was_locked = (draft_dir / ".locked").exists() and cap_running
    ui_status = "none"
    if cap_running:
        try:
            import uiautomation as auto
            with auto.UIAutomationInitializerInThread():
                _, ui_status = _find_capcut_uia_window()
        except Exception:
            ui_status = "none"

    should_bounce = was_locked or (cap_running and ui_status == "edit" and auto_reload)
    if should_bounce:
        reload_started = time.perf_counter()
        if progress_cb:
            progress_cb("Timing: returning CapCut to Home before the safe draft edit...")
        ok = switch_capcut_to_home(draft_dir)
        if progress_cb:
            progress_cb(f"Timing: CapCut Home switch {time.perf_counter() - reload_started:.2f}s")
        if was_locked and (not ok or is_draft_locked(draft_dir)):
            raise RuntimeError(
                f"Draft '{draft_dir.name}' is currently open/locked in CapCut and could not return to Home. "
                "Switch CapCut to Home manually and try again."
            )

    result = edit_fn()

    if auto_reload and cap_running:
        on_home = False
        try:
            import uiautomation as auto
            with auto.UIAutomationInitializerInThread():
                _, st = _find_capcut_uia_window()
                on_home = (st == "home")
        except Exception:
            on_home = False
        if was_locked or should_bounce or on_home:
            reopen_started = time.perf_counter()
            if progress_cb:
                progress_cb("Timing: reopening the updated CapCut draft...")
            open_draft_in_capcut(draft_dir.name, draft_dir=draft_dir)
            if progress_cb:
                progress_cb(f"Timing: CapCut reopen {time.perf_counter() - reopen_started:.2f}s")
    if progress_cb:
        progress_cb(f"Timing: safe edit + reload total {time.perf_counter() - total_started:.2f}s")
    return result


# ---------------------------------------------------------------------------
# Draft discovery, backup/restore, and JSON I/O
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class DraftInfo:
    name: str
    path: Path
    modified_ts: float
    locked: bool
    duration_sec: float


def _get_main_timeline_dir(draft_dir: Path) -> Path | None:
    """Return CapCut 9.9's active Timelines/<main_timeline_id> folder if present."""
    proj_file = draft_dir / "Timelines" / "project.json"
    if not proj_file.exists():
        return None
    try:
        proj = json.loads(proj_file.read_text(encoding="utf-8"))
        tl_id = str(proj.get("main_timeline_id", "")).strip()
        if tl_id:
            tl_dir = draft_dir / "Timelines" / tl_id
            if (tl_dir / "draft_content.json").exists():
                return tl_dir
        for tl in proj.get("timelines") or []:
            if isinstance(tl, dict) and not tl.get("is_marked_delete", False):
                tid = str(tl.get("id", "")).strip()
                if tid and (draft_dir / "Timelines" / tid / "draft_content.json").exists():
                    return draft_dir / "Timelines" / tid
    except Exception:
        pass
    return None


def _get_primary_timeline_json(draft_dir: Path) -> Path:
    """Return authoritative timeline draft_content.json (CapCut 9.9 Timelines/<id> first)."""
    tl_dir = _get_main_timeline_dir(draft_dir)
    if tl_dir is not None and (tl_dir / "draft_content.json").exists():
        return tl_dir / "draft_content.json"
    return draft_dir / "draft_content.json"


def list_capcut_drafts(drafts_root: Path = CAPCUT_DRAFTS_DIR) -> list[DraftInfo]:
    """List valid CapCut & standalone Coffee drafts sorted most recently modified first."""
    roots: list[Path] = [drafts_root]
    if Path(drafts_root) == CAPCUT_DRAFTS_DIR and COFFEE_LOCAL_DRAFTS_DIR != drafts_root:
        roots.append(COFFEE_LOCAL_DRAFTS_DIR)
    seen: set[Path] = set()
    out: list[DraftInfo] = []
    for root_dir in roots:
        if not root_dir.exists():
            continue
        for sub in root_dir.iterdir():
            if not sub.is_dir():
                continue
            rsub = sub.resolve()
            if rsub in seen:
                continue
            seen.add(rsub)
            dc_file = _get_primary_timeline_json(sub)
            if not dc_file.exists():
                continue
            dur_sec = 0.0
            try:
                data = json.loads(dc_file.read_text(encoding="utf-8"))
                dur_sec = float(data.get("duration", 0)) / 1_000_000.0
            except Exception:
                pass
            out.append(
                DraftInfo(
                    name=sub.name,
                    path=sub,
                    modified_ts=dc_file.stat().st_mtime,
                    locked=(sub / ".locked").exists(),
                    duration_sec=dur_sec,
                )
            )
    out.sort(key=lambda d: d.modified_ts, reverse=True)
    return out


def is_draft_locked(draft_dir: Path) -> bool:
    return (draft_dir / ".locked").exists() and is_capcut_running()


def _backup_dir(draft_dir: Path) -> Path:
    bdir = draft_dir / "_studio_backups"
    bdir.mkdir(parents=True, exist_ok=True)
    return bdir


def _history_dirs(draft_dir: Path) -> tuple[Path, Path]:
    bdir = _backup_dir(draft_dir)
    udir = bdir / "undo"
    rdir = bdir / "redo"
    udir.mkdir(parents=True, exist_ok=True)
    rdir.mkdir(parents=True, exist_ok=True)
    return udir, rdir


_MAX_SNAPSHOTS = 25
_SNAP_SEQ = 0


def _atomic_write_text(path: Path, text: str) -> None:
    tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex[:8]}.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _next_snap_name(label: str) -> str:
    global _SNAP_SEQ
    _SNAP_SEQ = (_SNAP_SEQ + 1) % 10_000
    clean = "".join(ch for ch in label if ch.isalnum() or ch in ("_", "-")) or "snap"
    return f"{time.time_ns()}_{_SNAP_SEQ:04d}_{clean}"


def _snap_sort_key(p: Path) -> tuple[int, int, str]:
    parts = p.name.split("_", 2)
    try:
        ns = int(parts[0])
        seq = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
        return (ns, seq, p.name)
    except ValueError:
        return (0, 0, p.name)


def _sorted_snaps(folder: Path) -> list[Path]:
    snaps = [p for p in folder.iterdir() if p.is_dir() and (p / "draft_content.json").exists()]
    snaps.sort(key=_snap_sort_key, reverse=True)
    return snaps


def _prune_old_snaps(folder: Path, keep: int = _MAX_SNAPSHOTS) -> None:
    for old in _sorted_snaps(folder)[keep:]:
        shutil.rmtree(old, ignore_errors=True)


def _copy_state_files(src_dir: Path, dst_dir: Path) -> None:
    dst_dir.mkdir(parents=True, exist_ok=True)
    tl_json = _get_primary_timeline_json(src_dir)
    if tl_json.exists():
        shutil.copy2(tl_json, dst_dir / "draft_content.json")
    for rel in (
        "draft_meta_info.json",
        "_studio_backups/auto_editor_gaps.json",
        "_studio_backups/reframe_state.json",
        "_studio_backups/compounds.json",
    ):
        src = src_dir / rel
        if src.exists():
            dst = dst_dir / Path(rel).name
            shutil.copy2(src, dst)


def _restore_state_files(snap_dir: Path, draft_dir: Path) -> None:
    dc_src = snap_dir / "draft_content.json"
    if dc_src.exists():
        data = json.loads(dc_src.read_text(encoding="utf-8"))
        _save_draft_json(draft_dir, data)
    meta_src = snap_dir / "draft_meta_info.json"
    if meta_src.exists():
        _atomic_write_text(draft_dir / "draft_meta_info.json", meta_src.read_text(encoding="utf-8"))
    for optional_name in ("auto_editor_gaps.json", "reframe_state.json", "compounds.json"):
        opt_src = snap_dir / optional_name
        opt_dst = _backup_dir(draft_dir) / optional_name
        if opt_src.exists():
            shutil.copy2(opt_src, opt_dst)
        elif opt_dst.exists():
            opt_dst.unlink()
    _sync_metadata(draft_dir)


def load_compound_fx_groups(draft_dir: Path) -> list[dict[str, Any]]:
    """Load persisted Compound FX group descriptors for collapsing FX layers on Main Timeline."""
    p = _backup_dir(draft_dir) / "compounds.json"
    if not p.exists():
        return []
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
        return [dict(g) for g in raw if isinstance(g, dict)] if isinstance(raw, list) else []
    except Exception:
        return []


def save_compound_fx_groups(draft_dir: Path, groups: list[dict[str, Any]]) -> Path:
    """Persist Compound FX group descriptors atomically inside _studio_backups/compounds.json."""
    p = _backup_dir(draft_dir) / "compounds.json"
    _atomic_write_text(p, json.dumps(list(groups), indent=2, ensure_ascii=False))
    return p


def history_counts(draft_dir: Path) -> tuple[int, int]:
    udir, rdir = _history_dirs(draft_dir)
    return len(_sorted_snaps(udir)), len(_sorted_snaps(rdir))


def save_snapshot(draft_dir: Path, label: str, summary: str = "") -> Path:
    """Push current draft state onto the Undo stack, clear Redo history, and record a ledger entry."""
    udir, rdir = _history_dirs(draft_dir)
    for old_redo in _sorted_snaps(rdir):
        shutil.rmtree(old_redo, ignore_errors=True)

    snap_dir = udir / _next_snap_name(label)
    _copy_state_files(draft_dir, snap_dir)
    try:
        ledger = {
            "label": str(label),
            "summary": str(summary or label.replace("_", " ")),
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        (snap_dir / "ledger.json").write_text(json.dumps(ledger, indent=2), encoding="utf-8")
    except Exception:
        pass
    _prune_old_snaps(udir)
    return snap_dir


def get_snapshot_ledger(draft_dir: Path) -> list[dict[str, str]]:
    """Return human-readable undo ledger descriptions (most recent first)."""
    out: list[dict[str, str]] = []
    for snap_dir in list_snapshots(draft_dir):
        lp = snap_dir / "ledger.json"
        if lp.exists():
            try:
                out.append(dict(json.loads(lp.read_text(encoding="utf-8"))))
                continue
            except Exception:
                pass
        out.append({"label": snap_dir.name, "summary": snap_dir.name, "timestamp": ""})
    return out


def audit_draft_dependencies(draft_dir: Path) -> dict[str, Any]:
    """Audit all file paths referenced by videos, audios, and fonts inside draft_content.json."""
    draft_p = Path(draft_dir).resolve()
    data = _load_draft_json(draft_p)
    mats = data.get("materials") or {}
    missing: list[dict[str, str]] = []
    external: list[dict[str, str]] = []
    local_cnt = 0

    def _check_path(kind: str, raw_path: Any, mat_id: str) -> None:
        nonlocal local_cnt
        s = str(raw_path or "").strip()
        if not s or s.startswith("##_draftpath_placeholder_"):
            return
        p = Path(s)
        if not p.exists():
            missing.append({"kind": kind, "id": mat_id, "path": s})
            return
        try:
            p.resolve().relative_to(draft_p)
            local_cnt += 1
        except ValueError:
            external.append({"kind": kind, "id": mat_id, "path": str(p.resolve())})

    for v in mats.get("videos") or []:
        if isinstance(v, dict):
            _check_path("video", v.get("path"), str(v.get("id") or ""))
    for a in mats.get("audios") or []:
        if isinstance(a, dict):
            _check_path("audio", a.get("path"), str(a.get("id") or ""))
    for t in mats.get("texts") or []:
        if isinstance(t, dict):
            _check_path("font", t.get("font_path"), str(t.get("id") or ""))

    return {
        "ok": len(missing) == 0,
        "missing": missing,
        "external": external,
        "local_count": local_cnt,
    }


def collect_draft_dependencies(draft_dir: Path, *, include_fonts: bool = False) -> dict[str, Any]:
    """Copy external video/audio dependencies inside draft Resources/collected and rewrite JSON atomically."""
    draft_p = Path(draft_dir).resolve()
    audit = audit_draft_dependencies(draft_p)
    targets = [item for item in audit["external"] if include_fonts or item["kind"] != "font"]
    if not targets:
        return {"copied": 0, "skipped_missing": len(audit["missing"]), "collected_dir": ""}

    save_snapshot(draft_p, "before_collect_deps", f"Collect {len(targets)} external asset(s) into draft")
    data = _load_draft_json(draft_p)
    col_dir = draft_p / "Resources" / "collected"
    col_dir.mkdir(parents=True, exist_ok=True)
    remap: dict[str, str] = {}
    copied = 0

    for item in targets:
        src = Path(item["path"])
        if not src.exists():
            continue
        dst = col_dir / f"{src.stem}_{item['id'][:6]}{src.suffix}"
        if not dst.exists():
            shutil.copy2(src, dst)
            copied += 1
        remap[str(src)] = str(dst.resolve())

    mats = data.get("materials") or {}
    for bucket in ("videos", "audios"):
        for m in mats.get(bucket) or []:
            if isinstance(m, dict) and m.get("path"):
                res_p = str(Path(str(m["path"])).resolve()) if Path(str(m["path"])).exists() else ""
                if res_p in remap:
                    m["path"] = remap[res_p]
    if include_fonts:
        for t in mats.get("texts") or []:
            if isinstance(t, dict) and t.get("font_path"):
                res_p = str(Path(str(t["font_path"])).resolve()) if Path(str(t["font_path"])).exists() else ""
                if res_p in remap:
                    t["font_path"] = remap[res_p]

    _save_draft_json(draft_p, data)
    return {
        "copied": copied,
        "skipped_missing": len(audit["missing"]),
        "collected_dir": str(col_dir),
    }


def list_snapshots(draft_dir: Path) -> list[Path]:
    udir, _ = _history_dirs(draft_dir)
    return _sorted_snaps(udir)


def restore_snapshot(draft_dir: Path, snap_dir: Path) -> None:
    """Restore draft files from a specific snapshot directory."""
    _restore_state_files(snap_dir, draft_dir)


def undo_last_edit(draft_dir: Path) -> tuple[str | None, int, int]:
    """Step back one edit, pushing current state onto Redo."""
    udir, rdir = _history_dirs(draft_dir)
    undos = _sorted_snaps(udir)
    if not undos:
        return None, 0, len(_sorted_snaps(rdir))

    latest = undos[0]
    parts = latest.name.split("_", 2)
    label = parts[2] if len(parts) == 3 else (parts[-1] if parts else "edit")
    redo_dir = rdir / _next_snap_name(label)
    _copy_state_files(draft_dir, redo_dir)
    try:
        _restore_state_files(latest, draft_dir)
    except Exception:
        shutil.rmtree(redo_dir, ignore_errors=True)
        raise
    shutil.rmtree(latest, ignore_errors=True)
    _prune_old_snaps(rdir)
    u_cnt, r_cnt = history_counts(draft_dir)
    return latest.name, u_cnt, r_cnt


def redo_last_edit(draft_dir: Path) -> tuple[str | None, int, int]:
    """Re-apply the most recently undone edit."""
    udir, rdir = _history_dirs(draft_dir)
    redos = _sorted_snaps(rdir)
    if not redos:
        return None, len(_sorted_snaps(udir)), 0

    latest = redos[0]
    parts = latest.name.split("_", 2)
    label = parts[2] if len(parts) == 3 else (parts[-1] if parts else "edit")
    undo_dir = udir / _next_snap_name(label)
    _copy_state_files(draft_dir, undo_dir)
    try:
        _restore_state_files(latest, draft_dir)
    except Exception:
        shutil.rmtree(undo_dir, ignore_errors=True)
        raise
    shutil.rmtree(latest, ignore_errors=True)
    _prune_old_snaps(udir)
    u_cnt, r_cnt = history_counts(draft_dir)
    return latest.name, u_cnt, r_cnt


def _gc_unreferenced_materials(data: dict[str, Any]) -> None:
    """Remove unreferenced text/animation/fade/transition/SFX materials left behind by edits."""
    used_ids: set[str] = set()
    for trk in data.get("tracks", []):
        for seg in trk.get("segments", []):
            mid = seg.get("material_id")
            if mid:
                used_ids.add(mid)
            for ref in seg.get("extra_material_refs", []):
                if ref:
                    used_ids.add(ref)

    mats = data.get("materials") or {}
    for bucket in ("texts", "material_animations", "audio_fades", "transitions", "speeds", "effects", "video_effects"):
        items = mats.get(bucket)
        if isinstance(items, list):
            mats[bucket] = [m for m in items if not isinstance(m, dict) or not m.get("id") or m["id"] in used_ids]

    audios = mats.get("audios")
    if isinstance(audios, list):
        sfx_marker = str(SFX_KIT_DIR.name).lower()
        mats["audios"] = [
            m
            for m in audios
            if not isinstance(m, dict)
            or not m.get("id")
            or m["id"] in used_ids
            or sfx_marker not in str(m.get("path", "")).lower()
        ]


def _load_draft_json(draft_dir: Path) -> dict[str, Any]:
    return json.loads(_get_primary_timeline_json(draft_dir).read_text(encoding="utf-8"))


def _normalize_render_indices(data: dict[str, Any]) -> None:
    """Ensure CapCut 9.9 render_index & track_render_index match track types & stacking order."""
    text_base = 14000
    for t_idx, trk in enumerate(data.get("tracks", [])):
        ttype = trk.get("type", "")
        for seg in trk.get("segments", []):
            seg["track_render_index"] = t_idx
            if ttype == "text":
                cur_ri = int(seg.get("render_index", 0) or 0)
                if cur_ri < 14000:
                    seg["render_index"] = text_base + t_idx
            elif "render_index" not in seg:
                seg["render_index"] = 0


def _save_draft_json(draft_dir: Path, data: dict[str, Any]) -> None:
    _normalize_render_indices(data)
    max_end = 0
    for trk in data.get("tracks", []):
        for seg in trk.get("segments", []):
            tr = seg.get("target_timerange") or {}
            max_end = max(max_end, int(tr.get("start", 0)) + int(tr.get("duration", 0)))
    data["duration"] = max_end
    payload = json.dumps(data, ensure_ascii=False, indent=2)

    # Write BOTH root draft_content.json AND CapCut 9.9's active Timelines/<id>/draft_content.json
    # (plus .bak and template-2.tmp mirrors so CapCut never reloads stale state).
    dirs_to_sync: list[Path] = [draft_dir]
    tl_dir = _get_main_timeline_dir(draft_dir)
    if tl_dir is not None and tl_dir != draft_dir:
        dirs_to_sync.append(tl_dir)

    for d in dirs_to_sync:
        _atomic_write_text(d / "draft_content.json", payload)
        for mirror_name in ("draft_content.json.bak", "template-2.tmp"):
            mp = d / mirror_name
            if mp.exists():
                _atomic_write_text(mp, payload)

    proj_file = draft_dir / "Timelines" / "project.json"
    if proj_file.exists():
        try:
            proj = json.loads(proj_file.read_text(encoding="utf-8"))
            now_us = int(time.time() * 1_000_000)
            proj["update_time"] = now_us
            main_id = str(proj.get("main_timeline_id", ""))
            for tl in proj.get("timelines") or []:
                if isinstance(tl, dict) and tl.get("id") == main_id:
                    tl["update_time"] = now_us
            _atomic_write_text(proj_file, json.dumps(proj, ensure_ascii=False))
        except Exception:
            pass

    ds_file = draft_dir / "draft_settings"
    if ds_file.exists():
        try:
            txt = ds_file.read_text(encoding="utf-8")
            new_txt = re.sub(
                r"(draft_last_edit_time=)\d+",
                rf"\g<1>{int(time.time())}",
                txt,
            )
            _atomic_write_text(ds_file, new_txt)
        except Exception:
            pass

    _sync_metadata(draft_dir, max_end)


def _sync_metadata(draft_dir: Path, duration_us: int | None = None) -> None:
    """Update draft_meta_info.json and root_meta_info.json so CapCut shows latest duration."""
    drafts_root = draft_dir.parent
    draft_name = draft_dir.name
    if duration_us is None:
        data = _load_draft_json(draft_dir)
        duration_us = int(data.get("duration", 0))

    now_us = int(time.time() * 1_000_000)
    fold_str = str(draft_dir).replace("\\", "/")
    root_str = str(drafts_root).replace("\\", "/")
    draft_id = str(uuid.uuid4()).upper()

    meta_path = draft_dir / "draft_meta_info.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        draft_id = meta.get("draft_id") or draft_id
        meta["draft_id"] = draft_id
        meta["draft_name"] = draft_name
        meta["draft_fold_path"] = fold_str
        meta["draft_root_path"] = root_str
        meta["tm_draft_create"] = meta.get("tm_draft_create") or now_us
        meta["tm_draft_modified"] = now_us
        meta["tm_duration"] = duration_us
        _atomic_write_text(meta_path, json.dumps(meta, ensure_ascii=False))

    root_meta_path = drafts_root / "root_meta_info.json"
    if root_meta_path.exists():
        root_meta = json.loads(root_meta_path.read_text(encoding="utf-8"))
        store = root_meta.get("all_draft_store", [])
        existing = next((e for e in store if e.get("draft_name") == draft_name), None)
        if existing:
            existing["draft_id"] = draft_id
            existing["draft_fold_path"] = fold_str
            existing["draft_root_path"] = root_str
            existing["draft_cover"] = f"{fold_str}/draft_cover.jpg"
            existing["draft_json_file"] = f"{fold_str}/draft_content.json"
            existing["tm_draft_modified"] = now_us
            existing["tm_duration"] = duration_us
            try:
                store.remove(existing)
                store.insert(0, existing)
            except ValueError:
                pass
        else:
            store.insert(
                0,
                {
                    "cloud_draft_cover": False,
                    "cloud_draft_sync": False,
                    "draft_cloud_last_action_download": False,
                    "draft_cloud_purchase_info": "",
                    "draft_cloud_template_id": "",
                    "draft_cloud_tutorial_info": "",
                    "draft_cloud_videocut_purchase_info": "",
                    "draft_cover": f"{fold_str}/draft_cover.jpg",
                    "draft_fold_path": fold_str,
                    "draft_id": draft_id,
                    "draft_is_ai_shorts": False,
                    "draft_is_cloud_temp_draft": False,
                    "draft_is_infinite_canvas_draft": False,
                    "draft_is_invisible": False,
                    "draft_is_pippit_draft": False,
                    "draft_is_web_article_video": False,
                    "draft_json_file": f"{fold_str}/draft_content.json",
                    "draft_name": draft_name,
                    "draft_new_version": "",
                    "draft_root_path": root_str,
                    "draft_timeline_materials_size": 0,
                    "draft_type": "",
                    "draft_web_article_video_enter_from": "",
                    "pippit_avatar_url": "",
                    "pippit_extra_info": "",
                    "pippit_id": "",
                    "pippit_user_name": "",
                    "streaming_edit_draft_ready": True,
                    "tm_draft_cloud_completed": "",
                    "tm_draft_cloud_entry_id": -1,
                    "tm_draft_cloud_modified": 0,
                    "tm_draft_cloud_parent_entry_id": -1,
                    "tm_draft_cloud_space_id": -1,
                    "tm_draft_cloud_user_id": -1,
                    "tm_draft_create": now_us,
                    "tm_draft_modified": now_us,
                    "tm_draft_removed": 0,
                    "tm_duration": duration_us,
                },
            )
            root_meta["draft_ids"] = max(int(root_meta.get("draft_ids", 0)), len(store))
        root_meta["all_draft_store"] = store
        _atomic_write_text(root_meta_path, json.dumps(root_meta, ensure_ascii=False))


def create_blank_draft(
    draft_name: str,
    *,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    drafts_root: Path = COFFEE_LOCAL_DRAFTS_DIR,
) -> Path:
    """Create a fresh CapCut 9.9-compatible blank project with an empty V1 track."""
    safe_name = re.sub(r'[<>:"/\\|?*]+', "_", str(draft_name or "Blank_Project")).strip() or "Blank_Project"
    drafts_root = Path(drafts_root)
    drafts_root.mkdir(parents=True, exist_ok=True)
    folder = cc.DraftFolder(str(drafts_root))
    script = folder.create_draft(safe_name, int(width), int(height), int(fps), allow_replace=True)
    script.add_track(cc.TrackType.video, "main_video")
    script.save()
    draft_dir = drafts_root / safe_name

    tl_id = str(uuid.uuid4()).upper()
    tl_dir = draft_dir / "Timelines" / tl_id
    tl_dir.mkdir(parents=True, exist_ok=True)
    raw_json = (draft_dir / "draft_content.json").read_text(encoding="utf-8")
    _atomic_write_text(tl_dir / "draft_content.json", raw_json)
    now_us = int(time.time() * 1_000_000)
    proj_obj = {
        "config": {
            "color_space": -1,
            "hdr_vivid": False,
            "mixed_track_mode_on": False,
            "render_index_track_mode_on": False,
            "use_float_render": False,
        },
        "create_time": now_us,
        "id": str(uuid.uuid4()).upper(),
        "main_timeline_id": tl_id,
        "timelines": [
            {
                "create_time": now_us,
                "id": tl_id,
                "is_marked_delete": False,
                "name": "Timeline 01",
                "update_time": now_us,
            }
        ],
        "update_time": now_us,
        "version": 0,
    }
    _atomic_write_text(draft_dir / "Timelines" / "project.json", json.dumps(proj_obj, ensure_ascii=False))
    _sync_metadata(draft_dir, 0)
    return draft_dir


def create_draft_from_video(video_path: Path, draft_name: str, drafts_root: Path = CAPCUT_DRAFTS_DIR) -> Path:
    """Create a fresh CapCut 9.9-compatible draft populated with the source video."""
    src_p = Path(video_path)
    if not src_p.exists():
        raise FileNotFoundError(f"Video file not found: {src_p}")
    safe_name = re.sub(r'[<>:"/\\|?*]+', "_", str(draft_name or src_p.stem)).strip() or "New_Project"
    drafts_root = Path(drafts_root)
    drafts_root.mkdir(parents=True, exist_ok=True)
    vmat = cc.VideoMaterial(str(src_p))
    vw = max(2, int(getattr(vmat, "width", 0) or 1080))
    vh = max(2, int(getattr(vmat, "height", 0) or 1920))
    vdur = max(1_000_000, int(getattr(vmat, "duration", 0) or 0))
    folder = cc.DraftFolder(str(drafts_root))
    script = folder.create_draft(safe_name, vw, vh, 30, allow_replace=True)
    script.add_track(cc.TrackType.video, "main_video")
    script.add_segment(cc.VideoSegment(vmat, trange(0, vdur)), "main_video")
    script.save()
    draft_dir = drafts_root / safe_name

    # Scaffold CapCut 9.9 Timelines/<uuid> structure so edits stay synced immediately.
    tl_id = str(uuid.uuid4()).upper()
    tl_dir = draft_dir / "Timelines" / tl_id
    tl_dir.mkdir(parents=True, exist_ok=True)
    raw_json = (draft_dir / "draft_content.json").read_text(encoding="utf-8")
    _atomic_write_text(tl_dir / "draft_content.json", raw_json)
    now_us = int(time.time() * 1_000_000)
    proj_obj = {
        "config": {
            "color_space": -1,
            "hdr_vivid": False,
            "mixed_track_mode_on": False,
            "render_index_track_mode_on": False,
            "use_float_render": False,
        },
        "create_time": now_us,
        "id": str(uuid.uuid4()).upper(),
        "main_timeline_id": tl_id,
        "timelines": [
            {
                "create_time": now_us,
                "id": tl_id,
                "is_marked_delete": False,
                "name": "Timeline 01",
                "update_time": now_us,
            }
        ],
        "update_time": now_us,
        "version": 0,
    }
    _atomic_write_text(draft_dir / "Timelines" / "project.json", json.dumps(proj_obj, ensure_ascii=False))
    _sync_metadata(draft_dir, vdur)
    return draft_dir


def get_primary_video_info(draft_dir: Path) -> dict[str, Any]:
    """Return primary video track index, material record, media path, and segments."""
    data = _load_draft_json(draft_dir)
    tracks = data.get("tracks", [])
    v_mats = {m.get("id"): m for m in data.get("materials", {}).get("videos", []) if m.get("id")}

    # Prefer a video track whose segments reference a real local media file.
    v_idx = None
    for i, t in enumerate(tracks):
        if t.get("type") != "video" or not t.get("segments"):
            continue
        mid = t["segments"][0].get("material_id")
        mat = v_mats.get(mid)
        if mat and mat.get("path"):
            v_idx = i
            break
    if v_idx is None:
        v_idx = next((i for i, t in enumerate(tracks) if t.get("type") == "video" and t.get("segments")), None)
    if v_idx is None:
        raise RuntimeError("No video segments found in this CapCut draft.")

    segs = tracks[v_idx]["segments"]
    mat_id = segs[0]["material_id"]
    mat = v_mats.get(mat_id)
    media_path = Path(mat["path"]) if mat and mat.get("path") else None
    canvas = data.get("canvas_config", {})
    return {
        "track_index": v_idx,
        "material_id": mat_id,
        "material": mat,
        "media_path": media_path,
        "segments": segs,
        "canvas_width": int(canvas.get("width", mat.get("width", 1080) if mat else 1080)),
        "canvas_height": int(canvas.get("height", mat.get("height", 1920) if mat else 1920)),
        "duration_sec": float(data.get("duration", 0)) / 1_000_000.0,
    }


def _ensure_speed_material(data: dict[str, Any], speed: float = 1.0) -> str:
    spd_id = uuid.uuid4().hex
    data.setdefault("materials", {}).setdefault("speeds", []).append(
        {"curve_speed": None, "id": spd_id, "mode": 0, "speed": speed, "type": "speed"}
    )
    return spd_id


def _ensure_canvas_material(data: dict[str, Any]) -> str:
    cid = uuid.uuid4().hex
    data.setdefault("materials", {}).setdefault("canvases", []).append(
        {
            "album_image": "",
            "blur": 0.0,
            "color": "",
            "id": cid,
            "image": "",
            "image_id": "",
            "image_name": "",
            "source_platform": 0,
            "team_id": "",
            "type": "canvas_color",
        }
    )
    return cid


def _ensure_scm_material(data: dict[str, Any]) -> str:
    sid = uuid.uuid4().hex
    data.setdefault("materials", {}).setdefault("sound_channel_mappings", []).append(
        {"audio_channel_mapping": 0, "id": sid, "is_config_open": False, "type": ""}
    )
    return sid


# ---------------------------------------------------------------------------
# Tool 1: Auto-Editor (Non-destructive split + individual silence restore)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class DeletedSilenceGap:
    index: int
    source_start_sec: float
    source_end_sec: float
    duration_sec: float
    restored: bool = False
    source_start_us: int | None = None
    source_end_us: int | None = None
    duration_us: int | None = None


def _parse_timebase(tb_str: str) -> float:
    if "/" in tb_str:
        n, d = tb_str.split("/", 1)
        return float(n) / float(d)
    return float(tb_str)


def _compute_adaptive_threshold_pct(media_path: Path) -> float:
    """Estimate an adaptive auto-editor silence threshold % from audio RMS percentiles."""
    try:
        import numpy as np

        pcm = _decode_pcm_16k(media_path)
    except Exception:
        return 7.5
    win = 1600  # 100ms at 16kHz
    n_blocks = len(pcm) // win
    if n_blocks < 8:
        return 6.0
    blocks = pcm[: n_blocks * win].reshape(n_blocks, win)
    rms = np.sqrt(np.mean(blocks * blocks, axis=1))
    peak = float(np.percentile(rms, 98))
    if peak <= 1e-6:
        return 4.5
    floor = float(np.percentile(rms, 18))
    floor_pct = (floor / peak) * 100.0
    return round(max(5.0, min(14.0, floor_pct * 1.45 + 2.5)), 1)


def _find_pause_split_points(
    s0: float,
    s1: float,
    words: list[dict[str, Any]],
    full_pcm: Any,
    *,
    min_clip_sec: float = 4.5,
    pause_gap_sec: float = 0.32,
    min_piece_sec: float = 1.5,
) -> list[float]:
    """Choose clean speech-pause split timestamps inside [s0, s1] for long uncut segments."""
    if s1 - s0 <= min_clip_sec * 1.2:
        return []

    chosen: list[float] = []
    seg_words = [
        (float(w["s"]), float(w["e"]))
        for w in words
        if float(w["e"]) > s0 + 0.05 and float(w["s"]) < s1 - 0.05
    ]
    seg_words.sort(key=lambda x: x[0])

    candidates: list[tuple[float, float]] = []
    for i in range(len(seg_words) - 1):
        gap = seg_words[i + 1][0] - seg_words[i][1]
        if gap >= pause_gap_sec:
            mid = 0.5 * (seg_words[i][1] + seg_words[i + 1][0])
            if s0 + min_piece_sec <= mid <= s1 - min_piece_sec:
                candidates.append((mid, gap))

    # Greedily accept pause gaps that break long spans without creating tiny stubs.
    last_cut = s0
    for mid, _gap in candidates:
        if mid - last_cut >= min_piece_sec and s1 - mid >= min_piece_sec:
            if mid - last_cut >= min_clip_sec * 0.72 or len(candidates) <= 6:
                chosen.append(round(mid, 3))
                last_cut = mid

    # Fill remaining long spans using low-energy valleys in 50ms audio RMS.
    if full_pcm is not None and len(full_pcm) > 1600:
        import numpy as np

        sr = 16000
        hop = 800  # 50ms
        bounds = [s0] + chosen + [s1]
        extra: list[float] = []
        for a, b in zip(bounds, bounds[1:]):
            if b - a <= min_clip_sec * 1.35:
                continue
            target = a + min_clip_sec
            while target < b - min_piece_sec:
                win_s = max(a + min_piece_sec, target - 1.25)
                win_e = min(b - min_piece_sec, target + 1.25)
                if win_e <= win_s + 0.1:
                    break
                i0 = max(0, int(round(win_s * sr)))
                i1 = min(len(full_pcm), int(round(win_e * sr)))
                nb = (i1 - i0) // hop
                if nb >= 2:
                    arr = full_pcm[i0 : i0 + nb * hop].reshape(nb, hop)
                    rms = np.sqrt(np.mean(arr * arr, axis=1))
                    best_k = int(np.argmin(rms))
                    cut_t = round(win_s + (best_k + 0.5) * (hop / sr), 3)
                else:
                    cut_t = round(0.5 * (win_s + win_e), 3)
                extra.append(cut_t)
                target = cut_t + min_clip_sec
        chosen = sorted(set(chosen + extra))

    return chosen


def _slice_segment_into_pieces(
    data: dict[str, Any],
    seg: dict[str, Any],
    s0: float,
    valid_pieces: list[tuple[float, float]],
    cursor_us: int,
    fade_map: dict[str, Any],
    trans_ids: set[str],
    speed_map: dict[str, float],
) -> tuple[list[dict[str, Any]], int]:
    """Split a video segment into contiguous sequential CapCut pieces preserving keyframes/fades."""
    mats = data.setdefault("materials", {})
    seg_speed = 1.0
    orig_fade_in_us, orig_fade_out_us = 0, 0
    orig_trans = None
    for ref in seg.get("extra_material_refs", []):
        if ref in speed_map:
            seg_speed = max(0.05, speed_map[ref])
        elif ref in fade_map:
            orig_fade_in_us = int(fade_map[ref].get("fade_in_duration", 0))
            orig_fade_out_us = int(fade_map[ref].get("fade_out_duration", 0))
        elif ref in trans_ids:
            orig_trans = next((t for t in mats.get("transitions", []) if t.get("id") == ref), None)

    out_segs: list[dict[str, Any]] = []
    for p_idx, (ps, pe) in enumerate(valid_pieces):
        src_dur_us = int(round((pe - ps) * 1_000_000))
        tl_dur_us = max(40_000, int(round(src_dur_us / seg_speed)))
        rel_s_us = int(round(((ps - s0) * 1_000_000) / seg_speed))
        rel_e_us = rel_s_us + tl_dur_us

        cseg = deepcopy(seg)
        cseg["id"] = uuid.uuid4().hex
        cseg["source_timerange"] = {"start": int(round(ps * 1_000_000)), "duration": src_dur_us}
        cseg["target_timerange"] = {"start": cursor_us, "duration": tl_dur_us}
        _slice_seg_keyframes(cseg, rel_s_us, rel_e_us)

        refs = [
            _ensure_speed_material(data, seg_speed),
            _ensure_canvas_material(data),
            _ensure_scm_material(data),
        ]
        piece_in = orig_fade_in_us if p_idx == 0 else 0
        piece_out = orig_fade_out_us if p_idx == len(valid_pieces) - 1 else 0
        if piece_in > 0 or piece_out > 0:
            af = AudioFade(min(piece_in, tl_dur_us // 2), min(piece_out, tl_dur_us // 2))
            mats.setdefault("audio_fades", []).append(af.export_json())
            refs.append(af.fade_id)
        if p_idx == len(valid_pieces) - 1 and orig_trans is not None:
            tr_copy = deepcopy(orig_trans)
            tr_copy["id"] = uuid.uuid4().hex
            tr_copy["duration"] = min(int(tr_copy.get("duration", 350_000)), tl_dur_us)
            mats.setdefault("transitions", []).append(tr_copy)
            refs.append(tr_copy["id"])
        cseg["extra_material_refs"] = refs
        out_segs.append(cseg)
        cursor_us += tl_dur_us
    return out_segs, cursor_us


def _split_track_segments_at_pauses(
    data: dict[str, Any],
    v_track: dict[str, Any],
    media_path: Path,
    *,
    min_clip_sec: float = 4.5,
    pause_gap_sec: float = 0.32,
) -> int:
    """Split overly long continuous video clips at speech/energy pauses for visible center cuts."""
    segs = v_track.get("segments", [])
    if not segs:
        return 0

    words_file = media_path.with_suffix(".words.json")
    words = json.loads(words_file.read_text(encoding="utf-8")) if words_file.exists() else []
    try:
        full_pcm = _decode_pcm_16k(media_path)
    except Exception:
        full_pcm = None

    mats = data.setdefault("materials", {})
    fade_map = {f["id"]: f for f in mats.get("audio_fades", []) if isinstance(f, dict) and "id" in f}
    trans_ids = {t["id"] for t in mats.get("transitions", []) if isinstance(t, dict) and "id" in t}
    speed_map = {s["id"]: float(s.get("speed", 1.0)) for s in mats.get("speeds", []) if isinstance(s, dict) and "id" in s}

    new_segs: list[dict[str, Any]] = []
    cursor_us = 0
    for seg in segs:
        sr = seg.get("source_timerange") or seg["target_timerange"]
        s0 = int(sr["start"]) / 1_000_000.0
        s1 = s0 + int(sr["duration"]) / 1_000_000.0
        cuts = _find_pause_split_points(
            s0, s1, words, full_pcm, min_clip_sec=min_clip_sec, pause_gap_sec=pause_gap_sec
        )
        pts = [s0] + cuts + [s1]
        pieces = [(a, b) for a, b in zip(pts, pts[1:]) if int(round((b - a) * 1_000_000)) >= 40_000]
        if len(pieces) <= 1:
            tl_dur_us = int(seg["target_timerange"]["duration"])
            kept = deepcopy(seg)
            kept["target_timerange"]["start"] = cursor_us
            new_segs.append(kept)
            cursor_us += tl_dur_us
        else:
            split_segs, cursor_us = _slice_segment_into_pieces(
                data, seg, s0, pieces, cursor_us, fade_map, trans_ids, speed_map
            )
            new_segs.extend(split_segs)

    v_track["segments"] = new_segs
    return len(new_segs)


def split_video_at_pauses(
    draft_dir: Path,
    *,
    min_clip_sec: float = 4.5,
    pause_gap_sec: float = 0.32,
) -> int:
    """Visibly split long continuous video clips at speech pauses so center cuts accept transitions."""
    info = get_primary_video_info(draft_dir)
    media = info["media_path"]
    if not media or not media.exists():
        raise FileNotFoundError(f"Source video file not found: {media}")
    save_snapshot(draft_dir, "before_pause_split")
    data = _load_draft_json(draft_dir)
    v_track = data["tracks"][info["track_index"]]
    count = _split_track_segments_at_pauses(
        data, v_track, media, min_clip_sec=min_clip_sec, pause_gap_sec=pause_gap_sec
    )
    reframe_state = _backup_dir(draft_dir) / "reframe_state.json"
    if reframe_state.exists():
        reframe_state.unlink()
    _gc_unreferenced_materials(data)
    _save_draft_json(draft_dir, data)
    return count


def run_auto_editor_cut(
    draft_dir: Path,
    margin: str = "0.2s",
    *,
    threshold_pct: str = "auto",
    split_pauses: bool = True,
    micro_fade_ms: int = 0,
) -> tuple[int, list[DeletedSilenceGap]]:
    """Run auto-editor --export v3, adaptively catch silences, and split long clips at pauses."""
    info = get_primary_video_info(draft_dir)
    media = info["media_path"]
    if not media or not media.exists():
        raise FileNotFoundError(f"Source video file not found: {media}")

    bdir = _backup_dir(draft_dir)
    v3_path = bdir / "auto_editor_last.v3"
    if v3_path.exists():
        v3_path.unlink()

    t_low = str(threshold_pct).strip().lower()
    if t_low.startswith("auto"):
        eff_pct = _compute_adaptive_threshold_pct(media)
    else:
        try:
            eff_pct = max(1.0, min(40.0, float(t_low.rstrip("%").split()[0])))
        except ValueError:
            eff_pct = _compute_adaptive_threshold_pct(media)

    proc = subprocess.run(
        [
            str(VENV_AUTO_EDITOR),
            str(media),
            "--edit",
            f"audio:threshold={eff_pct:.1f}%",
            "--margin",
            margin,
            "--export",
            "v3",
            "-o",
            str(v3_path),
        ],
        capture_output=True,
        text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=False,
    )
    if proc.returncode != 0 or not v3_path.exists():
        raise RuntimeError(f"auto-editor failed:\n{proc.stderr or proc.stdout}")

    v3 = json.loads(v3_path.read_text(encoding="utf-8"))
    tb = _parse_timebase(v3.get("timebase", "30/1"))
    kept_clips = (v3.get("v") or [[]])[0]
    if not kept_clips:
        raise RuntimeError("auto-editor kept 0 clips (try lowering margin or check audio track).")

    save_snapshot(draft_dir, "before_auto_editor")

    data = _load_draft_json(draft_dir)
    v_track = data["tracks"][info["track_index"]]
    template_seg = deepcopy(v_track["segments"][0])

    new_segs: list[dict[str, Any]] = []
    deleted_gaps: list[DeletedSilenceGap] = []
    prev_src_us = 0

    for clip in kept_clips:
        src_start_us = int(round((float(clip["offset"]) / tb) * 1_000_000))
        dur_us = int(round((float(clip["dur"]) / tb) * 1_000_000))
        tl_start_us = int(round((float(clip["start"]) / tb) * 1_000_000))
        if src_start_us - prev_src_us > 40_000:
            gap_dur_us = src_start_us - prev_src_us
            deleted_gaps.append(
                DeletedSilenceGap(
                    index=len(deleted_gaps),
                    source_start_sec=round(prev_src_us / 1_000_000.0, 3),
                    source_end_sec=round(src_start_us / 1_000_000.0, 3),
                    duration_sec=round(gap_dur_us / 1_000_000.0, 3),
                    restored=False,
                    source_start_us=prev_src_us,
                    source_end_us=src_start_us,
                    duration_us=gap_dur_us,
                )
            )
        prev_src_us = src_start_us + dur_us

        seg = deepcopy(template_seg)
        seg["id"] = uuid.uuid4().hex
        seg["source_timerange"] = {"start": src_start_us, "duration": dur_us}
        seg["target_timerange"] = {"start": tl_start_us, "duration": dur_us}
        seg["common_keyframes"] = []
        seg["extra_material_refs"] = [
            _ensure_speed_material(data, 1.0),
            _ensure_canvas_material(data),
            _ensure_scm_material(data),
        ]
        new_segs.append(seg)

    total_src_us = int(info["material"].get("duration", 0))
    if total_src_us - prev_src_us > 80_000:
        gap_dur_us = total_src_us - prev_src_us
        deleted_gaps.append(
            DeletedSilenceGap(
                index=len(deleted_gaps),
                source_start_sec=round(prev_src_us / 1_000_000.0, 3),
                source_end_sec=round(total_src_us / 1_000_000.0, 3),
                duration_sec=round(gap_dur_us / 1_000_000.0, 3),
                restored=False,
                source_start_us=prev_src_us,
                source_end_us=total_src_us,
                duration_us=gap_dur_us,
            )
        )

    v_track["segments"] = new_segs
    if split_pauses:
        _split_track_segments_at_pauses(data, v_track, media)
    reframe_state = _backup_dir(draft_dir) / "reframe_state.json"
    if reframe_state.exists():
        reframe_state.unlink()
    _gc_unreferenced_materials(data)
    _save_draft_json(draft_dir, data)
    if micro_fade_ms > 0 and len(v_track["segments"]) > 1:
        try:
            apply_audio_fades(draft_dir, fade_in_ms=int(micro_fade_ms), fade_out_ms=int(micro_fade_ms))
        except Exception:
            pass

    manifest = {
        "material_id": info["material_id"],
        "gaps": [g.__dict__ for g in deleted_gaps],
    }
    _atomic_write_text(bdir / "auto_editor_gaps.json", json.dumps(manifest, indent=2))
    return len(v_track["segments"]), deleted_gaps


def list_deleted_silence_gaps(draft_dir: Path) -> list[DeletedSilenceGap]:
    gf = _backup_dir(draft_dir) / "auto_editor_gaps.json"
    if not gf.exists():
        return []
    raw = json.loads(gf.read_text(encoding="utf-8"))
    out: list[DeletedSilenceGap] = []
    for g in raw.get("gaps", []):
        out.append(
            DeletedSilenceGap(
                index=int(g["index"]),
                source_start_sec=float(g["source_start_sec"]),
                source_end_sec=float(g["source_end_sec"]),
                duration_sec=float(g["duration_sec"]),
                restored=bool(g.get("restored", False)),
                source_start_us=g.get("source_start_us"),
                source_end_us=g.get("source_end_us"),
                duration_us=g.get("duration_us"),
            )
        )
    return out


def restore_silence_gap(draft_dir: Path, gap_index: int) -> bool:
    """Splice a previously deleted silence interval back into the CapCut video track."""
    gf = _backup_dir(draft_dir) / "auto_editor_gaps.json"
    if not gf.exists():
        return False
    manifest = json.loads(gf.read_text(encoding="utf-8"))
    gaps = manifest.get("gaps", [])
    target = next((g for g in gaps if g["index"] == gap_index and not g.get("restored")), None)
    if not target:
        return False

    info = get_primary_video_info(draft_dir)
    data = _load_draft_json(draft_dir)
    v_track = data["tracks"][info["track_index"]]
    segs = v_track["segments"]
    if not segs:
        return False

    save_snapshot(draft_dir, "before_restore_gap")

    gap_start_us = int(target.get("source_start_us") or round(target["source_start_sec"] * 1_000_000))
    gap_dur_us = int(target.get("duration_us") or round(target["duration_sec"] * 1_000_000))
    if gap_dur_us <= 0:
        return False

    new_seg = deepcopy(segs[0])
    new_seg["id"] = uuid.uuid4().hex
    new_seg["source_timerange"] = {"start": gap_start_us, "duration": gap_dur_us}
    new_seg["target_timerange"] = {"start": 0, "duration": gap_dur_us}
    new_seg["speed"] = 1.0
    new_seg["common_keyframes"] = []
    new_seg["extra_material_refs"] = [
        _ensure_speed_material(data, 1.0),
        _ensure_canvas_material(data),
        _ensure_scm_material(data),
    ]

    inserted = False
    ordered: list[dict[str, Any]] = []
    for s in segs:
        s_src = int((s.get("source_timerange") or {}).get("start", 0))
        if not inserted and s_src >= gap_start_us:
            ordered.append(new_seg)
            inserted = True
        ordered.append(s)
    if not inserted:
        ordered.append(new_seg)

    cursor = 0
    for s in ordered:
        dur = int(s["target_timerange"]["duration"])
        s["target_timerange"]["start"] = cursor
        cursor += dur

    v_track["segments"] = ordered
    _save_draft_json(draft_dir, data)

    target["restored"] = True
    _atomic_write_text(gf, json.dumps(manifest, indent=2))
    return True


@dataclass(frozen=True)
class TimelineClipInfo:
    index: int
    timeline_start_sec: float
    timeline_end_sec: float
    source_start_sec: float
    duration_sec: float
    fade_in_ms: int
    fade_out_ms: int


def list_timeline_clips(draft_dir: Path) -> list[TimelineClipInfo]:
    """List every clip on the primary video track along with its current audio fades."""
    info = get_primary_video_info(draft_dir)
    data = _load_draft_json(draft_dir)
    fade_map = {
        f["id"]: f for f in data.get("materials", {}).get("audio_fades", []) if isinstance(f, dict) and "id" in f
    }
    clips: list[TimelineClipInfo] = []
    for idx, seg in enumerate(data["tracks"][info["track_index"]]["segments"]):
        tr = seg.get("target_timerange") or {}
        sr = seg.get("source_timerange") or tr
        t_start = int(tr.get("start", 0)) / 1_000_000.0
        t_dur = int(tr.get("duration", 0)) / 1_000_000.0
        s_start = int(sr.get("start", 0)) / 1_000_000.0
        f_in, f_out = 0, 0
        for ref in seg.get("extra_material_refs", []):
            if ref in fade_map:
                f_in = int(round(int(fade_map[ref].get("fade_in_duration", 0)) / 1000))
                f_out = int(round(int(fade_map[ref].get("fade_out_duration", 0)) / 1000))
                break
        clips.append(
            TimelineClipInfo(
                index=idx,
                timeline_start_sec=round(t_start, 3),
                timeline_end_sec=round(t_start + t_dur, 3),
                source_start_sec=round(s_start, 3),
                duration_sec=round(t_dur, 3),
                fade_in_ms=f_in,
                fade_out_ms=f_out,
            )
        )
    return clips


def apply_audio_fades(
    draft_dir: Path,
    fade_in_ms: int,
    fade_out_ms: int,
    *,
    clip_indices: list[int] | None = None,
) -> int:
    """Apply (or clear if 0/0) AudioFade on individual, bulk-selected, or all main-track clips."""
    info = get_primary_video_info(draft_dir)
    data = _load_draft_json(draft_dir)
    segs = data["tracks"][info["track_index"]]["segments"]
    target_set = set(range(len(segs))) if clip_indices is None else {i for i in clip_indices if 0 <= i < len(segs)}
    if not target_set:
        return 0

    save_snapshot(draft_dir, "before_audio_fades")
    fades_mat = data.setdefault("materials", {}).setdefault("audio_fades", [])
    fade_ids = {f["id"] for f in fades_mat if isinstance(f, dict) and "id" in f}

    updated = 0
    in_us = max(0, int(fade_in_ms) * 1000)
    out_us = max(0, int(fade_out_ms) * 1000)

    for idx, seg in enumerate(segs):
        if idx not in target_set:
            continue
        seg_dur_us = int((seg.get("target_timerange") or {}).get("duration", 0))
        eff_in = min(in_us, seg_dur_us // 2) if seg_dur_us > 0 else in_us
        eff_out = min(out_us, max(0, seg_dur_us - eff_in)) if seg_dur_us > 0 else out_us
        refs = [r for r in seg.get("extra_material_refs", []) if r not in fade_ids]
        if eff_in > 0 or eff_out > 0:
            af = AudioFade(eff_in, eff_out)
            fades_mat.append(af.export_json())
            refs.append(af.fade_id)
        seg["extra_material_refs"] = refs
        updated += 1

    _gc_unreferenced_materials(data)
    _save_draft_json(draft_dir, data)
    return updated


@dataclass(frozen=True)
class FillerHit:
    index: int
    word: str
    kind: str  # 'filler' | 'repeat'
    start_sec: float
    end_sec: float


def _active_source_intervals(segments: list[dict[str, Any]]) -> list[tuple[float, float, float, float]]:
    """Return [(src_start_sec, src_end_sec, tl_start_sec, speed)] for active track segments."""
    out: list[tuple[float, float, float, float]] = []
    for seg in segments:
        tr = seg.get("target_timerange") or {}
        sr = seg.get("source_timerange") or tr
        s0 = int(sr.get("start", 0)) / 1_000_000.0
        sdur = int(sr.get("duration", 0)) / 1_000_000.0
        tl0 = int(tr.get("start", 0)) / 1_000_000.0
        tdur = int(tr.get("duration", 0)) / 1_000_000.0
        if sdur <= 0 or tdur <= 0:
            continue
        speed = sdur / tdur if tdur > 0 else 1.0
        out.append((s0, s0 + sdur, tl0, speed))
    return out


def _map_source_words_to_timeline(words: list[dict[str, Any]], segments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Filter source-timed words against active video segments and remap timestamps to timeline."""
    intervals = _active_source_intervals(segments)
    if not intervals:
        return list(words)
    mapped: list[dict[str, Any]] = []
    for src_s, src_e, tl0, speed in intervals:
        for w in words:
            ws = float(w["s"])
            we = float(w["e"])
            if we <= src_s + 0.01 or ws >= src_e - 0.01:
                continue
            cs = max(ws, src_s)
            ce = min(we, src_e)
            if ce <= cs:
                continue
            mapped.append(
                {
                    "w": w["w"],
                    "s": round(tl0 + (cs - src_s) / speed, 3),
                    "e": round(tl0 + (ce - src_s) / speed, 3),
                }
            )
    mapped.sort(key=lambda x: (float(x["s"]), float(x["e"])))
    return mapped


def _decode_pcm_16k(media_path: Path):
    import numpy as np

    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(media_path), "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "pipe:1"],
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=False,
    )
    if proc.returncode != 0 or not proc.stdout:
        raise RuntimeError(f"FFmpeg audio extraction failed for {media_path.name}")
    return np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32768.0


def _extract_timeline_pcm(media_path: Path, segments: list[dict[str, Any]]):
    """Assemble cut-timeline mono 16kHz PCM buffer matching v_track segments."""
    import numpy as np

    full_pcm = _decode_pcm_16k(media_path)
    sr = 16000
    chunks: list[Any] = []
    for src_s, src_e, _tl0, _spd in _active_source_intervals(segments):
        i0 = max(0, int(round(src_s * sr)))
        i1 = min(len(full_pcm), int(round(src_e * sr)))
        if i1 > i0:
            chunks.append(full_pcm[i0:i1])
    return np.concatenate(chunks) if chunks else full_pcm


def _eval_kf_list_at(kf_dict: dict[str, Any], t_us: int, default_val: float = 1.0) -> float:
    pts = sorted(kf_dict.get("keyframe_list", []), key=lambda x: int(x.get("time_offset", 0)))
    if not pts:
        return default_val
    if t_us <= int(pts[0].get("time_offset", 0)):
        return float((pts[0].get("values") or [default_val])[0])
    if t_us >= int(pts[-1].get("time_offset", 0)):
        return float((pts[-1].get("values") or [default_val])[0])
    for i in range(len(pts) - 1):
        t0 = int(pts[i].get("time_offset", 0))
        t1 = int(pts[i + 1].get("time_offset", 0))
        v0 = float((pts[i].get("values") or [default_val])[0])
        v1 = float((pts[i + 1].get("values") or [default_val])[0])
        if t0 <= t_us <= t1:
            if t1 == t0:
                return v1
            alpha = (t_us - t0) / float(t1 - t0)
            return v0 + (v1 - v0) * alpha
    return default_val


def _slice_seg_keyframes(seg: dict[str, Any], piece_start_us: int, piece_end_us: int) -> None:
    """Slice and offset segment-local common_keyframes onto [piece_start_us, piece_end_us]."""
    kfs = seg.get("common_keyframes") or []
    if not kfs:
        return
    new_kfs: list[dict[str, Any]] = []
    piece_dur_us = max(0, piece_end_us - piece_start_us)
    for kf_list_obj in kfs:
        prop = kf_list_obj.get("property_type", "")
        pts = sorted(kf_list_obj.get("keyframe_list", []), key=lambda x: int(x.get("time_offset", 0)))
        if not pts:
            continue
        default_v = 1.0 if "Scale" in prop else 0.0
        sliced: list[tuple[int, float]] = [
            (0, _eval_kf_list_at(kf_list_obj, piece_start_us, default_v))
        ]
        for pt in pts:
            t_off = int(pt.get("time_offset", 0))
            if piece_start_us < t_off < piece_end_us:
                val = float((pt.get("values") or [default_v])[0])
                sliced.append((t_off - piece_start_us, val))
        if piece_dur_us > 0:
            sliced.append((piece_dur_us, _eval_kf_list_at(kf_list_obj, piece_end_us, default_v)))
        new_kfs.append(build_capcut_curved_kf_list(prop, sliced))
    seg["common_keyframes"] = new_kfs


def detect_filler_words(
    draft_dir: Path,
    filler_terms: list[str] | None = None,
    *,
    include_repeats: bool = True,
    whisper_model: str = "base",
) -> list[FillerHit]:
    """Scan active draft clips with Whisper and return removable filler/repeat word timestamps."""
    info = get_primary_video_info(draft_dir)
    media = info["media_path"]
    if not media or not media.exists():
        raise FileNotFoundError(f"Source video not found: {media}")

    words_file = media.with_suffix(".words.json")
    if words_file.exists():
        words = json.loads(words_file.read_text(encoding="utf-8"))
    else:
        transcribe_to_srt_cues(draft_dir, model=whisper_model)
        words = json.loads(words_file.read_text(encoding="utf-8")) if words_file.exists() else []

    intervals = _active_source_intervals(info["segments"])
    terms = {t.strip().lower() for t in (filler_terms or ["um", "uh", "erm", "er", "ah", "like"]) if t.strip()}
    hits: list[FillerHit] = []
    prev_clean = ""
    for w in words:
        raw = str(w.get("w", "")).strip()
        clean = "".join(ch for ch in raw.lower() if ch.isalnum() or ch == " ")
        s_sec, e_sec = float(w["s"]), float(w["e"])
        if intervals and not any(e_sec > a + 0.02 and s_sec < b - 0.02 for a, b, _, _ in intervals):
            prev_clean = ""
            continue
        if clean in terms:
            hits.append(FillerHit(len(hits), raw, "filler", round(s_sec, 3), round(e_sec, 3)))
        elif include_repeats and clean and clean == prev_clean:
            hits.append(FillerHit(len(hits), raw, "repeat", round(s_sec, 3), round(e_sec, 3)))
        prev_clean = clean
    return hits


def cut_source_intervals_in_draft(
    draft_dir: Path,
    cut_intervals: list[tuple[float, float]],
    *,
    pad_sec: float = 0.03,
) -> tuple[int, list[DeletedSilenceGap]]:
    """Non-destructively cut specified [start_sec, end_sec] intervals from current CapCut clips."""
    if not cut_intervals:
        return 0, list_deleted_silence_gaps(draft_dir)

    info = get_primary_video_info(draft_dir)
    data = _load_draft_json(draft_dir)
    v_track = data["tracks"][info["track_index"]]
    segs = v_track["segments"]
    if not segs:
        return 0, []

    save_snapshot(draft_dir, "before_filler_cut")

    mats = data.setdefault("materials", {})
    fade_map = {f["id"]: f for f in mats.get("audio_fades", []) if isinstance(f, dict) and "id" in f}
    trans_ids = {t["id"] for t in mats.get("transitions", []) if isinstance(t, dict) and "id" in t}
    speed_map = {s["id"]: float(s.get("speed", 1.0)) for s in mats.get("speeds", []) if isinstance(s, dict) and "id" in s}

    merged_cuts: list[tuple[float, float]] = []
    for s, e in sorted((max(0.0, a - pad_sec), b + pad_sec) for a, b in cut_intervals if b > a):
        if merged_cuts and s <= merged_cuts[-1][1]:
            merged_cuts[-1] = (merged_cuts[-1][0], max(merged_cuts[-1][1], e))
        else:
            merged_cuts.append((s, e))

    new_segs: list[dict[str, Any]] = []
    existing_gaps = list_deleted_silence_gaps(draft_dir)
    next_gap_idx = max((g.index for g in existing_gaps), default=-1) + 1
    cursor_us = 0

    for seg in segs:
        sr = seg.get("source_timerange") or seg["target_timerange"]
        s0 = int(sr["start"]) / 1_000_000.0
        s1 = s0 + int(sr["duration"]) / 1_000_000.0

        pieces: list[tuple[float, float]] = [(s0, s1)]
        for cs, ce in merged_cuts:
            next_pieces: list[tuple[float, float]] = []
            for ps, pe in pieces:
                if ce <= ps or cs >= pe:
                    next_pieces.append((ps, pe))
                else:
                    if cs - ps > 0.04:
                        next_pieces.append((ps, cs))
                    cut_a, cut_b = max(ps, cs), min(pe, ce)
                    if cut_b - cut_a > 0.02:
                        ca_us = int(round(cut_a * 1_000_000))
                        cb_us = int(round(cut_b * 1_000_000))
                        existing_gaps.append(
                            DeletedSilenceGap(
                                index=next_gap_idx,
                                source_start_sec=round(cut_a, 3),
                                source_end_sec=round(cut_b, 3),
                                duration_sec=round(cut_b - cut_a, 3),
                                restored=False,
                                source_start_us=ca_us,
                                source_end_us=cb_us,
                                duration_us=cb_us - ca_us,
                            )
                        )
                        next_gap_idx += 1
                    if pe - ce > 0.04:
                        next_pieces.append((ce, pe))
            pieces = next_pieces

        valid_pieces = [(ps, pe) for ps, pe in pieces if int(round((pe - ps) * 1_000_000)) >= 40_000]
        if valid_pieces:
            split_segs, cursor_us = _slice_segment_into_pieces(
                data, seg, s0, valid_pieces, cursor_us, fade_map, trans_ids, speed_map
            )
            new_segs.extend(split_segs)

    v_track["segments"] = new_segs
    _gc_unreferenced_materials(data)
    _save_draft_json(draft_dir, data)
    _atomic_write_text(
        _backup_dir(draft_dir) / "auto_editor_gaps.json",
        json.dumps({"material_id": info["material_id"], "gaps": [g.__dict__ for g in existing_gaps]}, indent=2),
    )
    return len(new_segs), existing_gaps


# ---------------------------------------------------------------------------
# Tool 2: Reframe -> CapCut editable pan/zoom keyframes
# ---------------------------------------------------------------------------

def _build_kf_list_dict(prop: KeyframeProperty, points: list[tuple[int, float]]) -> dict[str, Any]:
    kl = KeyframeList(prop)
    for t_us, val in points:
        kl.add_keyframe(t_us, val)
    return kl.export_json()


def apply_reframe_keyframes(
    draft_dir: Path,
    aspect: str = "9:16",
    preset: str = "talking_head",
    sample_interval_sec: float = 0.25,
    curve_profile: str = "Ease In-Out",
    no_face: bool = False,
    overrides: dict[str, Any] | None = None,
) -> int:
    """Run vxnuaj/reframe with full preset overrides and write curved CapCut keyframes."""
    info = get_primary_video_info(draft_dir)
    media = info["media_path"]
    if not media or not media.exists():
        raise FileNotFoundError(f"Source video not found: {media}")

    bdir = _backup_dir(draft_dir)
    crop_json = bdir / "reframe_crop.json"

    cmd = [str(VENV_REFRAME), str(media), "--preset", preset, "--aspect", aspect, "-o", str(crop_json)]
    if no_face:
        cmd.append("--no-face")
    for k, v in (overrides or {}).items():
        cmd.extend(["--set", f"{k}={v}"])

    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=False,
    )
    if proc.returncode != 0 or not crop_json.exists():
        raise RuntimeError(f"reframe failed:\n{proc.stderr or proc.stdout}")

    crop = json.loads(crop_json.read_text(encoding="utf-8"))
    kfs = crop.get("keyframes", [])
    if not kfs:
        return 0

    src_w = float(crop["width"])
    src_h = float(crop["height"])
    aw, ah = (float(x) for x in aspect.split(":"))
    src_ar = src_w / src_h
    tgt_ar = aw / ah
    canvas_w = 1080 if aw <= ah else 1920
    canvas_h = int(round(canvas_w * ah / aw))
    canvas_h -= canvas_h % 2

    fit_scale = max(src_ar / tgt_ar, tgt_ar / src_ar)

    save_snapshot(draft_dir, "before_reframe")
    data = _load_draft_json(draft_dir)
    data["canvas_config"] = {"width": canvas_w, "height": canvas_h, "ratio": "original"}
    v_track = data["tracks"][info["track_index"]]

    def _interp_crop_at(t_src: float) -> dict[str, float]:
        if t_src <= float(kfs[0]["t"]):
            return kfs[0]
        if t_src >= float(kfs[-1]["t"]):
            return kfs[-1]
        for idx in range(len(kfs) - 1):
            t0 = float(kfs[idx]["t"])
            t1 = float(kfs[idx + 1]["t"])
            if t0 <= t_src <= t1:
                if t1 <= t0 + 1e-6:
                    return kfs[idx + 1]
                a = (t_src - t0) / (t1 - t0)
                return {
                    "t": t_src,
                    "cx": float(kfs[idx]["cx"]) + (float(kfs[idx + 1]["cx"]) - float(kfs[idx]["cx"])) * a,
                    "cy": float(kfs[idx]["cy"]) + (float(kfs[idx + 1]["cy"]) - float(kfs[idx]["cy"])) * a,
                    "zoom": float(kfs[idx].get("zoom", 1.0)) + (float(kfs[idx + 1].get("zoom", 1.0)) - float(kfs[idx].get("zoom", 1.0))) * a,
                }
        return kfs[-1]

    def _kf_to_capcut_vals(k_obj: dict[str, float]) -> tuple[float, float, float]:
        rf_zoom = float(k_obj.get("zoom", 1.0))
        scale = rf_zoom * fit_scale
        nx = ((src_w / 2.0) - float(k_obj["cx"])) / (src_w / 2.0)
        ny = (float(k_obj["cy"]) - (src_h / 2.0)) / (src_h / 2.0)
        if src_ar >= tgt_ar:
            px = nx * scale
            py = ny * rf_zoom
        else:
            px = nx * rf_zoom
            py = ny * scale
        return round(px, 4), round(py, 4), round(scale, 4)

    total_kfs = 0
    reframe_base_by_seg: dict[str, list[tuple[int, float]]] = {}
    for seg in v_track["segments"]:
        src_tr = seg.get("source_timerange") or {"start": 0, "duration": seg["target_timerange"]["duration"]}
        s0 = src_tr["start"] / 1_000_000.0
        src_dur = src_tr["duration"] / 1_000_000.0
        tl_dur = seg["target_timerange"]["duration"] / 1_000_000.0
        s1 = s0 + src_dur
        tl_dur_us = int(seg["target_timerange"]["duration"])

        px_pts: list[tuple[int, float]] = []
        py_pts: list[tuple[int, float]] = []
        sc_pts: list[tuple[int, float]] = []
        prev_nx = None

        px0, py0, sc0 = _kf_to_capcut_vals(_interp_crop_at(s0))
        px_pts.append((0, px0))
        py_pts.append((0, py0))
        sc_pts.append((0, sc0))
        last_t = 0.0

        for k in kfs:
            kt = float(k["t"])
            if kt <= s0 + 0.01 or kt >= s1 - 0.01:
                continue
            local_t = max(0.0, min(tl_dur, (kt - s0) * (tl_dur / src_dur if src_dur > 0 else 1.0)))
            cur_nx = ((src_w / 2.0) - float(k["cx"])) / (src_w / 2.0)
            is_snap_cut = prev_nx is not None and (local_t - last_t) < 0.08 and abs(cur_nx - prev_nx) > 0.08
            if (local_t - last_t < sample_interval_sec) and not is_snap_cut:
                continue
            last_t = local_t
            prev_nx = cur_nx
            t_us = int(round(local_t * 1_000_000))
            px, py, sc = _kf_to_capcut_vals(k)
            px_pts.append((t_us, px))
            py_pts.append((t_us, py))
            sc_pts.append((t_us, sc))

        if tl_dur_us > 50_000:
            px1, py1, sc1 = _kf_to_capcut_vals(_interp_crop_at(s1))
            if abs(sc1 - sc_pts[-1][1]) > 1e-4 or abs(px1 - px_pts[-1][1]) > 1e-4 or abs(py1 - py_pts[-1][1]) > 1e-4:
                px_pts.append((tl_dur_us, px1))
                py_pts.append((tl_dur_us, py1))
                sc_pts.append((tl_dur_us, sc1))

        drop_props = {"KFTypePositionX", "KFTypePositionY", "KFTypeScaleX", "KFTypeScaleY"}
        preserved = [k for k in seg.get("common_keyframes", []) if k.get("property_type") not in drop_props]
        seg["uniform_scale"] = {"on": True, "value": 1.0}
        seg["common_keyframes"] = preserved + [
            build_capcut_curved_kf_list("KFTypePositionX", px_pts, curve_profile),
            build_capcut_curved_kf_list("KFTypePositionY", py_pts, curve_profile),
            build_capcut_curved_kf_list("KFTypeScaleX", sc_pts, curve_profile),
        ]
        reframe_base_by_seg[seg["id"]] = sc_pts
        total_kfs += len(sc_pts)

    _save_draft_json(draft_dir, data)
    _atomic_write_text(
        bdir / "reframe_state.json",
        json.dumps({"fit_scale": round(fit_scale, 4), "aspect": aspect, "seg_scales": reframe_base_by_seg}),
    )
    return total_kfs


# ---------------------------------------------------------------------------
# Tool 3: Naifu Punch-In Zoom -> CapCut editable keyframes & curve graphs
# ---------------------------------------------------------------------------

def _timeline_to_source_sec(t_tl: float, intervals: list[tuple[float, float, float, float]]) -> float:
    for src_s, src_e, tl0, speed in intervals:
        tl_end = tl0 + (src_e - src_s) / speed
        if tl0 <= t_tl <= tl_end:
            return min(src_e, src_s + (t_tl - tl0) * speed)
    return max(0.0, t_tl)


def _detect_face_focus_points(
    media_path: Path,
    moments: list[ZoomMoment],
    segments: list[dict[str, Any]],
) -> list[ZoomMoment]:
    """Sample one video frame per zoom moment via OpenCV Haar cascade to anchor focus X/Y on speaker's face."""
    if not moments:
        return moments
    try:
        import cv2
    except Exception:
        return moments

    cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
    if not cascade_path.exists():
        return moments
    cascade = cv2.CascadeClassifier(str(cascade_path))
    cap = cv2.VideoCapture(str(media_path))
    if not cap.isOpened():
        return moments

    intervals = _active_source_intervals(segments)
    out: list[ZoomMoment] = []
    try:
        for m in moments:
            t_tl = m.start + min(0.6, max(0.1, (m.end - m.start) * 0.35))
            t_src = _timeline_to_source_sec(t_tl, intervals)
            cap.set(cv2.CAP_PROP_POS_MSEC, t_src * 1000.0)
            ok, frame = cap.read()
            if not ok or frame is None:
                out.append(m)
                continue
            fh, fw = frame.shape[:2]
            if fw > 480:
                scale = 480.0 / float(fw)
                frame = cv2.resize(frame, (480, max(2, int(round(fh * scale)))))
                fh, fw = frame.shape[:2]
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = cascade.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=4, minSize=(28, 28))
            if len(faces) == 0:
                out.append(m)
                continue
            x, y, w, h = max(faces, key=lambda r: int(r[2]) * int(r[3]))
            fcx = x + w * 0.5
            fcy = y + h * 0.42
            fx = max(-0.85, min(0.85, ((fw / 2.0) - fcx) / (fw / 2.0)))
            fy = max(-0.85, min(0.85, (fcy - (fh / 2.0)) / (fh / 2.0)))
            out.append(replace(m, focus_x=round(fx, 3), focus_y=round(fy, 3)))
    finally:
        cap.release()
    return out


def scan_naifu_zooms(
    draft_dir: Path,
    *,
    sensitivity: str = "medium",
    max_sec: float = 10.0,
    min_gap_sec: float | None = None,
    hold_until_pause: bool = True,
    director_mode: str = "smart",
    track_face: bool = True,
) -> tuple[list[ZoomMoment], float]:
    """Scan active draft timeline audio + words + speaker face coordinates with Naifu Director."""
    info = get_primary_video_info(draft_dir)
    media = info["media_path"]
    if not media or not media.exists():
        raise FileNotFoundError(f"Source media not found: {media}")

    words_file = media.with_suffix(".words.json")
    raw_words = json.loads(words_file.read_text(encoding="utf-8")) if words_file.exists() else []
    tl_words = _map_source_words_to_timeline(raw_words, info["segments"])
    pcm = _extract_timeline_pcm(media, info["segments"])
    moments, dur = detect_zoom_moments(
        str(media),
        words=tl_words,
        sensitivity=sensitivity,
        max_sec=max_sec,
        min_gap_sec=min_gap_sec,
        hold_until_pause=hold_until_pause,
        pcm_samples=pcm,
        director_mode=director_mode,
    )
    if track_face and moments:
        moments = _detect_face_focus_points(media, moments, info["segments"])
    return moments, dur


def _eval_zoom_kfs_at(kfs: list[ZoomKeyframe], t_sec: float) -> tuple[float, float, float, float]:
    if not kfs:
        return 1.0, 1.0, 0.0, 0.0
    if t_sec <= kfs[0].time_sec:
        k = kfs[0]
        return k.scale_x, k.scale_y, k.pos_x, k.pos_y
    if t_sec >= kfs[-1].time_sec:
        k = kfs[-1]
        return k.scale_x, k.scale_y, k.pos_x, k.pos_y
    for i in range(len(kfs) - 1):
        a, b = kfs[i], kfs[i + 1]
        if a.time_sec <= t_sec <= b.time_sec:
            if b.time_sec <= a.time_sec + 1e-6:
                return b.scale_x, b.scale_y, b.pos_x, b.pos_y
            f = (t_sec - a.time_sec) / (b.time_sec - a.time_sec)
            return (
                round(a.scale_x + (b.scale_x - a.scale_x) * f, 4),
                round(a.scale_y + (b.scale_y - a.scale_y) * f, 4),
                round(a.pos_x + (b.pos_x - a.pos_x) * f, 4),
                round(a.pos_y + (b.pos_y - a.pos_y) * f, 4),
            )
    return 1.0, 1.0, 0.0, 0.0


def apply_naifu_zooms(
    draft_dir: Path,
    moments: list[ZoomMoment],
    *,
    amount_pct: float = 115.0,
    ramp_sec: float = 0.45,
    escalation_pct: float = 8.0,
    style: str = "ramp",
    curve_profile: str = "Ease In-Out",
    axis_mode: str = "Uniform (X+Y)",
    focus_x: float = 0.0,
    focus_y: float = 0.0,
    camera_pull: bool = True,
    camera_pull_peak_pct: float = 128.0,
    camera_pull_sec: float = 2.2,
    director_mode: str = "smart",
    custom_handles: tuple[float, float] | None = None,
) -> list[dict[str, Any]]:
    """Write customized Naifu zoom & pan keyframes with CapCut speed graph curves."""
    info = get_primary_video_info(draft_dir)
    save_snapshot(draft_dir, "before_naifu_zoom")

    data = _load_draft_json(draft_dir)
    v_track = data["tracks"][info["track_index"]]
    total_dur = float(data.get("duration", 0)) / 1_000_000.0
    kfs = build_capcut_zoom_keyframes(
        moments,
        total_dur,
        amount_pct=amount_pct,
        ramp_sec=ramp_sec,
        escalation_pct=escalation_pct,
        style=style,
        curve_profile=curve_profile,
        axis_mode=axis_mode,
        focus_x=focus_x,
        focus_y=focus_y,
        camera_pull=camera_pull,
        camera_pull_peak_pct=camera_pull_peak_pct,
        camera_pull_sec=camera_pull_sec,
        director_mode=director_mode,
    )

    reframe_state_file = _backup_dir(draft_dir) / "reframe_state.json"
    reframe_state = json.loads(reframe_state_file.read_text(encoding="utf-8")) if reframe_state_file.exists() else {}
    seg_base_scales: dict[str, list[tuple[int, float]]] = {
        k: [(int(p[0]), float(p[1])) for p in v]
        for k, v in reframe_state.get("seg_scales", {}).items()
    }

    is_independent_axis = axis_mode in ("Horizontal (X only)", "Vertical (Y only)")
    has_pan = (axis_mode == "Pan + Zoom (Focus X/Y)") or (
        not seg_base_scales and any(abs(kf.pos_x) > 1e-4 or abs(kf.pos_y) > 1e-4 for kf in kfs)
    )

    applied_events: list[dict[str, Any]] = []
    seen_event_keys: set[tuple[int, str]] = set()
    for seg in v_track["segments"]:
        tl_start = seg["target_timerange"]["start"] / 1_000_000.0
        tl_dur = seg["target_timerange"]["duration"] / 1_000_000.0
        tl_end = tl_start + tl_dur
        tl_dur_us = int(seg["target_timerange"]["duration"])

        base_pts = seg_base_scales.get(seg["id"])
        base_kf_dict = {"keyframe_list": [{"time_offset": t, "values": [v]} for t, v in base_pts]} if base_pts else None

        def _base_at(t_us: int) -> float:
            return _eval_kf_list_at(base_kf_dict, t_us, 1.0) if base_kf_dict else 1.0

        sx_pts: list[tuple[int, float]] = []
        sy_pts: list[tuple[int, float]] = []
        px_pts: list[tuple[int, float]] = []
        py_pts: list[tuple[int, float]] = []

        interior = [kf for kf in kfs if tl_start < kf.time_sec < tl_end]
        sx0, sy0, px0, py0 = _eval_zoom_kfs_at(kfs, tl_start)
        sx1, sy1, px1, py1 = _eval_zoom_kfs_at(kfs, tl_end)
        active_span = bool(interior) or any(abs(v - 1.0) > 1e-3 for v in (sx0, sy0, sx1, sy1)) or any(
            abs(v) > 1e-3 for v in (px0, py0, px1, py1)
        )

        if active_span:
            b0 = _base_at(0)
            sx_pts.append((0, round(b0 * sx0, 4)))
            sy_pts.append((0, round(b0 * sy0, 4)))
            px_pts.append((0, px0))
            py_pts.append((0, py0))

            for kf in kfs:
                if tl_start <= kf.time_sec <= tl_end:
                    if kf.event_kind:
                        ev_key = (int(round(kf.time_sec * 1000)), kf.event_kind)
                        if ev_key not in seen_event_keys:
                            seen_event_keys.add(ev_key)
                            applied_events.append({"time": kf.time_sec, "kind": kf.event_kind, "reason": kf.event_kind})
                    if tl_start < kf.time_sec < tl_end:
                        t_us = int(round((kf.time_sec - tl_start) * 1_000_000))
                        b = _base_at(t_us)
                        sx_pts.append((t_us, round(b * kf.scale_x, 4)))
                        sy_pts.append((t_us, round(b * kf.scale_y, 4)))
                        px_pts.append((t_us, kf.pos_x))
                        py_pts.append((t_us, kf.pos_y))

            if tl_dur_us > 0:
                b1 = _base_at(tl_dur_us)
                sx_pts.append((tl_dur_us, round(b1 * sx1, 4)))
                sy_pts.append((tl_dur_us, round(b1 * sy1, 4)))
                px_pts.append((tl_dur_us, px1))
                py_pts.append((tl_dur_us, py1))

            drop_props = {"KFTypeScaleX", "KFTypeScaleY"}
            if has_pan:
                drop_props.update({"KFTypePositionX", "KFTypePositionY"})
            existing = [
                k for k in seg.get("common_keyframes", []) if k.get("property_type") not in drop_props
            ]
            existing.append(build_capcut_curved_kf_list("KFTypeScaleX", sx_pts, curve_profile, custom_handles=custom_handles))
            if is_independent_axis:
                existing.append(build_capcut_curved_kf_list("KFTypeScaleY", sy_pts, curve_profile, custom_handles=custom_handles))
                seg["uniform_scale"] = {"on": False, "value": 1.0}
            else:
                seg["uniform_scale"] = {"on": True, "value": 1.0}

            if has_pan:
                existing.append(build_capcut_curved_kf_list("KFTypePositionX", px_pts, curve_profile, custom_handles=custom_handles))
                existing.append(build_capcut_curved_kf_list("KFTypePositionY", py_pts, curve_profile, custom_handles=custom_handles))

            seg["common_keyframes"] = existing

    _save_draft_json(draft_dir, data)
    return applied_events


def list_draft_zoom_targets(draft_dir: Path) -> list[dict[str, Any]]:
    """Return active Text Captions & PNG/Graphic Overlays with exact timing and CapCut X/Y coordinates."""
    data = _load_draft_json(draft_dir)
    mats = data.get("materials", {})
    text_mats = {m.get("id"): m for m in mats.get("texts", []) if isinstance(m, dict) and m.get("id")}
    vid_mats = {m.get("id"): m for m in mats.get("videos", []) if isinstance(m, dict) and m.get("id")}
    targets: list[dict[str, Any]] = []

    for ti, trk in enumerate(data.get("tracks", [])):
        ttype = trk.get("type")
        tname = str(trk.get("name") or "")
        for seg in trk.get("segments") or []:
            tr = seg.get("target_timerange") or {}
            s_sec = round(int(tr.get("start", 0)) / 1_000_000.0, 2)
            e_sec = round(s_sec + max(0.1, int(tr.get("duration", 0)) / 1_000_000.0), 2)
            tfm = ((seg.get("clip") or {}).get("transform") or {})
            tx = round(float(tfm.get("x", 0.0)), 3)
            ty = round(float(tfm.get("y", 0.0)), 3)

            if ttype == "text":
                tmat = text_mats.get(seg.get("material_id"), {})
                txt = str(tmat.get("base_content") or "")
                if not txt:
                    try:
                        txt = str(json.loads(tmat.get("content") or "{}").get("text", ""))
                    except Exception:
                        pass
                txt = " ".join(txt.split()).strip()
                if txt:
                    targets.append({
                        "kind": "Caption",
                        "text": txt[:42],
                        "start_sec": s_sec,
                        "end_sec": e_sec,
                        "x": tx,
                        "y": ty,
                        "label": f'Caption: "{txt[:26]}" ({s_sec:.2f}s–{e_sec:.2f}s | x={tx:+.2f}, y={ty:+.2f})',
                    })
            elif ttype == "video" and (ti > 0 or tname == "studio_image_overlays") and tname != "subject_cutout_overlay":
                vmat = vid_mats.get(seg.get("material_id"), {})
                gname = str(vmat.get("material_name") or Path(str(vmat.get("path") or "Graphic")).name)
                targets.append({
                    "kind": "Graphic",
                    "text": gname[:42],
                    "start_sec": s_sec,
                    "end_sec": e_sec,
                    "x": tx,
                    "y": ty,
                    "label": f'Graphic: {gname[:26]} ({s_sec:.2f}s–{e_sec:.2f}s | x={tx:+.2f}, y={ty:+.2f})',
                })

    targets.sort(key=lambda t: t["start_sec"])
    return targets


def list_transition_names() -> list[str]:
    """Return available English CapCut transition names from pycapcut."""
    return [t.name for t in TransitionType if t.name.isascii() and t.name != "undefined"]


def apply_transitions_to_cuts(
    draft_dir: Path,
    transition_name: str | None,
    duration_ms: int = 350,
    *,
    clip_indices: list[int] | None = None,
) -> int:
    """Attach (or clear if transition_name is None) CapCut transitions after selected clips."""
    ttype = None
    if transition_name:
        if transition_name not in TransitionType.__members__:
            raise ValueError(f"Unknown CapCut transition: {transition_name!r}")
        ttype = TransitionType[transition_name]

    info = get_primary_video_info(draft_dir)
    data = _load_draft_json(draft_dir)
    segs = data["tracks"][info["track_index"]]["segments"]
    if len(segs) < 2:
        return 0
    target_set = set(range(max(0, len(segs) - 1))) if clip_indices is None else {
        i for i in clip_indices if 0 <= i < len(segs) - 1
    }
    if not target_set:
        return 0

    save_snapshot(draft_dir, "before_transitions")
    trans_mat = data.setdefault("materials", {}).setdefault("transitions", [])
    trans_ids = {t["id"] for t in trans_mat if isinstance(t, dict) and "id" in t}

    req_dur_us = max(100_000, int(duration_ms) * 1000)
    updated = 0

    for idx, seg in enumerate(segs[:-1]):
        if idx not in target_set:
            continue
        cur_dur = int((seg.get("target_timerange") or {}).get("duration", 0))
        nxt_dur = int((segs[idx + 1].get("target_timerange") or {}).get("duration", 0))
        eff_dur_us = min(req_dur_us, cur_dur, nxt_dur)
        refs = [r for r in seg.get("extra_material_refs", []) if r not in trans_ids]
        if ttype is not None and eff_dur_us >= 50_000:
            tr = Transition(ttype, duration=eff_dur_us)
            trans_mat.append(tr.export_json())
            refs.append(tr.global_id)
        seg["extra_material_refs"] = refs
        updated += 1

    _gc_unreferenced_materials(data)
    _save_draft_json(draft_dir, data)
    return updated


# ---------------------------------------------------------------------------
# Tool 4: Vibha Ramprakash claude-video-effects
# ---------------------------------------------------------------------------

def list_claude_effects() -> list[tuple[str, str]]:
    """Return [(fx_name, description)] from claude-video-effects/scripts/fx.py."""
    proc = subprocess.run(
        [str(VENV_PY), str(FX_SCRIPT), "--list"],
        capture_output=True,
        text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=False,
    )
    items: list[tuple[str, str]] = []
    for line in (proc.stdout or "").splitlines():
        line = line.strip()
        if "." not in line:
            continue
        parts = line.split(None, 2)
        if len(parts) >= 3 and parts[0].rstrip(".").isdigit():
            items.append((parts[1], parts[2]))
    return items


def preview_claude_effect_still(
    draft_dir: Path,
    effects_plan: list[dict[str, Any]],
    time_sec: float,
    *,
    output_width: int = 720,
) -> Path:
    """Render a fast single-frame PNG preview via claude-video-effects `--still` without altering draft."""
    if not effects_plan:
        raise ValueError("Add at least one effect to preview.")
    info = get_primary_video_info(draft_dir)
    media = info["media_path"]
    if not media or not media.exists():
        raise FileNotFoundError(f"Source media not found: {media}")

    bdir = _backup_dir(draft_dir)
    tmp_plan = bdir / "_still_preview_plan.json"
    out_png = bdir / "_still_preview.png"
    _atomic_write_text(tmp_plan, json.dumps({"effects": effects_plan}, indent=2))
    if out_png.exists():
        out_png.unlink()

    proc = subprocess.run(
        [
            str(VENV_PY),
            str(FX_SCRIPT),
            "--plan",
            str(tmp_plan),
            "--still",
            f"{max(0.0, float(time_sec)):.2f}",
            "--width",
            str(int(output_width)),
            str(media),
            str(out_png),
        ],
        capture_output=True,
        text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=False,
    )
    if proc.returncode != 0 or not out_png.exists():
        raise RuntimeError(f"claude-video-effects --still preview failed:\n{proc.stderr or proc.stdout}")
    return out_png


FREE_CAPCUT_NATIVE_EFFECTS: dict[str, tuple[str, Any]] = {
    "[Face] Pop Out": ("character", VideoCharacterEffectType.Pop_Out),
    "[Face] Halo Aura I": ("character", VideoCharacterEffectType.光环_I),
    "[Face] Halo Aura II": ("character", VideoCharacterEffectType.光环_II),
    "[Face] Voice Beat Wave": ("character", VideoCharacterEffectType.声波),
    "[Face] Clone Split": ("character", VideoCharacterEffectType.分身),
    "[Face] People Flash": ("character", VideoCharacterEffectType.人影爆闪),
    "[Face] Center Axis Spin": ("character", VideoCharacterEffectType.中轴旋转),
    "[Face] Tyndall Light Rays": ("character", VideoCharacterEffectType.丁达尔效应),
    "[Face] CRASH Impact": ("character", VideoCharacterEffectType.CRASH),
    "[Scene] Beat Shots": ("scene", VideoSceneEffectType.Beat_Shots),
    "[Scene] Spinning Focus": ("scene", VideoSceneEffectType.Spinning_Focus),
    "[Scene] Shaky Dolly": ("scene", VideoSceneEffectType.Shaky_Dolly),
    "[Scene] Slit Lighting": ("scene", VideoSceneEffectType.Slit_Lighting),
    "[Scene] Kirakira Sparkle": ("scene", VideoSceneEffectType.kirakira),
    "[Scene] Flickery Shots": ("scene", VideoSceneEffectType.Flickery_Shots),
    "[Scene] 3D Dynamic Camera": ("scene", VideoSceneEffectType._3D运镜),
}


def add_native_capcut_effect_to_draft(
    draft_dir: Path,
    effect_key: str,
    start_sec: float,
    end_sec: float,
    *,
    track_name: str = "studio_capcut_effects",
) -> dict[str, Any]:
    """Attach a 100% free native CapCut Character/Face-Tracked or Scene EffectSegment onto an editable effect track."""
    spec = FREE_CAPCUT_NATIVE_EFFECTS.get(effect_key)
    if spec is None:
        try:
            import capcut_catalog as cat
            resolved = cat.resolve_effect(effect_key)
            if isinstance(resolved, tuple) and len(resolved) == 2:
                spec = (str(resolved[0]), resolved[1])
            elif resolved is not None:
                _kind = "character" if isinstance(resolved, VideoCharacterEffectType) else "scene"
                spec = (_kind, resolved)
        except Exception:
            spec = None
    if spec is None:
        raise ValueError(f"Unknown free CapCut effect key: {effect_key!r}")
    _kind, eff_enum = spec
    s_us = int(round(max(0.0, float(start_sec)) * 1_000_000))
    d_us = int(round(max(0.15, float(end_sec) - float(start_sec)) * 1_000_000))

    save_snapshot(draft_dir, "before_native_fx")
    data = _load_draft_json(draft_dir)

    eseg = EffectSegment(eff_enum, trange(s_us, d_us))
    mats = data.setdefault("materials", {})
    mats.setdefault("video_effects", []).append(eseg.effect_inst.export_json())
    seg_json = eseg.export_json()
    seg_json["render_index"] = 12000

    trk = _ensure_non_overlapping_track(data, track_name, "effect", s_us, d_us)
    trk["segments"].append(seg_json)
    _save_draft_json(draft_dir, data)
    return {"effect": effect_key, "kind": _kind, "start_sec": round(s_us / 1_000_000.0, 2), "end_sec": round((s_us + d_us) / 1_000_000.0, 2)}


def clear_native_capcut_effects(draft_dir: Path) -> int:
    save_snapshot(draft_dir, "before_clear_native_fx")
    data = _load_draft_json(draft_dir)
    before = len(data.get("tracks", []))
    data["tracks"] = [t for t in data.get("tracks", []) if t.get("name") != "studio_capcut_effects"]
    _gc_unreferenced_materials(data)
    _save_draft_json(draft_dir, data)
    return before - len(data["tracks"])


def _extract_timeline_window_mp4(
    info: dict[str, Any],
    slice_start: float,
    slice_end: float,
    out_mp4: Path,
    *,
    output_width: int = 1080,
) -> bool:
    """Extract an exact timeline window [slice_start, slice_end] from active draft video segments."""
    media = Path(str(info.get("media_path") or ""))
    if not media.exists():
        return False
    segs = info.get("segments") or []
    parts: list[tuple[float, float]] = []
    for seg in segs:
        t0 = float(seg.get("tl_start", 0.0))
        t1 = float(seg.get("tl_end", t0 + 1.0))
        if t1 <= slice_start + 0.01 or t0 >= slice_end - 0.01:
            continue
        ov0 = max(t0, slice_start)
        ov1 = min(t1, slice_end)
        spd = max(0.25, float(seg.get("speed", 1.0) or 1.0))
        src0 = float(seg.get("src_start", 0.0)) + (ov0 - t0) * spd
        src1 = src0 + (ov1 - ov0) * spd
        if src1 > src0 + 0.02:
            parts.append((src0, src1))
    if not parts:
        dur = max(0.2, slice_end - slice_start)
        parts = [(max(0.0, slice_start), max(0.0, slice_start) + dur)]

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    if len(parts) == 1:
        s0, s1 = parts[0]
        cmd = [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-ss", f"{s0:.3f}", "-t", f"{max(0.15, s1 - s0):.3f}",
            "-i", str(media),
            "-vf", f"scale='if(lte(iw,ih),{int(output_width)},-2)':'if(gt(iw,ih),{int(output_width)},-2)'",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p", "-an",
            str(out_mp4),
        ]
    else:
        filt = []
        maps = []
        for idx_p, (s0, s1) in enumerate(parts):
            filt.append(f"[0:v]trim=start={s0:.3f}:end={s1:.3f},setpts=PTS-STARTPTS[v{idx_p}]")
            maps.append(f"[v{idx_p}]")
        fstr = ";".join(filt) + f";{''.join(maps)}concat=n={len(parts)}:v=1:a=0,scale='if(lte(iw,ih),{int(output_width)},-2)':'if(gt(iw,ih),{int(output_width)},-2)'[vout]"
        cmd = [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(media),
            "-filter_complex", fstr, "-map", "[vout]",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p",
            str(out_mp4),
        ]
    proc = subprocess.run(cmd, capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), check=False)
    return proc.returncode == 0 and out_mp4.exists() and out_mp4.stat().st_size > 1000


CARD_EDITABLE_FX = {
    "orbit",
    "carousel-spin",
    "fan-build",
    "place-in-grid",
    "phone-fan",
    "noise",
    "logo-pop",
    "timeline",
    "profile-wall",
    "broll-split",
}

def _append_native_approximate_fx_layers(
    data: dict[str, Any], item: dict[str, Any], route: dict[str, Any], route_index: int
) -> None:
    """Append one non-overlapping-per-track filter/effect pair to an in-memory draft."""
    s_t = max(0.0, float(item.get("start", 0.0)))
    e_t = max(s_t + 0.15, float(item.get("end", s_t + 2.0)))
    s_us = int(round(s_t * 1_000_000))
    d_us = int(round((e_t - s_t) * 1_000_000))
    materials = data.setdefault("materials", {})

    intensity = float(item.get("intensity", 0.72) or 0.72)
    intensity = min(1.0, intensity / 100.0) if intensity > 1.0 else max(0.0, min(1.0, intensity))
    route_key = f"{route_index}_{uuid.uuid4().hex[:8]}"
    fseg = cc.FilterSegment(route["filter_enum"], trange(s_us, d_us), intensity)
    materials.setdefault("effects", []).append(fseg.material.export_json())
    fseg_json = fseg.export_json()
    fseg_json["render_index"] = 11000
    _ensure_named_track(data, f"studio_claude_native_filter_{route_key}", "filter")["segments"].append(fseg_json)

    eseg = EffectSegment(route["scene_effect_enum"], trange(s_us, d_us))
    materials.setdefault("video_effects", []).append(eseg.effect_inst.export_json())
    eseg_json = eseg.export_json()
    eseg_json["render_index"] = 12000
    _ensure_named_track(data, f"studio_claude_native_effect_{route_key}", "effect")["segments"].append(eseg_json)


def clear_claude_effects_from_draft(draft_dir: Path) -> int:
    """Remove all Studio-added Claude FX, photo deck, and photo text tracks cleanly."""
    save_snapshot(draft_dir, "before_clear_claude_fx")
    data = _load_draft_json(draft_dir)
    before = len(data.get("tracks", []))
    data["tracks"] = [
        t
        for t in data.get("tracks", [])
        if not (
            str(t.get("name") or "") == "studio_claude_fx"
            or str(t.get("name") or "").startswith("studio_fx_")
            or str(t.get("name") or "").startswith("studio_claude_native_")
            or str(t.get("name") or "") == "subject_cutout_overlay"
        )
    ]
    _gc_unreferenced_materials(data)
    _save_draft_json(draft_dir, data)
    return before - len(data["tracks"])


def _resolve_card_photo_specs(
    draft_dir: Path,
    info: dict[str, Any],
    item: dict[str, Any],
) -> list[dict[str, str]]:
    """Resolve ordered [{path, text}] photo card specs from explicit cards, images folder, or fallback video frames."""
    specs: list[dict[str, str]] = []
    raw_cards = item.get("cards")
    if isinstance(raw_cards, list):
        for entry in raw_cards:
            if isinstance(entry, dict):
                p = Path(str(entry.get("path") or "").strip())
                txt = str(entry.get("text") or "").strip()
            else:
                p = Path(str(entry).strip())
                txt = ""
            if p.exists() and p.is_file():
                specs.append({"path": str(p.resolve()), "text": txt})

    if not specs:
        img_dir_s = str(item.get("images") or "").strip()
        raw_texts = item.get("card_texts") if isinstance(item.get("card_texts"), list) else []
        if img_dir_s and Path(img_dir_s).is_dir():
            files = [
                p
                for p in sorted(Path(img_dir_s).iterdir())
                if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
            ]
            for idx, p in enumerate(files):
                txt = str(raw_texts[idx] or "").strip() if idx < len(raw_texts) else ""
                specs.append({"path": str(p.resolve()), "text": txt})

    if not specs:
        # Fallback: sample 4 crisp frames from primary media so empty decks still create editable clips
        media = info.get("media_path")
        if media and Path(media).exists():
            import cv2

            card_dir = ROOT / "output" / draft_dir.name / "fx_cards"
            card_dir.mkdir(parents=True, exist_ok=True)
            cap = cv2.VideoCapture(str(media))
            if cap.isOpened():
                total_f = max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 30))
                raw_texts = item.get("card_texts") if isinstance(item.get("card_texts"), list) else []
                for idx in range(4):
                    f_pos = int(total_f * (idx + 0.5) / 4.0)
                    cap.set(cv2.CAP_PROP_POS_FRAMES, f_pos)
                    ok, frm = cap.read()
                    if ok and frm is not None:
                        out_p = card_dir / f"auto_card_{idx + 1}.jpg"
                        cv2.imwrite(str(out_p), frm)
                        txt = str(raw_texts[idx] or "").strip() if idx < len(raw_texts) else ""
                        specs.append({"path": str(out_p.resolve()), "text": txt})
                cap.release()
    return specs


def _sample_card_fx_motion(
    fx_name: str,
    card_idx: int,
    total_cards: int,
    lt: float,
    dur: float,
    face_cx: float,
    face_cy: float,
    head_ry: float,
    item: dict[str, Any],
) -> tuple[float, float, float, float, float, float, float]:
    """Return (x_cc, y_cc, sx_mult, sy_mult, rot_deg, alpha, depth) at local time lt in [0..dur].

    depth < 0 means behind the speaker; depth >= 0 means in front of the speaker.
    """
    def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
        return max(lo, min(hi, v))

    def _ease_out(x: float) -> float:
        x = _clamp(x)
        return 1.0 - (1.0 - x) ** 3

    def _ease_back(x: float) -> float:
        x = _clamp(x)
        s = 1.7
        x -= 1.0
        return x * x * ((s + 1.0) * x + s) + 1.0

    fade_in = _clamp(lt / 0.15)
    fade_out = _clamp((dur - lt) / 0.25)
    alpha = _clamp(fade_in * fade_out)

    if fx_name == "carousel-spin":
        turns = float(item.get("turns", 1.1) or 1.1)
        speed_mult = float(item.get("speed", 1.0) or 1.0)
        p = _clamp(lt / max(0.1, dur))
        spin = turns * speed_mult * 2.0 * math.pi * (1.0 - (1.0 - p) ** 2.4)
        th = card_idx * 2.0 * math.pi / max(1, total_cards) + spin
        intro = _ease_out(lt / 0.45)
        depth = math.cos(th)
        rx_cc = 0.78 * intro
        ry_cc = 0.14
        x_cc = _clamp(face_cx + rx_cc * math.sin(th), -0.95, 0.95)
        y_cc = _clamp((face_cy - 0.18) - ry_cc * depth, -0.88, 0.88)
        depth_scale = (0.74 + 0.30 * (depth + 1.0) * 0.5) * (0.5 + 0.5 * intro)
        sx_mult = depth_scale * max(0.16, abs(math.cos(th)) ** 0.55)
        sy_mult = depth_scale
        return x_cc, y_cc, sx_mult, sy_mult, 0.0, _clamp(alpha * (0.85 + 0.15 * depth)), depth

    if fx_name == "fan-build":
        t0 = 0.055 * card_idx
        if lt < t0:
            return face_cx, face_cy, 0.4, 0.4, -95.0, 0.0, -1.0
        _q, ang = fan_build_curve(card_idx, total_cards, lt)
        rad = math.radians(ang)
        R = max(0.42, head_ry * 2.1)
        x_cc = _clamp(face_cx + R * math.sin(rad), -0.92, 0.92)
        y_cc = _clamp((face_cy - 0.04) + R * math.cos(rad) * 0.85, -0.85, 0.85)
        return x_cc, y_cc, 1.0, 1.0, -ang, alpha, -1.0

    if fx_name == "place-in-grid":
        cols = min(3, max(2, int(math.ceil(math.sqrt(max(1, total_cards))))))
        rows = max(1, int(math.ceil(total_cards / cols)))
        r = card_idx // cols
        c_i = card_idx % cols
        dx = (c_i - (cols - 1) / 2.0) * 0.58
        dy = ((rows - 1) / 2.0 - r) * 0.48
        t0 = 0.06 * card_idx
        if lt < t0:
            return dx, dy - 0.08, 0.5, 0.5, 0.0, 0.0, 1.0
        k = _ease_back((lt - t0) / 0.25)
        sc = 0.72 + 0.28 * k
        return _clamp(dx, -0.88, 0.88), _clamp(dy, -0.82, 0.82), sc, sc, 0.0, _clamp(_clamp((lt - t0) / 0.10) * fade_out), 1.0

    if fx_name == "phone-fan":
        offset = card_idx - (total_cards - 1) / 2.0
        q = _ease_back((lt - 0.12 - 0.06 * card_idx) / 0.38)
        x_cc = _clamp(face_cx * 0.4 + offset * 0.36 * q, -0.90, 0.90)
        y_cc = _clamp(-0.34 - (offset * offset) * 0.04 * q, -0.85, 0.65)
        rot_deg = offset * 10.0 * q
        return x_cc, y_cc, 0.92, 0.92, rot_deg, _clamp(_clamp((lt - 0.12) / 0.12) * fade_out), 1.0

    if fx_name == "noise":
        import random

        rnd = random.Random(7 + card_idx * 13)
        tx = rnd.uniform(-0.68, 0.68)
        ty = rnd.uniform(-0.15, 0.62)
        trot = rnd.uniform(-7.0, 7.0)
        t0 = card_idx * 0.20
        if lt < t0:
            return tx, ty, 0.6, 0.6, trot, 0.0, -1.0
        k = _ease_back((lt - t0) / 0.25)
        sc = 0.6 + 0.4 * k
        return tx, ty, sc, sc, trot, _clamp(_clamp((lt - t0) / 0.08) * fade_out), -1.0

    if fx_name == "logo-pop":
        t0 = 0.08 * card_idx
        if lt < t0:
            return 0.0, 0.0, 0.2, 0.2, 0.0, 0.0, 1.0
        k = _ease_back((lt - t0) / 0.28)
        col = card_idx - (total_cards - 1) / 2.0
        x_cc = _clamp(col * (0.48 if total_cards <= 4 else 0.34), -0.88, 0.88)
        y_cc = _clamp(face_cy + 0.10 + (0.06 if card_idx % 2 == 0 else -0.06), -0.78, 0.78)
        sc = 0.45 + 0.62 * k
        rot_deg = -4.0 if card_idx % 2 == 0 else 4.0
        return x_cc, y_cc, sc, sc, rot_deg, _clamp(_clamp((lt - t0) / 0.08) * fade_out), 1.0

    if fx_name == "timeline":
        frac = lt / max(0.2, dur)
        slot = (card_idx / max(1, total_cards))
        x_cc = _clamp(0.88 - ((frac + slot) % 1.15) * 1.6, -0.92, 0.92)
        y_cc = _clamp(-0.18 + 0.18 * math.sin((card_idx + frac * 3.0)), -0.78, 0.65)
        sc = 0.86 + 0.16 * (1.0 - min(1.0, abs(x_cc)))
        return x_cc, y_cc, sc, sc, 0.0, alpha, 1.0

    if fx_name == "profile-wall":
        cols = min(3, max(2, total_cards))
        r = card_idx // cols
        c = card_idx % cols
        t0 = 0.07 * card_idx
        q = _ease_out((lt - t0) / 0.32)
        x_cc = _clamp((c - (cols - 1) / 2.0) * 0.56, -0.88, 0.88)
        y_cc = _clamp(0.42 - r * 0.52 + (1.0 - q) * -0.18, -0.82, 0.82)
        sc = 0.74 + 0.20 * q
        return x_cc, y_cc, sc, sc, 0.0, _clamp(_clamp((lt - t0) / 0.10) * fade_out), 1.0

    if fx_name == "broll-split":
        q = _ease_out(lt / 0.30)
        is_top = card_idx % 2 == 0
        x_cc = _clamp((-0.42 if is_top else 0.42) * q, -0.88, 0.88)
        y_cc = _clamp(0.28 if is_top else -0.28, -0.82, 0.82)
        sc = 0.82 + 0.18 * q
        return x_cc, y_cc, sc, sc, 0.0, alpha, 1.0

    # Default & 'orbit': smooth elliptical orbit around speaker
    speed = float(item.get("speed", 1.9) or 1.9)
    intro = _ease_out(lt / 0.40)
    th = card_idx * 2.0 * math.pi / max(1, total_cards) + lt * speed
    depth = math.sin(th)
    rx_cc = 0.72 * intro
    ry_cc = max(0.20, head_ry * 1.45)
    x_cc = _clamp(face_cx + rx_cc * math.cos(th), -0.92, 0.92)
    y_cc = _clamp((face_cy - 0.14) - ry_cc * math.sin(th), -0.88, 0.88)
    sc = (0.78 + 0.24 * (depth + 1.0) * 0.5) * (0.5 + 0.5 * intro)
    rot_deg = 6.0 * math.cos(th)
    return x_cc, y_cc, sc, sc, rot_deg, alpha, depth


def _ensure_named_track(data: dict[str, Any], name: str, trk_type: str) -> dict[str, Any]:
    trk = next((t for t in data.get("tracks", []) if t.get("type") == trk_type and t.get("name") == name), None)
    if trk is None:
        trk = {
            "attribute": 0 if trk_type != "effect" else 0,
            "flag": 2 if trk_type == "video" else (1 if trk_type == "text" else 0),
            "id": uuid.uuid4().hex,
            "is_default_name": False,
            "name": name,
            "segments": [],
            "type": trk_type,
        }
        data.setdefault("tracks", []).append(trk)
    return trk


def _ensure_non_overlapping_track(
    data: dict[str, Any],
    base_name: str,
    trk_type: str,
    start_us: int,
    dur_us: int,
) -> dict[str, Any]:
    """Return `base_name` (or `base_name_N`) where [start_us, start_us + dur_us) does not overlap existing segments."""
    end_us = int(start_us) + max(1, int(dur_us))
    for suffix_idx in range(1, 100):
        cand_name = base_name if suffix_idx == 1 else f"{base_name}_{suffix_idx}"
        trk = _ensure_named_track(data, cand_name, trk_type)
        overlaps = False
        for seg in trk.get("segments") or []:
            tr = seg.get("target_timerange") or {}
            s0 = int(tr.get("start", 0))
            e0 = s0 + int(tr.get("duration", 0))
            if e0 > start_us + 10_000 and s0 < end_us - 10_000:
                overlaps = True
                break
        if not overlaps:
            return trk
    return _ensure_named_track(data, f"{base_name}_{uuid.uuid4().hex[:4]}", trk_type)


def _prerender_styled_card_png(
    draft_dir: Path,
    img_path: str,
    card_idx: int,
    item: dict[str, Any],
) -> str:
    """Pre-render a card's custom ratio/fit/backing/corners/outline/shadow to PNG so CapCut layers keep styling."""
    card_ratio = float(item.get("card_ratio", 9 / 16) or (9 / 16))
    card_fit = str(item.get("card_fit") or "fill").lower()
    card_bg = str(item.get("card_background") or "transparent").lower()
    card_radius = float(item.get("card_radius", item.get("card_corner", 0.07)) or 0.07)
    outline_w = int(item.get("card_outline_width", 2) if item.get("card_outline_width") is not None else 2)
    add_shadow = bool(item.get("card_shadow", True))

    needs_custom = (
        abs(card_ratio - (9 / 16)) > 0.001
        or card_fit != "fill"
        or card_bg != "transparent"
        or abs(card_radius - 0.07) > 0.001
        or outline_w != 2
        or not add_shadow
    )
    if not needs_custom:
        return img_path

    import hashlib
    from PIL import Image, ImageDraw, ImageFilter

    src_p = Path(img_path)
    sig = hashlib.sha1(
        f"{src_p}|{src_p.stat().st_mtime_ns if src_p.exists() else 0}|{card_ratio:.3f}|{card_fit}|{card_bg}|{card_radius:.3f}|{outline_w}|{item.get('card_outline_color')}|{add_shadow}".encode("utf-8")
    ).hexdigest()[:12]
    out_dir = ROOT / "output" / draft_dir.name / "fx_cards"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_png = out_dir / f"styled_card_{card_idx + 1}_{sig}.png"
    if out_png.is_file():
        return str(out_png.resolve())

    w = 720
    ratio = max(0.25, min(2.4, card_ratio))
    h = max(1, int(round(w / ratio)))
    col_hex = str(item.get("color") or "#FFD60A").strip().lstrip("#")
    accent_rgb = tuple(int(col_hex[j:j + 2], 16) for j in (0, 2, 4)) if len(col_hex) == 6 else (255, 214, 10)
    if card_bg == "dark":
        bg_rgba = (18, 20, 26, 255)
    elif card_bg == "light":
        bg_rgba = (246, 246, 248, 255)
    elif card_bg == "accent":
        bg_rgba = accent_rgb + (255,)
    elif card_bg.startswith("#") and len(card_bg.lstrip("#")) == 6:
        c2 = card_bg.lstrip("#")
        bg_rgba = (int(c2[0:2], 16), int(c2[2:4], 16), int(c2[4:6], 16), 255)
    else:
        bg_rgba = (0, 0, 0, 0)

    im = Image.open(src_p).convert("RGB")
    sw, sh = im.size
    if card_fit == "fit":
        sc = min(w / sw, h / sh)
        resized = im.resize((max(1, int(sw * sc)), max(1, int(sh * sc))), Image.LANCZOS).convert("RGBA")
        canvas = Image.new("RGBA", (w, h), bg_rgba)
        canvas.alpha_composite(resized, ((w - resized.width) // 2, (h - resized.height) // 2))
        src_rgba = canvas
    else:
        sc = max(w / sw, h / sh)
        resized = im.resize((max(w, int(sw * sc)), max(h, int(sh * sc))), Image.LANCZOS)
        left, top = (resized.width - w) // 2, (resized.height - h) // 2
        src_rgba = resized.crop((left, top, left + w, top + h)).convert("RGBA")

    rad = int(w * max(0.0, min(0.35, card_radius)))
    if rad > 0:
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], rad, fill=255)
        src_rgba.putalpha(mask)

    if outline_w > 0:
        oc_hex = str(item.get("card_outline_color") or "").strip().lstrip("#")
        outline_rgba = (int(oc_hex[0:2], 16), int(oc_hex[2:4], 16), int(oc_hex[4:6], 16), 220) if len(oc_hex) == 6 else (0, 0, 0, 120)
        ImageDraw.Draw(src_rgba).rounded_rectangle([0, 0, w - 1, h - 1], rad, outline=outline_rgba, width=max(1, outline_w * 2))

    if add_shadow:
        blur = max(8, w // 18)
        dy = w // 24
        pad = blur * 2 + dy
        out_im = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
        a_ch = src_rgba.split()[3].point(lambda v: v * 150 // 255)
        sh_im = Image.new("RGBA", (w, h), (0, 0, 0, 255))
        sh_im.putalpha(a_ch)
        out_im.paste(sh_im, (pad, pad + dy), sh_im)
        out_im = out_im.filter(ImageFilter.GaussianBlur(blur))
        out_im.alpha_composite(src_rgba, (pad, pad))
        src_rgba = out_im

    src_rgba.save(out_png, format="PNG")
    return str(out_png.resolve())


def _apply_editable_card_fx_to_draft(
    draft_dir: Path,
    data: dict[str, Any],
    info: dict[str, Any],
    item: dict[str, Any],
    *,
    anchors: list[Any] | None = None,
    out_segment_ids: list[str] | None = None,
) -> int:
    """Create individual keyframed CapCut photo clips + linked editable TextSegments for revolving/card FX."""
    fx_name = str(item.get("fx") or "orbit").lower()
    s_t = max(0.0, float(item.get("start", 0.0)))
    e_t = max(s_t + 0.3, float(item.get("end", s_t + 3.0)))
    dur = e_t - s_t

    photo_specs = _resolve_card_photo_specs(draft_dir, info, item)
    if not photo_specs:
        return 0

    K = int(item.get("count") or (13 if fx_name == "fan-build" else len(photo_specs)))
    K = max(1, min(13 if fx_name == "fan-build" else 12, K))
    behind_person = bool(item.get("behind_person", True)) and fx_name in ("orbit", "carousel-spin", "fan-build", "noise")
    relativity_scale = max(0.35, min(2.4, float(item.get("relativity_scale", 1.0) or 1.0)))
    master_size = max(0.25, min(3.0, float(item.get("master_size", 1.0) or 1.0)))
    size_mult = max(0.25, min(3.5, relativity_scale * master_size))
    target_w_frac = float(item.get("size", 0.24 if fx_name in ("orbit", "fan-build") else 0.28) or 0.24) * size_mult
    raw_target = item.get("target_anchor")
    custom_anchor: tuple[float, float] | None = None
    if isinstance(raw_target, (list, tuple)) and len(raw_target) >= 2:
        try:
            custom_anchor = (
                max(-0.85, min(0.85, float(raw_target[0]))),
                max(-0.85, min(0.85, float(raw_target[1]))),
            )
        except Exception:
            custom_anchor = None
    col_hex = str(item.get("color") or "#FFD60A")
    col_unit = tuple(_hex_to_rgb_unit(col_hex))

    canvas_cfg = data.get("canvas_config") or {}
    cw = float(canvas_cfg.get("width") or info.get("width") or 1080)
    ch = float(canvas_cfg.get("height") or info.get("height") or 1920)

    def _face_at(t_abs: float) -> tuple[float, float, float]:
        if custom_anchor is not None:
            base_rx = max(0.14, 0.22 * size_mult)
            if anchors:
                best = min(anchors, key=lambda a: abs(float(getattr(a, "t_sec", 0.0)) - t_abs))
                if getattr(best, "has_face", False):
                    base_rx = max(0.14, abs(float(best.head_top_y) - float(best.shoulder_y)) * 0.75 * size_mult)
            return custom_anchor[0], custom_anchor[1], base_rx
        if anchors:
            best = min(anchors, key=lambda a: abs(float(getattr(a, "t_sec", 0.0)) - t_abs))
            if getattr(best, "has_face", False):
                fx_c = max(-0.55, min(0.55, float(best.head_cx)))
                fy_c = max(-0.35, min(0.65, float(best.head_top_y) - 0.16))
                h_ry = max(0.16, abs(float(best.head_top_y) - float(best.shoulder_y)) * 0.75 * size_mult)
                return fx_c, fy_c, h_ry
        return 0.0, 0.18, round(0.22 * size_mult, 4)

    # Pre-sample full trajectory at 0.10s steps so segments & text share exact smooth motion
    step_s = 0.10
    n_steps = max(2, int(round(dur / step_s)) + 1)
    t_locals = [round(min(dur, k * dur / max(1, n_steps - 1)), 4) for k in range(n_steps)]
    mats = data.setdefault("materials", {})
    use_non_uniform = fx_name == "carousel-spin"
    created_segments = 0

    for card_i in range(K):
        spec = photo_specs[card_i % len(photo_specs)]
        img_path = _prerender_styled_card_png(draft_dir, spec["path"], card_i, item)
        card_text = spec["text"].strip()

        vmat_probe = cc.VideoMaterial(img_path)
        iw = max(1.0, float(getattr(vmat_probe, "width", 1080) or 1080))
        ih = max(1.0, float(getattr(vmat_probe, "height", 1080) or 1080))
        fit_to_canvas = min(cw / iw, ch / ih)
        fitted_w = iw * fit_to_canvas
        fitted_h = ih * fit_to_canvas
        base_scale = (target_w_frac * cw) / max(1.0, fitted_w)
        base_half_h_cc = (fitted_h * base_scale) / max(1.0, ch)

        samples: list[dict[str, float]] = []
        card_adjustments = item.get("card_transforms") or {}
        card_transform = card_adjustments.get(str(card_i)) or {}
        card_dx = max(-1.0, min(1.0, float(card_transform.get("x", 0.0))))
        card_dy = max(-1.0, min(1.0, float(card_transform.get("y", 0.0))))
        card_scale = max(0.25, min(3.0, float(card_transform.get("scale", 1.0))))
        card_rotation = max(-180.0, min(180.0, float(card_transform.get("rotation", 0.0))))
        time_scale = max(0.25, min(4.0, float(item.get("time_scale", 1.0) or 1.0)))
        time_curve = str(item.get("time_curve", "linear") or "linear")
        for lt in t_locals:
            fcx, fcy, hry = _face_at(s_t + lt)
            progress = max(0.0, min(1.0, lt / max(0.05, dur)))
            motion_lt = dur * time_scale * temporal_progress(progress, time_curve)
            x_cc, y_cc, sx_m, sy_m, rot_d, al, depth = _sample_card_fx_motion(
                fx_name, card_i, K, motion_lt, dur * time_scale, fcx, fcy, hry, item
            )
            # Direct-manipulation edits are offsets from the generated motion path:
            # they preserve the effect animation while moving/scaling/rotating the chosen card.
            x_cc = max(-0.98, min(0.98, x_cc + card_dx))
            y_cc = max(-0.98, min(0.98, y_cc + card_dy))
            sx_m *= card_scale
            sy_m *= card_scale
            rot_d += card_rotation
            samples.append(
                {
                    "lt": lt,
                    "x": round(x_cc, 4),
                    "y": round(y_cc, 4),
                    "sx": round(base_scale * sx_m, 4),
                    "sy": round(base_scale * sy_m, 4),
                    "tsy": round(sy_m, 4),
                    "rot": round(rot_d, 2),
                    "alpha": round(al, 3),
                    "depth": depth,
                    "ty": round(max(-0.92, min(0.92, y_cc - base_half_h_cc * sy_m - 0.045)), 4),
                }
            )

        # Group contiguous intervals by depth layer (behind vs front) when behind_person is active
        runs: list[tuple[bool, list[dict[str, float]]]] = []
        if behind_person:
            cur_behind = samples[0]["depth"] < 0
            cur_list = [samples[0]]
            for smp in samples[1:]:
                b_flag = smp["depth"] < 0
                if b_flag == cur_behind:
                    cur_list.append(smp)
                else:
                    # Include boundary sample for seamless handoff, only keep run if >= 0.08s
                    if cur_list[-1]["lt"] - cur_list[0]["lt"] >= 0.08:
                        runs.append((cur_behind, cur_list + [smp]))
                    cur_behind = b_flag
                    cur_list = [smp]
            if cur_list and cur_list[-1]["lt"] - cur_list[0]["lt"] >= 0.08:
                runs.append((cur_behind, cur_list))
        else:
            runs.append((False, samples))

        for is_behind, run_pts in runs:
            r_start_lt = run_pts[0]["lt"]
            r_end_lt = run_pts[-1]["lt"]
            if r_end_lt - r_start_lt < 0.08:
                continue
            seg_s_us = int(round((s_t + r_start_lt) * 1_000_000))
            seg_d_us = max(80_000, int(round((r_end_lt - r_start_lt) * 1_000_000)))

            imat = cc.VideoMaterial(img_path)
            p0 = run_pts[0]
            iseg = cc.VideoSegment(
                imat,
                trange(seg_s_us, seg_d_us),
                clip_settings=ClipSettings(
                    alpha=p0["alpha"],
                    rotation=p0["rot"],
                    scale_x=p0["sx"],
                    scale_y=p0["sy"],
                    transform_x=p0["x"],
                    transform_y=p0["y"],
                ),
            )
            mats.setdefault("videos", []).append(imat.export_json())
            mats.setdefault("speeds", []).append(iseg.speed.export_json())
            iseg_json = iseg.export_json()
            iseg_json["uniform_scale"] = {"on": not use_non_uniform, "value": 1.0}

            px_pts = [(int(round((pt["lt"] - r_start_lt) * 1_000_000)), pt["x"]) for pt in run_pts]
            py_pts = [(int(round((pt["lt"] - r_start_lt) * 1_000_000)), pt["y"]) for pt in run_pts]
            sx_pts = [(int(round((pt["lt"] - r_start_lt) * 1_000_000)), pt["sx"]) for pt in run_pts]
            sy_pts = [(int(round((pt["lt"] - r_start_lt) * 1_000_000)), pt["sy"]) for pt in run_pts]
            rot_pts = [(int(round((pt["lt"] - r_start_lt) * 1_000_000)), pt["rot"]) for pt in run_pts]
            al_pts = [(int(round((pt["lt"] - r_start_lt) * 1_000_000)), pt["alpha"]) for pt in run_pts]

            kf_list = [
                _build_kf_list_dict(KeyframeProperty.position_x, px_pts),
                _build_kf_list_dict(KeyframeProperty.position_y, py_pts),
                _build_kf_list_dict(KeyframeProperty.scale_x, sx_pts),
                _build_kf_list_dict(KeyframeProperty.rotation, rot_pts),
                _build_kf_list_dict(KeyframeProperty.alpha, al_pts),
            ]
            if use_non_uniform:
                kf_list.append(_build_kf_list_dict(KeyframeProperty.scale_y, sy_pts))
            iseg_json["common_keyframes"] = kf_list

            if behind_person:
                trk_name = f"studio_fx_photo_{card_i + 1}_{'behind' if is_behind else 'front'}"
                iseg_json["render_index"] = (14200 + card_i) if is_behind else (14700 + card_i)
            else:
                trk_name = f"studio_fx_photo_{card_i + 1}"
                iseg_json["render_index"] = 14600 + card_i
            _ensure_non_overlapping_track(data, trk_name, "video", seg_s_us, seg_d_us)["segments"].append(iseg_json)
            if out_segment_ids is not None and iseg_json.get("id"):
                out_segment_ids.append(str(iseg_json["id"]))
            created_segments += 1

            if card_text:
                tseg = cc.TextSegment(
                    card_text,
                    trange(seg_s_us, seg_d_us),
                    font=FontType.Anton,
                    style=TextStyle(size=6.8, color=col_unit, align=1, bold=True),
                    background=TextBackground(color="#101218", alpha=0.84, round_radius=0.35),
                    border=TextBorder(alpha=1.0, color=(0.04, 0.05, 0.08), width=26.0),
                    clip_settings=ClipSettings(transform_x=p0["x"], transform_y=p0["ty"], alpha=p0["alpha"]),
                )
                tmat = tseg.export_material()
                tmat["font_size"] = 6.8
                tmat["text_color"] = col_hex
                tmat["base_content"] = card_text
                mats.setdefault("texts", []).append(tmat)
                tseg_json = tseg.export_json()
                tseg_json["uniform_scale"] = {"on": True, "value": 1.0}
                ty_pts = [(int(round((pt["lt"] - r_start_lt) * 1_000_000)), pt["ty"]) for pt in run_pts]
                tsc_pts = [(int(round((pt["lt"] - r_start_lt) * 1_000_000)), max(0.45, pt["tsy"])) for pt in run_pts]
                tseg_json["common_keyframes"] = [
                    _build_kf_list_dict(KeyframeProperty.position_x, px_pts),
                    _build_kf_list_dict(KeyframeProperty.position_y, ty_pts),
                    _build_kf_list_dict(KeyframeProperty.scale_x, tsc_pts),
                    _build_kf_list_dict(KeyframeProperty.alpha, al_pts),
                ]
                if behind_person:
                    txt_trk_name = f"studio_fx_photo_text_{card_i + 1}_{'behind' if is_behind else 'front'}"
                    tseg_json["render_index"] = (14250 + card_i) if is_behind else (14800 + card_i)
                else:
                    txt_trk_name = f"studio_fx_photo_text_{card_i + 1}"
                    tseg_json["render_index"] = 14800 + card_i
                _ensure_non_overlapping_track(data, txt_trk_name, "text", seg_s_us, seg_d_us)["segments"].append(tseg_json)
                if out_segment_ids is not None and tseg_json.get("id"):
                    out_segment_ids.append(str(tseg_json["id"]))

    return created_segments


def apply_claude_effects_to_draft(
    draft_dir: Path,
    effects_plan: list[dict[str, Any]],
    *,
    output_width: int = 1080,
    fast_render: bool = False,
    sync_face_anchors: bool = False,
    editable_layers: bool = True,
    editable_text: bool | None = None,
    replace_base: bool = False,
    replace_existing: bool = True,
    progress_cb: Any = None,
) -> Path:
    """Apply editable native layers where supported and render remaining FX as a timeline overlay.

    Fast mode uses the same 480px/20fps proxy extractor as animated preview,
    but only over the queued effect window. The 1080p/2160p render remains an
    explicit quality option. The base source is not replaced unless requested.
    """
    if not effects_plan:
        raise ValueError("Add at least one effect to the plan first.")
    apply_started = time.perf_counter()
    info = get_primary_video_info(draft_dir)
    media = info["media_path"]
    if not media or not media.exists():
        raise FileNotFoundError(f"Source media not found: {media}")

    data_probe = _load_draft_json(draft_dir)
    draft_dur = max(
        0.5,
        float(data_probe.get("duration", 0)) / 1_000_000.0 if data_probe.get("duration") else float(info.get("duration_sec", 0.0) or 5.0),
    )

    eff_plan = [dict(e) for e in effects_plan]
    editable_text_layers = bool(editable_layers) if editable_text is None else bool(editable_text)
    anchors = None
    COMPOSABLE_FX_IDS = {"over-the-shoulder-zoom"}
    anchor_items = [
        item for item in eff_plan
        if (
            bool(item.get("track_face", sync_face_anchors))
            and str(item.get("fx") or "").lower() not in COMPOSABLE_FX_IDS
        )
        or (
            str(item.get("fx") or "").lower() in COMPOSABLE_FX_IDS
            and str(item.get("anchor_mode") or "").startswith("Follow")
        )
        or (
            editable_layers
            and str(item.get("fx") or "").lower() in CARD_EDITABLE_FX
            and str(item.get("delivery", "capcut_layers")) == "capcut_layers"
        )
    ]
    need_anchors = bool(anchor_items)
    if need_anchors:
        tracking_started = time.perf_counter()
        anchor_windows = [
            (
                max(0.0, float(item.get("start", 0.0)) - 0.25),
                min(draft_dur, float(item.get("end", float(item.get("start", 0.0)) + 2.0)) + 0.25),
            )
            for item in anchor_items
        ]
        if progress_cb:
            progress_cb(f"Tracking face anchors only across {len(anchor_windows)} queued effect window(s)...")
        try:
            anchors = track_subject_anchors(
                Path(media),
                info.get("segments", []),
                sample_fps=4.0,
                time_windows=anchor_windows,
            )
            if anchors:
                for item in eff_plan:
                    if not bool(item.get("track_face", sync_face_anchors)):
                        continue
                    if "at" not in item:
                        mid_t = 0.5 * (float(item.get("start", 0.0)) + float(item.get("end", 2.0)))
                        best = min(anchors, key=lambda a: abs(a.t_sec - mid_t))
                        if best.has_face:
                            fx_norm = round(max(0.15, min(0.85, (best.head_cx + 1.0) * 0.5)), 3)
                            fy_norm = round(max(0.15, min(0.85, (1.0 - (best.head_top_y - 0.14)) * 0.5)), 3)
                            item["at"] = f"{fx_norm},{fy_norm}"
        except Exception:
            anchors = None
        if progress_cb:
            progress_cb(f"Timing: face analysis {time.perf_counter() - tracking_started:.2f}s")

    # Partition plan into composable AE layers, native editable photo/card tracks, or video-baked FX
    composable_items: list[dict[str, Any]] = []
    native_card_items: list[dict[str, Any]] = []
    native_recipe_items: list[tuple[dict[str, Any], dict[str, Any]]] = []
    video_fx_items: list[dict[str, Any]] = []
    use_native_recipe_route = editable_layers and len(eff_plan) == 1
    for item in eff_plan:
        fx_id = str(item.get("fx") or "").lower()
        delivery = str(item.get("delivery") or ("capcut_layers" if editable_layers else "baked"))
        if editable_layers and delivery != "baked" and fx_id in COMPOSABLE_FX_IDS:
            composable_items.append(item)
        elif editable_layers and delivery == "capcut_layers" and fx_id in CARD_EDITABLE_FX:
            native_card_items.append(item)
        elif use_native_recipe_route and delivery == "capcut_layers":
            route = resolve_native_approximate_fx_route(item)
            if route:
                native_recipe_items.append((item, route))
            else:
                video_fx_items.append(item)
        else:
            video_fx_items.append(item)

    bdir = _backup_dir(draft_dir)
    out_dir = ROOT / "output" / draft_dir.name
    out_dir.mkdir(parents=True, exist_ok=True)
    rendered_mp4 = out_dir / f"{media.stem}_fx_capcut.mp4"

    use_slice = False
    slice_s = 0.0
    slice_e = draft_dur
    if video_fx_items:
        min_s = max(0.0, min(float(e.get("start", 0.0)) for e in video_fx_items))
        max_e = min(draft_dur, max(float(e.get("end", min_s + 2.5)) for e in video_fx_items))
        if max_e <= min_s:
            max_e = min(draft_dur, min_s + 2.5)
        span_dur = max_e - min_s
        # Keep the source clip intact by default. Render only the active FX
        # window, even when it spans most of the draft; the baked result is an
        # overlay layer, not a replacement for the base material.
        use_slice = not replace_base
        slice_s = max(0.0, round(min_s - 0.15, 3)) if use_slice else 0.0
        slice_e = min(draft_dur, round(max_e + 0.15, 3)) if use_slice else draft_dur

        render_src = Path(media)
        render_plan = [dict(e) for e in video_fx_items]
        if use_slice:
            extraction_started = time.perf_counter()
            if progress_cb:
                profile = "480p/20fps preview proxy" if fast_render else f"{output_width}p source-rate window"
                progress_cb(f"Preparing {profile} for {slice_s:.1f}s–{slice_e:.1f}s FX window...")
            if fast_render:
                # Lazy import avoids the studio_preview <-> capcut_draft_ops
                # module cycle during startup. This is the same timeline-aware
                # source-frame extraction used by the animated FX preview.
                from studio_preview import extract_timeline_slice

                slice_in, _unused_wav, proxy_dur = extract_timeline_slice(
                    draft_dir,
                    slice_s,
                    max(0.5, slice_e - slice_s),
                    max_width=480,
                    fps=20.0,
                    include_audio=False,
                    cache_name="proxy_apply_slice",
                )
                slice_e = min(draft_dur, slice_s + proxy_dur)
                for item in render_plan:
                    item["start"] = round(max(0.0, float(item.get("start", 0.0)) - slice_s), 3)
                    item["end"] = round(max(item["start"] + 0.15, float(item.get("end", 2.0)) - slice_s), 3)
                render_src = slice_in
            else:
                slice_in = bdir / "_fx_window_src.mp4"
                if _extract_timeline_window_mp4(info, slice_s, slice_e, slice_in, output_width=output_width):
                    for item in render_plan:
                        item["start"] = round(max(0.0, float(item.get("start", 0.0)) - slice_s), 3)
                        item["end"] = round(max(item["start"] + 0.15, float(item.get("end", 2.0)) - slice_s), 3)
                    render_src = slice_in
                else:
                    # Preserve the base material on extraction failure. Render
                    # the full source with original effect times as a separate
                    # overlay rather than silently switching to base replacement.
                    if progress_cb:
                        progress_cb("Effect-window extraction failed; rendering a full-source overlay fallback...")
                    slice_s = 0.0
                    slice_e = draft_dur
                    render_src = Path(media)
            if progress_cb:
                progress_cb(f"Timing: source slice preparation {time.perf_counter() - extraction_started:.2f}s")

        baked_text_fx = {
            "backdrop-word", "fire-word", "knockout-text", "word-flash",
            "word-spotlight", "caption-blast", "echo-title", "hero-banner",
            "caption-bar", "gradient-title", "kinetic-title", "lower-third",
            "highlight-bar", "call-out-text",
        }
        needs_fx_text_burn = any(
            str(e.get("fx") or "").lower() in baked_text_fx and str(e.get("text") or "").strip()
            for e in video_fx_items
        )
        has_editable_text = editable_text_layers and not needs_fx_text_burn and any(str(e.get("text") or "").strip() for e in video_fx_items)
        plan_file = bdir / "effects_plan.json"
        _atomic_write_text(plan_file, json.dumps({"effects": render_plan}, indent=2))

        stamp = int(time.time() * 100) % 100000
        rendered_mp4 = out_dir / (f"{media.stem}_fx_{stamp}.mp4" if use_slice else f"{media.stem}_effects.mp4")

        cmd = [
            str(VENV_PY),
            "-u",
            str(FX_SCRIPT),
            "--plan",
            str(plan_file),
            "--width",
            str(480 if fast_render and use_slice else int(output_width)),
            "--preset",
            "ultrafast",
            "--tracking-fps",
            "6",
        ]
        if has_editable_text:
            cmd.append("--no-text")
        cmd.extend([str(render_src), str(rendered_mp4)])

        if progress_cb:
            if fast_render and use_slice:
                progress_cb(f"Rendering {len(video_fx_items)} FX (480p/20fps preview profile)...")
            else:
                progress_cb(f"Rendering {len(video_fx_items)} FX ({output_width}p quality pass)...")
        render_started = time.perf_counter()
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        log_lines: list[str] = []
        if proc.stdout:
            for raw_line in proc.stdout:
                ln = raw_line.strip()
                if ln:
                    log_lines.append(ln)
                    if progress_cb:
                        progress_cb(ln[:90])
        rc = proc.wait()
        if rc != 0 or not rendered_mp4.exists():
            raise RuntimeError(f"claude-video-effects failed (exit {rc}):\n" + "\n".join(log_lines[-12:]))
        if progress_cb:
            progress_cb(f"Timing: Python effect render + encode {time.perf_counter() - render_started:.2f}s")

    draft_save_started = time.perf_counter()
    save_snapshot(draft_dir, "before_claude_fx")
    data = _load_draft_json(draft_dir)
    if replace_existing:
        data["tracks"] = [
            t
            for t in data.get("tracks", [])
            if not (
                str(t.get("name") or "") == "studio_claude_fx"
                or str(t.get("name") or "").startswith("studio_fx_")
                or str(t.get("name") or "").startswith("studio_claude_native_")
            )
        ]

    before_seg_ids: set[str] = {
        str(s.get("id") or "")
        for t in data.get("tracks", [])
        for s in (t.get("segments") or [])
        if s.get("id")
    }

    if video_fx_items:
        if use_slice:
            vmat = cc.VideoMaterial(str(rendered_mp4.resolve()))
            s_us = int(round(slice_s * 1_000_000))
            d_us = max(100_000, int(round((slice_e - slice_s) * 1_000_000)))
            if vmat.duration > 0:
                d_us = min(d_us, int(vmat.duration))
            vseg = cc.VideoSegment(vmat, trange(s_us, d_us), volume=0.0)
            mats = data.setdefault("materials", {})
            mats.setdefault("videos", []).append(vmat.export_json())
            mats.setdefault("speeds", []).append(vseg.speed.export_json())
            seg_json = vseg.export_json()
            seg_json["render_index"] = 12500
            _ensure_non_overlapping_track(data, "studio_claude_fx", "video", s_us, d_us)["segments"].append(seg_json)
        else:
            for m in data.get("materials", {}).get("videos", []):
                if m.get("id") == info["material_id"]:
                    m["path"] = str(rendered_mp4.resolve())
                    m["material_name"] = rendered_mp4.name

    composable_results: dict[int, dict[str, Any]] = {}
    if composable_items:
        import composable_fx as cfx

        if progress_cb:
            progress_cb(f"Composing editable AE layer rig for {len(composable_items)} effect(s)...")
        for c_i, c_item in enumerate(composable_items):
            fx_low = str(c_item.get("fx") or "").lower()
            if fx_low == "over-the-shoulder-zoom":
                composable_results[id(c_item)] = cfx.compose_over_the_shoulder_zoom(
                    draft_dir,
                    data,
                    info,
                    c_item,
                    anchors=anchors,
                    cutout_ready=False,
                    replace_existing=replace_existing,
                    progress_cb=progress_cb,
                )

    # Build native editable CapCut keyframed photo clips & linked per-photo text tracks
    if native_card_items:
        need_cutout = any(
            bool(it.get("behind_person", True))
            and str(it.get("fx") or "").lower() in ("orbit", "carousel-spin", "fan-build", "noise")
            for it in native_card_items
        )
        if need_cutout:
            c_ws = max(0.0, min(float(it.get("start", 0.0)) for it in native_card_items))
            c_we = min(draft_dur, max(float(it.get("end", c_ws + 3.0)) for it in native_card_items))
            if progress_cb:
                progress_cb(f"Generating speaker cutout ({c_ws:.1f}s-{c_we:.1f}s) for 3D depth...")
            _attach_subject_cutout_to_data(
                draft_dir,
                data,
                info,
                max_width=min(1080, int(output_width)),
                time_window=(c_ws, c_we),
                track_name="studio_fx_subject_cutout",
                replace_track=replace_existing,
            )
        if progress_cb:
            progress_cb(f"Writing editable CapCut photo & text tracks ({len(native_card_items)} FX)...")
        for item in native_card_items:
            _apply_editable_card_fx_to_draft(draft_dir, data, info, item, anchors=anchors)

    if native_recipe_items:
        if progress_cb:
            route_label = ", ".join(
                f"{route['filter_name']} + {route['scene_effect_name']} (approximate)"
                for _item, route in native_recipe_items
            )
            progress_cb(f"Adding editable native CapCut effect layers: {route_label}...")
        for route_index, (item, route) in enumerate(native_recipe_items, start=1):
            _append_native_approximate_fx_layers(data, item, route, route_index)

    # Emit editable native CapCut TextSegments for headline/main text items across any FX
    if editable_layers or editable_text_layers:
        mats = data.setdefault("materials", {})
        txt_trk = None
        img_trk = None
        for item in eff_plan:
            s_t = max(0.0, float(item.get("start", 0.0)))
            e_t = max(s_t + 0.2, float(item.get("end", s_t + 2.0)))
            s_us = int(round(s_t * 1_000_000))
            d_us = int(round((e_t - s_t) * 1_000_000))
            txt_val = str(item.get("text") or "").replace("|", "\n").strip()
            fx_low_it = str(item.get("fx") or "").lower()
            is_baked_text_fx = (item in video_fx_items) and fx_low_it in (
                "backdrop-word", "fire-word", "knockout-text", "word-flash",
                "word-spotlight", "caption-blast", "echo-title", "hero-banner",
                "caption-bar", "gradient-title", "kinetic-title", "lower-third",
                "highlight-bar", "call-out-text",
            )
            if txt_val and editable_text_layers and not is_baked_text_fx and item not in composable_items:
                txt_trk = _ensure_non_overlapping_track(data, "studio_fx_text", "text", s_us, d_us)
                col_hex = str(item.get("color") or "#FFD60A")
                txt_transform = item.get("headline_transform") or {}
                txt_x = max(-1.0, min(1.0, float(txt_transform.get("x", 0.0))))
                txt_y = max(-1.0, min(1.0, float(txt_transform.get("y", 0.35))))
                txt_scale = max(0.25, min(3.0, float(txt_transform.get("scale", 1.0))))
                txt_rotation = max(-180.0, min(180.0, float(txt_transform.get("rotation", 0.0))))
                tseg = cc.TextSegment(
                    txt_val,
                    trange(s_us, d_us),
                    font=FontType.Anton,
                    style=TextStyle(size=9.5, color=tuple(_hex_to_rgb_unit(col_hex)), align=1, bold=True),
                    clip_settings=ClipSettings(
                        transform_x=txt_x,
                        transform_y=txt_y,
                        scale_x=txt_scale,
                        scale_y=txt_scale,
                        rotation=txt_rotation,
                    ),
                    border=TextBorder(alpha=1.0, color=(0.05, 0.05, 0.08), width=42.0),
                )
                try:
                    tseg.add_animation(TextIntro.POP_OUT if hasattr(TextIntro, "POP_OUT") else list(TextIntro)[0], duration=min(260_000, d_us // 2))
                except Exception:
                    pass
                if tseg.animations_instance is not None:
                    mats.setdefault("material_animations", []).append(tseg.animations_instance.export_json())
                tmat = tseg.export_material()
                tmat["font_size"] = 9.5
                tmat["text_color"] = col_hex
                tmat["base_content"] = txt_val
                mats.setdefault("texts", []).append(tmat)
                tseg_json = tseg.export_json()
                tseg_json["render_index"] = 14900
                txt_trk["segments"].append(tseg_json)

            # Only drop fallback static images for non-native-card baked FX (never duplicate native_card_items!)
            if editable_layers and item not in native_card_items:
                img_dir_s = str(item.get("images") or "").strip()
                if img_dir_s and Path(img_dir_s).is_dir():
                    imgs = [p for p in sorted(Path(img_dir_s).iterdir()) if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")][:3]
                    if imgs and img_trk is None:
                        img_trk = _ensure_named_track(data, "studio_fx_images", "video")
                    for im_i, im_p in enumerate(imgs):
                        imat = cc.VideoMaterial(str(im_p.resolve()))
                        px = -0.35 + im_i * 0.35 if len(imgs) > 1 else 0.0
                        iseg = cc.VideoSegment(
                            imat,
                            trange(s_us, d_us),
                            clip_settings=ClipSettings(transform_x=px, transform_y=0.35, scale_x=0.32, scale_y=0.32),
                        )
                        mats.setdefault("videos", []).append(imat.export_json())
                        mats.setdefault("speeds", []).append(iseg.speed.export_json())
                        iseg_json = iseg.export_json()
                        iseg_json["render_index"] = 14050 + im_i
                        img_trk["segments"].append(iseg_json)

    _gc_unreferenced_materials(data)
    _save_draft_json(draft_dir, data)

    # Record Compound FX groups so Main Timeline collapses multi-track FX into 1 editable bar
    # while double-click opens Breakdown View of member segment IDs.
    new_studio_segs: list[tuple[str, float, float]] = []
    for trk in data.get("tracks", []):
        tname = str(trk.get("name") or "")
        if not (
            tname == "studio_claude_fx"
            or tname.startswith("studio_fx_")
            or tname.startswith("studio_claude_native_")
        ):
            continue
        for seg in trk.get("segments") or []:
            sid = str(seg.get("id") or "")
            if not sid or sid in before_seg_ids:
                continue
            tr = seg.get("target_timerange") or {}
            ss = float(tr.get("start", 0)) / 1_000_000.0
            ee = ss + float(tr.get("duration", 0)) / 1_000_000.0
            new_studio_segs.append((sid, ss, ee))

    existing_compounds = [] if replace_existing else load_compound_fx_groups(draft_dir)
    for item in eff_plan:
        comp_meta = composable_results.get(id(item))
        s_t = float(comp_meta["start"]) if comp_meta else max(0.0, float(item.get("start", 0.0)))
        e_t = float(comp_meta["end"]) if comp_meta else max(s_t + 0.2, float(item.get("end", s_t + 2.0)))
        if comp_meta:
            members = list(comp_meta.get("member_ids") or [])
        elif len(eff_plan) == 1:
            members = [sid for sid, _ss, _ee in new_studio_segs]
        else:
            members = [
                sid
                for sid, ss, ee in new_studio_segs
                if (ee > s_t + 0.01 and ss < e_t - 0.01)
            ]
        if not members:
            continue
        cmp_entry: dict[str, Any] = {
            "id": f"cmp_{uuid.uuid4().hex[:10]}",
            "name": str(item.get("name") or item.get("fx") or "Effect FX"),
            "fx": str(item.get("fx") or "orbit"),
            "start": round(s_t, 4),
            "end": round(e_t, 4),
            "member_ids": members,
            "target_anchor": item.get("target_anchor"),
            "relativity_scale": round(float((comp_meta or {}).get("params", {}).get("relativity_scale", item.get("relativity_scale", 1.0)) or 1.0), 4),
            "master_size": round(float((comp_meta or {}).get("params", {}).get("master_size", item.get("master_size", 1.0)) or 1.0), 4),
            "time_scale": round(float(item.get("time_scale", 1.0) or 1.0), 4),
            "color": str((comp_meta or {}).get("params", {}).get("accent_color") or item.get("color") or "#FFD60A"),
            "text": str(item.get("text") or ""),
        }
        if comp_meta:
            cmp_entry["camera_rig"] = dict(comp_meta.get("params") or {})
            cmp_entry["primary_ids"] = list(comp_meta.get("primary_ids") or [])
        existing_compounds.append(cmp_entry)
    save_compound_fx_groups(draft_dir, existing_compounds)
    if progress_cb:
        progress_cb(f"Timing: snapshot + CapCut draft save {time.perf_counter() - draft_save_started:.2f}s")
        progress_cb(f"Timing: effect apply total (excluding CapCut reload) {time.perf_counter() - apply_started:.2f}s")
    return rendered_mp4


# ---------------------------------------------------------------------------
# Tool 5: Wyzowl SFX Kit -> CapCut audio tracks
# ---------------------------------------------------------------------------

def load_sfx_catalogue(*, include_custom: bool = True, include_legacy: bool = True) -> list[dict[str, Any]]:
    idx = SFXKitIndex(SFX_KIT_DIR, include_custom=include_custom, include_legacy=include_legacy)
    return list(idx.sounds.values())


def _speech_intervals_for_draft(draft_dir: Path, info: dict[str, Any]) -> list[tuple[float, float]] | None:
    """Return timeline [(start_sec, end_sec)] where voice speech is active."""
    media = info.get("media_path")
    if not media or not Path(media).exists():
        return None
    words_file = Path(media).with_suffix(".words.json")
    if words_file.exists():
        try:
            raw_words = json.loads(words_file.read_text(encoding="utf-8"))
            tl_words = _map_source_words_to_timeline(raw_words, info.get("segments", []))
            if tl_words:
                merged: list[tuple[float, float]] = []
                for w in tl_words:
                    s, e = float(w["s"]), float(w["e"])
                    if merged and s <= merged[-1][1] + 0.25:
                        merged[-1] = (merged[-1][0], max(merged[-1][1], e))
                    else:
                        merged.append((s, e))
                return merged
        except Exception:
            pass
    # Fallback: adaptive energy VAD over active timeline PCM (ported from reframe.audio.speech_mask)
    try:
        import numpy as np

        pcm = _extract_timeline_pcm(Path(media), info.get("segments", []))
        hop = 800  # 50ms @ 16kHz
        nb = len(pcm) // hop
        if nb < 4:
            return None
        blocks = pcm[: nb * hop].reshape(nb, hop)
        rms = np.sqrt(np.mean(blocks * blocks, axis=1))
        lo = float(np.percentile(rms, 15))
        hi = float(np.percentile(rms, 90))
        thr = max(1e-4, lo + 0.15 * max(0.0, hi - lo))
        active = rms > thr
        out: list[tuple[float, float]] = []
        in_seg = False
        seg_s = 0.0
        for idx, flag in enumerate(active):
            t0 = idx * 0.05
            if flag and not in_seg:
                in_seg = True
                seg_s = t0
            elif not flag and in_seg:
                if out and seg_s <= out[-1][1] + 0.25:
                    out[-1] = (out[-1][0], t0)
                else:
                    out.append((seg_s, t0))
                in_seg = False
        if in_seg:
            out.append((seg_s, nb * 0.05))
        return out
    except Exception:
        return None


def add_sfx_cues_to_draft(
    draft_dir: Path,
    cues: list[dict[str, Any]],
    *,
    replace_existing: bool = False,
    speech_intervals: list[tuple[float, float]] | None = None,
) -> int:
    """Add SFX cues [{'sound_id', 'moment_sec', 'volume', 'rate'?, 'fade_in_ms'?, 'fade_out_ms'?}] to CapCut."""
    idx = SFXKitIndex(SFX_KIT_DIR)
    info = get_primary_video_info(draft_dir)
    if speech_intervals is None:
        speech_intervals = _speech_intervals_for_draft(draft_dir, info)

    save_snapshot(draft_dir, "before_sfx")
    data = _load_draft_json(draft_dir)
    draft_dur_us = int(data.get("duration", 0))

    if replace_existing:
        data["tracks"] = [t for t in data.get("tracks", []) if not str(t.get("name", "")).startswith("sfx_")]

    sfx_tracks: list[dict[str, Any]] = [
        t for t in data.get("tracks", []) if t.get("type") == "audio" and str(t.get("name", "")).startswith("sfx_")
    ]

    added = 0
    for item in cues:
        entry = idx.get(item["sound_id"])
        if not entry:
            continue
        raw_audio_p = idx.resolve_audio_path(entry)
        if not raw_audio_p.exists():
            continue
        from sfx_planner import ensure_wav_for_playback
        wav_path = ensure_wav_for_playback(raw_audio_p).resolve()
        if not wav_path.exists():
            continue

        amat = cc.AudioMaterial(str(wav_path))
        rate = max(0.5, min(2.0, float(item.get("rate", 1.0))))
        sync_at = float(entry["sync"]["at"]) / rate
        moment = float(item["moment_sec"])
        raw_start = moment - sync_at
        trim_src_s = max(0.0, -raw_start) * rate
        trim_us = int(round(trim_src_s * 1_000_000))
        start_us = int(round(max(0.0, raw_start) * 1_000_000))
        if start_us >= draft_dur_us and draft_dur_us > 0:
            continue

        src_avail = max(0, amat.duration - trim_us)
        max_tl_avail = int(round(src_avail / rate))
        cue_tl_us = min(max_tl_avail, (draft_dur_us - start_us) if draft_dur_us > 0 else max_tl_avail)
        if cue_tl_us <= 20_000:
            continue
        src_dur_us = min(src_avail, max(20_000, int(round(cue_tl_us * rate))))

        timing = entry.get("timing", {})
        onset_t = max(0.0, raw_start + float(timing.get("onset", 0.0)) / rate)
        body_end_t = max(onset_t, raw_start + float(timing.get("body_end", entry["duration"])) / rate)
        overlaps_speech = (
            True if speech_intervals is None else any(body_end_t > s0 and onset_t < s1 for s0, s1 in speech_intervals)
        )

        raw_vol = float(item.get("volume", 0.85))
        if raw_vol <= 0.0:
            vol_mult = 0.0
        else:
            duck_db = float(entry.get("under_voiceover_db", -4.0)) if overlaps_speech else 0.0
            vol_mult = max(0.05, min(1.5, raw_vol * db_to_linear(duck_db)))

        aseg = cc.AudioSegment(
            amat,
            trange(start_us, cue_tl_us),
            source_timerange=trange(trim_us, src_dur_us),
            speed=round(rate, 3),
            volume=round(vol_mult, 3),
        )
        mats = data.setdefault("materials", {})
        amat_json = aseg.material_instance.export_json()
        amat_json["path"] = str(wav_path).replace("\\", "/")
        amat_json["check_flag"] = 1
        mats.setdefault("audios", []).append(amat_json)
        mats.setdefault("speeds", []).append(aseg.speed.export_json())
        seg_json = aseg.export_json()
        seg_json["render_index"] = 0

        f_in_ms = int(item.get("fade_in_ms", 18 if trim_us > 15_000 else 0))
        f_out_ms = int(item.get("fade_out_ms", 35 if src_dur_us < src_avail - 40_000 else 0))
        if f_in_ms > 0 or f_out_ms > 0:
            af = AudioFade(min(f_in_ms * 1000, cue_tl_us // 3), min(f_out_ms * 1000, cue_tl_us // 3))
            mats.setdefault("audio_fades", []).append(af.export_json())
            seg_json.setdefault("extra_material_refs", []).append(af.fade_id)

        chosen_track = None
        for trk in sfx_tracks:
            overlaps = any(
                not (
                    start_us + cue_tl_us <= s["target_timerange"]["start"]
                    or start_us >= s["target_timerange"]["start"] + s["target_timerange"]["duration"]
                )
                for s in trk.get("segments", [])
            )
            if not overlaps:
                chosen_track = trk
                break

        if chosen_track is None:
            chosen_track = {
                "attribute": 0,
                "flag": 0,
                "id": uuid.uuid4().hex,
                "is_default_name": False,
                "name": f"sfx_{len(sfx_tracks) + 1}",
                "segments": [],
                "type": "audio",
            }
            sfx_tracks.append(chosen_track)
            data.setdefault("tracks", []).append(chosen_track)

        chosen_track["segments"].append(seg_json)
        added += 1

    _gc_unreferenced_materials(data)
    _save_draft_json(draft_dir, data)
    return added


def list_sfx_categories(*, include_custom: bool = True, include_legacy: bool = True) -> list[tuple[str, int]]:
    """Return sorted [(category, count)] across all sounds in Custom Libraries + SFX Kit."""
    idx = SFXKitIndex(SFX_KIT_DIR, include_custom=include_custom, include_legacy=include_legacy)
    counts: dict[str, int] = {}
    for s in idx.sounds.values():
        cat = str(s.get("category") or "other").strip().lower()
        counts[cat] = counts.get(cat, 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))


def list_draft_timeline_events(draft_dir: Path) -> list[dict[str, Any]]:
    """Extract editable timeline events (Cuts, Captions, Zooms, Effects) from a CapCut draft."""
    data = _load_draft_json(draft_dir)
    tracks = data.get("tracks", [])
    mats = data.get("materials", {})
    text_mats = {m.get("id"): m for m in mats.get("texts", []) if isinstance(m, dict) and m.get("id")}
    trans_mats = {m.get("id"): m for m in mats.get("transitions", []) if isinstance(m, dict) and m.get("id")}
    events: list[dict[str, Any]] = []

    # 1) Cuts + transitions + zoom ramps on primary video track
    v_track = next((t for t in tracks if t.get("type") == "video" and t.get("segments")), None)
    if v_track:
        segs = v_track.get("segments", [])
        for idx, seg in enumerate(segs):
            tl0 = int((seg.get("target_timerange") or {}).get("start", 0)) / 1_000_000.0
            if idx > 0:
                prev_refs = segs[idx - 1].get("extra_material_refs", [])
                tr = next((trans_mats[r] for r in prev_refs if r in trans_mats), None)
                tr_label = f" + {tr.get('name', 'Transition')}" if tr else ""
                ev_kind = "transition" if tr else "cut"
                events.append(
                    {
                        "id": f"cut_{idx}",
                        "category": "Cut",
                        "kind": ev_kind,
                        "has_transition": bool(tr),
                        "span_sec": round(int(tr.get("duration", 0)) / 1_000_000.0, 3) if tr else None,
                        "time_sec": round(tl0, 3),
                        "label": f"Cut #{idx}{tr_label} @ {tl0:.2f}s",
                        "suggested_sfx": DEFAULT_SFX_MAP.get(ev_kind, "swish-soft"),
                    }
                )
            for kf_list in seg.get("common_keyframes", []):
                if kf_list.get("property_type") != "KFTypeScaleX":
                    continue
                pts = sorted(kf_list.get("keyframe_list", []), key=lambda p: int(p.get("time_offset", 0)))
                prev_val = 1.0
                prev_t = tl0
                for p in pts:
                    val = float((p.get("values") or [1.0])[0])
                    t_sec = round(tl0 + int(p.get("time_offset", 0)) / 1_000_000.0, 3)
                    curve_name = str(p.get("curveType") or "FreeCurveInOut")
                    span = round(max(0.15, t_sec - prev_t), 3)
                    if val >= prev_val + 0.08:
                        events.append(
                            {
                                "id": f"zoom_in_{t_sec:.2f}",
                                "category": "Zoom",
                                "kind": "zoom_in",
                                "time_sec": t_sec,
                                "span_sec": span,
                                "curve": curve_name,
                                "label": f"Zoom In ({val * 100:.0f}%) @ {t_sec:.2f}s",
                                "suggested_sfx": DEFAULT_SFX_MAP.get("zoom_in", "move-zoom-in"),
                            }
                        )
                    elif prev_val >= 1.12 and val <= prev_val - 0.08:
                        events.append(
                            {
                                "id": f"zoom_out_{t_sec:.2f}",
                                "category": "Zoom",
                                "kind": "zoom_out",
                                "time_sec": t_sec,
                                "span_sec": span,
                                "curve": curve_name,
                                "label": f"Zoom Out ({val * 100:.0f}%) @ {t_sec:.2f}s",
                                "suggested_sfx": DEFAULT_SFX_MAP.get("zoom_out", "move-zoom-out"),
                            }
                        )
                    prev_val = val
                    prev_t = t_sec

    # 2) Captions
    for trk in tracks:
        if trk.get("type") != "text":
            continue
        for idx, seg in enumerate(trk.get("segments", [])):
            t_sec = round(int((seg.get("target_timerange") or {}).get("start", 0)) / 1_000_000.0, 3)
            raw_c = (text_mats.get(seg.get("material_id"), {}) or {}).get("content", "")
            snippet = raw_c
            try:
                parsed = json.loads(raw_c) if isinstance(raw_c, str) and raw_c.strip().startswith("{") else {}
                if isinstance(parsed, dict) and parsed.get("text"):
                    snippet = str(parsed["text"])
            except Exception:
                pass
            snippet = " ".join(str(snippet).split())[:32]
            is_key_line = bool(
                any(ch.isdigit() for ch in snippet)
                or any(len(w) >= 2 and w.isalpha() and w.isupper() for w in snippet.split())
            )
            events.append(
                {
                    "id": f"cap_{idx}_{t_sec:.2f}",
                    "category": "Caption",
                    "kind": "caption_key_reveal" if is_key_line else "caption_pop",
                    "is_key": is_key_line,
                    "time_sec": t_sec,
                    "label": f"Caption: \"{snippet}\" @ {t_sec:.2f}s",
                    "suggested_sfx": DEFAULT_SFX_MAP.get("caption_key_reveal" if is_key_line else "caption_pop", "pop-small-in"),
                }
            )

    # 3) Claude Effects plan entries if present (including spans & multi-beat combos)
    fx_file = _backup_dir(draft_dir) / "effects_plan.json"
    if fx_file.exists():
        try:
            fx_items = json.loads(fx_file.read_text(encoding="utf-8")).get("effects", [])
            for idx, item in enumerate(fx_items):
                fx_name = str(item.get("fx") or item.get("name") or "effect").strip()
                t_sec = round(float(item.get("start", 0.0)), 3)
                e_sec = float(item.get("end", t_sec + 1.0))
                span_sec = round(max(0.15, e_sec - t_sec), 3)
                kind = f"effect:{fx_name}"
                events.append(
                    {
                        "id": f"fx_{idx}_{t_sec:.2f}",
                        "category": "Effect",
                        "kind": kind,
                        "time_sec": t_sec,
                        "span_sec": span_sec,
                        "label": f"Effect ({fx_name}) @ {t_sec:.2f}s",
                        "suggested_sfx": DEFAULT_SFX_MAP.get(kind, "whoosh-fast-soft"),
                    }
                )
        except Exception:
            pass

    events.sort(key=lambda e: (e["time_sec"], e["category"]))
    return events


def auto_score_sfx_for_draft(
    draft_dir: Path,
    *,
    tone: str = "Bold",
    editorial_mode: bool = True,
    include_cuts: bool = False,
    include_transitions: bool = True,
    include_zooms: bool = True,
    include_captions: bool = False,
    include_effects: bool = True,
    min_gap_sec: float = 2.0,
    volume: float = 0.85,
    replace_existing: bool = True,
) -> int:
    """Score SFX onto CapCut using tscaps-editor editorial rules + wyzowl sfx-kit sync/ducking."""
    prof = TONE_PROFILES.get(tone)
    if prof and int(prof["max_per_30s"]) <= 0:
        if replace_existing:
            clear_sfx_tracks(draft_dir)
        return 0

    info = get_primary_video_info(draft_dir)
    speech_intervals = _speech_intervals_for_draft(draft_dir, info)
    raw_events = list_draft_timeline_events(draft_dir)

    filtered: list[dict[str, Any]] = []
    for e in raw_events:
        cat = e["category"]
        if cat == "Cut":
            if e.get("has_transition") and include_transitions:
                filtered.append(e)
            elif include_cuts:
                filtered.append(e)
        elif cat == "Zoom" and include_zooms:
            filtered.append(e)
        elif cat == "Effect" and include_effects:
            filtered.append(e)
        elif cat == "Caption" and include_captions:
            # Editorial mode scores key/number/CAPS caption pops rather than nagging every word.
            if not editorial_mode or e.get("is_key"):
                filtered.append(e)

    if not filtered:
        return 0

    planner_events = [
        {
            "time": e["time_sec"],
            "kind": e["kind"],
            "reason": e["label"],
            "span_sec": e.get("span_sec"),
            "curve": e.get("curve"),
        }
        for e in filtered
    ]
    eff_gap = max(2.0, min_gap_sec) if editorial_mode else min_gap_sec
    planned = plan_sfx_cues(
        SFX_KIT_DIR,
        planner_events,
        video_duration_sec=info["duration_sec"],
        min_gap_sec=eff_gap,
        base_volume=volume,
        speech_intervals=speech_intervals,
        tone=tone if editorial_mode else None,
    )
    cues = [
        {
            "sound_id": p.sound_id,
            "moment_sec": p.moment_sec,
            "volume": volume,
            "rate": p.playback_rate,
            "fade_in_ms": p.fade_in_ms,
            "fade_out_ms": p.fade_out_ms,
        }
        for p in planned
    ]
    return add_sfx_cues_to_draft(
        draft_dir, cues, replace_existing=replace_existing, speech_intervals=speech_intervals
    )


# ---------------------------------------------------------------------------
# Tool 6: TS Caps Style Presets + Editable SRT Captions in CapCut
# ---------------------------------------------------------------------------

CAPTION_PRESETS: dict[str, dict[str, Any]] = {
    "TS Pop Bold (White + Black Stroke)": {
        "font": FontType.Anton,
        "font_file": "Anton-Regular.ttf",
        "size": 8.5,
        "color": (1.0, 1.0, 1.0),
        "border_color": (0.0, 0.0, 0.0),
        "border_width": 55.0,
        "bg_color": None,
        "kf_anim": "pop-in",
        "y": -0.52,
    },
    "Hormozi Yellow Punch": {
        "font": FontType.BANGERS,
        "font_file": "SigmarOne-Regular.ttf",
        "size": 9.5,
        "color": (1.0, 0.86, 0.05),
        "border_color": (0.0, 0.0, 0.0),
        "border_width": 60.0,
        "bg_color": None,
        "kf_anim": "snap-in",
        "y": -0.45,
    },
    "Clean Pill Box (Dark Backdrop)": {
        "font": FontType.Barlow,
        "font_file": "Inter.ttf",
        "size": 6.5,
        "color": (0.98, 0.98, 0.98),
        "border_color": None,
        "border_width": 0.0,
        "bg_color": "#111318",
        "kf_anim": "rise-in",
        "y": -0.62,
    },
    "Neon Cyan Studio": {
        "font": FontType.Anton,
        "font_file": "ArchivoBlack-Regular.ttf",
        "size": 8.0,
        "color": (0.22, 0.74, 0.97),
        "border_color": (0.05, 0.08, 0.14),
        "border_width": 50.0,
        "bg_color": None,
        "kf_anim": "scale-in",
        "y": -0.50,
    },
    # Official 11 TS Caps named presets mapped to real distinct TTF/OTF fonts on disk
    "TS: Yuki (Tender Soft White)": {
        "font": FontType.Barlow,
        "font_file": "InstrumentSerif-Italic.ttf",
        "size": 7.0,
        "color": (0.96, 0.96, 0.94),
        "border_color": (0.08, 0.08, 0.10),
        "border_width": 25.0,
        "bg_color": None,
        "kf_anim": "fade-in",
        "y": -0.58,
    },
    "TS: Enzo (Clean Bold Explainer)": {
        "font": FontType.Barlow,
        "font_file": "Montserrat-Bold.otf",
        "size": 7.6,
        "color": (0.98, 0.98, 0.98),
        "border_color": (0.05, 0.06, 0.08),
        "border_width": 42.0,
        "bg_color": None,
        "kf_anim": "rise-in",
        "y": -0.55,
    },
    "TS: Margo (Warm Story Serif)": {
        "font": FontType.ALEGREYA,
        "font_file": "PlayfairDisplay-Italic.ttf",
        "size": 7.4,
        "color": (0.99, 0.94, 0.84),
        "border_color": (0.12, 0.09, 0.07),
        "border_width": 32.0,
        "bg_color": None,
        "kf_anim": "fade-in",
        "y": -0.56,
    },
    "TS: Mira (Casual Vlog Pill)": {
        "font": FontType.Barlow,
        "font_file": "Montserrat.ttf",
        "size": 7.0,
        "color": (1.0, 1.0, 1.0),
        "border_color": None,
        "border_width": 0.0,
        "bg_color": "#181B24",
        "kf_anim": "pop-in",
        "y": -0.55,
    },
    "TS: Nova (Bold High-Contrast)": {
        "font": FontType.Anton,
        "font_file": "ArchivoBlack-Regular.ttf",
        "size": 8.8,
        "color": (1.0, 1.0, 1.0),
        "border_color": (0.0, 0.0, 0.0),
        "border_width": 58.0,
        "bg_color": None,
        "kf_anim": "snap-in",
        "y": -0.50,
    },
    "TS: Ezra (Punchy Statements)": {
        "font": FontType.BebasNeue,
        "font_file": "Anton-Regular.ttf",
        "size": 9.0,
        "color": (0.98, 0.99, 1.0),
        "border_color": (0.04, 0.05, 0.09),
        "border_width": 52.0,
        "bg_color": None,
        "kf_anim": "slam-in",
        "y": -0.48,
    },
    "TS: Miso (Playful Pop Gold)": {
        "font": FontType.BANGERS,
        "font_file": "DynaPuff-SemiBold.ttf",
        "size": 9.2,
        "color": (1.0, 0.84, 0.10),
        "border_color": (0.07, 0.05, 0.03),
        "border_width": 56.0,
        "bg_color": None,
        "kf_anim": "wobble-in",
        "y": -0.48,
    },
    "TS: Loki (Comic Gaming Punch)": {
        "font": FontType.Bungee_Regular,
        "font_file": "PermanentMarker-Regular.ttf",
        "size": 8.6,
        "color": (0.38, 0.95, 0.65),
        "border_color": (0.04, 0.07, 0.05),
        "border_width": 58.0,
        "bg_color": None,
        "kf_anim": "pop-in",
        "y": -0.48,
    },
    "TS: Cleo (Minimal Studio Slate)": {
        "font": FontType.Barlow,
        "font_file": "SpaceMono-Bold.ttf",
        "size": 6.8,
        "color": (0.93, 0.95, 0.98),
        "border_color": None,
        "border_width": 0.0,
        "bg_color": "#0F172A",
        "kf_anim": "rise-in",
        "y": -0.60,
    },
    "TS: Rhea (Editorial Cream)": {
        "font": FontType.Barlow,
        "font_file": "PlayfairDisplay.ttf",
        "size": 7.4,
        "color": (0.99, 0.95, 0.88),
        "border_color": (0.10, 0.08, 0.06),
        "border_width": 35.0,
        "bg_color": None,
        "kf_anim": "fade-in",
        "y": -0.56,
    },
    "TS: Aria (Crisp Coral Accent)": {
        "font": FontType.Anton,
        "font_file": "CapCutSansText-Bold.otf",
        "size": 8.4,
        "color": (1.0, 0.45, 0.38),
        "border_color": (0.05, 0.05, 0.08),
        "border_width": 52.0,
        "bg_color": None,
        "kf_anim": "scale-in",
        "y": -0.50,
    },
}


@dataclass
class SRTCue:
    index: int
    start_sec: float
    end_sec: float
    text: str


def parse_srt_text(raw: str) -> list[SRTCue]:
    """Parse raw .srt text into SRTCue items."""

    def _to_sec(ts: str) -> float:
        cleaned = ts.strip().replace(".", ",")
        if "," not in cleaned:
            cleaned = f"{cleaned},000"
        hhmmss, ms = cleaned.split(",", 1)
        parts = hhmmss.split(":")
        if len(parts) != 3:
            raise ValueError(f"Invalid SRT timestamp: {ts!r}")
        h, m, s = (int(x) for x in parts)
        return h * 3600 + m * 60 + s + int(ms[:3].ljust(3, "0")) / 1000.0

    cues: list[SRTCue] = []
    blocks = [b.strip() for b in raw.lstrip("\ufeff").replace("\r\n", "\n").split("\n\n") if b.strip()]
    for blk in blocks:
        lines = blk.splitlines()
        if len(lines) < 2:
            continue
        ts_line = lines[1] if "-->" in lines[1] else lines[0]
        if "-->" not in ts_line:
            continue
        s_str, e_str = ts_line.split("-->", 1)
        e_str = e_str.strip().split()[0]
        txt_lines = lines[2:] if "-->" in lines[1] else lines[1:]
        s_sec = _to_sec(s_str)
        e_sec = _to_sec(e_str)
        cues.append(
            SRTCue(
                index=len(cues) + 1,
                start_sec=s_sec,
                end_sec=max(s_sec + 0.05, e_sec),
                text="\n".join(txt_lines).strip(),
            )
        )
    return cues


def parse_srt_file(srt_path: Path) -> list[SRTCue]:
    """Parse standard .srt subtitle file into SRTCue items."""
    return parse_srt_text(srt_path.read_text(encoding="utf-8-sig"))


def _fmt_srt_ts(sec: float) -> str:
    ms = max(0, int(round(sec * 1000)))
    h, r = divmod(ms, 3_600_000)
    m, r = divmod(r, 60_000)
    s, ms = divmod(r, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def cues_to_srt_text(cues: list[SRTCue]) -> str:
    """Serialize SRTCues back to standard .srt text."""
    blocks = [
        f"{idx}\n{_fmt_srt_ts(c.start_sec)} --> {_fmt_srt_ts(max(c.end_sec, c.start_sec + 0.08))}\n{c.text}"
        for idx, c in enumerate(cues, start=1)
    ]
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def words_to_srt_cues(
    words: list[dict],
    *,
    words_per_segment: int = 3,
    max_dur_sec: float = 1.8,
    pause_gap_sec: float = 0.35,
) -> list[SRTCue]:
    """Group word timestamps into configurable 1..N words-per-timeline SRT cues."""
    cues: list[SRTCue] = []
    buf: list[dict] = []
    max_w = max(1, int(words_per_segment))

    for w in words:
        if not buf:
            buf.append(w)
            continue
        gap = float(w["s"]) - float(buf[-1]["e"])
        span = float(w["e"]) - float(buf[0]["s"])
        if len(buf) >= max_w or gap > pause_gap_sec or span > max_dur_sec:
            cues.append(
                SRTCue(
                    len(cues) + 1,
                    round(float(buf[0]["s"]), 2),
                    round(max(float(buf[-1]["e"]), float(buf[0]["s"]) + 0.15), 2),
                    " ".join(x["w"] for x in buf),
                )
            )
            buf = [w]
        else:
            buf.append(w)
    if buf:
        cues.append(
            SRTCue(
                len(cues) + 1,
                round(float(buf[0]["s"]), 2),
                round(max(float(buf[-1]["e"]), float(buf[0]["s"]) + 0.15), 2),
                " ".join(x["w"] for x in buf),
            )
        )
    return cues


def resegment_cues(
    cues: list[SRTCue],
    *,
    words_per_segment: int = 3,
    max_dur_sec: float = 1.8,
    pause_gap_sec: float = 0.35,
) -> list[SRTCue]:
    """Re-segment any external SRT cue list into 1..N words-per-timeline proportionally."""
    synth_words: list[dict[str, Any]] = []
    for c in cues:
        tokens = [t for t in c.text.replace("\n", " ").split(" ") if t.strip()]
        if not tokens:
            continue
        dur = max(0.08, c.end_sec - c.start_sec)
        step = dur / len(tokens)
        for i, tok in enumerate(tokens):
            synth_words.append(
                {
                    "w": tok,
                    "s": round(c.start_sec + i * step, 3),
                    "e": round(c.start_sec + (i + 1) * step, 3),
                }
            )
    return words_to_srt_cues(
        synth_words,
        words_per_segment=words_per_segment,
        max_dur_sec=max_dur_sec,
        pause_gap_sec=pause_gap_sec,
    )


def resegment_draft_words(
    draft_dir: Path,
    *,
    words_per_segment: int = 3,
    max_dur_sec: float = 1.8,
    pause_gap_sec: float = 0.35,
) -> list[SRTCue] | None:
    """Re-segment cached Whisper words.json mapped onto the current CapCut timeline."""
    info = get_primary_video_info(draft_dir)
    media = info["media_path"]
    if not media:
        return None
    words_file = media.with_suffix(".words.json")
    if not words_file.exists():
        return None
    raw_words = json.loads(words_file.read_text(encoding="utf-8"))
    tl_words = _map_source_words_to_timeline(raw_words, info["segments"])
    return words_to_srt_cues(
        tl_words,
        words_per_segment=words_per_segment,
        max_dur_sec=max_dur_sec,
        pause_gap_sec=pause_gap_sec,
    )


def _split_cue_into_lines(text: str, lines_per_cue: int = 1) -> list[str]:
    """Split a caption cue cleanly into 1..3 balanced display lines preserving word order."""
    n_lines = max(1, min(3, int(lines_per_cue or 1)))
    raw = str(text or "").strip()
    if not raw or n_lines == 1:
        return [raw] if raw else []
    if "\n" in raw or "|" in raw:
        parts = [p.strip() for p in raw.replace("|", "\n").splitlines() if p.strip()]
        if len(parts) >= n_lines:
            return parts[: n_lines - 1] + [" ".join(parts[n_lines - 1 :])]
        return parts
    words = raw.split()
    if len(words) <= 1:
        return [raw]
    n_lines = min(n_lines, len(words))
    out: list[str] = []
    start = 0
    for li in range(n_lines):
        rem_words = len(words) - start
        rem_lines = n_lines - li
        take = max(1, (rem_words + rem_lines - 1) // rem_lines)
        out.append(" ".join(words[start : start + take]))
        start += take
    return [ln for ln in out if ln]


def transcribe_to_srt_cues(
    draft_dir: Path,
    model: str = "base",
    max_words: int = 3,
    max_dur_sec: float = 1.8,
    pause_gap_sec: float = 0.35,
    language: str = "auto",
) -> tuple[list[SRTCue], Path]:
    """Transcribe draft's primary media via Whisper and map cues to the active CapCut timeline."""
    from faster_whisper import WhisperModel

    info = get_primary_video_info(draft_dir)
    media = info["media_path"]
    if not media or not media.exists():
        raise FileNotFoundError(f"Source video not found: {media}")

    audio = _decode_pcm_16k(media)
    whisper = WhisperModel(model, device="cpu", compute_type="int8")
    lang_norm = str(language or "auto").strip().lower()
    tr_kw: dict[str, Any] = {"word_timestamps": True, "vad_filter": True}
    if lang_norm in ("hinglish", "hinglish romanized"):
        tr_kw["language"] = "en"
        tr_kw["initial_prompt"] = (
            "Namaste dosto, aaj hum seekhenge how to edit viral reels fast. "
            "Dekho ye trick aur step by step follow karo."
        )
    elif lang_norm not in ("", "auto", "auto detect"):
        tr_kw["language"] = lang_norm
    segs, _ = whisper.transcribe(audio, **tr_kw)
    words = [
        {"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)}
        for s in segs
        for w in (s.words or [])
        if w.word.strip()
    ]
    _atomic_write_text(media.with_suffix(".words.json"), json.dumps(words, indent=2))

    tl_words = _map_source_words_to_timeline(words, info["segments"])
    cues = words_to_srt_cues(
        tl_words,
        words_per_segment=max_words,
        max_dur_sec=max_dur_sec,
        pause_gap_sec=pause_gap_sec,
    )
    srt_out = _backup_dir(draft_dir) / "studio_captions.srt"
    _atomic_write_text(srt_out, cues_to_srt_text(cues))
    return cues, srt_out


@dataclass(frozen=True)
class TemplateTextClip:
    track_index: int
    seg_index: int
    preview_text: str
    font_size: float
    text_color: str
    y_pos: float
    has_anim: bool = False
    anim_summary: str = ""
    is_compound: bool = False


def _summarize_capcut_seg_motion(seg: dict[str, Any], mats: dict[str, Any]) -> tuple[bool, str]:
    """Inspect a CapCut TextSegment for custom In/Out/Loop animations, Keyframes & Text Effects."""
    parts: list[str] = []
    refs = set(seg.get("extra_material_refs") or [])
    for ma in mats.get("material_animations") or []:
        if isinstance(ma, dict) and ma.get("id") in refs:
            for a in ma.get("animations") or []:
                nm = str(a.get("name") or "").strip()
                tp = str(a.get("type") or "").strip().lower()
                if nm:
                    tag = {"in": "In", "out": "Out", "group": "Loop", "loop": "Loop"}.get(tp, tp.title() or "Anim")
                    parts.append(f"{tag}: {nm}")
    for ef in mats.get("effects") or []:
        if isinstance(ef, dict) and ef.get("id") in refs and ef.get("name"):
            parts.append(f"FX: {ef['name']}")
    kf_props = [str(k.get("property_type", "")).replace("KFType", "") for k in (seg.get("common_keyframes") or []) if isinstance(k, dict)]
    if kf_props:
        parts.append("KFs: " + ",".join(kf_props[:3]))
    return bool(parts), " · ".join(parts)


def list_template_text_clips(template_draft_dir: Path) -> list[TemplateTextClip]:
    """List every styled text clip (including animated clips & Compound clips) inside a CapCut draft."""
    data = _load_draft_json(template_draft_dir)
    out: list[TemplateTextClip] = []

    def _collect_from_container(container: dict[str, Any], *, track_offset: int = 0, is_compound: bool = False, compound_label: str = "") -> None:
        mats = container.get("materials") or {}
        text_mats = {m["id"]: m for m in mats.get("texts", []) if isinstance(m, dict) and "id" in m}
        for ti, trk in enumerate(container.get("tracks", [])):
            if trk.get("type") != "text":
                continue
            for si, seg in enumerate(trk.get("segments", [])):
                tmat = text_mats.get(seg.get("material_id"))
                if not tmat:
                    continue
                txt = ""
                try:
                    txt = str(json.loads(tmat.get("content", "{}")).get("text", "")).replace("\n", " ").strip()
                except Exception:
                    txt = str(tmat.get("base_content", "")).strip()
                if compound_label:
                    txt = f"[{compound_label}] {txt or '(text)'}"
                y_pos = float(((seg.get("clip") or {}).get("transform") or {}).get("y", 0.0))
                has_anim, anim_sum = _summarize_capcut_seg_motion(seg, mats)
                out.append(
                    TemplateTextClip(
                        track_index=track_offset - ti if is_compound else ti,
                        seg_index=si,
                        preview_text=txt[:45] or "(empty)",
                        font_size=float(tmat.get("font_size", 8.0)),
                        text_color=str(tmat.get("text_color", "#ffffff")),
                        y_pos=round(y_pos, 2),
                        has_anim=has_anim,
                        anim_summary=anim_sum,
                        is_compound=is_compound,
                    )
                )

    _collect_from_container(data)
    # Also scan nested Compound Clips (materials.drafts) so custom animated captions inside Compounds can be cloned!
    for ci, md in enumerate((data.get("materials") or {}).get("drafts", []) or []):
        sub = md.get("draft") if isinstance(md, dict) else None
        if isinstance(sub, dict):
            c_name = str(sub.get("name") or f"Compound #{ci + 1}")
            # Encode track_index as -(ci * 1000 + local_ti + 1) so root indices >= 0 never collide
            mats = sub.get("materials") or {}
            text_mats = {m["id"]: m for m in mats.get("texts", []) if isinstance(m, dict) and "id" in m}
            for ti, trk in enumerate(sub.get("tracks", [])):
                if trk.get("type") != "text":
                    continue
                for si, seg in enumerate(trk.get("segments", [])):
                    tmat = text_mats.get(seg.get("material_id"))
                    if not tmat:
                        continue
                    try:
                        txt = str(json.loads(tmat.get("content", "{}")).get("text", "")).replace("\n", " ").strip()
                    except Exception:
                        txt = str(tmat.get("base_content", "")).strip()
                    y_pos = float(((seg.get("clip") or {}).get("transform") or {}).get("y", 0.0))
                    has_anim, anim_sum = _summarize_capcut_seg_motion(seg, mats)
                    out.append(
                        TemplateTextClip(
                            track_index=-(ci * 1000 + ti + 1),
                            seg_index=si,
                            preview_text=f"[{c_name}] {(txt or '(text)')[:30]}",
                            font_size=float(tmat.get("font_size", 8.0)),
                            text_color=str(tmat.get("text_color", "#ffffff")),
                            y_pos=round(y_pos, 2),
                            has_anim=has_anim,
                            anim_summary=anim_sum,
                            is_compound=True,
                        )
                    )
    return out


def _hex_to_rgb_unit(hex_color: str) -> list[float]:
    cleaned = hex_color.strip()
    if not re.fullmatch(r"#?[0-9A-Fa-f]{6}", cleaned):
        raise ValueError(f"Invalid hex color: {hex_color!r} (expected #RRGGBB)")
    h = cleaned.lstrip("#")
    return [int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0]


def _normalize_non_overlapping_cues(cues: list[SRTCue]) -> list[SRTCue]:
    ordered = sorted(
        (SRTCue(c.index, max(0.0, float(c.start_sec)), max(float(c.start_sec) + 0.05, float(c.end_sec)), c.text.strip())
         for c in cues if c.text.strip()),
        key=lambda x: (x.start_sec, x.end_sec),
    )
    fixed: list[SRTCue] = []
    for i, c in enumerate(ordered):
        s = c.start_sec
        e = c.end_sec
        if fixed and s < fixed[-1].end_sec:
            s = fixed[-1].end_sec
        nxt_s = ordered[i + 1].start_sec if i + 1 < len(ordered) else float("inf")
        if nxt_s > s + 0.05 and e > nxt_s:
            e = nxt_s
        if e <= s:
            e = s + 0.05
        fixed.append(SRTCue(len(fixed) + 1, round(s, 3), round(e, 3), c.text))
    return fixed


def _expand_word_by_word(cues: list[SRTCue]) -> list[SRTCue]:
    expanded: list[SRTCue] = []
    for cue in cues:
        tokens = [t for t in cue.text.replace("\n", " ").split(" ") if t.strip()]
        if not tokens:
            continue
        span = max(0.06 * len(tokens), cue.end_sec - cue.start_sec)
        step = span / len(tokens)
        for i, tok in enumerate(tokens):
            ws = cue.start_sec + i * step
            we = cue.start_sec + (i + 1) * step
            expanded.append(SRTCue(len(expanded) + 1, ws, max(ws + 0.05, we), tok))
    return _normalize_non_overlapping_cues(expanded)


def _is_highlight_cue(
    text: str,
    *,
    keywords: list[str] | None = None,
    highlight_numbers: bool = False,
    highlight_caps: bool = False,
) -> bool:
    kw_set = {k.strip().lower() for k in (keywords or []) if k.strip()}
    if not kw_set and not highlight_numbers and not highlight_caps:
        return False
    low = text.lower()
    if kw_set and any(k in low for k in kw_set):
        return True
    tokens = re.findall(r"[A-Za-z0-9$%]+", text)
    if highlight_numbers and any(any(ch.isdigit() for ch in t) for t in tokens):
        return True
    if highlight_caps and any(len(t) >= 2 and t.isupper() and t.isalpha() for t in tokens):
        return True
    return False


def _resolve_template_container(tpl_data: dict[str, Any], track_index: int) -> tuple[dict[str, Any], int]:
    """Resolve root draft or nested Compound Clip container encoded by negative track_index."""
    if track_index >= 0:
        return tpl_data, track_index
    enc = -track_index - 1
    ci = enc // 1000
    local_ti = enc % 1000
    drafts_list = (tpl_data.get("materials") or {}).get("drafts") or []
    if 0 <= ci < len(drafts_list) and isinstance(drafts_list[ci], dict):
        sub = drafts_list[ci].get("draft")
        if isinstance(sub, dict):
            return sub, local_ti
    raise IndexError(f"Compound template container #{ci} not found in draft.")


def _clone_single_capcut_text_cue(
    *,
    cue: SRTCue,
    tpl_seg: dict[str, Any],
    tpl_tmat: dict[str, Any],
    ref_lookup: dict[str, tuple[str, dict[str, Any]]],
    mats: dict[str, Any],
    override_size: float | None,
    override_y: float | None,
    override_color_hex: str | None,
    tpl_graph_lookup: dict[str, dict[str, Any]] | None = None,
    dst_data: dict[str, Any] | None = None,
    copy_motion: bool = True,
) -> tuple[dict[str, Any], dict[str, Any]]:
    new_seg = deepcopy(tpl_seg)
    new_tmat = deepcopy(tpl_tmat)
    new_seg_id = uuid.uuid4().hex
    new_mat_id = uuid.uuid4().hex
    new_seg["id"] = new_seg_id
    new_seg["material_id"] = new_mat_id

    start_us = int(round(max(0.0, cue.start_sec) * 1_000_000))
    dur_us = int(round(max(0.05, cue.end_sec - cue.start_sec) * 1_000_000))
    new_seg["target_timerange"] = {"start": start_us, "duration": dur_us}
    if "render_timerange" in new_seg:
        new_seg["render_timerange"] = {"start": 0, "duration": 0}
    if override_y is not None:
        new_seg.setdefault("clip", {}).setdefault("transform", {})["y"] = float(override_y)

    # Scale & regenerate UUIDs inside cloned common_keyframes + referenced keyframe_graph_list entries
    tpl_dur_us = int((tpl_seg.get("target_timerange") or {}).get("duration", 0) or 0)
    kf_scale_t = (dur_us / float(tpl_dur_us)) if tpl_dur_us > 10_000 and dur_us > 0 else 1.0
    if not copy_motion:
        new_seg["common_keyframes"] = []
        new_seg["keyframe_refs"] = []
    else:
        for kf_list_obj in new_seg.get("common_keyframes") or []:
            if isinstance(kf_list_obj, dict):
                kf_list_obj["id"] = uuid.uuid4().hex.upper()
                for kf_pt in kf_list_obj.get("keyframe_list") or []:
                    if isinstance(kf_pt, dict):
                        kf_pt["id"] = uuid.uuid4().hex.upper()
                        old_gid = str(kf_pt.get("graphID") or "")
                        if old_gid and tpl_graph_lookup and dst_data is not None and old_gid in tpl_graph_lookup:
                            g_clone = deepcopy(tpl_graph_lookup[old_gid])
                            new_gid = str(uuid.uuid4()).upper()
                            g_clone["id"] = new_gid
                            dst_data.setdefault("keyframe_graph_list", []).append(g_clone)
                            kf_pt["graphID"] = new_gid
                        if "time_offset" in kf_pt and kf_scale_t != 1.0:
                            kf_pt["time_offset"] = min(dur_us, max(0, int(round(int(kf_pt["time_offset"]) * kf_scale_t))))

        new_krefs: list[str] = []
        for kref in tpl_seg.get("keyframe_refs") or []:
            found_kr = ref_lookup.get(kref)
            if found_kr:
                bkt, kr_obj = found_kr
                kr_c = deepcopy(kr_obj)
                new_kid = uuid.uuid4().hex
                kr_c["id"] = new_kid
                mats.setdefault(bkt, []).append(kr_c)
                new_krefs.append(new_kid)
        if new_krefs:
            new_seg["keyframe_refs"] = new_krefs

    cloned_refs: list[str] = []
    for old_ref in tpl_seg.get("extra_material_refs", []):
        found = ref_lookup.get(old_ref)
        if not found:
            continue
        bucket, obj = found
        if bucket == "material_animations" and not copy_motion:
            continue
        cloned_obj = deepcopy(obj)
        new_ref_id = uuid.uuid4().hex
        cloned_obj["id"] = new_ref_id
        if bucket == "material_animations" and isinstance(cloned_obj.get("animations"), list):
            anims_list = [a for a in cloned_obj["animations"] if isinstance(a, dict)]
            # Prevent In + Out from overlapping on short cues by scaling proportionally if needed
            in_sum = sum(max(0, int(a.get("duration", 0))) for a in anims_list if a.get("type") == "in")
            out_sum = sum(max(0, int(a.get("duration", 0))) for a in anims_list if a.get("type") == "out")
            io_scale = (dur_us / float(in_sum + out_sum)) if (in_sum + out_sum) > dur_us and (in_sum + out_sum) > 0 else 1.0
            for anim in anims_list:
                orig_dur = max(0, int(anim.get("duration", dur_us)))
                orig_start = max(0, int(anim.get("start", 0)))
                atype = str(anim.get("type") or "")
                if atype in ("in", "out"):
                    a_dur = min(dur_us, max(60_000, int(round(orig_dur * io_scale)))) if orig_dur > 0 else 0
                    anim["duration"] = a_dur
                    # Preserve CapCut Desktop's native start=0 for 'out', or shift pycapcut start proportionally
                    anim["start"] = 0 if (atype == "in" or orig_start == 0) else max(0, dur_us - a_dur)
                else:
                    # Loop / group animation covers full remaining interior duration
                    anim["duration"] = min(dur_us, max(80_000, int(round(orig_dur * kf_scale_t))) if orig_dur > 0 else dur_us)
                    anim["start"] = min(int(round(orig_start * kf_scale_t)), max(0, dur_us - anim["duration"]))
        mats.setdefault(bucket, []).append(cloned_obj)
        cloned_refs.append(new_ref_id)
    new_seg["extra_material_refs"] = cloned_refs

    new_tmat["id"] = new_mat_id
    if "base_content" in new_tmat:
        new_tmat["base_content"] = cue.text
    if override_size is not None:
        new_tmat["font_size"] = float(override_size)
    if override_color_hex:
        new_tmat["text_color"] = override_color_hex

    utf16_len = len(cue.text.encode("utf-16-le")) // 2
    try:
        cobj = json.loads(new_tmat.get("content") or "{}")
        if not isinstance(cobj, dict):
            cobj = {}
    except Exception:
        cobj = {}
    orig_txt = str(cobj.get("text") or "")
    orig_u16 = max(1, len(orig_txt.encode("utf-16-le")) // 2)
    cobj["text"] = cue.text
    styles = cobj.get("styles") or [{}]
    if override_color_hex or override_size is not None or len(styles) <= 1:
        st0 = deepcopy(styles[0]) if isinstance(styles[0], dict) else {}
        st0["range"] = [0, utf16_len]
        if override_size is not None:
            st0["size"] = float(override_size)
        if override_color_hex:
            solid = st0.setdefault("fill", {}).setdefault("content", {})
            solid["render_type"] = "solid"
            solid_cfg = solid.setdefault("solid", {})
            solid_cfg["alpha"] = float(solid_cfg.get("alpha", 1.0))
            solid_cfg["color"] = _hex_to_rgb_unit(override_color_hex)
        cobj["styles"] = [st0]
    else:
        # Preserve multi-span custom CapCut styles/effects/colors across new cue length
        remapped: list[dict[str, Any]] = []
        for idx_s, st in enumerate(styles):
            if not isinstance(st, dict):
                continue
            scpy = deepcopy(st)
            rng = scpy.get("range") or [0, orig_u16]
            s0 = int(round((rng[0] / float(orig_u16)) * utf16_len)) if idx_s > 0 else 0
            s1 = int(round((rng[1] / float(orig_u16)) * utf16_len)) if idx_s < len(styles) - 1 else utf16_len
            scpy["range"] = [max(0, min(utf16_len, s0)), max(s0, min(utf16_len, s1))]
            remapped.append(scpy)
        cobj["styles"] = remapped or [{"range": [0, utf16_len]}]
    new_tmat["content"] = json.dumps(cobj, ensure_ascii=False)
    return new_seg, new_tmat


def _index_template_refs(tpl_data: dict[str, Any]) -> dict[str, tuple[str, dict[str, Any]]]:
    ref_lookup: dict[str, tuple[str, dict[str, Any]]] = {}
    for bucket, items in tpl_data.get("materials", {}).items():
        if isinstance(items, list):
            for obj in items:
                if isinstance(obj, dict) and obj.get("id"):
                    ref_lookup[obj["id"]] = (bucket, obj)
    return ref_lookup


def apply_cloned_template_captions(
    draft_dir: Path,
    template_draft_dir: Path,
    track_index: int,
    seg_index: int,
    cues: list[SRTCue],
    *,
    word_by_word: bool = False,
    override_size: float | None = None,
    override_y: float | None = None,
    override_color_hex: str | None = None,
    highlight_template_clip: tuple[int, int] | None = None,
    highlight_keywords: list[str] | None = None,
    highlight_numbers: bool = False,
    highlight_caps: bool = False,
    highlight_color_hex: str | None = None,
    highlight_scale_mult: float = 1.15,
    behind_subject: bool = False,
    origin_point: tuple[float, float] | None = None,
    copy_motion: bool = True,
    replace_existing: bool = True,
) -> int:
    """Clone primary (and optional highlight) CapCut styled TextSegments onto studio_captions (preserving animations, keyframes, graphs, effects, glow & compound templates)."""
    if not cues:
        raise ValueError("No caption cues to apply.")
    if override_color_hex:
        _hex_to_rgb_unit(override_color_hex)
    if highlight_color_hex:
        _hex_to_rgb_unit(highlight_color_hex)

    final_cues = _expand_word_by_word(cues) if word_by_word else _normalize_non_overlapping_cues(cues)
    if not final_cues:
        raise ValueError("No non-empty caption cues to apply.")

    tpl_root = _load_draft_json(template_draft_dir)
    tpl_data, eff_track_idx = _resolve_template_container(tpl_root, track_index)
    tpl_seg = tpl_data["tracks"][eff_track_idx]["segments"][seg_index]
    tpl_mats = tpl_data.get("materials", {})
    tpl_tmat = next((m for m in tpl_mats.get("texts", []) if m.get("id") == tpl_seg.get("material_id")), None)
    if not tpl_tmat:
        raise RuntimeError("Template text material not found in selected CapCut draft.")
    ref_lookup = _index_template_refs(tpl_data)
    graph_lookup = {
        str(g.get("id")): g
        for g in (tpl_data.get("keyframe_graph_list") or tpl_root.get("keyframe_graph_list") or [])
        if isinstance(g, dict) and g.get("id")
    }

    hl_seg = None
    hl_tmat = None
    hl_ref_lookup = ref_lookup
    if highlight_template_clip is not None:
        hti, hsi = highlight_template_clip
        hl_container, eff_hti = _resolve_template_container(tpl_root, hti)
        hl_seg = hl_container["tracks"][eff_hti]["segments"][hsi]
        hl_mats = hl_container.get("materials", {})
        hl_tmat = next((m for m in hl_mats.get("texts", []) if m.get("id") == hl_seg.get("material_id")), None)
        if hl_container is not tpl_data:
            hl_ref_lookup = _index_template_refs(hl_container)

    def _template_font_size(tmat: dict[str, Any]) -> float:
        try:
            cstyles = json.loads(tmat.get("content") or "{}").get("styles") or []
            if cstyles and isinstance(cstyles[0], dict) and "size" in cstyles[0]:
                return float(cstyles[0]["size"])
        except Exception:
            pass
        return float(tmat.get("font_size", 8.0))

    save_snapshot(draft_dir, "before_cloned_captions")
    data = _load_draft_json(draft_dir)
    if replace_existing:
        data["tracks"] = [
            t
            for t in data.get("tracks", [])
            if t.get("name") not in ("studio_captions", "studio_captions_line2", "studio_captions_line3", "subject_cutout_overlay")
        ]

    cap_track = {
        "attribute": 0,
        "flag": 0,
        "id": uuid.uuid4().hex,
        "is_default_name": False,
        "name": "studio_captions",
        "segments": [],
        "type": "text",
    }

    mats = data.setdefault("materials", {})
    texts_mat = mats.setdefault("texts", [])

    for cue in final_cues:
        is_hl = _is_highlight_cue(
            cue.text,
            keywords=highlight_keywords,
            highlight_numbers=highlight_numbers,
            highlight_caps=highlight_caps,
        )
        use_hl_tpl = is_hl and hl_seg is not None and hl_tmat is not None
        active_tmat = hl_tmat if use_hl_tpl else tpl_tmat
        base_size = override_size if override_size is not None else _template_font_size(active_tmat)
        eff_size = round(base_size * highlight_scale_mult, 2) if (is_hl and not use_hl_tpl and highlight_scale_mult != 1.0) else override_size
        eff_col = (highlight_color_hex or override_color_hex) if (is_hl and not use_hl_tpl) else override_color_hex

        new_seg, new_tmat = _clone_single_capcut_text_cue(
            cue=cue,
            tpl_seg=hl_seg if use_hl_tpl else tpl_seg,
            tpl_tmat=active_tmat,
            ref_lookup=hl_ref_lookup if use_hl_tpl else ref_lookup,
            mats=mats,
            override_size=eff_size,
            override_y=override_y,
            override_color_hex=eff_col,
            tpl_graph_lookup=graph_lookup,
            dst_data=data,
            copy_motion=copy_motion,
        )
        if origin_point is not None and not new_seg.get("common_keyframes"):
            dur_u = int(new_seg["target_timerange"]["duration"])
            anim_u = min(dur_u // 2, 220_000)
            dest_y = float(((new_seg.get("clip") or {}).get("transform") or {}).get("y", -0.52))
            ox, oy = origin_point
            new_seg["common_keyframes"] = [
                build_capcut_curved_kf_list("KFTypePositionX", [(0, ox), (anim_u, 0.0)], "Snap Out (Smooth Settle)"),
                build_capcut_curved_kf_list("KFTypePositionY", [(0, oy), (anim_u, dest_y)], "Snap Out (Smooth Settle)"),
                build_capcut_curved_kf_list("KFTypeScaleX", [(0, 0.28), (anim_u, 1.0)], "Snap Out (Smooth Settle)"),
            ]
        new_seg["render_index"] = 14000
        texts_mat.append(new_tmat)
        cap_track["segments"].append(new_seg)

    data.setdefault("tracks", []).append(cap_track)
    if behind_subject:
        try:
            info = get_primary_video_info(draft_dir)
            _attach_subject_cutout_to_data(draft_dir, data, info)
        except Exception:
            pass
    _gc_unreferenced_materials(data)
    _save_draft_json(draft_dir, data)
    return len(final_cues)


_FONT_CACHE: list[tuple[str, str]] | None = None


def list_available_local_fonts() -> list[tuple[str, str]]:
    """Return deduplicated [(display_name, forward_slash_path)] across workspace & CapCut font folders."""
    global _FONT_CACHE
    if _FONT_CACHE is not None:
        return list(_FONT_CACHE)

    seen_names: set[str] = set()
    found: list[tuple[str, str]] = []
    local_app = Path(os.environ.get("LOCALAPPDATA", ""))
    roots = [
        ROOT / "repos" / "claude-video-effects" / "fonts",
        local_app / "CapCut" / "User Data" / "Cache" / "AITextTemplate" / "Resource",
        local_app / "CapCut" / "User Data" / "Cache" / "effect",
        local_app / "CapCut" / "User Data" / "Resources" / "Font" / "SystemFont",
    ]
    apps_dir = local_app / "CapCut" / "Apps"
    if apps_dir.exists():
        for sf in sorted(apps_dir.glob("*/Resources/Font/SystemFont"), reverse=True):
            roots.append(sf)

    for folder in roots:
        if not folder.exists():
            continue
        for p in sorted(folder.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in (".ttf", ".otf"):
                continue
            if "__MACOSX" in p.parts or p.name.startswith("._"):
                continue
            stem_key = p.name.lower()
            if stem_key in seen_names:
                continue
            seen_names.add(stem_key)
            found.append((p.stem, str(p.resolve()).replace("\\", "/")))

    _FONT_CACHE = found
    return list(found)


def _resolve_capcut_font_path(font_filename: str = "CapCutSansText-Bold.otf") -> str:
    """Resolve any local workspace or CapCut TTF/OTF font path (never overriding custom fonts with sans default)."""
    if not font_filename:
        font_filename = "CapCutSansText-Bold.otf"
    direct = Path(font_filename)
    if direct.is_file():
        return str(direct.resolve()).replace("\\", "/")

    target_low = font_filename.lower()
    target_stem = Path(font_filename).stem.lower()
    fonts = list_available_local_fonts()
    for _disp, fpath in fonts:
        if Path(fpath).name.lower() == target_low:
            return fpath
    for _disp, fpath in fonts:
        if Path(fpath).stem.lower() == target_stem:
            return fpath
    for _disp, fpath in fonts:
        if "capcutsanstext-bold" in fpath.lower():
            return fpath
    return fonts[0][1] if fonts else ""


def _build_free_caption_keyframes(
    kf_anim: str,
    dur_us: int,
    y_pos: float,
    *,
    enter_ms: int | None = None,
    overshoot_ratio: float | None = None,
) -> list[dict[str, Any]]:
    """Build 100% free CapCut-native entrance keyframe lists (honoring measured reference timing/overshoot)."""
    if not kf_anim or kf_anim == "none" or dur_us < 120_000:
        return []
    target_anim_us = (enter_ms * 1000) if enter_ms else 200_000
    anim_us = min(dur_us // 2, max(60_000, min(420_000, target_anim_us)))
    peak_ov = max(1.02, min(1.38, float(overshoot_ratio or 1.10)))
    out: list[dict[str, Any]] = []
    if kf_anim == "pop-in":
        out.append(build_capcut_curved_kf_list("KFTypeScaleX", [(0, 0.72), (anim_us // 2, round(peak_ov, 3)), (anim_us, 1.0)], "Snap Out (Smooth Settle)"))
    elif kf_anim == "scale-in":
        out.append(build_capcut_curved_kf_list("KFTypeScaleX", [(0, 0.78), (anim_us, 1.0)], "Ease In-Out"))
    elif kf_anim == "snap-in":
        mid = max(40_000, anim_us // 2)
        out.append(build_capcut_curved_kf_list("KFTypeScaleX", [(0, max(1.22, round(peak_ov + 0.14, 3))), (mid, 0.97), (anim_us, 1.0)], "Whip (Steep Snappy)"))
    elif kf_anim == "slam-in":
        mid = max(40_000, anim_us // 2)
        out.append(build_capcut_curved_kf_list("KFTypeScaleX", [(0, max(1.32, round(peak_ov + 0.22, 3))), (mid, 0.96), (anim_us, 1.0)], "Whip (Steep Snappy)"))
        out.append(build_capcut_curved_kf_list("KFTypePositionY", [(0, round(y_pos + 0.035, 4)), (mid, y_pos)], "Snap Out (Smooth Settle)"))
    elif kf_anim == "wobble-in":
        t1, t2 = max(40_000, anim_us // 3), max(80_000, (anim_us * 2) // 3)
        out.append(build_capcut_curved_kf_list("KFTypeScaleX", [(0, 0.85), (t1, round(peak_ov, 3)), (t2, 0.96), (anim_us, 1.0)], "Ease In-Out"))
    elif kf_anim == "rise-in":
        out.append(build_capcut_curved_kf_list("KFTypePositionY", [(0, round(y_pos - 0.04, 4)), (anim_us, y_pos)], "Snap Out (Smooth Settle)"))
        out.append(build_capcut_curved_kf_list("KFTypeAlpha", [(0, 0.0), (anim_us, 1.0)], "Ease In-Out"))
    elif kf_anim == "slide-in":
        out.append(build_capcut_curved_kf_list("KFTypePositionX", [(0, -0.06), (anim_us, 0.0)], "Snap Out (Smooth Settle)"))
        out.append(build_capcut_curved_kf_list("KFTypeAlpha", [(0, 0.0), (anim_us, 1.0)], "Ease In-Out"))
    elif kf_anim == "fade-in":
        out.append(build_capcut_curved_kf_list("KFTypeAlpha", [(0, 0.0), (anim_us, 1.0)], "Ease In-Out"))
    return out


def _word_matches_highlight(
    tok: str,
    kw_set: set[str],
    *,
    highlight_numbers: bool,
    highlight_caps: bool,
) -> bool:
    clean = "".join(ch for ch in tok if ch.isalnum())
    if not clean:
        return False
    low = clean.lower()
    if kw_set and (low in kw_set or any(k in low for k in kw_set)):
        return True
    if highlight_numbers and any(ch.isdigit() for ch in clean):
        return True
    alpha = "".join(ch for ch in tok if ch.isalpha())
    if highlight_caps and len(alpha) >= 2 and alpha.isupper():
        return True
    return False


def _build_inline_content_styles(
    cue_text: str,
    base_style: dict[str, Any],
    font_path: str,
    *,
    base_size: float,
    hl_color_rgb: tuple[float, float, float] | None,
    hl_size: float,
    kw_set: set[str],
    highlight_numbers: bool,
    highlight_caps: bool,
    highlight_font_path: str | None = None,
    word_font_overrides: dict[str, str] | None = None,
) -> list[dict[str, Any]] | None:
    """Partition multi-word cue UTF-16 ranges into base, highlight, and per-word font style spans."""
    matches = list(re.finditer(r"\S+", cue_text))
    if len(matches) < 2 and not word_font_overrides:
        return None

    wf_norm = {str(k).strip().lower(): _resolve_capcut_font_path(v) for k, v in (word_font_overrides or {}).items() if str(v).strip()}
    token_specs: list[tuple[int, int, bool, str]] = []
    any_custom = False

    for w_idx, m in enumerate(matches):
        tok = m.group(0)
        is_hl = bool(
            hl_color_rgb is not None
            and _word_matches_highlight(
                tok, kw_set, highlight_numbers=highlight_numbers, highlight_caps=highlight_caps
            )
        )
        clean_low = "".join(ch for ch in tok if ch.isalnum()).lower()
        custom_fp = wf_norm.get(f"#{w_idx + 1}") or wf_norm.get(clean_low) or wf_norm.get(tok.lower())
        tok_font = custom_fp or (highlight_font_path if (is_hl and highlight_font_path) else font_path)
        if is_hl or (tok_font and tok_font != font_path):
            any_custom = True
        u0 = len(cue_text[: m.start()].encode("utf-16-le")) // 2
        u1 = len(cue_text[: m.end()].encode("utf-16-le")) // 2
        if u1 > u0:
            token_specs.append((u0, u1, is_hl, tok_font))

    utf16_len = len(cue_text.encode("utf-16-le")) // 2
    if not any_custom:
        return None

    def _clone_span(u0: int, u1: int, is_hl: bool, span_font: str) -> dict[str, Any]:
        st = deepcopy(base_style)
        st["range"] = [u0, u1]
        st["size"] = float(hl_size if is_hl else base_size)
        if span_font:
            st["font"] = {"path": span_font, "id": ""}
        if is_hl and hl_color_rgb is not None:
            st["useLetterColor"] = True
            fill = st.setdefault("fill", {})
            content = fill.setdefault("content", {"render_type": "solid", "solid": {"alpha": 1.0, "color": list(hl_color_rgb)}})
            solid = content.setdefault("solid", {"alpha": 1.0, "color": list(hl_color_rgb)})
            solid["color"] = list(hl_color_rgb)
            for stk in st.get("strokes") or []:
                if isinstance(stk, dict) and "width" in stk:
                    stk["width"] = round(float(stk["width"]) * 1.12, 4)
        return st

    spans: list[dict[str, Any]] = []
    cursor = 0
    for u0, u1, is_hl, tok_font in token_specs:
        if is_hl or (tok_font and tok_font != font_path):
            if u0 > cursor:
                spans.append(_clone_span(cursor, u0, False, font_path))
            spans.append(_clone_span(u0, u1, is_hl, tok_font))
            cursor = u1
    if cursor < utf16_len:
        spans.append(_clone_span(cursor, utf16_len, False, font_path))
    return spans or None


FREE_CAPCUT_TEXT_INTROS: dict[str, Any] = {
    "(None)": None,
    "Pop Out (弹出)": TextIntro.弹出,
    "Bounce Up (向上弹入)": TextIntro.向上弹入,
    "Slide Up (向上滑动)": TextIntro.向上滑动,
    "Slide Right (向右滑动)": TextIntro.向右滑动,
    "Zoom In (放大)": TextIntro.放大,
    "Typewriter (打字机)": TextIntro.打字机,
    "Word-by-Word (逐字)": TextIntro.逐字,
    "Karaoke (卡拉OK)": TextIntro.卡拉OK,
    "Voice Beat (声纹弹跳)": TextIntro.声纹弹跳,
    "Elastic Stretch (弹性伸缩)": TextIntro.弹性伸缩_II,
    "Glitch Pop (故障弹跳)": TextIntro.故障弹跳,
    "Whip In (甩出)": TextIntro.甩出,
    "Fade In (渐显)": TextIntro.渐显,
    "Glow In (微光弹入)": TextIntro.微光弹入,
    "Color Pop (炫彩弹入)": TextIntro.炫彩弹入,
}

FREE_CAPCUT_TEXT_OUTROS: dict[str, Any] = {
    "(None)": None,
    "Fade Out (渐隐)": TextOutro.渐隐,
    "Slide Down (向下滑动)": TextOutro.向下滑动,
    "Shrink Out (缩小)": TextOutro.缩小,
    "Spring Out (弹簧)": TextOutro.弹簧,
    "Fly Out (飞出)": TextOutro.飞出,
    "Glitch Out (故障)": TextOutro.故障,
    "Blur Out (模糊)": TextOutro.模糊,
}

FREE_CAPCUT_TEXT_LOOPS: dict[str, Any] = {
    "(None)": None,
    "Upper Arc Ring (上弧)": TextLoopAnim.上弧,
    "Word Magnify (逐字放大)": TextLoopAnim.逐字放大,
    "Wave Bounce (波浪)": TextLoopAnim.波浪,
    "Float (漂浮)": TextLoopAnim.漂浮,
    "Glow Float (漂浮发光)": TextLoopAnim.漂浮发光,
    "Swing Shake (晃动)": TextLoopAnim.晃动,
    "Heartbeat Pulse (心跳频闪)": TextLoopAnim.心跳频闪,
    "Pixel Bounce (像素跳动)": TextLoopAnim.像素跳动,
    "Random Pop (随机弹跳)": TextLoopAnim.随机弹跳,
}


def _build_raw_cloned_keyframes(
    raw_kfs: dict[str, Any],
    dur_us: int,
    base_y: float,
) -> tuple[list[dict[str, Any]], bool]:
    """Replay RDP-simplified multi-axis curves (ScaleX, ScaleY, PosX, PosY, Rotation, Alpha)."""
    if not raw_kfs or dur_us < 80_000:
        return [], False

    def _pts_us(key: str, *, offset: float = 0.0) -> list[tuple[int, float]]:
        pts = raw_kfs.get(key) or []
        out: list[tuple[int, float]] = []
        last_t = -1
        for pair in pts:
            if not isinstance(pair, (list, tuple)) or len(pair) < 2:
                continue
            t_norm = max(0.0, min(1.0, float(pair[0])))
            t_us = int(round(t_norm * dur_us))
            if t_us <= last_t:
                t_us = last_t + 10_000
            if t_us > dur_us:
                break
            out.append((t_us, round(float(pair[1]) + offset, 4)))
            last_t = t_us
        return out

    sx_pts = _pts_us("scale_x")
    sy_pts = _pts_us("scale_y")
    px_pts = _pts_us("pos_x")
    py_pts = _pts_us("pos_y", offset=base_y)
    rot_pts = _pts_us("rotation")
    alp_pts = _pts_us("alpha")

    out: list[dict[str, Any]] = []
    non_uniform = False
    if sx_pts and sy_pts:
        non_uniform = any(abs(a[1] - b[1]) > 0.035 for a, b in zip(sx_pts, sy_pts)) or (len(sx_pts) != len(sy_pts))

    if len(sx_pts) >= 2 and (max(p[1] for p in sx_pts) - min(p[1] for p in sx_pts) >= 0.03):
        out.append(build_capcut_curved_kf_list("KFTypeScaleX", sx_pts, "Snap Out (Smooth Settle)"))
    if non_uniform and len(sy_pts) >= 2 and (max(p[1] for p in sy_pts) - min(p[1] for p in sy_pts) >= 0.03):
        out.append(build_capcut_curved_kf_list("KFTypeScaleY", sy_pts, "Snap Out (Smooth Settle)"))
    if len(px_pts) >= 2 and (max(p[1] for p in px_pts) - min(p[1] for p in px_pts) >= 0.015):
        out.append(build_capcut_curved_kf_list("KFTypePositionX", px_pts, "Snap Out (Smooth Settle)"))
    if len(py_pts) >= 2 and (max(p[1] for p in py_pts) - min(p[1] for p in py_pts) >= 0.015):
        out.append(build_capcut_curved_kf_list("KFTypePositionY", py_pts, "Snap Out (Smooth Settle)"))
    if len(rot_pts) >= 2 and (max(abs(p[1]) for p in rot_pts) >= 0.6):
        out.append(build_capcut_curved_kf_list("KFTypeRotation", rot_pts, "Ease In-Out"))
    if len(alp_pts) >= 2 and (min(p[1] for p in alp_pts) <= 0.88):
        out.append(build_capcut_curved_kf_list("KFTypeAlpha", alp_pts, "Ease In-Out"))
    return out, non_uniform


def _allocate_non_overlapping_track(
    data: dict[str, Any],
    *,
    track_type: str,
    base_name: str,
    start_us: int,
    dur_us: int,
    flag: int = 0,
    replace_existing: bool = False,
) -> dict[str, Any]:
    """Find or create a named track whose segments never overlap [start_us, start_us + dur_us)."""
    tracks = data.setdefault("tracks", [])
    if replace_existing:
        data["tracks"] = [
            t for t in tracks
            if not (t.get("type") == track_type and str(t.get("name", "")) == base_name)
        ]
        tracks = data["tracks"]
    end_us = start_us + dur_us
    for trk in tracks:
        if trk.get("type") == track_type and str(trk.get("name", "")).startswith(base_name):
            overlap = False
            for s in trk.get("segments") or []:
                tr = s.get("target_timerange") or {}
                s0 = int(tr.get("start", 0))
                e0 = s0 + int(tr.get("duration", 0))
                if start_us < e0 and s0 < end_us:
                    overlap = True
                    break
            if not overlap:
                return trk
    count = sum(1 for t in tracks if t.get("type") == track_type and str(t.get("name", "")).startswith(base_name))
    name = base_name if count == 0 else f"{base_name}_{count + 1}"
    trk = {
        "attribute": 0,
        "flag": flag,
        "id": uuid.uuid4().hex,
        "is_default_name": False,
        "name": name,
        "segments": [],
        "type": track_type,
    }
    tracks.append(trk)
    return trk


def add_overlay_image_to_draft(
    draft_dir: Path,
    image_path: Path,
    start_sec: float,
    end_sec: float,
    *,
    pos_x: float = 0.0,
    pos_y: float = 0.28,
    scale: float = 0.62,
    scale_x: float | None = None,
    scale_y: float | None = None,
    rotation: float = 0.0,
    alpha: float = 1.0,
    flip_horizontal: bool = False,
    flip_vertical: bool = False,
    native_intro: str | None = None,
    native_outro: str | None = None,
    keyframes: list[dict[str, Any]] | None = None,
    render_index: int = 14200,
    track_name: str = "studio_image_overlays",
    replace_track: bool = False,
) -> dict[str, Any]:
    """Insert a custom / generated PNG overlay onto a non-overlapping CapCut video track."""
    img_p = Path(image_path)
    if not img_p.exists():
        raise FileNotFoundError(f"Overlay image not found: {img_p}")
    s_sec = max(0.0, float(start_sec))
    e_sec = max(s_sec + 0.15, float(end_sec))
    start_us = int(round(s_sec * 1_000_000))
    dur_us = int(round((e_sec - s_sec) * 1_000_000))
    sx = float(scale_x if scale_x is not None else scale)
    sy = float(scale_y if scale_y is not None else scale)

    save_snapshot(draft_dir, "before_image_overlay")
    data = _load_draft_json(draft_dir)

    vmat = cc.VideoMaterial(str(img_p))
    vseg = cc.VideoSegment(
        vmat,
        trange(start_us, dur_us),
        clip_settings=ClipSettings(
            transform_x=float(pos_x),
            transform_y=float(pos_y),
            scale_x=sx,
            scale_y=sy,
            rotation=float(rotation),
            alpha=max(0.0, min(1.0, float(alpha))),
            flip_horizontal=bool(flip_horizontal),
            flip_vertical=bool(flip_vertical),
        ),
    )
    mats = data.setdefault("materials", {})
    if native_intro or native_outro:
        try:
            import capcut_catalog as cat
            in_us = min(dur_us // 2, 320_000)
            out_us = min(max(0, dur_us - in_us), 320_000)
            if native_intro and native_intro != "(None)" and in_us >= 100_000:
                vseg.add_animation(cat.resolve_video_intro(native_intro), duration=in_us)
            if native_outro and native_outro != "(None)" and out_us >= 100_000:
                vseg.add_animation(cat.resolve_video_outro(native_outro), duration=out_us)
            if vseg.animations_instance is not None:
                mats.setdefault("material_animations", []).append(vseg.animations_instance.export_json())
        except Exception:
            pass

    mats.setdefault("videos", []).append(vmat.export_json())
    mats.setdefault("speeds", []).append(vseg.speed.export_json())
    seg_json = vseg.export_json()
    seg_json["render_index"] = int(render_index)
    if abs(sx - sy) > 1e-4:
        seg_json["uniform_scale"] = {"on": False, "value": 1.0}
    if keyframes:
        seg_json["common_keyframes"] = list(keyframes)

    target_trk = _allocate_non_overlapping_track(
        data,
        track_type="video",
        base_name=track_name,
        start_us=start_us,
        dur_us=dur_us,
        flag=2,
        replace_existing=replace_track,
    )
    target_trk["segments"].append(seg_json)
    trk_idx = next((i for i, t in enumerate(t for t in data["tracks"] if t.get("type") == "video") if t is target_trk), 0)
    _save_draft_json(draft_dir, data)
    return {
        "image": img_p.name,
        "layer_id": seg_json["id"],
        "segment_id": seg_json["id"],
        "track_type": "video",
        "track_index": trk_idx,
        "clip_index": len(target_trk["segments"]) - 1,
        "start_sec": round(s_sec, 3),
        "end_sec": round(e_sec, 3),
        "track": target_trk["name"],
    }


def add_text_overlay_to_draft(
    draft_dir: Path,
    text: str,
    start_sec: float,
    end_sec: float,
    *,
    pos_x: float = 0.0,
    pos_y: float = 0.0,
    scale_x: float = 1.0,
    scale_y: float = 1.0,
    rotation: float = 0.0,
    alpha: float = 1.0,
    size: float = 10.0,
    font_path: str | None = None,
    color_hex: str = "#FFFFFF",
    border_hex: str | None = None,
    border_width: float = 45.0,
    bg_hex: str | None = None,
    shadow_alpha: float = 0.55,
    glow_color_hex: str | None = None,
    glow_diffuse: float = 48.0,
    bold: bool = True,
    italic: bool = False,
    align: int = 1,
    max_line_width: float = 0.86,
    native_intro: str | None = None,
    native_outro: str | None = None,
    native_loop: str | None = None,
    keyframes: list[dict[str, Any]] | None = None,
    render_index: int = 14900,
    track_name: str = "studio_fx_text",
    replace_track: bool = False,
) -> dict[str, Any]:
    """Place a standalone editable CapCut TextSegment on a named text track without wiping captions."""
    txt_val = str(text or "").strip()
    if not txt_val:
        raise ValueError("add_text_overlay_to_draft requires non-empty text.")
    s_sec = max(0.0, float(start_sec))
    e_sec = max(s_sec + 0.15, float(end_sec))
    start_us = int(round(s_sec * 1_000_000))
    dur_us = int(round((e_sec - s_sec) * 1_000_000))

    save_snapshot(draft_dir, "before_text_overlay")
    data = _load_draft_json(draft_dir)
    mats = data.setdefault("materials", {})
    texts_mat = mats.setdefault("texts", [])
    anims_mat = mats.setdefault("material_animations", [])
    speeds_mat = mats.setdefault("speeds", [])

    color_rgb = tuple(_hex_to_rgb_unit(color_hex))
    border = (
        TextBorder(color=tuple(_hex_to_rgb_unit(border_hex)), width=float(border_width))
        if (border_hex and str(border_hex).strip())
        else None
    )
    bg = TextBackground(color=str(bg_hex).strip(), alpha=0.82, round_radius=0.22) if (bg_hex and str(bg_hex).strip()) else None
    eff_glow = (glow_color_hex or "").strip()
    if eff_glow:
        tshadow = TextShadow(color=tuple(_hex_to_rgb_unit(eff_glow)), alpha=0.92, distance=0.0, diffuse=float(glow_diffuse))
    elif float(shadow_alpha) > 0.01:
        tshadow = TextShadow(alpha=float(shadow_alpha), distance=6.0, diffuse=18.0)
    else:
        tshadow = None

    preset = next(iter(CAPTION_PRESETS.values()))
    resolved_fp = _resolve_capcut_font_path(font_path or preset.get("font_file", "CapCutSansText-Bold.otf"))

    tseg = TextSegment(
        txt_val,
        trange(start_us, dur_us),
        font=preset["font"],
        style=TextStyle(
            size=float(size),
            bold=bool(bold),
            italic=bool(italic),
            color=color_rgb,
            align=int(align),
            alpha=max(0.0, min(1.0, float(alpha))),
            auto_wrapping=True,
            max_line_width=float(max_line_width),
        ),
        border=border,
        background=bg,
        shadow=tshadow,
        clip_settings=ClipSettings(
            transform_x=float(pos_x),
            transform_y=float(pos_y),
            scale_x=float(scale_x),
            scale_y=float(scale_y),
            rotation=float(rotation),
            alpha=max(0.0, min(1.0, float(alpha))),
        ),
    )

    try:
        import capcut_catalog as cat
        in_us = min(dur_us // 2, 260_000)
        out_us = min(max(0, dur_us - in_us), 250_000)
        if native_intro and native_intro != "(None)" and in_us >= 100_000:
            intro_e = FREE_CAPCUT_TEXT_INTROS.get(native_intro) or cat.resolve_text_intro(native_intro)
            tseg.add_animation(intro_e, duration=in_us)
        if native_outro and native_outro != "(None)" and out_us >= 100_000:
            outro_e = FREE_CAPCUT_TEXT_OUTROS.get(native_outro) or cat.resolve_text_outro(native_outro)
            tseg.add_animation(outro_e, duration=out_us)
        if native_loop and native_loop != "(None)" and (dur_us - in_us - out_us) >= 120_000:
            loop_e = FREE_CAPCUT_TEXT_LOOPS.get(native_loop) or cat.resolve_text_loop(native_loop)
            tseg.add_animation(loop_e)
        if tseg.animations_instance is not None:
            anims_mat.append(tseg.animations_instance.export_json())
    except Exception:
        pass

    tmat = tseg.export_material()
    rgb_hex = "#{:02X}{:02X}{:02X}".format(
        int(round(color_rgb[0] * 255)),
        int(round(color_rgb[1] * 255)),
        int(round(color_rgb[2] * 255)),
    )
    tmat["font_size"] = float(size)
    tmat["text_color"] = rgb_hex
    tmat["base_content"] = txt_val
    if resolved_fp:
        tmat["font_path"] = resolved_fp
        tmat["font_id"] = ""
        tmat["font_resource_id"] = ""
    try:
        cobj = json.loads(tmat.get("content") or "{}")
        utf16_len = len(txt_val.encode("utf-16-le")) // 2
        for st in (cobj.get("styles") or []):
            if isinstance(st, dict):
                st["range"] = [0, utf16_len]
                if resolved_fp:
                    st["font"] = {"path": resolved_fp, "id": ""}
        tmat["content"] = json.dumps(cobj, ensure_ascii=False)
    except Exception:
        pass

    seg_json = tseg.export_json()
    seg_json["render_index"] = int(render_index)
    if abs(float(scale_x) - float(scale_y)) > 1e-4:
        seg_json["uniform_scale"] = {"on": False, "value": 1.0}
    if keyframes:
        seg_json["common_keyframes"] = list(keyframes)

    texts_mat.append(tmat)
    speeds_mat.append(tseg.speed.export_json())

    target_trk = _allocate_non_overlapping_track(
        data,
        track_type="text",
        base_name=track_name,
        start_us=start_us,
        dur_us=dur_us,
        flag=1,
        replace_existing=replace_track,
    )
    target_trk["segments"].append(seg_json)
    trk_idx = next((i for i, t in enumerate(t for t in data["tracks"] if t.get("type") == "text") if t is target_trk), 0)
    _save_draft_json(draft_dir, data)
    return {
        "layer_id": seg_json["id"],
        "segment_id": seg_json["id"],
        "track_type": "text",
        "track_index": trk_idx,
        "clip_index": len(target_trk["segments"]) - 1,
        "track": target_trk["name"],
        "text": txt_val,
        "start_sec": round(s_sec, 3),
        "end_sec": round(e_sec, 3),
    }


def _attach_subject_cutout_to_data(
    draft_dir: Path,
    data: dict[str, Any],
    info: dict[str, Any],
    *,
    max_width: int = 1080,
    time_window: tuple[float, float] | None = None,
    track_name: str = "subject_cutout_overlay",
    replace_track: bool = True,
) -> Path | None:
    """Render & append a transparent foreground speaker track above studio_captions (render_index=14500)."""
    media = info.get("media_path")
    if not media or not Path(media).exists():
        return None
    out_dir = ROOT / "output" / draft_dir.name
    if time_window is not None:
        ws = max(0.0, float(time_window[0]))
        we = max(ws + 0.2, float(time_window[1]))
        cut_mov = out_dir / f"subject_cutout_{int(round(ws * 100))}_{int(round(we * 100))}.mov"
        cut_path, _tl_dur = render_subject_cutout_overlay(
            Path(media), info.get("segments", []), cut_mov, max_width=max_width, time_window=(ws, we)
        )
        start_us = int(round(ws * 1_000_000))
    else:
        cut_mov = out_dir / "subject_cutout.mov"
        cut_path, _tl_dur = render_subject_cutout_overlay(Path(media), info.get("segments", []), cut_mov, max_width=max_width)
        start_us = 0
    vmat = cc.VideoMaterial(str(cut_path))
    dur_us = int(vmat.duration)
    if dur_us <= 40_000:
        return None
    vseg = cc.VideoSegment(vmat, trange(start_us, dur_us))
    mats = data.setdefault("materials", {})
    mats.setdefault("videos", []).append(vmat.export_json())
    mats.setdefault("speeds", []).append(vseg.speed.export_json())
    seg_json = vseg.export_json()
    seg_json["render_index"] = 14500
    if replace_track:
        data["tracks"] = [t for t in data.get("tracks", []) if t.get("name") != track_name]
        data.setdefault("tracks", []).append(
            {
                "attribute": 0,
                "flag": 2,
                "id": uuid.uuid4().hex,
                "is_default_name": False,
                "name": track_name,
                "segments": [seg_json],
                "type": "video",
            }
        )
    else:
        _ensure_non_overlapping_track(data, track_name, "video", start_us, dur_us)["segments"].append(seg_json)
    return cut_path


def apply_captions_to_draft(
    draft_dir: Path,
    cues: list[SRTCue],
    preset_name: str,
    *,
    word_by_word: bool = False,
    override_size: float | None = None,
    override_y: float | None = None,
    override_color_hex: str | None = None,
    override_font_path: str | None = None,
    override_kf_anim: str | None = None,
    override_border_hex: str | None = None,
    override_border_width: float | None = None,
    override_bg_hex: str | None = None,
    override_shadow_alpha: float | None = None,
    override_enter_ms: int | None = None,
    override_overshoot: float | None = None,
    glow_color_hex: str | None = None,
    glow_diffuse: float = 52.0,
    raw_keyframes: dict[str, Any] | None = None,
    highlight_keywords: list[str] | None = None,
    highlight_numbers: bool = False,
    highlight_caps: bool = False,
    highlight_color_hex: str | None = "#FFD60A",
    highlight_font_path: str | None = None,
    word_font_overrides: dict[str, str] | None = None,
    highlight_scale_mult: float = 1.18,
    inline_word_highlights: bool = True,
    body_engagement: str = "standard_overlay",
    fallback_mode: str = "empty_space",
    origin_point: tuple[float, float] | None = None,
    native_intro: str | None = None,
    native_outro: str | None = None,
    native_loop: str | None = None,
    cue_overrides: list[dict[str, Any]] | None = None,
    lines_per_cue: int = 1,
    line_styles: list[dict[str, Any]] | None = None,
    apply_to_all: bool = True,
    replace_existing: bool = True,
) -> int:
    """Write editable animated TextSegments onto CapCut's text track with body-tracking, native anims & behind-subject cutouts."""
    if not cues:
        raise ValueError("No caption cues to apply.")
    preset = CAPTION_PRESETS.get(preset_name, next(iter(CAPTION_PRESETS.values())))
    base_color_rgb = tuple(_hex_to_rgb_unit(override_color_hex)) if override_color_hex else preset["color"]
    hl_color_rgb = tuple(_hex_to_rgb_unit(highlight_color_hex)) if highlight_color_hex else None

    final_cues = _expand_word_by_word(cues) if word_by_word else _normalize_non_overlapping_cues(cues)
    if not final_cues:
        raise ValueError("No non-empty caption cues to apply.")

    save_snapshot(draft_dir, "before_captions")
    data = _load_draft_json(draft_dir)
    if replace_existing:
        data["tracks"] = [
            t
            for t in data.get("tracks", [])
            if t.get("name") not in ("studio_captions", "studio_captions_line2", "studio_captions_line3", "subject_cutout_overlay")
        ]

    cap_track = {
        "attribute": 0,
        "flag": 0,
        "id": uuid.uuid4().hex,
        "is_default_name": False,
        "name": "studio_captions",
        "segments": [],
        "type": "text",
    }

    mats = data.setdefault("materials", {})
    texts_mat = mats.setdefault("texts", [])
    anims_mat = mats.setdefault("material_animations", [])
    speeds_mat = mats.setdefault("speeds", [])

    if override_border_hex is not None:
        border = (
            TextBorder(
                color=tuple(_hex_to_rgb_unit(override_border_hex)),
                width=float(override_border_width if override_border_width is not None else 52.0),
            )
            if override_border_hex.strip()
            else None
        )
    else:
        border = (
            TextBorder(color=preset["border_color"], width=float(override_border_width if override_border_width is not None else preset["border_width"]))
            if preset.get("border_color")
            else None
        )

    eff_bg_hex = preset.get("bg_color") if override_bg_hex is None else (override_bg_hex.strip() or None)
    bg = TextBackground(color=eff_bg_hex, alpha=0.78, round_radius=0.25) if eff_bg_hex else None
    sh_alpha = float(override_shadow_alpha if override_shadow_alpha is not None else 0.55)
    eff_glow_hex = (glow_color_hex or "").strip()
    if eff_glow_hex:
        text_shadow = TextShadow(
            color=tuple(_hex_to_rgb_unit(eff_glow_hex)),
            alpha=0.92,
            distance=0.0,
            diffuse=float(glow_diffuse or 52.0),
        )
    else:
        text_shadow = TextShadow(alpha=sh_alpha, distance=6.0, diffuse=18.0)

    base_sz = float(override_size) if override_size is not None else preset["size"]
    y_pos = float(override_y) if override_y is not None else preset["y"]
    kw_set = {k.strip().lower() for k in (highlight_keywords or []) if k.strip()}
    hl_sz = round(base_sz * highlight_scale_mult, 2) if highlight_scale_mult != 1.0 else base_sz
    resolved_base_font = _resolve_capcut_font_path(override_font_path or preset.get("font_file", "CapCutSansText-Bold.otf"))
    resolved_hl_font = _resolve_capcut_font_path(highlight_font_path) if highlight_font_path else None
    eff_kf_anim = override_kf_anim if override_kf_anim else preset.get("kf_anim", "pop-in")

    try:
        import capcut_catalog as cat
        intro_enum = FREE_CAPCUT_TEXT_INTROS.get(native_intro or "(None)") or (
            cat.resolve_text_intro(native_intro) if (native_intro and native_intro != "(None)") else None
        )
        outro_enum = FREE_CAPCUT_TEXT_OUTROS.get(native_outro or "(None)") or (
            cat.resolve_text_outro(native_outro) if (native_outro and native_outro != "(None)") else None
        )
        eff_loop_name = native_loop
        if body_engagement == "head_arc" and (not eff_loop_name or eff_loop_name == "(None)"):
            eff_loop_name = "Upper Arc Ring (上弧)"
        loop_enum = FREE_CAPCUT_TEXT_LOOPS.get(eff_loop_name or "(None)") or (
            cat.resolve_text_loop(eff_loop_name) if (eff_loop_name and eff_loop_name != "(None)") else None
        )
    except Exception:
        intro_enum = FREE_CAPCUT_TEXT_INTROS.get(native_intro or "(None)")
        outro_enum = FREE_CAPCUT_TEXT_OUTROS.get(native_outro or "(None)")
        eff_loop_name = native_loop
        if body_engagement == "head_arc" and (not eff_loop_name or eff_loop_name == "(None)"):
            eff_loop_name = "Upper Arc Ring (上弧)"
        loop_enum = FREE_CAPCUT_TEXT_LOOPS.get(eff_loop_name or "(None)")

    ovr_map: dict[int, dict[str, Any]] = {}
    for ov in (cue_overrides or []):
        try:
            ovr_map[int(ov.get("cue_index", ov.get("idx", -1)))] = ov
        except Exception:
            pass

    body_anchors = None
    open_space_pos = None
    info = None
    track_modes = (
        "above_head", "head_arc", "mouth_origin", "hand_origin",
        "face_side", "chest_torso", "empty_space", "behind_subject",
    )
    ovr_modes = {str(ov.get("body_engagement") or "") for ov in ovr_map.values()}
    needs_tracking = (
        body_engagement in track_modes
        or any(m in track_modes for m in ovr_modes)
        or (body_engagement == "custom_point" and fallback_mode == "empty_space")
    )
    if needs_tracking:
        try:
            info = get_primary_video_info(draft_dir)
            if info.get("media_path") and Path(info["media_path"]).exists():
                only_behind = (body_engagement == "behind_subject") and not (ovr_modes - {"behind_subject", ""})
                if not only_behind:
                    body_anchors = track_subject_anchors(Path(info["media_path"]), info["segments"], sample_fps=6.0)
                    if body_engagement == "empty_space" or fallback_mode == "empty_space" or "empty_space" in ovr_modes:
                        try:
                            import cv2, asset_analyzer as aa
                            cap_s = cv2.VideoCapture(str(info["media_path"]))
                            ok_s, frm_s = cap_s.read()
                            cap_s.release()
                            if ok_s and frm_s is not None:
                                open_space_pos = aa.find_open_screen_zone(frm_s)
                        except Exception:
                            pass
        except Exception:
            body_anchors = None

    any_behind_subject = (body_engagement == "behind_subject") or ("behind_subject" in ovr_modes)

    extra_line_tracks = [
        {
            "attribute": 0,
            "flag": 0,
            "id": uuid.uuid4().hex,
            "is_default_name": False,
            "name": f"studio_captions_line{li}",
            "segments": [],
            "type": "text",
        }
        for li in (2, 3)
    ]

    for cue_pos_idx, cue in enumerate(final_cues):
        covr = ovr_map.get(cue.index) or ovr_map.get(cue_pos_idx + 1) or {}
        eff_cue_body = str(covr.get("body_engagement") or body_engagement)
        eff_cue_fb = str(covr.get("fallback_mode") or fallback_mode)
        eff_cue_origin = tuple(covr["origin_point"]) if covr.get("origin_point") else origin_point

        is_hl = _is_highlight_cue(
            cue.text,
            keywords=highlight_keywords,
            highlight_numbers=highlight_numbers,
            highlight_caps=highlight_caps,
        )
        cue_base_font = _resolve_capcut_font_path(covr["font_path"]) if covr.get("font_path") else resolved_base_font
        font_path = cue_base_font
        use_whole_hl = bool(is_hl and (not inline_word_highlights or word_by_word or len(cue.text.split()) < 2))
        if use_whole_hl and resolved_hl_font:
            font_path = resolved_hl_font
        cue_base_color = tuple(_hex_to_rgb_unit(str(covr["color_hex"]))) if covr.get("color_hex") else base_color_rgb
        color_rgb = hl_color_rgb if (use_whole_hl and hl_color_rgb is not None) else cue_base_color
        cue_base_sz = float(covr["size"]) if covr.get("size") is not None else base_sz
        font_sz = round(cue_base_sz * highlight_scale_mult, 2) if (use_whole_hl and highlight_scale_mult != 1.0) else cue_base_sz
        cue_y_pos = float(covr["y_pos"]) if covr.get("y_pos") is not None else y_pos

        start_us = int(round(max(0.0, cue.start_sec) * 1_000_000))
        dur_us = int(round(max(0.05, cue.end_sec - cue.start_sec) * 1_000_000))

        bt_kfs: list[dict[str, Any]] = []
        init_x, init_y = 0.0, cue_y_pos
        if eff_cue_body != "behind_subject" and (body_anchors is not None or eff_cue_body in ("custom_point", "empty_space")):
            bt_kfs, init_x, init_y = build_body_tracked_caption_kfs(
                body_anchors or [],
                cue.start_sec,
                dur_us,
                cue_y_pos,
                eff_cue_body,
                enter_ms=int(override_enter_ms or 220),
                overshoot_ratio=float(override_overshoot or 1.10),
                fallback_mode=eff_cue_fb,
                origin_point=eff_cue_origin,
                open_space_pos=open_space_pos,
            )

        n_lines_req = max(1, min(3, int(covr.get("lines_per_cue") or lines_per_cue or 1)))
        line_texts = _split_cue_into_lines(cue.text, n_lines_req) if (n_lines_req > 1 and not word_by_word) else [cue.text]
        eff_lstyles = covr.get("line_styles") if (not apply_to_all and isinstance(covr.get("line_styles"), list)) else line_styles

        for line_idx, line_txt in enumerate(line_texts):
            lstyle = eff_lstyles[line_idx] if (eff_lstyles and line_idx < len(eff_lstyles) and isinstance(eff_lstyles[line_idx], dict)) else {}
            l_color_rgb = tuple(_hex_to_rgb_unit(str(lstyle["color_hex"]))) if lstyle.get("color_hex") else color_rgb
            l_kf_anim = str(lstyle.get("anim") or eff_kf_anim)
            l_y_off = ((len(line_texts) - 1) * 0.5 - line_idx) * 0.095 if len(line_texts) > 1 else 0.0
            l_init_y = max(-0.92, min(0.92, init_y + l_y_off))

            tseg = TextSegment(
                line_txt,
                trange(start_us, dur_us),
                font=preset["font"],
                style=TextStyle(
                    size=font_sz,
                    bold=True,
                    color=l_color_rgb,
                    align=1,
                    auto_wrapping=True,
                    max_line_width=0.82,
                ),
                border=border,
                background=bg,
                shadow=text_shadow,
                clip_settings=ClipSettings(transform_x=init_x, transform_y=l_init_y),
            )

            # Attach FREE native CapCut TextIntro / TextOutro / TextLoopAnim before exporting JSON
            in_us = min(dur_us // 2, max(120_000, int((override_enter_ms or 240) * 1000))) if intro_enum else 0
            out_us = min(max(0, dur_us - in_us), 250_000) if outro_enum else 0
            if intro_enum is not None and in_us >= 100_000:
                tseg.add_animation(intro_enum, duration=in_us)
            if outro_enum is not None and out_us >= 100_000:
                tseg.add_animation(outro_enum, duration=out_us)
            if loop_enum is not None and dur_us - (in_us + out_us) >= 120_000:
                tseg.add_animation(loop_enum)
            if tseg.animations_instance is not None:
                anims_mat.append(tseg.animations_instance.export_json())

            tmat = tseg.export_material()
            rgb_hex = "#{:02X}{:02X}{:02X}".format(
                int(round(l_color_rgb[0] * 255)),
                int(round(l_color_rgb[1] * 255)),
                int(round(l_color_rgb[2] * 255)),
            )
            tmat["font_size"] = float(font_sz)
            tmat["text_color"] = rgb_hex
            tmat["base_content"] = line_txt
            if font_path:
                tmat["font_path"] = font_path
                tmat["font_id"] = ""
                tmat["font_resource_id"] = ""
            try:
                cobj = json.loads(tmat.get("content") or "{}")
                utf16_len = len(line_txt.encode("utf-16-le")) // 2
                styles = cobj.get("styles") or []
                if styles and isinstance(styles[0], dict):
                    inline_spans = None
                    if (inline_word_highlights and not word_by_word) or word_font_overrides:
                        inline_spans = _build_inline_content_styles(
                            line_txt,
                            styles[0],
                            resolved_base_font,
                            base_size=base_sz,
                            hl_color_rgb=hl_color_rgb if (is_hl and not use_whole_hl) else None,
                            hl_size=hl_sz if (is_hl and not use_whole_hl) else base_sz,
                            kw_set=kw_set if is_hl else set(),
                            highlight_numbers=bool(is_hl and highlight_numbers),
                            highlight_caps=bool(is_hl and highlight_caps),
                            highlight_font_path=resolved_hl_font,
                            word_font_overrides=word_font_overrides,
                        )
                    if inline_spans:
                        cobj["styles"] = inline_spans
                        tmat["is_rich_text"] = True
                        tmat["check_flag"] = 39
                    else:
                        for st in styles:
                            if isinstance(st, dict):
                                st["range"] = [0, utf16_len]
                                if font_path:
                                    st["font"] = {"path": font_path, "id": ""}
                tmat["content"] = json.dumps(cobj, ensure_ascii=False)
            except Exception:
                pass

            seg_json = tseg.export_json()
            seg_json["render_index"] = 14000 + line_idx
            if bt_kfs and line_idx == 0:
                seg_json["common_keyframes"] = bt_kfs
            else:
                raw_kfs_built, non_uni = _build_raw_cloned_keyframes(raw_keyframes or {}, dur_us, l_init_y)
                if raw_kfs_built and line_idx == 0:
                    seg_json["common_keyframes"] = raw_kfs_built
                    if non_uni:
                        seg_json["uniform_scale"] = {"on": False, "value": 1.0}
                else:
                    kf_list = _build_free_caption_keyframes(
                        l_kf_anim,
                        dur_us,
                        l_init_y,
                        enter_ms=override_enter_ms,
                        overshoot_ratio=override_overshoot,
                    )
                    if kf_list:
                        seg_json["common_keyframes"] = kf_list

            texts_mat.append(tmat)
            speeds_mat.append(tseg.speed.export_json())
            target_trk = cap_track if line_idx == 0 else extra_line_tracks[min(len(extra_line_tracks) - 1, line_idx - 1)]
            target_trk["segments"].append(seg_json)

    data.setdefault("tracks", []).append(cap_track)
    for elt in extra_line_tracks:
        if elt["segments"]:
            data["tracks"].append(elt)
    if any_behind_subject and info is not None:
        _attach_subject_cutout_to_data(draft_dir, data, info)
    _gc_unreferenced_materials(data)
    _save_draft_json(draft_dir, data)
    return len(final_cues)


def apply_reference_stylesheet(
    draft_dir: Path,
    ref_sheet: dict[str, Any],
    *,
    cues: list[SRTCue] | None = None,
    apply_captions: bool = True,
    apply_sfx: bool = True,
    apply_capcut_effects: bool = True,
    origin_point: tuple[float, float] | None = None,
    cue_overrides: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Apply a learned Reference Stylesheet onto any active CapCut draft (captions, perspective fallback, CapCut FX & locked SFX)."""
    cs = ref_sheet.get("caption_style") or {}
    sr = ref_sheet.get("sfx_rules") or {}
    be = ref_sheet.get("body_engagement") or {}
    summary: dict[str, Any] = {"style": str(ref_sheet.get("name") or "Reference")}

    use_cues = list(cues) if cues else []
    if apply_captions and not use_cues:
        use_cues, _ = transcribe_to_srt_cues(
            draft_dir,
            max_words=int(cs.get("words_per_line", 3)),
            max_dur_sec=float(cs.get("max_dur_sec", 1.8)),
        )

    if apply_captions and use_cues:
        n_caps = apply_captions_to_draft(
            draft_dir,
            use_cues,
            "TS Pop Bold (White + Black Stroke)",
            word_by_word=bool(cs.get("word_by_word", False)),
            override_size=float(cs["size"]) if "size" in cs else None,
            override_y=float(cs["y_pos"]) if "y_pos" in cs else None,
            override_color_hex=cs.get("primary_color_hex") or "#FFFFFF",
            override_font_path=cs.get("font_file"),
            override_kf_anim=cs.get("kf_anim"),
            override_border_hex=cs.get("border_color_hex", ""),
            override_border_width=float(cs.get("border_width", 52.0)),
            override_bg_hex=cs.get("bg_color_hex", ""),
            override_shadow_alpha=float(cs.get("shadow_alpha", 0.55)),
            override_enter_ms=int(cs["enter_ms"]) if cs.get("enter_ms") else None,
            override_overshoot=float(cs["overshoot_ratio"]) if cs.get("overshoot_ratio") else None,
            glow_color_hex=cs.get("glow_color_hex") or None,
            glow_diffuse=float(cs.get("glow_diffuse", 52.0) or 52.0),
            raw_keyframes=cs.get("raw_keyframes") or None,
            highlight_numbers=True,
            highlight_caps=True,
            highlight_color_hex=cs.get("highlight_color_hex") or "#FFD60A",
            highlight_scale_mult=float(cs.get("highlight_scale_mult", 1.18)),
            inline_word_highlights=bool(cs.get("inline_word_highlights", True)),
            body_engagement=str(be.get("mode", "standard_overlay")),
            fallback_mode=str(be.get("fallback_mode", "empty_space")),
            origin_point=origin_point,
            native_intro=cs.get("native_intro"),
            native_outro=cs.get("native_outro"),
            native_loop=cs.get("native_loop"),
            cue_overrides=cue_overrides,
        )
        summary["captions"] = n_caps

    if apply_capcut_effects and ref_sheet.get("capcut_native_effects"):
        nat_fx = ref_sheet["capcut_native_effects"]
        eff_name = nat_fx.get("character_effect") or nat_fx.get("scene_effect")
        if eff_name:
            try:
                import capcut_catalog as cat
                eff_enum = cat.resolve_effect(str(eff_name))
                if eff_enum is not None:
                    info_fx = get_primary_video_info(draft_dir)
                    dur_total = max(1.0, float(info_fx.get("duration_sec") or 3.0))
                    data_fx = _load_draft_json(draft_dir)
                    eseg = EffectSegment(eff_enum, trange(0, int(round(min(dur_total, 4.0) * 1_000_000))))
                    data_fx.setdefault("materials", {}).setdefault("video_effects", []).append(eseg.effect_inst.export_json())
                    sjson = eseg.export_json()
                    sjson["render_index"] = 12000
                    data_fx["tracks"] = [t for t in data_fx.get("tracks", []) if t.get("name") != "studio_capcut_effects"]
                    data_fx.setdefault("tracks", []).append({
                        "attribute": 0, "flag": 0, "id": uuid.uuid4().hex, "is_default_name": False,
                        "name": "studio_capcut_effects", "segments": [sjson], "type": "effect",
                    })
                    _save_draft_json(draft_dir, data_fx)
                    summary["capcut_effect"] = str(eff_name)
            except Exception:
                pass

    if apply_sfx:
        tone = str(sr.get("tone") or "Bold")
        info = get_primary_video_info(draft_dir)
        speech_intervals = _speech_intervals_for_draft(draft_dir, info)
        events = list_draft_timeline_events(draft_dir)
        lock_offset_sec = float(sr.get("lock_offset_ms", 0)) / 1000.0
        cap_sfx_id = str(sr.get("caption_enter_sfx") or "pop-small-in")
        tr_sfx_id = str(sr.get("transition_sfx") or "whoosh-fast-soft")
        zm_sfx_id = str(sr.get("zoom_sfx") or "move-zoom-in")

        planner_events: list[dict[str, Any]] = []
        for ev in events:
            cat = ev["category"]
            if cat == "Cut" and ev.get("has_transition"):
                planner_events.append({"time": max(0.0, ev["time_sec"] + lock_offset_sec), "kind": "transition", "sound_id": tr_sfx_id, "reason": ev["label"]})
            elif cat == "Zoom":
                planner_events.append({"time": ev["time_sec"], "kind": ev["kind"], "sound_id": zm_sfx_id if ev["kind"] == "zoom_in" else "move-zoom-out", "reason": ev["label"]})
            elif cat == "Caption" and ev.get("is_key"):
                planner_events.append({"time": max(0.0, ev["time_sec"] + lock_offset_sec), "kind": "caption_pop", "sound_id": cap_sfx_id, "reason": ev["label"]})
            elif cat == "Effect":
                planner_events.append({"time": ev["time_sec"], "kind": ev["kind"], "reason": ev["label"]})

        planned = plan_sfx_cues(
            SFX_KIT_DIR,
            planner_events,
            video_duration_sec=info["duration_sec"],
            tone=tone,
            speech_intervals=speech_intervals,
        )
        sfx_cues = [
            {"sound_id": p.sound_id, "moment_sec": p.moment_sec, "volume": 0.85, "rate": p.playback_rate, "fade_in_ms": p.fade_in_ms, "fade_out_ms": p.fade_out_ms}
            for p in planned
        ]
        summary["sfx"] = add_sfx_cues_to_draft(draft_dir, sfx_cues, replace_existing=True, speech_intervals=speech_intervals)

    return summary


def apply_master_reel_preset_to_draft(
    draft_dir: Path,
    ref_sheet: dict[str, Any],
    *,
    cues: list[SRTCue] | None = None,
    new_topic: str = "",
    slot_overrides: dict[str, str] | None = None,
    assets_folder: Path | None = None,
    apply_zooms: bool = True,
    apply_sfx: bool = True,
    apply_capcut_effects: bool = True,
    origin_point: tuple[float, float] | None = None,
) -> dict[str, Any]:
    """Apply a broken-down Master Reel Preset (multi-style sub-captions + motion zooms + swapped topic assets + SFX)."""
    from reference_analyzer import remap_master_preset_for_topic

    cs = ref_sheet.get("caption_style") or {}
    use_cues = list(cues) if cues else []
    if not use_cues:
        use_cues, _ = transcribe_to_srt_cues(
            draft_dir,
            max_words=int(cs.get("words_per_line", 3)),
            max_dur_sec=float(cs.get("max_dur_sec", 1.8)),
        )

    remap = remap_master_preset_for_topic(
        ref_sheet,
        new_topic=new_topic,
        slot_overrides=slot_overrides,
        assets_folder=assets_folder,
        target_cues=use_cues,
    )
    summary = apply_reference_stylesheet(
        draft_dir,
        ref_sheet,
        cues=use_cues,
        apply_captions=bool(use_cues),
        apply_sfx=False,
        apply_capcut_effects=apply_capcut_effects,
        origin_point=origin_point,
        cue_overrides=remap.get("cue_overrides") or None,
    )
    summary["topic"] = new_topic or str(remap["master_preset"].get("topic") or "")
    summary["sub_styles_applied"] = len(remap["master_preset"].get("sub_styles") or [])

    # Apply zoom beats detected inside Master Preset motion timeline
    m_timeline = list(remap.get("motion_timeline") or [])
    if apply_zooms and m_timeline:
        z_moments = [
            ZoomMoment(
                start=float(m.get("time_sec", 0.0)),
                end=max(float(m.get("time_sec", 0.0)) + 0.55, float(m.get("end_sec", 1.0))),
                peak_db=0.0,
                words=str(m.get("motion_type") or "master_beat"),
                move_style=str(m.get("move_style") or "whip"),
            )
            for m in m_timeline[:8]
        ]
        if z_moments:
            try:
                applied_z = apply_naifu_zooms(
                    draft_dir,
                    z_moments,
                    amount_pct=float(m_timeline[0].get("amount_pct", 116.0)),
                    curve_profile=str(cs.get("ease_profile") or "Ease In-Out"),
                )
                summary["zooms"] = len(applied_z)
            except Exception:
                summary["zooms"] = 0

    # Clear previous topic asset tracks so re-runs stay non-overlapping and tidy
    data_topic_clean = _load_draft_json(draft_dir)
    data_topic_clean["tracks"] = [
        t for t in data_topic_clean.get("tracks", [])
        if not str(t.get("name") or "").startswith("studio_topic_assets")
    ]
    _gc_unreferenced_materials(data_topic_clean)
    _save_draft_json(draft_dir, data_topic_clean)

    # Place swapped topic graphic assets onto non-overlapping CapCut overlay tracks (`studio_topic_assets*`)
    placed_assets = 0
    track_ends: dict[str, float] = {}
    for idx_sl, sl in enumerate(remap.get("remapped_slots") or []):
        ap = str(sl.get("replacement_asset") or "").strip()
        if not ap or not Path(ap).is_file():
            continue
        s_sec = float(sl.get("start_sec", 0.3 + idx_sl * 1.5))
        e_sec = max(s_sec + 0.4, float(sl.get("end_sec", s_sec + 1.5)))
        chosen_trk = "studio_topic_assets"
        slot_n = 1
        while s_sec < track_ends.get(chosen_trk, -1.0) - 0.01:
            slot_n += 1
            chosen_trk = f"studio_topic_assets_{slot_n}"
        try:
            add_overlay_image_to_draft(
                draft_dir,
                Path(ap),
                s_sec,
                e_sec,
                pos_x=float(sl.get("pos_x", 0.0)),
                pos_y=float(sl.get("pos_y", 0.30)),
                scale=float(sl.get("scale", 0.56)),
                render_index=14120 + idx_sl,
                track_name=chosen_trk,
            )
            track_ends[chosen_trk] = e_sec
            placed_assets += 1
        except Exception:
            pass
    summary["topic_assets"] = placed_assets

    if apply_sfx:
        sfx_sum = apply_reference_stylesheet(
            draft_dir,
            ref_sheet,
            cues=use_cues,
            apply_captions=False,
            apply_sfx=True,
            apply_capcut_effects=False,
        )
        summary["sfx"] = sfx_sum.get("sfx", 0)
    return summary


def run_batch_stack(
    draft_dir: Path,
    *,
    do_auto_editor: bool = True,
    ae_margin: str = "0.20s",
    ae_threshold_pct: str = "auto",
    ae_split_pauses: bool = True,
    fade_in_ms: int = 0,
    fade_out_ms: int = 0,
    transition_name: str | None = None,
    transition_dur_ms: int = 350,
    do_reframe: bool = False,
    aspect: str = "9:16",
    rf_curve_profile: str = "Ease In-Out",
    rf_no_face: bool = False,
    rf_overrides: dict[str, Any] | None = None,
    do_naifu: bool = True,
    zoom_trigger: str = "Loudness + Pause",
    zoom_sensitivity: str = "medium",
    zoom_director_mode: str = "smart",
    zoom_track_face: bool = True,
    zoom_amount: float = 115.0,
    zoom_escalation_pct: float = 8.0,
    zoom_ramp_sec: float = 0.45,
    zoom_style: str = "ramp",
    zoom_curve_profile: str = "Ease In-Out",
    zoom_axis_mode: str = "Uniform (X+Y)",
    zoom_focus_x: float = 0.0,
    zoom_focus_y: float = 0.0,
    zoom_hold_until_pause: bool = True,
    camera_pull: bool = True,
    do_sfx: bool = True,
    sfx_tone: str = "Bold",
    do_captions: bool = True,
    caption_preset: str = "TS Pop Bold (White + Black Stroke)",
    word_by_word: bool = True,
    inline_word_highlights: bool = True,
    cap_words_per_seg: int = 3,
    cap_max_dur_sec: float = 1.8,
    cap_pause_gap_sec: float = 0.35,
    cap_cues_override: list[SRTCue] | None = None,
    clone_template: tuple[Path, int, int] | None = None,
    highlight_template_clip: tuple[int, int] | None = None,
    override_size: float | None = None,
    override_y: float | None = None,
    override_color_hex: str | None = None,
    override_font_path: str | None = None,
    override_kf_anim: str | None = None,
    override_border_hex: str | None = None,
    override_border_width: float | None = None,
    override_bg_hex: str | None = None,
    override_shadow_alpha: float | None = None,
    override_enter_ms: int | None = None,
    override_overshoot: float | None = None,
    glow_color_hex: str | None = None,
    glow_diffuse: float = 52.0,
    highlight_keywords: list[str] | None = None,
    highlight_numbers: bool = False,
    highlight_caps: bool = False,
    highlight_color_hex: str | None = "#FFD60A",
    highlight_font_path: str | None = None,
    word_font_overrides: dict[str, str] | None = None,
    highlight_scale_mult: float = 1.18,
    body_engagement: str = "standard_overlay",
    fallback_mode: str = "empty_space",
    origin_point: tuple[float, float] | None = None,
    native_intro: str | None = None,
    native_outro: str | None = None,
    native_loop: str | None = None,
) -> dict[str, Any]:
    """Run all selected tools in one pass on a CapCut draft (zero intermediate reloads)."""
    summary: dict[str, Any] = {}
    if do_auto_editor:
        segs, gaps = run_auto_editor_cut(
            draft_dir,
            margin=ae_margin,
            threshold_pct=ae_threshold_pct,
            split_pauses=ae_split_pauses,
        )
        summary["auto_editor"] = f"{segs} clips, {len(gaps)} cuts"

    if fade_in_ms > 0 or fade_out_ms > 0:
        n_f = apply_audio_fades(draft_dir, fade_in_ms, fade_out_ms, clip_indices=None)
        if n_f:
            summary["fades"] = f"{n_f} clips"

    if transition_name and transition_name != "(None)":
        n_tr = apply_transitions_to_cuts(draft_dir, transition_name, transition_dur_ms, clip_indices=None)
        if n_tr:
            summary["transitions"] = f"{n_tr} cuts ({transition_name})"

    if do_reframe:
        kf_count = apply_reframe_keyframes(
            draft_dir,
            aspect=aspect,
            curve_profile=rf_curve_profile,
            no_face=rf_no_face,
            overrides=rf_overrides,
        )
        summary["reframe"] = f"{kf_count} keyframes"

    cues: list[SRTCue] = list(cap_cues_override) if cap_cues_override else []
    if (do_captions or (do_naifu and zoom_trigger == "Captions / Keywords")) and not cues:
        cues, _ = transcribe_to_srt_cues(
            draft_dir,
            max_words=cap_words_per_seg,
            max_dur_sec=cap_max_dur_sec,
            pause_gap_sec=cap_pause_gap_sec,
        )

    zoom_events: list[dict[str, Any]] = []
    if do_naifu:
        if zoom_trigger == "Captions / Keywords" and cues:
            moments = detect_caption_zoom_moments(
                cues,
                keywords=highlight_keywords,
                match_numbers=highlight_numbers,
                match_uppercase=highlight_caps,
            )
            if zoom_track_face and moments:
                info = get_primary_video_info(draft_dir)
                if info["media_path"] and info["media_path"].exists():
                    moments = _detect_face_focus_points(info["media_path"], moments, info["segments"])
        else:
            moments, _ = scan_naifu_zooms(
                draft_dir,
                sensitivity=zoom_sensitivity,
                hold_until_pause=zoom_hold_until_pause,
                director_mode=zoom_director_mode,
                track_face=zoom_track_face,
            )
        zoom_events = apply_naifu_zooms(
            draft_dir,
            moments,
            amount_pct=zoom_amount,
            ramp_sec=zoom_ramp_sec,
            escalation_pct=zoom_escalation_pct,
            style=zoom_style,
            curve_profile=zoom_curve_profile,
            axis_mode=zoom_axis_mode,
            focus_x=zoom_focus_x,
            focus_y=zoom_focus_y,
            camera_pull=camera_pull,
            director_mode=zoom_director_mode,
        )
        summary["naifu_zoom"] = f"{len(zoom_events)} zoom events"

    if do_sfx:
        n_sfx = auto_score_sfx_for_draft(
            draft_dir,
            tone=sfx_tone,
            editorial_mode=True,
            include_cuts=False,
            include_transitions=True,
            include_zooms=True,
            include_captions=bool(do_captions),
            include_effects=True,
            replace_existing=True,
        )
        if not n_sfx and zoom_events and sfx_tone != "Tender":
            sfx_cues = [
                {
                    "sound_id": "move-zoom-in" if ev["kind"] == "zoom_in" else (
                        "move-zoom-out" if ev["kind"] == "zoom_out" else "whoosh-slow-soft"
                    ),
                    "moment_sec": ev["time"],
                    "volume": 0.85,
                }
                for ev in zoom_events
            ]
            n_sfx = add_sfx_cues_to_draft(draft_dir, sfx_cues, replace_existing=True)
        if n_sfx:
            summary["sfx"] = f"{n_sfx} SFX ({sfx_tone})"

    if do_captions and cues:
        if clone_template is not None:
            tpl_dir, tti, tsi = clone_template
            n_caps = apply_cloned_template_captions(
                draft_dir,
                tpl_dir,
                tti,
                tsi,
                cues,
                word_by_word=word_by_word,
                override_size=override_size,
                override_y=override_y,
                override_color_hex=override_color_hex,
                highlight_template_clip=highlight_template_clip,
                highlight_keywords=highlight_keywords,
                highlight_numbers=highlight_numbers,
                highlight_caps=highlight_caps,
                highlight_color_hex=highlight_color_hex,
                highlight_scale_mult=highlight_scale_mult,
            )
        else:
            n_caps = apply_captions_to_draft(
                draft_dir,
                cues,
                caption_preset,
                word_by_word=word_by_word,
                override_size=override_size,
                override_y=override_y,
                override_color_hex=override_color_hex,
                override_font_path=override_font_path,
                override_kf_anim=override_kf_anim,
                glow_color_hex=glow_color_hex,
                glow_diffuse=glow_diffuse,
                highlight_keywords=highlight_keywords,
                highlight_numbers=highlight_numbers,
                highlight_caps=highlight_caps,
                highlight_color_hex=highlight_color_hex,
                highlight_font_path=highlight_font_path,
                word_font_overrides=word_font_overrides,
                highlight_scale_mult=highlight_scale_mult,
                inline_word_highlights=inline_word_highlights,
                body_engagement=body_engagement,
                native_intro=native_intro,
                native_outro=native_outro,
                native_loop=native_loop,
            )
        summary["captions"] = f"{n_caps} captions"

    return summary


# ---------------------------------------------------------------------------
# Surgical Clear Helpers (each records Undo state first)
# ---------------------------------------------------------------------------

def clear_reframe_keyframes(draft_dir: Path) -> int:
    info = get_primary_video_info(draft_dir)
    save_snapshot(draft_dir, "before_clear_reframe")
    data = _load_draft_json(draft_dir)
    cleared = 0
    for seg in data["tracks"][info["track_index"]]["segments"]:
        before = len(seg.get("common_keyframes", []))
        seg["common_keyframes"] = [
            k for k in seg.get("common_keyframes", [])
            if k.get("property_type") not in ("KFTypePositionX", "KFTypePositionY", "KFTypeScaleX", "KFTypeScaleY")
        ]
        seg["uniform_scale"] = {"on": True, "value": 1.0}
        if len(seg["common_keyframes"]) != before:
            cleared += 1
    data["canvas_config"] = {
        "width": int(info["material"].get("width", 1080)) if info["material"] else 1080,
        "height": int(info["material"].get("height", 1920)) if info["material"] else 1920,
        "ratio": "original",
    }
    rf_state = _backup_dir(draft_dir) / "reframe_state.json"
    if rf_state.exists():
        rf_state.unlink()
    _save_draft_json(draft_dir, data)
    return cleared


def clear_zoom_keyframes(draft_dir: Path) -> int:
    info = get_primary_video_info(draft_dir)
    save_snapshot(draft_dir, "before_clear_zooms")
    data = _load_draft_json(draft_dir)
    cleared = 0
    for seg in data["tracks"][info["track_index"]]["segments"]:
        before = len(seg.get("common_keyframes", []))
        seg["common_keyframes"] = [
            k for k in seg.get("common_keyframes", [])
            if k.get("property_type") not in ("KFTypeScaleX", "KFTypeScaleY")
        ]
        seg["uniform_scale"] = {"on": True, "value": 1.0}
        if len(seg["common_keyframes"]) != before:
            cleared += 1
    _save_draft_json(draft_dir, data)
    return cleared


def clear_sfx_tracks(draft_dir: Path) -> int:
    save_snapshot(draft_dir, "before_clear_sfx")
    data = _load_draft_json(draft_dir)
    before = len(data.get("tracks", []))
    data["tracks"] = [t for t in data.get("tracks", []) if not str(t.get("name", "")).startswith("sfx_")]
    _gc_unreferenced_materials(data)
    _save_draft_json(draft_dir, data)
    return before - len(data["tracks"])


def clear_captions_track(draft_dir: Path) -> int:
    save_snapshot(draft_dir, "before_clear_captions")
    data = _load_draft_json(draft_dir)
    before = len(data.get("tracks", []))
    data["tracks"] = [t for t in data.get("tracks", []) if t.get("name") not in ("studio_captions", "subject_cutout_overlay")]
    _gc_unreferenced_materials(data)
    _save_draft_json(draft_dir, data)
    return before - len(data["tracks"])


# ---------------------------------------------------------------------------
# Saved Studio Profiles / Presets (presets/*.json)
# ---------------------------------------------------------------------------

PRESETS_DIR = ROOT / "presets"

STARTER_PRESETS: dict[str, dict[str, Any]] = {
    "Talking Head Viral": {
        "ae_margin": 0.18,
        "ae_thresh": "Auto (Adaptive)",
        "ae_split_pauses": True,
        "fade_in_ms": 35,
        "fade_out_ms": 35,
        "fil_terms": "um, uh, erm, er, ah",
        "fil_repeats": True,
        "tr_combo": "(None)",
        "tr_dur_ms": 350,
        "rf_aspect": "9:16",
        "rf_min_zoom": 1.05,
        "rf_max_zoom": 1.75,
        "rf_deadzone": 0.06,
        "rf_step": 0.25,
        "rf_resp": 0.055,
        "rf_damp": 0.88,
        "rf_switch": 0,
        "rf_face": True,
        "rf_curve": "Ease In-Out",
        "nf_trigger": "Loudness + Pause",
        "nf_director": "Smart Director (Auto-Mix)",
        "nf_face_track": True,
        "nf_sens": "medium",
        "nf_amt": 116.0,
        "nf_esc": 8.0,
        "nf_ramp": 0.45,
        "nf_style": "ramp",
        "nf_curve": "Ease In-Out",
        "nf_axis": "Uniform (X+Y)",
        "nf_fx": 0.0,
        "nf_fy": 0.10,
        "nf_hold": True,
        "nf_pull": True,
        "sfx_tone": "Bold",
        "cap_words_per_seg": 3,
        "cap_max_dur": 1.80,
        "cap_pause_gap": 0.35,
        "cap_word_pop": False,
        "cap_inline_hl": True,
        "cap_mode_clone": False,
        "cap_preset": "TS Pop Bold (White + Black Stroke)",
        "cap_font": "(Preset Default)",
        "cap_hl_font": "(Preset Default)",
        "cap_anim": "(Preset Default)",
        "cap_word_fonts": "",
        "cap_body_mode": "standard_overlay",
        "cap_native_intro": "(None)",
        "cap_native_outro": "(None)",
        "cap_native_loop": "(None)",
        "cap_hl_enabled": True,
        "cap_hl_keywords": "",
        "cap_hl_numbers": True,
        "cap_hl_caps": True,
        "cap_hl_color": "#FFD60A",
        "cap_hl_scale": 1.18,
        "ov_size_chk": False,
        "ov_size": 9.0,
        "ov_y_chk": False,
        "ov_y": -0.52,
        "ov_col_chk": False,
        "ov_col": "#FFFFFF",
        "cap_glow_hex": "",
    },
    "Fast 1-Word Hook": {
        "ae_margin": 0.12,
        "ae_thresh": "Auto (Adaptive)",
        "ae_split_pauses": True,
        "fade_in_ms": 25,
        "fade_out_ms": 25,
        "fil_terms": "um, uh, erm, er, ah, like",
        "fil_repeats": True,
        "tr_combo": "(None)",
        "tr_dur_ms": 250,
        "rf_aspect": "9:16",
        "rf_min_zoom": 1.10,
        "rf_max_zoom": 1.85,
        "rf_deadzone": 0.04,
        "rf_step": 0.20,
        "rf_resp": 0.08,
        "rf_damp": 0.84,
        "rf_switch": 4,
        "rf_face": True,
        "rf_curve": "Whip (Steep Snappy)",
        "nf_trigger": "Captions / Keywords",
        "nf_director": "Whip Overshoot",
        "nf_face_track": True,
        "nf_sens": "high",
        "nf_amt": 122.0,
        "nf_esc": 10.0,
        "nf_ramp": 0.25,
        "nf_style": "ramp",
        "nf_curve": "Snap Out (Smooth Settle)",
        "nf_axis": "Uniform (X+Y)",
        "nf_fx": 0.0,
        "nf_fy": 0.10,
        "nf_hold": True,
        "nf_pull": True,
        "sfx_tone": "Playful",
        "cap_words_per_seg": 1,
        "cap_max_dur": 1.40,
        "cap_pause_gap": 0.30,
        "cap_word_pop": True,
        "cap_inline_hl": True,
        "cap_mode_clone": False,
        "cap_preset": "Hormozi Yellow Punch",
        "cap_font": "(Preset Default)",
        "cap_hl_font": "(Preset Default)",
        "cap_anim": "(Preset Default)",
        "cap_word_fonts": "",
        "cap_body_mode": "standard_overlay",
        "cap_native_intro": "(None)",
        "cap_native_outro": "(None)",
        "cap_native_loop": "(None)",
        "cap_hl_enabled": True,
        "cap_hl_keywords": "",
        "cap_hl_numbers": True,
        "cap_hl_caps": True,
        "cap_hl_color": "#38BDF8",
        "cap_hl_scale": 1.25,
        "ov_size_chk": False,
        "ov_size": 9.5,
        "ov_y_chk": False,
        "ov_y": -0.50,
        "ov_col_chk": False,
        "ov_col": "#FFFFFF",
        "cap_glow_hex": "",
    },
    "Podcast Clean": {
        "ae_margin": 0.30,
        "ae_thresh": "6%",
        "ae_split_pauses": True,
        "fade_in_ms": 60,
        "fade_out_ms": 60,
        "fil_terms": "um, uh, erm",
        "fil_repeats": False,
        "tr_combo": "(None)",
        "tr_dur_ms": 400,
        "rf_aspect": "9:16",
        "rf_min_zoom": 1.00,
        "rf_max_zoom": 1.45,
        "rf_deadzone": 0.08,
        "rf_step": 0.35,
        "rf_resp": 0.04,
        "rf_damp": 0.92,
        "rf_switch": 8,
        "rf_face": True,
        "rf_curve": "Ease In-Out",
        "nf_trigger": "Loudness + Pause",
        "nf_director": "Slow Creep Push",
        "nf_face_track": True,
        "nf_sens": "low",
        "nf_amt": 110.0,
        "nf_esc": 5.0,
        "nf_ramp": 0.60,
        "nf_style": "ramp",
        "nf_curve": "Ease In-Out",
        "nf_axis": "Uniform (X+Y)",
        "nf_fx": 0.0,
        "nf_fy": 0.05,
        "nf_hold": True,
        "nf_pull": False,
        "sfx_tone": "Clean",
        "cap_words_per_seg": 5,
        "cap_max_dur": 2.40,
        "cap_pause_gap": 0.45,
        "cap_word_pop": False,
        "cap_inline_hl": False,
        "cap_mode_clone": False,
        "cap_preset": "Clean Pill Box (Dark Backdrop)",
        "cap_font": "(Preset Default)",
        "cap_hl_font": "(Preset Default)",
        "cap_anim": "(Preset Default)",
        "cap_word_fonts": "",
        "cap_body_mode": "standard_overlay",
        "cap_native_intro": "(None)",
        "cap_native_outro": "(None)",
        "cap_native_loop": "(None)",
        "cap_hl_enabled": False,
        "cap_hl_keywords": "",
        "cap_hl_numbers": True,
        "cap_hl_caps": False,
        "cap_hl_color": "#FFD60A",
        "cap_hl_scale": 1.12,
        "ov_size_chk": False,
        "ov_size": 7.5,
        "ov_y_chk": False,
        "ov_y": -0.58,
        "ov_col_chk": False,
        "ov_col": "#FFFFFF",
        "cap_glow_hex": "",
    },
}


def ensure_starter_presets() -> None:
    PRESETS_DIR.mkdir(parents=True, exist_ok=True)
    if any(PRESETS_DIR.glob("*.json")):
        return
    for name, cfg in STARTER_PRESETS.items():
        save_studio_preset(name, cfg)


def list_studio_presets() -> list[str]:
    ensure_starter_presets()
    return sorted(p.stem for p in PRESETS_DIR.glob("*.json"))


def save_studio_preset(name: str, config: dict[str, Any]) -> Path:
    PRESETS_DIR.mkdir(parents=True, exist_ok=True)
    safe = "".join(ch for ch in name if ch.isalnum() or ch in (" ", "-", "_")).strip() or "CustomPreset"
    path = PRESETS_DIR / f"{safe}.json"
    path.write_text(json.dumps(config, indent=2), encoding="utf-8")
    return path


def load_studio_preset(name: str) -> dict[str, Any]:
    path = PRESETS_DIR / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def delete_studio_preset(name: str) -> bool:
    path = PRESETS_DIR / f"{name}.json"
    if path.exists():
        path.unlink()
        return True
    return False


# ---------------------------------------------------------------------------
# Standalone NLE Import / Export & Direct Canvas Layer Editing
# ---------------------------------------------------------------------------

def import_draft_archive_or_dir(src_path: Path, target_root: Path | None = None) -> Path:
    """Import an existing CapCut draft directory or .zip package into standalone Coffee projects."""
    src = Path(src_path)
    if not src.exists():
        raise FileNotFoundError(f"Draft source not found: {src}")
    dest_root = Path(target_root) if target_root is not None else COFFEE_LOCAL_DRAFTS_DIR
    dest_root.mkdir(parents=True, exist_ok=True)

    if src.is_file() and src.suffix.lower() == ".zip":
        base_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", src.stem).strip("_") or "Imported_Project"
        dst = dest_root / base_name
        idx = 2
        while dst.exists():
            dst = dest_root / f"{base_name}_{idx}"
            idx += 1
        dst.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(src, "r") as zf:
            zf.extractall(dst)
        # Handle single nested top folder inside zip
        subs = [p for p in dst.iterdir() if p.is_dir() and not p.name.startswith("__")]
        if not _get_primary_timeline_json(dst).exists() and len(subs) == 1:
            inner = subs[0]
            for child in list(inner.iterdir()):
                shutil.move(str(child), str(dst / child.name))
            inner.rmdir()
    elif src.is_dir():
        base_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", src.name).strip("_") or "Imported_Project"
        dst = dest_root / base_name
        if dst.resolve() != src.resolve():
            idx = 2
            while dst.exists():
                dst = dest_root / f"{base_name}_{idx}"
                idx += 1
            shutil.copytree(src, dst)
    else:
        raise ValueError(f"Unsupported draft package (expected directory or .zip): {src}")

    if not _get_primary_timeline_json(dst).exists():
        raise ValueError(f"Imported folder '{dst.name}' is not a valid CapCut draft (missing draft_content.json).")
    # Sync root/timeline mirror
    _save_draft_json(dst, _load_draft_json(dst))
    return dst


def export_draft_package_zip(draft_dir: Path, out_zip: Path, *, collect_media: bool = True) -> Path:
    """Bundle a Coffee/CapCut draft (with collected local media) as a portable .zip archive."""
    dp = Path(draft_dir)
    if not dp.exists():
        raise FileNotFoundError(f"Draft not found: {dp}")
    if collect_media:
        collect_draft_dependencies(dp)
    out = Path(out_zip)
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in dp.rglob("*"):
            if f.is_dir():
                continue
            rel = f.relative_to(dp)
            if rel.parts and rel.parts[0] in ("_studio_backups", "_studio_proxies"):
                continue
            zf.write(f, arcname=f"{dp.name}/{rel.as_posix()}")
    return out


def send_draft_to_capcut(draft_dir: Path, *, auto_open: bool = False) -> Path:
    """Ensure a standalone Coffee draft lives inside CAPCUT_DRAFTS_DIR, synced & ready for CapCut."""
    src = Path(draft_dir).resolve()
    CAPCUT_DRAFTS_DIR.mkdir(parents=True, exist_ok=True)
    target = (CAPCUT_DRAFTS_DIR / src.name).resolve()
    if src != target:
        if target.exists():
            def _run_copy() -> None:
                # Overwrite timeline & metadata cleanly into existing CapCut folder
                for item in src.iterdir():
                    if item.name in (".locked", "_studio_proxies"):
                        continue
                    dst_item = target / item.name
                    if item.is_dir():
                        if dst_item.exists():
                            shutil.rmtree(dst_item)
                        shutil.copytree(item, dst_item)
                    else:
                        shutil.copy2(item, dst_item)

            run_with_safe_capcut_reload(target, _run_copy, auto_reload=auto_open)
            return target
        shutil.copytree(src, target, ignore=shutil.ignore_patterns("_studio_proxies", ".locked"))
    else:
        _save_draft_json(target, _load_draft_json(target))
    data = _load_draft_json(target)
    _sync_metadata(target, int(data.get("duration", 0)))
    if auto_open and is_capcut_running():
        switch_capcut_to_home(target.name)
        open_draft_in_capcut(target.name, target)
    return target


def _find_segment_in_draft(data: dict[str, Any], segment_id: str) -> tuple[dict[str, Any], dict[str, Any], int] | None:
    sid = str(segment_id or "").strip()
    if not sid:
        return None
    for trk in data.get("tracks") or []:
        for idx, seg in enumerate(trk.get("segments") or []):
            if str(seg.get("id") or seg.get("segment_id") or "") == sid:
                return trk, seg, idx
    return None


def _hex_to_norm_rgb(color_hex: str) -> list[float]:
    h = str(color_hex or "#FFFFFF").strip().lstrip("#")
    if len(h) == 6:
        try:
            return [round(int(h[0:2], 16) / 255.0, 4), round(int(h[2:4], 16) / 255.0, 4), round(int(h[4:6], 16) / 255.0, 4)]
        except ValueError:
            pass
    return [1.0, 1.0, 1.0]


def get_draft_layer_details(draft_dir: Path, segment_id: str) -> dict[str, Any]:
    """Return full editable credentials for any segment clicked in preview or timeline."""
    data = _load_draft_json(draft_dir)
    found = _find_segment_in_draft(data, segment_id)
    if not found:
        return {}
    trk, seg, idx = found
    ttype = str(trk.get("type") or "")
    tr = seg.get("target_timerange") or {}
    start_sec = round(int(tr.get("start", 0)) / 1_000_000.0, 3)
    duration_sec = round(max(0.05, int(tr.get("duration", 1_000_000)) / 1_000_000.0), 3)
    clip = seg.get("clip") or {}
    tf = clip.get("transform") or {}
    sc = clip.get("scale") or {}
    mats = data.get("materials") or {}
    mat_id = str(seg.get("material_id") or "")

    out: dict[str, Any] = {
        "segment_id": str(seg.get("id") or segment_id),
        "track_name": str(trk.get("name") or ttype),
        "track_type": ttype,
        "segment_index": idx,
        "start_sec": start_sec,
        "duration_sec": duration_sec,
        "x": float(tf.get("x", 0.0)),
        "y": float(tf.get("y", 0.0)),
        "scale_x": float(sc.get("x", 1.0)),
        "scale_y": float(sc.get("y", 1.0)),
        "rotation": float(clip.get("rotation", 0.0)),
        "alpha": float(clip.get("alpha", 1.0)),
        "blend_mode": str(clip.get("blend_mode") or "normal"),
    }
    if ttype == "text":
        tm = next((m for m in (mats.get("texts") or []) if str(m.get("id") or "") == mat_id), {})
        txt = str(tm.get("base_content") or "")
        if not txt:
            try:
                txt = str(json.loads(tm.get("content") or "{}").get("text") or "")
            except Exception:
                txt = ""
        out.update({
            "kind": "caption",
            "text": txt,
            "font_size": float(tm.get("font_size", 8.5)),
            "font_path": str(tm.get("font_path") or ""),
            "color_hex": str(tm.get("text_color") or "#FFFFFF"),
            "bg_hex": str(tm.get("background_color") or ""),
            "border_hex": str(tm.get("border_color") or ""),
            "border_width": float(tm.get("border_width", 0.08) or 0.08),
            "glow_hex": str(tm.get("shadow_color") or "") if tm.get("has_shadow") else "",
        })
    elif ttype == "video":
        vm = next((m for m in (mats.get("videos") or []) if str(m.get("id") or "") == mat_id), {})
        out.update({
            "kind": "overlay" if (str(trk.get("name") or "").startswith("studio_") or "overlay" in str(trk.get("name") or "").lower()) else "video",
            "name": str(seg.get("name") or vm.get("material_name") or Path(str(vm.get("path") or "Clip")).stem),
            "path": str(vm.get("path") or ""),
            "speed": float(seg.get("speed", 1.0)),
        })
    else:
        out["kind"] = ttype or "other"
    return out


def update_draft_layer_properties(
    draft_dir: Path,
    segment_id: str,
    updates: dict[str, Any],
    *,
    save_undo: bool = False,
) -> dict[str, Any]:
    """Mutate transform, timing, or text styling for a specific segment ID cleanly."""
    if save_undo:
        save_snapshot(draft_dir, "edit_layer", f"Edit layer {segment_id[:8]}")
    data = _load_draft_json(draft_dir)
    found = _find_segment_in_draft(data, segment_id)
    if not found:
        raise ValueError(f"Layer segment '{segment_id}' not found in draft.")
    trk, seg, _idx = found
    clip = seg.setdefault("clip", {})
    tf = clip.setdefault("transform", {"x": 0.0, "y": 0.0})
    sc = clip.setdefault("scale", {"x": 1.0, "y": 1.0})

    if "x" in updates:
        tf["x"] = round(float(updates["x"]), 4)
    if "y" in updates:
        tf["y"] = round(float(updates["y"]), 4)
    if "scale" in updates:
        sv = max(0.05, float(updates["scale"]))
        sc["x"] = round(sv, 4)
        sc["y"] = round(sv, 4)
    if "scale_x" in updates:
        sc["x"] = round(max(0.05, float(updates["scale_x"])), 4)
    if "scale_y" in updates:
        sc["y"] = round(max(0.05, float(updates["scale_y"])), 4)
    if abs(float(sc.get("x", 1.0)) - float(sc.get("y", 1.0))) > 1e-4:
        seg["uniform_scale"] = {"on": False, "value": 1.0}
    if "rotation" in updates:
        clip["rotation"] = round(float(updates["rotation"]), 2)
    if "alpha" in updates:
        clip["alpha"] = max(0.0, min(1.0, float(updates["alpha"])))
    if "blend_mode" in updates:
        clip["blend_mode"] = str(updates["blend_mode"] or "normal")

    tr = seg.setdefault("target_timerange", {"start": 0, "duration": 1_000_000})
    if "start_sec" in updates:
        tr["start"] = max(0, int(round(float(updates["start_sec"]) * 1_000_000)))
    if "duration_sec" in updates:
        tr["duration"] = max(50_000, int(round(float(updates["duration_sec"]) * 1_000_000)))

    if trk.get("type") == "text":
        mats = data.setdefault("materials", {})
        mat_id = str(seg.get("material_id") or "")
        tm = next((m for m in (mats.get("texts") or []) if str(m.get("id") or "") == mat_id), None)
        if tm is not None:
            new_text = updates.get("text")
            if new_text is not None:
                s_val = str(new_text)
                tm["base_content"] = s_val
                try:
                    cobj = json.loads(tm.get("content") or "{}")
                except Exception:
                    cobj = {}
                cobj["text"] = s_val
                styles = cobj.get("styles")
                if isinstance(styles, list) and styles:
                    utf16_len = len(s_val.encode("utf-16-le")) // 2
                    styles[0]["range"] = [0, utf16_len]
                    cobj["styles"] = [styles[0]]
                tm["content"] = json.dumps(cobj, ensure_ascii=False)
            if "font_size" in updates:
                tm["font_size"] = max(2.0, min(64.0, float(updates["font_size"])))
            if "font_path" in updates:
                fp = str(updates["font_path"] or "")
                tm["font_path"] = fp
                if fp:
                    tm["font_name"] = Path(fp).stem
            if "color_hex" in updates:
                ch = str(updates["color_hex"] or "#FFFFFF")
                tm["text_color"] = ch
                try:
                    cobj = json.loads(tm.get("content") or "{}")
                    rgb = _hex_to_norm_rgb(ch)
                    for st in (cobj.get("styles") or []):
                        st.setdefault("fill", {}).setdefault("content", {})["solid"] = {"color": rgb}
                    tm["content"] = json.dumps(cobj, ensure_ascii=False)
                except Exception:
                    pass
            if "bg_hex" in updates:
                tm["background_color"] = str(updates["bg_hex"] or "")
                tm["background_alpha"] = 0.85 if tm["background_color"] else 0.0
            if "border_hex" in updates:
                tm["border_color"] = str(updates["border_hex"] or "")
            if "border_width" in updates:
                bw = max(0.0, min(1.0, float(updates["border_width"])))
                tm["border_width"] = bw
                try:
                    cobj = json.loads(tm.get("content") or "{}")
                    rgb = _hex_to_norm_rgb(str(tm.get("border_color") or "#0F0F0F"))
                    for st in (cobj.get("styles") or []):
                        st["strokes"] = [{"width": bw, "content": {"solid": {"color": rgb}}}] if bw > 0.001 else []
                    tm["content"] = json.dumps(cobj, ensure_ascii=False)
                except Exception:
                    pass
            if "glow_hex" in updates:
                gh = str(updates["glow_hex"] or "").strip()
                tm["has_shadow"] = bool(gh)
                tm["shadow_color"] = gh
                tm["shadow_alpha"] = 0.85 if gh else 0.0
                if gh:
                    tm["shadow_diffuse"] = max(0.15, float(updates.get("glow_intensity", 0.45) or 0.45))

    # Sync CapCut total duration if segment extended past end
    max_end = max(
        (int((s.get("target_timerange") or {}).get("start", 0)) + int((s.get("target_timerange") or {}).get("duration", 0))
         for t in (data.get("tracks") or []) for s in (t.get("segments") or [])),
        default=int(data.get("duration", 0)),
    )
    if max_end > int(data.get("duration", 0)):
        data["duration"] = max_end
    _save_draft_json(draft_dir, data)
    return get_draft_layer_details(draft_dir, segment_id)


def delete_draft_layer(draft_dir: Path, segment_id: str) -> bool:
    """Remove a caption/overlay segment cleanly and save an undo snapshot."""
    data = _load_draft_json(draft_dir)
    found = _find_segment_in_draft(data, segment_id)
    if not found:
        return False
    save_snapshot(draft_dir, "delete_layer", f"Delete layer {segment_id[:8]}")
    data = _load_draft_json(draft_dir)
    found2 = _find_segment_in_draft(data, segment_id)
    if not found2:
        return False
    trk, _seg, idx = found2
    trk["segments"].pop(idx)
    _save_draft_json(draft_dir, data)
    return True

