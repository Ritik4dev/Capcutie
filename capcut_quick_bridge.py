"""Quick cursor command palette, deterministic prompt->recipe parser, and CapCut foreground bridge.

Provides:
- parse_prompt_to_recipe: deterministic zero-network NL command -> capcut_automator recipe parser
- CapCutQuickPalette: frameless always-on-top cursor popup with prompt input & 2x4 quick actions
- CapCutFloatingLauncher: tiny draggable '⚡ Studio' pill shown while CapCut is active
- CapCutQuickBridge: optional CapCut.exe foreground watcher (Alt+RightClick / Ctrl+Shift+Space / Middle-Click)
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes
import re
import sys
from pathlib import Path
from typing import Any

from PySide6.QtCore import QEvent, QObject, QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QCursor, QGuiApplication, QKeyEvent, QMouseEvent
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

# ---------------------------------------------------------------------------
# Design Tokens (Dark Pro-NLE — WCAG AA >= 4.5:1, zero pure #000000/#FFFFFF)
# ---------------------------------------------------------------------------

BG_BASE = "#111318"
BG_CARD = "#171B24"
BG_ELEVATED = "#1E2431"
BORDER_DEFAULT = "#262D3D"
BORDER_HOVER = "#3B4761"
ACCENT_CYAN = "#0EA5E9"
ACCENT_CYAN_SOFT = "#162A3E"
TEXT_PRIMARY = "#F1F5F9"
TEXT_MUTED = "#94A3B8"

QUICK_ACTIONS: tuple[tuple[str, str], ...] = (
    ("punch_zoom", "🔍 Punch Zoom Here"),
    ("behind_subject_cap", "💬 Behind Subject Cap"),
    ("hand_empty_cap", "✋ Hand->Empty Cap"),
    ("run_selected_fx", "✨ Run Selected FX"),
    ("pinned_sfx", "⭐ Pinned SFX"),
    ("apply_brand_style", "🎨 Apply Brand Style"),
    ("preview_5s", "▶ 5s Preview"),
    ("focus_dock", "⚙ Focus Dock"),
)

_FILTER_KEYWORD_MAP: tuple[tuple[tuple[str, ...], str], ...] = (
    (("teal & orange", "teal and orange", "teal orange"), "Teal & Orange (橙蓝)"),
    (("warm", "amber", "golden", "roast"), "Warm Amber (暖黄)"),
    (("moody", "dark", "espresso"), "Moody Dark (暗调)"),
    (("cold", "cool", "blue", "icy"), "Cold Blue (冷蓝)"),
    (("sunset", "dusk"), "Sunset (落日)"),
    (("vivid", "punchy", "vibrant"), "Vivid I (鲜艳_I)"),
    (("b&w", "bw", "black and white", "noir", "monochrome"), "B&W 2 (BW_2)"),
    (("silent film", "vintage", "retro", "film"), "Silent Film (默片)"),
    (("peach",), "Peach (蜜桃)"),
    (("glow skin", "soft skin"), "Glow Skin (高光肌)"),
)

_MASK_KEYWORD_MAP: tuple[tuple[tuple[str, ...], str], ...] = (
    (("circle", "round", "oval"), "圆形"),
    (("rect", "rectangle", "box", "square"), "矩形"),
    (("mirror", "split"), "镜面"),
    (("heart",), "爱心"),
    (("star",), "星形"),
    (("linear", "gradient", "line"), "线性"),
)

_TRANSITION_KEYWORD_MAP: tuple[tuple[tuple[str, ...], str], ...] = (
    (("white flash", "flash white", "flash"), "White_Flash"),
    (("glitch",), "故障"),
    (("wipe left",), "向左擦除"),
    (("wipe right", "wipe"), "向右擦除"),
    (("spin",), "顺时针旋转"),
    (("shake",), "抖动"),
    (("blur",), "横向模糊"),
    (("push in", "push"), "推近"),
    (("pull out", "pull"), "拉远"),
    (("dissolve", "crossfade", "fade", "cross dissolve"), "叠化"),
)

_EFFECT_KEYWORD_MAP: tuple[tuple[tuple[str, ...], str], ...] = (
    (("camera shake", "handheld", "shake"), "Camera Shake"),
    (("halation", "halo", "glow"), "Halation Glow"),
    (("vignette",), "Vignette"),
    (("grain", "film grain"), "Film Grain"),
    (("chromatic", "glitch"), "Chromatic Glitch II"),
    (("sparkle", "kirakira"), "Kirakira Sparkle"),
    (("motion blur", "blur"), "Motion Blur"),
)


# ---------------------------------------------------------------------------
# 1) Deterministic Prompt -> CapCut Automation Recipe Parser
# ---------------------------------------------------------------------------


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def _split_prompt_clauses(prompt_text: str) -> list[str]:
    protected = (
        prompt_text.replace("black and white", "black__and__white")
        .replace("teal and orange", "teal__and__orange")
    )
    raw_parts = re.split(r"[,;\n+]+|\s+\band\b\s+", protected, flags=re.IGNORECASE)
    out: list[str] = []
    for part in raw_parts:
        restored = (
            part.replace("black__and__white", "black and white")
            .replace("teal__and__orange", "teal and orange")
            .strip()
        )
        if restored:
            out.append(restored)
    return out


def _extract_first_number(text: str, default: float | None = None) -> float | None:
    m = re.search(r"([+-]?\d+(?:\.\d+)?)", text)
    if not m:
        return default
    try:
        return float(m.group(1))
    except ValueError:
        return default


def parse_prompt_to_recipe(
    prompt_text: str,
    *,
    time_sec: float = 0.0,
    dur_sec: float = 2.0,
    clip_index: int = 0,
) -> list[dict[str, Any]]:
    """Deterministically parse short natural-language edit commands into capcut_automator recipe steps."""
    text = str(prompt_text or "").strip()
    if not text:
        return []

    t0 = max(0.0, float(time_sec))
    dur = max(0.35, float(dur_sec))
    t1 = round(t0 + dur, 3)
    t0_us = int(round(t0 * 1_000_000))
    t1_us = int(round(t1 * 1_000_000))
    c_idx = max(0, int(clip_index))

    recipe: list[dict[str, Any]] = []
    for clause in _split_prompt_clauses(text):
        low = clause.lower()

        # 1. Behind-subject cutout layering
        if any(k in low for k in ("behind subject", "behind speaker", "behind person", "cutout")):
            disable = any(k in low for k in ("disable", "off", "remove", "undo"))
            recipe.append({"action": "behind_subject_cutout", "enable_cutout": not disable})
            continue

        # 2. Mask
        if "mask" in low:
            mask_name = "线性"
            for keys, m_val in _MASK_KEYWORD_MAP:
                if any(k in low for k in keys):
                    mask_name = m_val
                    break
            invert = "invert" in low
            recipe.append(
                {
                    "action": "add_mask",
                    "clip_index": c_idx,
                    "mask_type_name": mask_name,
                    "center_x": 0.0,
                    "center_y": 0.0,
                    "size": 0.55,
                    "feather": 0.1,
                    "invert": invert,
                }
            )
            continue

        # 3. Transition
        if "transition" in low or "crossfade" in low or "cross dissolve" in low:
            t_name = "叠化"
            for keys, trans_val in _TRANSITION_KEYWORD_MAP:
                if any(k in low for k in keys):
                    t_name = trans_val
                    break
            ms_match = re.search(r"(\d+)\s*ms", low)
            dur_ms = int(_clamp(float(ms_match.group(1)), 120.0, 2000.0)) if ms_match else 350
            recipe.append(
                {
                    "action": "add_transition",
                    "transition_name": t_name,
                    "duration_ms": dur_ms,
                }
            )
            continue

        # 4. Speed
        if "speed" in low or "slow mo" in low or "slowmo" in low or re.search(r"\b\d+(?:\.\d+)?\s*x\b", low):
            spd: float | None = None
            m_x = re.search(r"(\d+(?:\.\d+)?)\s*x\b", low)
            if m_x:
                spd = float(m_x.group(1))
            elif "slow" in low:
                spd = _extract_first_number(low, 0.5)
            else:
                spd = _extract_first_number(low, 1.25)
            eff_speed = round(_clamp(float(spd if spd is not None else 1.25), 0.1, 100.0), 3)
            recipe.append({"action": "set_speed", "clip_index": c_idx, "speed": eff_speed})
            continue

        # 5. Pan / position shift keyframe
        if any(k in low for k in ("pan right", "pan left", "pan up", "pan down", "pan x", "pan y")):
            mag = _extract_first_number(low)
            step_amt = abs(float(mag)) if mag is not None else 0.18
            if step_amt > 1.5:
                step_amt = _clamp(step_amt / 100.0, 0.05, 0.85)
            if "left" in low or "right" in low or "pan x" in low:
                target = -step_amt if "left" in low else step_amt
                prop = "KFTypePositionX"
            else:
                target = -step_amt if "down" in low else step_amt
                prop = "KFTypePositionY"
            recipe.append(
                {
                    "action": "set_keyframe",
                    "clip_index": c_idx,
                    "property_type": prop,
                    "points": [(t0_us, 0.0), (t1_us, round(target, 4))],
                    "curve_profile": "Ease In-Out",
                }
            )
            continue

        # 6. Rotate / tilt keyframe
        if any(k in low for k in ("rotate", "tilt", "rotation")):
            angle = _extract_first_number(low, 5.0)
            eff_angle = round(float(angle if angle is not None else 5.0), 2)
            recipe.append(
                {
                    "action": "set_keyframe",
                    "clip_index": c_idx,
                    "property_type": "KFTypeRotation",
                    "points": [(t0_us, 0.0), (t1_us, eff_angle)],
                    "curve_profile": "Ease In-Out",
                }
            )
            continue

        # 7. Opacity / fade keyframe
        if any(k in low for k in ("fade in", "fade out", "opacity", "alpha")):
            if "fade out" in low:
                pts = [(t0_us, 1.0), (t1_us, 0.0)]
            elif "fade in" in low:
                pts = [(t0_us, 0.0), (t1_us, 1.0)]
            else:
                val = _extract_first_number(low, 0.5) or 0.5
                alpha = _clamp(val / 100.0 if val > 1.0 else val, 0.0, 1.0)
                pts = [(t0_us, 1.0), (t1_us, round(alpha, 3))]
            recipe.append(
                {
                    "action": "set_keyframe",
                    "clip_index": c_idx,
                    "property_type": "KFTypeAlpha",
                    "points": pts,
                    "curve_profile": "Ease In-Out",
                }
            )
            continue

        # 8. Zoom / punch / creep / whip
        if any(k in low for k in ("zoom", "punch", "push in", "creep", "whip")):
            num = _extract_first_number(low)
            if "zoom out" in low:
                amount_pct = 100.0
            elif num is not None:
                amount_pct = round(_clamp(num * 100.0 if num < 5.0 else num, 100.0, 260.0), 1)
            elif "punch" in low:
                amount_pct = 125.0
            else:
                amount_pct = 120.0

            if "punch" in low:
                move_style, director_mode, ramp_sec = "punch", "punch", 0.22
            elif "creep" in low or "slow" in low:
                move_style, director_mode, ramp_sec = "creep", "creep", 0.8
            elif "stair" in low:
                move_style, director_mode, ramp_sec = "stair", "stair", 0.45
            else:
                move_style, director_mode, ramp_sec = "whip", "smart", 0.45

            recipe.append(
                {
                    "action": "zoom",
                    "amount_pct": amount_pct,
                    "style": "ramp",
                    "director_mode": director_mode,
                    "ramp_sec": ramp_sec,
                    "moments": [
                        {
                            "start": round(t0, 3),
                            "end": t1,
                            "move_style": move_style,
                        }
                    ],
                }
            )
            continue

        # 9. Filter / color grade
        matched_filter: str | None = None
        for keys, f_val in _FILTER_KEYWORD_MAP:
            if any(k in low for k in keys):
                matched_filter = f_val
                break
        if "filter" in low or matched_filter is not None:
            pct = _extract_first_number(low)
            intensity = round(_clamp((pct / 100.0) if pct is not None else 0.65, 0.1, 1.0), 2)
            recipe.append(
                {
                    "action": "add_filter",
                    "filter_name": matched_filter or "Warm Amber (暖黄)",
                    "start_sec": round(t0, 3),
                    "end_sec": t1,
                    "intensity": intensity,
                }
            )
            continue

        # 10. Native video effect
        matched_fx: str | None = None
        for keys, fx_val in _EFFECT_KEYWORD_MAP:
            if any(k in low for k in keys):
                matched_fx = fx_val
                break
        if "effect" in low or "fx" in low or matched_fx is not None:
            recipe.append(
                {
                    "action": "add_effect",
                    "effect_key": matched_fx or "Halation Glow",
                    "start_sec": round(t0, 3),
                    "end_sec": t1,
                }
            )
            continue

        # 11. SFX / audio cue
        if any(k in low for k in ("sfx", "sound", "whoosh", "riser", "hit", "pop")):
            tone = "Dramatic" if ("dramatic" in low or "riser" in low) else "Bold"
            recipe.append({"action": "add_sfx", "tone": tone})
            continue

        # 12. Captions
        if any(k in low for k in ("caption", "captions", "subtitle", "subtitles", "ts cap")):
            recipe.append({"action": "apply_captions"})
            continue

    return recipe


# ---------------------------------------------------------------------------
# 2) CapCutQuickPalette — Frameless Dark Always-on-Top Cursor Popup
# ---------------------------------------------------------------------------

_PALETTE_STYLESHEET = f"""
QFrame#QuickPaletteFrame {{
    background-color: {BG_BASE};
    border: 1.5px solid {ACCENT_CYAN};
    border-radius: 10px;
}}
QLabel#PaletteTitle {{
    color: {TEXT_PRIMARY};
    font-family: "Segoe UI";
    font-size: 12px;
    font-weight: 600;
    background: transparent;
}}
QLabel#ContextBadge {{
    background-color: {BG_CARD};
    color: {ACCENT_CYAN};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: 6px;
    padding: 2px 7px;
    font-family: "Segoe UI";
    font-size: 10px;
    font-weight: 600;
}}
QToolButton#PaletteCloseBtn {{
    background-color: transparent;
    color: {TEXT_MUTED};
    border: 1px solid transparent;
    border-radius: 6px;
    font-size: 13px;
    font-weight: 600;
}}
QToolButton#PaletteCloseBtn:hover {{
    background-color: {BG_ELEVATED};
    color: {TEXT_PRIMARY};
    border-color: {BORDER_HOVER};
}}
QLineEdit#QuickPromptInput {{
    background-color: {BG_CARD};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: 8px;
    padding: 6px 10px;
    font-family: "Segoe UI";
    font-size: 12px;
    selection-background-color: {ACCENT_CYAN};
}}
QLineEdit#QuickPromptInput:focus {{
    border: 1.5px solid {ACCENT_CYAN};
}}
QPushButton#RunPromptBtn {{
    background-color: {ACCENT_CYAN};
    color: {BG_BASE};
    border: 1px solid {ACCENT_CYAN};
    border-radius: 8px;
    padding: 6px 12px;
    font-family: "Segoe UI";
    font-size: 12px;
    font-weight: 600;
}}
QPushButton#RunPromptBtn:hover {{
    background-color: #38BDF8;
    border-color: #38BDF8;
}}
QPushButton#RunPromptBtn:focus {{
    border: 2px solid {TEXT_PRIMARY};
}}
QPushButton.QuickActionBtn {{
    background-color: {BG_CARD};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: 8px;
    padding: 7px 8px;
    font-family: "Segoe UI";
    font-size: 11px;
    font-weight: 500;
    text-align: left;
}}
QPushButton.QuickActionBtn:hover {{
    background-color: {BG_ELEVATED};
    border-color: {ACCENT_CYAN};
}}
QPushButton.QuickActionBtn:focus {{
    border: 1.5px solid {ACCENT_CYAN};
    background-color: {ACCENT_CYAN_SOFT};
}}
"""


class CapCutQuickPalette(QWidget):
    """Frameless dark always-on-top cursor command popup with quick prompt & 2x4 actions."""

    promptSubmitted = Signal(str, float)
    actionTriggered = Signal(str, float)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self._time_sec: float = 0.0
        self._clip_index: int = 0
        self.action_buttons: dict[str, QPushButton] = {}

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self._frame = QFrame(self)
        self._frame.setObjectName("QuickPaletteFrame")
        self._frame.setStyleSheet(_PALETTE_STYLESHEET)
        outer.addWidget(self._frame)

        lay = QVBoxLayout(self._frame)
        lay.setContentsMargins(12, 10, 12, 12)
        lay.setSpacing(8)

        # Header row: Title + Time/Clip badge + Close button
        hdr = QHBoxLayout()
        hdr.setSpacing(8)
        title = QLabel("⚡ Quick Studio Command", self._frame)
        title.setObjectName("PaletteTitle")
        hdr.addWidget(title)
        hdr.addStretch(1)

        self.context_badge = QLabel("0.0s · Clip #1", self._frame)
        self.context_badge.setObjectName("ContextBadge")
        hdr.addWidget(self.context_badge)

        self.close_btn = QToolButton(self._frame)
        self.close_btn.setObjectName("PaletteCloseBtn")
        self.close_btn.setText("✕")
        self.close_btn.setFixedSize(22, 22)
        self.close_btn.setToolTip("Close (Esc)")
        self.close_btn.clicked.connect(self.hide)
        hdr.addWidget(self.close_btn)
        lay.addLayout(hdr)

        # Quick prompt row
        prompt_row = QHBoxLayout()
        prompt_row.setSpacing(8)
        self.prompt_edit = QLineEdit(self._frame)
        self.prompt_edit.setObjectName("QuickPromptInput")
        self.prompt_edit.setPlaceholderText("zoom 125% punch, warm filter, circle mask...")
        self.prompt_edit.returnPressed.connect(self._submit_prompt)
        prompt_row.addWidget(self.prompt_edit, 1)

        self.run_prompt_btn = QPushButton("Run Prompt", self._frame)
        self.run_prompt_btn.setObjectName("RunPromptBtn")
        self.run_prompt_btn.clicked.connect(self._submit_prompt)
        prompt_row.addWidget(self.run_prompt_btn)
        lay.addLayout(prompt_row)

        # 2x4 grid of 1-click visual action buttons
        grid = QGridLayout()
        grid.setSpacing(6)
        for idx, (action_key, label) in enumerate(QUICK_ACTIONS):
            btn = QPushButton(label, self._frame)
            btn.setObjectName(action_key)
            btn.setProperty("class", "QuickActionBtn")
            btn.setMinimumSize(148, 34)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _chk=False, k=action_key: self._trigger_action(k))
            self.action_buttons[action_key] = btn
            grid.addWidget(btn, idx // 4, idx % 4)
        lay.addLayout(grid)

        self.setFixedWidth(648)
        self.adjustSize()

    # -- Public API --

    def set_context(self, *, time_sec: float | None = None, clip_index: int | None = None) -> None:
        if time_sec is not None:
            self._time_sec = max(0.0, float(time_sec))
        if clip_index is not None:
            self._clip_index = max(0, int(clip_index))
        self.context_badge.setText(f"{self._time_sec:.1f}s · Clip #{self._clip_index + 1}")

    def time_seconds(self) -> float:
        return self._time_sec

    def clip_index(self) -> int:
        return self._clip_index

    def popup_at(
        self,
        global_pos: QPoint | None = None,
        *,
        time_sec: float | None = None,
        clip_index: int | None = None,
    ) -> None:
        self.set_context(time_sec=time_sec, clip_index=clip_index)
        self.adjustSize()

        pos = global_pos if global_pos is not None else QCursor.pos()
        screen = QGuiApplication.screenAt(pos) or QGuiApplication.primaryScreen()
        if screen is not None:
            avail = screen.availableGeometry()
            x = int(_clamp(float(pos.x() - self.width() // 2), float(avail.left() + 8), float(avail.right() - self.width() - 8)))
            y = int(_clamp(float(pos.y() + 12), float(avail.top() + 8), float(avail.bottom() - self.height() - 8)))
            self.move(x, y)
        else:
            self.move(pos)

        self.show()
        self.raise_()
        self.activateWindow()
        self.prompt_edit.setFocus(Qt.FocusReason.PopupFocusReason)
        self.prompt_edit.selectAll()

    # -- Internal Handlers --

    def _submit_prompt(self) -> None:
        txt = self.prompt_edit.text().strip()
        if not txt:
            return
        self.promptSubmitted.emit(txt, self._time_sec)
        self.hide()

    def _trigger_action(self, action_key: str) -> None:
        self.actionTriggered.emit(action_key, self._time_sec)
        self.hide()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.hide()
            event.accept()
            return
        super().keyPressEvent(event)

    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.ActivationChange and not self.isActiveWindow():
            # Delay check slightly so internal child focus transitions stay open
            QTimer.singleShot(0, self._close_if_unfocused)
        super().changeEvent(event)

    def _close_if_unfocused(self) -> None:
        if not self.isVisible():
            return
        fw = QApplication.focusWidget()
        if fw is None or (fw is not self and not self.isAncestorOf(fw)):
            if not self.isActiveWindow():
                self.hide()


# ---------------------------------------------------------------------------
# 3) CapCutFloatingLauncher & CapCutQuickBridge
# ---------------------------------------------------------------------------


def is_capcut_foreground() -> bool:
    """Return True if CapCut.exe currently owns the Windows foreground window."""
    if sys.platform != "win32":
        return False
    try:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return False
        pid = ctypes.wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not pid.value:
            return False
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        hproc = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
        if not hproc:
            return False
        try:
            buf_len = ctypes.wintypes.DWORD(512)
            buf = ctypes.create_unicode_buffer(512)
            if kernel32.QueryFullProcessImageNameW(hproc, 0, buf, ctypes.byref(buf_len)):
                exe_name = Path(buf.value).name.lower()
                return exe_name == "capcut.exe"
        finally:
            kernel32.CloseHandle(hproc)
    except Exception:
        return False
    return False


class CapCutFloatingLauncher(QWidget):
    """Tiny draggable floating '⚡ Studio' pill launcher that opens CapCutQuickPalette."""

    clicked = Signal(QPoint)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._press_global: QPoint | None = None
        self._press_win_pos: QPoint = QPoint()
        self._moved: bool = False

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)

        self._pill = QFrame(self)
        self._pill.setStyleSheet(
            f"QFrame {{ background-color: {BG_BASE}; border: 1.5px solid {ACCENT_CYAN}; "
            f"border-radius: 15px; }}"
        )
        p_lay = QHBoxLayout(self._pill)
        p_lay.setContentsMargins(10, 4, 12, 4)
        p_lay.setSpacing(4)

        bolt = QLabel("⚡", self._pill)
        bolt.setStyleSheet(f"color: {ACCENT_CYAN}; font-size: 12px; font-weight: 700; border: none; background: transparent;")
        p_lay.addWidget(bolt)

        lbl = QLabel("Studio", self._pill)
        lbl.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-family: 'Segoe UI'; font-size: 11px; "
            f"font-weight: 600; border: none; background: transparent;"
        )
        p_lay.addWidget(lbl)
        lay.addWidget(self._pill)
        self.adjustSize()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_global = event.globalPosition().toPoint()
            self._press_win_pos = self.pos()
            self._moved = False
            event.accept()
            return
        if event.button() == Qt.MouseButton.RightButton:
            self.clicked.emit(event.globalPosition().toPoint())
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._press_global is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            delta = event.globalPosition().toPoint() - self._press_global
            if delta.manhattanLength() > 4:
                self._moved = True
                self.move(self._press_win_pos + delta)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._press_global is not None:
            gpos = event.globalPosition().toPoint()
            was_moved = self._moved
            self._press_global = None
            self._moved = False
            if not was_moved:
                self.clicked.emit(gpos)
            event.accept()
            return
        super().mouseReleaseEvent(event)


class CapCutQuickBridge(QObject):
    """Background CapCut.exe foreground watcher + hotkey trigger for CapCutQuickPalette."""

    paletteRequested = Signal(QPoint)
    promptSubmitted = Signal(str, float)
    actionTriggered = Signal(str, float)
    capcutForegroundChanged = Signal(bool)

    _VK_MBUTTON = 0x04
    _VK_RBUTTON = 0x02
    _VK_SHIFT = 0x10
    _VK_CONTROL = 0x11
    _VK_MENU = 0x12
    _VK_SPACE = 0x20

    def __init__(
        self,
        *,
        palette: CapCutQuickPalette | None = None,
        launcher: CapCutFloatingLauncher | None = None,
        hijack_plain_right_click: bool = False,
        show_launcher_when_active: bool = True,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._enabled: bool = False
        self._hijack_plain_right_click: bool = bool(hijack_plain_right_click)
        self._show_launcher_when_active: bool = bool(show_launcher_when_active)
        self._capcut_active: bool = False
        self._prev_combo_active: dict[str, bool] = {
            "alt_rclick": False,
            "ctrl_shift_space": False,
            "mclick": False,
            "plain_rclick": False,
        }

        self.palette = palette or CapCutQuickPalette()
        self.launcher = launcher or CapCutFloatingLauncher()

        self.palette.promptSubmitted.connect(self.promptSubmitted)
        self.palette.actionTriggered.connect(self.actionTriggered)
        self.launcher.clicked.connect(self.open_palette_at)

        self._fg_timer = QTimer(self)
        self._fg_timer.setInterval(300)
        self._fg_timer.timeout.connect(self._poll_foreground)

        self._key_timer = QTimer(self)
        self._key_timer.setInterval(45)
        self._key_timer.timeout.connect(self._poll_hotkeys)

    # -- Public API --

    def is_enabled(self) -> bool:
        return self._enabled

    def set_enabled(self, enabled: bool) -> None:
        flag = bool(enabled)
        if flag == self._enabled:
            return
        self._enabled = flag
        if flag:
            self._fg_timer.start()
            self._key_timer.start()
            self._poll_foreground()
        else:
            self._fg_timer.stop()
            self._key_timer.stop()
            self._capcut_active = False
            self.launcher.hide()
            self.palette.hide()

    def hijack_plain_right_click(self) -> bool:
        return self._hijack_plain_right_click

    def set_hijack_plain_right_click(self, hijack: bool) -> None:
        self._hijack_plain_right_click = bool(hijack)

    def set_context(self, *, time_sec: float | None = None, clip_index: int | None = None) -> None:
        self.palette.set_context(time_sec=time_sec, clip_index=clip_index)

    def open_palette_at(self, global_pos: QPoint | None = None) -> None:
        pos = global_pos if global_pos is not None else QCursor.pos()
        self.paletteRequested.emit(pos)
        self.palette.popup_at(pos)

    # -- Polling --

    def _poll_foreground(self) -> None:
        if not self._enabled:
            return
        active = is_capcut_foreground()
        if active != self._capcut_active:
            self._capcut_active = active
            self.capcutForegroundChanged.emit(active)
        if self._show_launcher_when_active:
            keep_visible = active or self.palette.isVisible() or self.launcher.isActiveWindow()
            if keep_visible and not self.launcher.isVisible():
                self._position_launcher_default()
                self.launcher.show()
            elif not keep_visible and self.launcher.isVisible():
                self.launcher.hide()

    def _position_launcher_default(self) -> None:
        if self.launcher.pos() != QPoint(0, 0):
            return
        screen = QGuiApplication.primaryScreen()
        if screen is not None:
            avail = screen.availableGeometry()
            self.launcher.move(avail.right() - self.launcher.width() - 28, avail.top() + 56)

    def _is_vk_down(self, vk: int) -> bool:
        if sys.platform != "win32":
            return False
        try:
            return bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)
        except Exception:
            return False

    def _poll_hotkeys(self) -> None:
        if not self._enabled or not self._capcut_active:
            for k in self._prev_combo_active:
                self._prev_combo_active[k] = False
            return

        alt_down = self._is_vk_down(self._VK_MENU)
        ctrl_down = self._is_vk_down(self._VK_CONTROL)
        shift_down = self._is_vk_down(self._VK_SHIFT)
        r_down = self._is_vk_down(self._VK_RBUTTON)
        m_down = self._is_vk_down(self._VK_MBUTTON)
        sp_down = self._is_vk_down(self._VK_SPACE)

        combos = {
            "alt_rclick": alt_down and r_down,
            "ctrl_shift_space": ctrl_down and shift_down and sp_down,
            "mclick": m_down,
            "plain_rclick": self._hijack_plain_right_click and r_down and not alt_down and not ctrl_down,
        }

        triggered = False
        for name, state in combos.items():
            if state and not self._prev_combo_active[name]:
                triggered = True
            self._prev_combo_active[name] = state

        if triggered:
            self.open_palette_at(QCursor.pos())


__all__ = [
    "QUICK_ACTIONS",
    "parse_prompt_to_recipe",
    "CapCutQuickPalette",
    "CapCutFloatingLauncher",
    "CapCutQuickBridge",
    "is_capcut_foreground",
]
