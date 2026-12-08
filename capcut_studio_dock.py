"""Floating always-on-top CapCut Studio Dock GUI.

Docks to the CapCut Desktop window corner (or drags freely) and provides
pop-up extension panels for Auto-Editor, Reframe, Naifu Zoom, Vibha's
Claude Video Effects, Wyzowl SFX Kit, and TS Caps / Editable SRT Captions.
"""

from __future__ import annotations

import cv2
import ctypes
import ctypes.wintypes
import json
import math
import os
import re
import subprocess
import sys
import traceback
import webbrowser
import winsound
from pathlib import Path
from typing import Any, Callable

from PySide6.QtCore import QEvent, QObject, QPoint, QRectF, QRegularExpression, Qt, QThread, QTimer, Signal
from PySide6.QtGui import (
    QAction,
    QBrush,
    QColor,
    QCursor,
    QFont,
    QFontDatabase,
    QFontMetrics,
    QIcon,
    QImage,
    QKeySequence,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRegularExpressionValidator,
    QShortcut,
)
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QApplication,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QStackedWidget,
    QSystemTrayIcon,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

import asset_analyzer as asset_ana
import body_tracker as bt
import capcut_automator as auto_eng
import capcut_catalog as cat
import capcut_draft_ops as ops
import capcut_quick_bridge as qbridge
import preview_catalog as pcat
import reference_analyzer as ref_ana
import studio_preview as sprev
import visual_widgets as vw
from naifu_zoom_port import CURVE_PROFILES, ZoomMoment, detect_caption_zoom_moments


STYLESHEET = """
QWidget {
    color: #F4F4F5;
    font-family: "Segoe UI";
    font-size: 12px;
}
QFrame#DockBar {
    background-color: #141720;
    border: 1.5px solid #38BDF8;
    border-radius: 14px;
}
QFrame#DrawerPanel {
    background-color: #141518;
    border: 1px solid #2D313D;
    border-radius: 10px;
}
QFrame#Card {
    background-color: #1C1E24;
    border: 1px solid #282C37;
    border-radius: 8px;
}
QPushButton {
    background-color: #242730;
    border: 1px solid #323746;
    border-radius: 6px;
    padding: 6px 11px;
    color: #E4E4E7;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #2E323E;
    border-color: #444B5F;
}
QPushButton:pressed {
    background-color: #1B1E25;
}
QPushButton:disabled {
    color: #6B7280;
    background-color: #1A1C22;
}
QPushButton#ToolTab {
    border-radius: 11px;
    padding: 4px 8px;
    font-size: 11px;
    border: 1px solid transparent;
    background-color: transparent;
    color: #CBD5E1;
}
QPushButton#ToolTab:hover {
    background-color: #232630;
    color: #F4F4F5;
}
QPushButton#ToolTab:checked {
    background-color: #1E3342;
    border: 1px solid #38BDF8;
    color: #38BDF8;
    font-weight: 600;
}
QPushButton#PrimaryBtn {
    background-color: #0284C7;
    border: 1px solid #38BDF8;
    color: #F8FAFC;
    font-weight: 600;
}
QPushButton#PrimaryBtn:hover {
    background-color: #0369A1;
}
QPushButton#WarnBtn {
    background-color: #3B2A12;
    border: 1px solid #F59E0B;
    color: #FDE68A;
}
QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox, QPlainTextEdit {
    background-color: #181A20;
    border: 1px solid #303543;
    border-radius: 6px;
    padding: 5px 8px;
    color: #F4F4F5;
}
QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus, QSpinBox:focus, QPlainTextEdit:focus,
QPushButton:focus, QCheckBox:focus, QRadioButton:focus, QTableWidget:focus, QListWidget:focus, QTabBar::tab:focus {
    border: 1px solid #38BDF8;
    outline: none;
}
QScrollArea {
    border: none;
    background-color: transparent;
}
QScrollBar:vertical {
    background: #14161D;
    width: 11px;
    margin: 2px;
    border-radius: 5px;
}
QScrollBar::handle:vertical {
    background: #3B4254;
    min-height: 28px;
    border-radius: 5px;
}
QScrollBar::handle:vertical:hover {
    background: #38BDF8;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar:horizontal {
    background: #14161D;
    height: 11px;
    margin: 2px;
    border-radius: 5px;
}
QScrollBar::handle:horizontal {
    background: #3B4254;
    min-width: 28px;
    border-radius: 5px;
}
QScrollBar::handle:horizontal:hover {
    background: #38BDF8;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}
QTabWidget::pane {
    border: 1px solid #282C37;
    border-radius: 6px;
    background-color: #16181E;
    padding: 6px;
}
QTabBar::tab {
    background-color: #1E2028;
    color: #9CA3AF;
    border: 1px solid #2A2E39;
    border-bottom: none;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    padding: 5px 10px;
    margin-right: 3px;
}
QTabBar::tab:selected {
    background-color: #252934;
    color: #38BDF8;
    font-weight: 600;
}
QTableWidget, QListWidget {
    background-color: #181A20;
    border: 1px solid #2B303C;
    border-radius: 6px;
    gridline-color: #262A35;
}
QHeaderView::section {
    background-color: #1F222A;
    color: #A1A6B3;
    border: none;
    border-bottom: 1px solid #2D313D;
    padding: 4px 6px;
    font-weight: 600;
}
QLabel#SectionTitle {
    font-size: 14px;
    font-weight: 600;
    color: #F4F4F5;
}
QLabel#Muted {
    color: #9CA3AF;
    font-size: 11px;
}
"""


DIRECTOR_MODES: dict[str, str] = {
    "Smart Director (Auto-Mix)": "smart",
    "Whip Overshoot": "whip",
    "Slow Creep Push": "creep",
    "Stair Escalation": "stair",
    "Classic Punch": "punch",
}


class CaptionPreviewWidget(QWidget):
    """Live WYSIWYG + motion preview canvas for TS Caps presets and inline word highlights."""

    _LOADED_FAMILIES: dict[str, str] = {}

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(88)
        self.setMaximumHeight(96)
        self._preset_name: str = ""
        self._sample_text: str = "Your 3X VIRAL Edit!"
        self._base_hex: str = "#FFFFFF"
        self._hl_hex: str = "#FFD60A"
        self._override_color: str | None = None
        self._override_border: str | None = None
        self._override_bg: str | None = None
        self._glow_color: str | None = None
        self._override_font: str | None = None
        self._hl_font: str | None = None
        self._override_kf_anim: str | None = None
        self._word_fonts: dict[str, str] = {}
        self._hl_enabled: bool = True
        self._inline_hl: bool = True
        self._hl_keywords: list[str] = ["viral", "secret"]
        self._hl_numbers: bool = True
        self._hl_caps: bool = True
        self._hl_scale: float = 1.18
        self._y_pos: float = -0.52
        self._anim_progress: float = 1.0
        self._timer = QTimer(self)
        self._timer.setInterval(24)
        self._timer.timeout.connect(self._tick_anim)

    @classmethod
    def _font_family_for_file(cls, font_file: str) -> str:
        key = str(font_file or "").strip()
        if key in cls._LOADED_FAMILIES:
            return cls._LOADED_FAMILIES[key]
        resolved = ops._resolve_capcut_font_path(key)
        fpath = Path(resolved) if resolved else Path("")
        fam = "Segoe UI"
        if resolved and fpath.is_file():
            fid = QFontDatabase.addApplicationFont(str(fpath))
            if fid >= 0:
                fams = QFontDatabase.applicationFontFamilies(fid)
                if fams:
                    fam = fams[0]
        cls._LOADED_FAMILIES[key] = fam
        return fam

    def set_preview_state(
        self,
        *,
        preset_name: str,
        sample_text: str,
        override_color: str | None = None,
        override_border: str | None = None,
        override_bg: str | None = None,
        glow_color: str | None = None,
        override_size: float | None = None,
        override_y: float | None = None,
        override_font: str | None = None,
        override_kf_anim: str | None = None,
        hl_font: str | None = None,
        word_fonts: dict[str, str] | None = None,
        hl_enabled: bool = True,
        inline_hl: bool = True,
        hl_keywords: list[str] | None = None,
        hl_numbers: bool = True,
        hl_caps: bool = True,
        hl_color: str | None = "#FFD60A",
        hl_scale: float = 1.18,
        animate: bool = False,
    ) -> None:
        self._preset_name = preset_name
        self._sample_text = (sample_text or "Your 3X VIRAL Edit!").strip()[:48]
        self._override_color = override_color
        self._override_border = override_border
        self._override_bg = override_bg
        self._glow_color = glow_color
        self._override_size = override_size
        self._override_y = override_y
        self._override_font = override_font
        self._override_kf_anim = override_kf_anim
        self._hl_font = hl_font
        self._word_fonts = {str(k).strip().lower(): v for k, v in (word_fonts or {}).items() if v}
        self._hl_enabled = hl_enabled
        self._inline_hl = inline_hl
        self._hl_keywords = [k.strip().lower() for k in (hl_keywords or []) if k.strip()]
        self._hl_numbers = hl_numbers
        self._hl_caps = hl_caps
        self._hl_hex = hl_color or "#FFD60A"
        self._hl_scale = hl_scale
        if animate:
            self.trigger_motion()
        else:
            self.update()

    def trigger_motion(self) -> None:
        self._anim_progress = 0.0
        self._timer.start()
        self.update()

    def _tick_anim(self) -> None:
        self._anim_progress = min(1.0, self._anim_progress + 0.085)
        if self._anim_progress >= 1.0:
            self._timer.stop()
        self.update()

    def _word_is_highlighted(self, tok: str) -> bool:
        if not self._hl_enabled:
            return False
        clean = "".join(ch for ch in tok if ch.isalnum())
        if not clean:
            return False
        low = clean.lower()
        if self._hl_keywords and (low in self._hl_keywords or any(k in low for k in self._hl_keywords)):
            return True
        if self._hl_numbers and any(ch.isdigit() for ch in clean):
            return True
        alpha = "".join(ch for ch in tok if ch.isalpha())
        return bool(self._hl_caps and len(alpha) >= 2 and alpha.isupper())

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)

        rect = QRectF(1.0, 1.0, max(10, self.width() - 2), max(10, self.height() - 2))
        p.setBrush(QColor("#101218"))
        p.setPen(QPen(QColor("#2B303C"), 1.0))
        p.drawRoundedRect(rect, 8.0, 8.0)

        preset = ops.CAPTION_PRESETS.get(self._preset_name) or next(iter(ops.CAPTION_PRESETS.values()))
        c_rgb = preset["color"]
        base_col = QColor(self._override_color) if getattr(self, "_override_color", None) else QColor.fromRgbF(c_rgb[0], c_rgb[1], c_rgb[2])
        if not base_col.isValid():
            base_col = QColor("#FFFFFF")
        hl_col = QColor(self._hl_hex) if QColor(self._hl_hex).isValid() else QColor("#FFD60A")

        kf_anim = str(self._override_kf_anim or preset.get("kf_anim", "pop-in"))
        sz_val = float(getattr(self, "_override_size", None) or preset.get("size", 8.5))
        y_val = float(getattr(self, "_override_y", None) or preset.get("y", -0.52))
        px_size = max(14, min(28, int(round(sz_val * 2.15))))
        base_font_ref = str(self._override_font or preset.get("font_file", "CapCutSansText-Bold.otf"))
        fam = self._font_family_for_file(base_font_ref)
        hl_fam = self._font_family_for_file(self._hl_font) if self._hl_font else fam

        t = self._anim_progress
        scale_m = 1.0
        dy_px = 0.0
        dx_px = 0.0
        alpha = 1.0
        if t < 1.0:
            if kf_anim == "pop-in":
                scale_m = (0.72 + (1.10 - 0.72) * (t * 2.0)) if t < 0.5 else (1.10 + (1.0 - 1.10) * ((t - 0.5) * 2.0))
            elif kf_anim == "snap-in":
                scale_m = 1.28 - 0.28 * t
            elif kf_anim == "slam-in":
                scale_m = 1.36 - 0.36 * t
                dy_px = (1.0 - t) * -10.0
            elif kf_anim == "rise-in":
                dy_px = (1.0 - t) * 14.0
                alpha = min(1.0, t * 1.4)
            elif kf_anim == "slide-in":
                dx_px = (1.0 - t) * -26.0
                alpha = min(1.0, t * 1.4)
            elif kf_anim == "fade-in":
                alpha = t
            elif kf_anim == "scale-in":
                scale_m = 0.78 + 0.22 * t

        # Subtle badge showing preset animation & Y-position
        p.setPen(QColor("#7D8596"))
        badge_font = QFont("Segoe UI", 8)
        p.setFont(badge_font)
        p.drawText(
            QRectF(10, 5, rect.width() - 20, 16),
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop,
            f"{kf_anim} · size {sz_val:.1f} · y {y_val:+.2f}",
        )

        tokens = self._sample_text.split()
        if not tokens:
            return
        cue_is_hl = any(self._word_is_highlighted(tok) for tok in tokens)
        whole_hl = cue_is_hl and (not self._inline_hl or len(tokens) < 2)

        runs: list[tuple[str, QFont, QColor]] = []
        for idx, tok in enumerate(tokens):
            is_tok_hl = whole_hl or (self._inline_hl and self._word_is_highlighted(tok))
            clean_low = "".join(ch for ch in tok if ch.isalnum()).lower()
            w_font_ref = (
                self._word_fonts.get(f"#{idx + 1}")
                or self._word_fonts.get(clean_low)
                or self._word_fonts.get(tok.lower())
            )
            tok_fam = self._font_family_for_file(w_font_ref) if w_font_ref else (hl_fam if is_tok_hl else fam)
            f = QFont(tok_fam)
            tok_px = max(12, int(round(px_size * (self._hl_scale if is_tok_hl else 1.0) * scale_m)))
            f.setPixelSize(tok_px)
            f.setBold(True)
            txt_part = tok + (" " if idx < len(tokens) - 1 else "")
            runs.append((txt_part, f, hl_col if is_tok_hl else base_col))

        total_w = sum(QFontMetrics(f).horizontalAdvance(txt) for txt, f, _ in runs)
        max_h = max(QFontMetrics(f).height() for _, f, _ in runs)
        x_cur = (rect.width() - total_w) / 2.0 + dx_px
        baseline_y = rect.height() * 0.66 + dy_px

        p.setOpacity(alpha)
        eff_bg = preset.get("bg_color") if self._override_bg is None else (self._override_bg or None)
        if eff_bg:
            bg_col = QColor(eff_bg) if isinstance(eff_bg, str) else QColor.fromRgbF(eff_bg[0], eff_bg[1], eff_bg[2])
            bg_col.setAlphaF(0.78)
            pad_x, pad_y = 14.0, 6.0
            pill = QRectF(
                x_cur - pad_x,
                baseline_y - max_h * 0.78 - pad_y,
                total_w + pad_x * 2.0,
                max_h + pad_y * 2.0,
            )
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(bg_col))
            p.drawRoundedRect(pill, 10.0, 10.0)

        border_col = None
        if self._override_border is not None:
            if self._override_border and QColor(self._override_border).isValid():
                border_col = QColor(self._override_border)
                stroke_w = 4.0
        elif preset.get("border_color"):
            bc = preset["border_color"]
            border_col = QColor.fromRgbF(bc[0], bc[1], bc[2])
            stroke_w = max(2.2, min(6.0, float(preset.get("border_width", 50.0)) / 13.0))

        glow_qcol = None
        if getattr(self, "_glow_color", None) and QColor(self._glow_color).isValid():
            glow_qcol = QColor(self._glow_color)

        for txt, f, col in runs:
            fm = QFontMetrics(f)
            path = QPainterPath()
            path.addText(x_cur, baseline_y, f, txt)
            # Outer neon glow halo (renders before stroke & shadow)
            if glow_qcol is not None:
                for gw, ga in ((12.0, 55), (7.0, 95), (3.5, 130)):
                    gc = QColor(glow_qcol)
                    gc.setAlpha(ga)
                    p.strokePath(path, QPen(gc, gw, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            # Shadow
            sh_path = QPainterPath()
            sh_path.addText(x_cur + 2.0, baseline_y + 2.5, f, txt)
            p.fillPath(sh_path, QColor(0, 0, 0, 145))
            if border_col is not None:
                pen = QPen(border_col, stroke_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
                p.strokePath(path, pen)
            p.fillPath(path, col)
            x_cur += fm.horizontalAdvance(txt)
        p.end()


class WheelScrollGuard(QObject):
    """Routes two-finger trackpad & mouse-wheel scroll smoothly to QScrollArea across all nested widgets."""

    def __init__(self, scroll_area: QScrollArea, root: QWidget) -> None:
        super().__init__(root)
        self._scroll_area = scroll_area
        self._root = root
        self._acc_x: float = 0.0
        self._acc_y: float = 0.0

    def install_on_children(self) -> None:
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)

    def uninstall(self) -> None:
        app = QApplication.instance()
        if app is not None:
            try:
                app.removeEventFilter(self)
            except Exception:
                pass

    def _wheel_delta_pixels(self, event) -> tuple[float, float]:
        px = event.pixelDelta() if hasattr(event, "pixelDelta") else QPoint(0, 0)
        ang = event.angleDelta() if hasattr(event, "angleDelta") else QPoint(0, 0)
        dx = float(px.x()) * 1.4 if px.x() != 0 else float(ang.x()) * 0.45
        dy = float(px.y()) * 1.4 if px.y() != 0 else float(ang.y()) * 0.45
        if (event.modifiers() & Qt.KeyboardModifier.ShiftModifier) and dx == 0.0:
            dx, dy = dy, 0.0
        return dx, dy

    def _forward_to_scroll_area(self, event) -> bool:
        dx, dy = self._wheel_delta_pixels(event)
        if dx == 0.0 and dy == 0.0:
            return False
        self._acc_x += dx
        self._acc_y += dy
        step_x = int(self._acc_x)
        step_y = int(self._acc_y)
        self._acc_x -= step_x
        self._acc_y -= step_y

        hbar = self._scroll_area.horizontalScrollBar()
        vbar = self._scroll_area.verticalScrollBar()
        moved = False
        if step_y != 0 and vbar.maximum() > 0:
            vbar.setValue(vbar.value() - step_y)
            moved = True
        if step_x != 0 and hbar.maximum() > 0:
            hbar.setValue(hbar.value() - step_x)
            moved = True
        if moved or abs(dx) > 0 or abs(dy) > 0:
            event.accept()
            return True
        return False

    def _nested_scroll_container(self, w: QWidget) -> QWidget | None:
        cur: QWidget | None = w
        while cur is not None and cur is not self._scroll_area and cur is not self._root:
            if isinstance(cur, (QTableWidget, QListWidget, QPlainTextEdit, QTextEdit)):
                return cur
            if isinstance(cur, QScrollArea) and cur is not self._scroll_area:
                return cur
            cur = cur.parentWidget()
        return None

    def eventFilter(self, watched, event) -> bool:
        try:
            if event.type() != QEvent.Type.Wheel or not isinstance(watched, QWidget):
                return False
            if not (watched is self._root or self._root.isAncestorOf(watched)):
                return False
            if isinstance(watched, (QComboBox, QAbstractSpinBox, QSlider)) and not watched.hasFocus():
                return self._forward_to_scroll_area(event)
            nested = self._nested_scroll_container(watched)
            if nested is not None:
                vb = nested.verticalScrollBar() if hasattr(nested, "verticalScrollBar") else None
                _, dy = self._wheel_delta_pixels(event)
                if vb is not None and vb.maximum() > 0:
                    at_top = dy > 0 and vb.value() <= vb.minimum()
                    at_bot = dy < 0 and vb.value() >= vb.maximum()
                    if not at_top and not at_bot:
                        if abs(event.angleDelta().y()) < 60:
                            step = int(round(dy)) or (1 if dy > 0 else -1)
                            vb.setValue(vb.value() - step)
                            event.accept()
                            return True
                        return False
                return self._forward_to_scroll_area(event)
            return self._forward_to_scroll_area(event)
        except RuntimeError:
            return False


_COFFEE_TOOL_DOCS: dict[str, str] = {
    "Auto-Editor": "Removes silent pauses cleanly across clips, adds 35ms edge micro-fades to prevent audio pops, and adds optional transitions between cuts.",
    "Reframe": "Tracks speaker face/motion dynamically to convert 16:9 horizontal clips into 9:16 Reels or 4:5 posts with smooth Bezier framing.",
    "Naifu Zoom": "Detects loud speech peaks, emphasis beats, or manual windows and writes curved CapCut zoom & pan keyframes (hold-on-pause + camera pull).",
    "Claude FX": "56 real-image animated motion graphics (Orbit, Spotlight, Headline, B-Roll Split) & official CapCut FX, rendered fast as editable CapCut layers.",
    "SFX Kit": "Mounts your Custom Trendy SFX folder alongside curated whooshes/impacts, shows true audio waveforms, and auto-syncs SFX to cuts/captions.",
    "TS Caps": "Caption designer with real hover galleries, boxed cue editor, glow/stroke controls, word-by-word pop, behind-subject cutout & CapCut template cloning.",
    "Ref Style": "Paste any Instagram Reel/Short URL or MP4 to extract a Master Reel Preset (multi-style captions, motion beats & swappable topic asset slots).",
    "Smart Assets": "Analyzes images/videos and auto-places B-roll, behind-subject PNGs & visual masks via natural-language prompts or automation recipes.",
}


class DelayedRichTooltipFilter(QObject):
    """Show detailed contextual Coffee guidance card after ~1.8s hover over any button or control."""

    def __init__(self, root: QWidget, delay_ms: int = 1850) -> None:
        super().__init__(root)
        self._root = root
        self._delay_ms = delay_ms
        self._pending_widget: QWidget | None = None
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._show_card)

        self._popup = QFrame(root, Qt.WindowType.ToolTip | Qt.WindowType.FramelessWindowHint)
        self._popup.setStyleSheet(
            "QFrame { background-color: #161922; border: 1.5px solid #38BDF8; border-radius: 8px; padding: 8px 10px; }"
        )
        p_lay = QVBoxLayout(self._popup)
        p_lay.setContentsMargins(8, 6, 8, 6)
        p_lay.setSpacing(3)
        self._title_lbl = QLabel()
        self._title_lbl.setStyleSheet("color: #38BDF8; font-weight: 600; font-size: 12px; border: none;")
        self._body_lbl = QLabel()
        self._body_lbl.setWordWrap(True)
        self._body_lbl.setMaximumWidth(310)
        self._body_lbl.setStyleSheet("color: #E2E8F0; font-size: 11px; border: none;")
        p_lay.addWidget(self._title_lbl)
        p_lay.addWidget(self._body_lbl)
        self._popup.hide()

    def _describe_widget(self, w: QWidget) -> tuple[str, str] | None:
        txt = ""
        if hasattr(w, "text") and callable(w.text):
            txt = str(w.text() or "").strip()
        if txt in _COFFEE_TOOL_DOCS:
            return txt, _COFFEE_TOOL_DOCS[txt]
        tip = str(w.toolTip() or "").strip()
        if not tip:
            return None
        title = txt[:42] if txt else w.__class__.__name__.lstrip("Q")
        return title, tip

    def _show_card(self) -> None:
        w = self._pending_widget
        if w is None or not w.isVisible():
            return
        desc = self._describe_widget(w)
        if not desc:
            return
        self._title_lbl.setText(desc[0])
        self._body_lbl.setText(desc[1])
        self._popup.adjustSize()
        pos = QCursor.pos() + QPoint(14, 18)
        scr = QApplication.primaryScreen()
        if scr:
            ag = scr.availableGeometry()
            pos.setX(min(pos.x(), ag.right() - self._popup.width() - 8))
            pos.setY(min(pos.y(), ag.bottom() - self._popup.height() - 8))
        self._popup.move(pos)
        self._popup.show()
        self._popup.raise_()

    def hide_card(self) -> None:
        self._timer.stop()
        self._pending_widget = None
        try:
            self._popup.hide()
        except RuntimeError:
            pass

    def install(self) -> None:
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)

    def uninstall(self) -> None:
        app = QApplication.instance()
        if app is not None:
            try:
                app.removeEventFilter(self)
            except Exception:
                pass
        self.hide_card()

    def eventFilter(self, watched, event) -> bool:
        try:
            et = event.type()
            if et not in (QEvent.Type.Enter, QEvent.Type.Leave, QEvent.Type.MouseButtonPress, QEvent.Type.Hide):
                return False
            if not isinstance(watched, QWidget):
                return False
            if not (watched is self._root or self._root.isAncestorOf(watched)):
                return False
            if et == QEvent.Type.Enter:
                if isinstance(watched, (QPushButton, QCheckBox, QRadioButton, QComboBox, vw.VisualPreviewCard)):
                    if self._describe_widget(watched):
                        self._pending_widget = watched
                        self._timer.start(self._delay_ms)
            else:
                if watched is self._pending_widget or et == QEvent.Type.MouseButtonPress:
                    self.hide_card()
        except RuntimeError:
            self._pending_widget = None
        return False


class BezierCurveGraphWidget(QWidget):
    """Interactive graph showing acceleration -> peak -> deceleration speed curve for Zoom & Reframe."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(74)
        self.setMaximumHeight(88)
        self._curve_name = "Ease In-Out"
        self._zoom_pct = 115.0
        self._custom_handles: tuple[float, float] | None = None

    def set_curve_state(
        self,
        curve_name: str,
        zoom_pct: float = 115.0,
        custom_handles: tuple[float, float] | None = None,
    ) -> None:
        self._curve_name = curve_name or "Ease In-Out"
        self._zoom_pct = float(zoom_pct)
        self._custom_handles = custom_handles
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(1.0, 1.0, max(10, self.width() - 2), max(10, self.height() - 2))
        p.setBrush(QColor("#11141B"))
        p.setPen(QPen(QColor("#2A303E"), 1.0))
        p.drawRoundedRect(r, 7.0, 7.0)

        gx0, gy0 = 14.0, r.height() - 16.0
        gw = max(20.0, r.width() - 28.0)
        gh = max(20.0, r.height() - 30.0)

        p.setPen(QPen(QColor("#222836"), 1.0, Qt.PenStyle.DotLine))
        for k in (0.25, 0.5, 0.75):
            p.drawLine(QPoint(int(gx0 + gw * k), int(gy0 - gh)), QPoint(int(gx0 + gw * k), int(gy0)))
            p.drawLine(QPoint(int(gx0), int(gy0 - gh * k)), QPoint(int(gx0 + gw), int(gy0 - gh * k)))
        p.drawLine(QPoint(int(gx0), int(gy0)), QPoint(int(gx0 + gw), int(gy0 - gh)))

        pts: list[QPoint] = []
        vals: list[float] = []
        steps = 48
        for i in range(steps + 1):
            u = i / float(steps)
            v = sprev.eval_curve_profile(u, self._curve_name, self._custom_handles)
            vals.append(v)
            pts.append(QPoint(int(round(gx0 + u * gw)), int(round(gy0 - v * gh))))

        for i in range(steps):
            dv = abs(vals[i + 1] - vals[i]) * steps
            bar_a = max(45, min(230, int(dv * 95)))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(56, 189, 248, bar_a))
            bx = gx0 + (i / float(steps)) * gw
            p.drawRect(QRectF(bx, gy0 + 4.0, max(2.0, gw / steps - 1.0), 6.0))

        path = QPainterPath()
        path.moveTo(pts[0].x(), pts[0].y())
        for pt in pts[1:]:
            path.lineTo(pt.x(), pt.y())
        p.setPen(QPen(QColor("#38BDF8"), 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)

        h_txt = f" [{int(round(self._custom_handles[0]*100))}/{int(round(self._custom_handles[1]*100))}]" if self._custom_handles else ""
        p.setPen(QColor("#94A3B8"))
        p.setFont(QFont("Segoe UI", 8))
        p.drawText(QRectF(10, 4, r.width() - 20, 14), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop, f"{self._curve_name}{h_txt} · {self._zoom_pct:.0f}% (Accel/Decel)")
        p.drawText(QRectF(12, 4, 140, 14), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, "Speed Curve Graph")
        p.end()


class WaveformCutStripWidget(QWidget):
    """Interactive speech-kept (emerald) vs silence-cut (crimson) bar strip; click any bar to keep/cut."""

    barToggled = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(52)
        self.setMaximumHeight(62)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Click any red silence bar to keep that pause, or green bar to revert")
        self._bars: list[tuple[float, float, bool]] = []
        self._kept_override: set[int] = set()

    def set_bars(self, bars: list[tuple[float, float, bool]]) -> None:
        self._bars = list(bars)
        self.update()

    def kept_overrides(self) -> set[int]:
        return set(self._kept_override)

    def reset_overrides(self) -> None:
        self._kept_override.clear()
        self.update()

    def mousePressEvent(self, event) -> None:
        if not self._bars or event.button() != Qt.MouseButton.LeftButton:
            return
        w_avail = max(20.0, float(self.width()) - 18.0)
        bw = w_avail / max(1, len(self._bars))
        idx = int((float(event.position().x()) - 8.0) / bw)
        if 0 <= idx < len(self._bars):
            if idx in self._kept_override:
                self._kept_override.remove(idx)
            else:
                self._kept_override.add(idx)
            t, lvl, _kept = self._bars[idx]
            self._bars[idx] = (t, lvl, idx in self._kept_override)
            self.update()
            self.barToggled.emit(idx)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(1.0, 1.0, max(10, self.width() - 2), max(10, self.height() - 2))
        p.setBrush(QColor("#11141B"))
        p.setPen(QPen(QColor("#2A303E"), 1.0))
        p.drawRoundedRect(r, 7.0, 7.0)

        if not self._bars:
            p.setPen(QColor("#6B7280"))
            p.setFont(QFont("Segoe UI", 8))
            p.drawText(r, Qt.AlignmentFlag.AlignCenter, "Click 'Preview Cuts (5s/10s/15s)' to inspect speech kept vs silence removed")
            p.end()
            return

        w_avail = max(20.0, r.width() - 16.0)
        bw = w_avail / max(1, len(self._bars))
        cy = r.height() * 0.56
        max_h = r.height() * 0.36
        for i, (_t, lvl, kept) in enumerate(self._bars):
            bh = max(4.0, lvl * max_h)
            col = QColor("#22C55E") if kept else QColor("#EF4444")
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(col)
            p.drawRoundedRect(QRectF(8.0 + i * bw, cy - bh, max(2.0, bw - 1.2), bh * 2.0), 1.5, 1.5)

        p.setPen(QColor("#CBD5E1"))
        p.setFont(QFont("Segoe UI", 8))
        n_keep = sum(1 for b in self._bars if b[2])
        p.drawText(QRectF(8, 3, r.width() - 16, 14), Qt.AlignmentFlag.AlignRight, f"Keep {n_keep}/{len(self._bars)} slices (Green=Keep, Red=Cut)")
        p.end()


class ImageFolderStripWidget(QFrame):
    """Live thumbnail strip previewing attached images for orbit/carousel/broll-split Claude FX."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 4)
        lay.setSpacing(6)
        self._info = QLabel("Attached Images: none (select Images folder for orbit/carousel preview)")
        self._info.setObjectName("Muted")
        lay.addWidget(self._info, 1)
        self._thumbs: list[QLabel] = []
        for _ in range(6):
            lbl = QLabel()
            lbl.setFixedSize(44, 44)
            lbl.setStyleSheet("background-color: #111318; border: 1px solid #2D313D; border-radius: 4px;")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.hide()
            lay.addWidget(lbl)
            self._thumbs.append(lbl)

    def set_folder(self, folder: str) -> None:
        files = sprev.list_image_folder_files(folder, limit=6)
        for lbl in self._thumbs:
            lbl.clear()
            lbl.hide()
        if not files:
            self._info.setText("Attached Images: none (pick Images folder to preview orbit/carousel graphics)")
            self._info.show()
            return
        self._info.setText(f"Attached ({len(files)}+):")
        for lbl, fpath in zip(self._thumbs, files):
            pm = QPixmap(str(fpath))
            if not pm.isNull():
                lbl.setPixmap(pm.scaled(42, 42, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
                lbl.setToolTip(fpath.name)
                lbl.show()


class LiveVideoPlayerWidget(QFrame):
    """Unified 5s / 10s / 15s live video + audio preview monitor right inside the CapCut Studio Drawer."""

    preview_draft_requested = Signal()
    pointPicked = Signal(float, float)
    zoomBoxPicked = Signal(float, float, float)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self._frames: list[QPixmap] = []
        self._fps: float = 20.0
        self._wav_path: Path | None = None
        self._playing = False
        self._frame_idx = 0
        self._collapsed = True

        self._play_timer = QTimer(self)
        self._play_timer.timeout.connect(self._on_tick)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 6, 8, 6)
        lay.setSpacing(5)

        hdr = QHBoxLayout()
        self.title_lbl = QLabel("Studio Monitor: Ready")
        self.title_lbl.setStyleSheet("color: #38BDF8; font-weight: 600;")
        hdr.addWidget(self.title_lbl, 1)

        hdr.addWidget(QLabel("Clip:"))
        self.dur_combo = QComboBox()
        self.dur_combo.addItems(["5s", "10s", "15s"])
        self.dur_combo.setCurrentIndex(0)
        hdr.addWidget(self.dur_combo)

        hdr.addWidget(QLabel("From(s):"))
        self.start_spin = QDoubleSpinBox()
        self.start_spin.setRange(0.0, 3600.0)
        self.start_spin.setSingleStep(1.0)
        self.start_spin.setValue(0.0)
        self.start_spin.setMaximumWidth(66)
        hdr.addWidget(self.start_spin)

        self.prev_draft_btn = QPushButton("▶ Preview Saved Draft")
        self.prev_draft_btn.setToolTip("Preview a 5s/10s/15s slice of what is currently saved inside CapCut right here")
        self.prev_draft_btn.clicked.connect(self.preview_draft_requested.emit)
        hdr.addWidget(self.prev_draft_btn)

        self.toggle_btn = QPushButton("Expand")
        self.toggle_btn.clicked.connect(lambda: self.set_collapsed(not self._collapsed))
        hdr.addWidget(self.toggle_btn)
        lay.addLayout(hdr)

        self.body = QWidget()
        b_lay = QVBoxLayout(self.body)
        b_lay.setContentsMargins(0, 0, 0, 0)
        b_lay.setSpacing(4)

        self.video_lbl = vw.InteractiveFrameCanvas("Click any '▶ Preview (5s/10s/15s)' button or '▶ Preview Saved Draft' to inspect live video here.")
        self.video_lbl.setMinimumHeight(165)
        self.video_lbl.setMaximumHeight(230)
        self.video_lbl.pointPicked.connect(self.pointPicked.emit)
        self.video_lbl.zoomBoxPicked.connect(self.zoomBoxPicked.emit)
        b_lay.addWidget(self.video_lbl)

        ctrl = QHBoxLayout()
        self.play_btn = QPushButton("▶ Play")
        self.play_btn.clicked.connect(self.toggle_play)
        ctrl.addWidget(self.play_btn)

        self.seek_slider = QSlider(Qt.Orientation.Horizontal)
        self.seek_slider.setRange(0, 0)
        self.seek_slider.sliderMoved.connect(self._on_scrub)
        ctrl.addWidget(self.seek_slider, 1)

        self.time_lbl = QLabel("0.0s / 0.0s")
        self.time_lbl.setObjectName("Muted")
        ctrl.addWidget(self.time_lbl)

        self.canvas_mode_combo = QComboBox()
        self.canvas_mode_combo.addItems(["View", "📍 Pick Point", "⬜ Drag Zoom"])
        self.canvas_mode_combo.setToolTip("Click frame in Pick Point mode to set Custom Origin (X,Y), or drag a box in Drag Zoom mode to zoom anywhere")
        self.canvas_mode_combo.currentTextChanged.connect(self._on_canvas_mode_changed)
        ctrl.addWidget(self.canvas_mode_combo)

        self.safe_zone_chk = QCheckBox("Safe Zone")
        self.safe_zone_chk.toggled.connect(self.video_lbl.set_safe_zones)
        ctrl.addWidget(self.safe_zone_chk)

        self.split_cmp_chk = QCheckBox("Split B/A")
        self.split_cmp_chk.setToolTip("Toggle Before/After split-screen wipe divider")
        self.split_cmp_chk.toggled.connect(lambda c: self.video_lbl.set_split_compare(c))
        ctrl.addWidget(self.split_cmp_chk)

        self.loop_chk = QCheckBox("Loop")
        self.loop_chk.setChecked(True)
        ctrl.addWidget(self.loop_chk)

        self.mute_chk = QCheckBox("Mute")
        self.mute_chk.setChecked(False)
        ctrl.addWidget(self.mute_chk)
        b_lay.addLayout(ctrl)

        lay.addWidget(self.body)
        self.body.hide()

    def _on_canvas_mode_changed(self, txt: str) -> None:
        if "Pick Point" in txt:
            self.video_lbl.set_interaction_mode("pick_point")
        elif "Drag Zoom" in txt:
            self.video_lbl.set_interaction_mode("drag_zoom_box")
        else:
            self.video_lbl.set_interaction_mode("view")

    def duration_seconds(self) -> float:
        try:
            return float(self.dur_combo.currentText().rstrip("s"))
        except Exception:
            return 5.0

    def start_seconds(self) -> float:
        return float(self.start_spin.value())

    def set_collapsed(self, collapsed: bool) -> None:
        self._collapsed = collapsed
        self.body.setVisible(not collapsed)
        self.toggle_btn.setText("Expand" if collapsed else "Collapse")
        if collapsed:
            self.stop()

    def load_video(self, mp4_path: Path, wav_path: Path | None, title: str, *, auto_play: bool = True) -> None:
        self.stop()
        frames: list[QPixmap] = []
        fps = 20.0
        cap = cv2.VideoCapture(str(mp4_path))
        if cap.isOpened():
            fps = float(cap.get(cv2.CAP_PROP_FPS) or 20.0)
            try:
                while len(frames) < 420:
                    ok, frm = cap.read()
                    if not ok or frm is None:
                        break
                    rgb = cv2.cvtColor(frm, cv2.COLOR_BGR2RGB)
                    h, w, ch = rgb.shape
                    qimg = QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888).copy()
                    frames.append(QPixmap.fromImage(qimg))
            finally:
                cap.release()
        self._frames = frames
        self._fps = max(8.0, min(30.0, fps))
        self._wav_path = wav_path if (wav_path and wav_path.exists()) else None
        self._frame_idx = 0
        self.seek_slider.setRange(0, max(0, len(frames) - 1))
        self.seek_slider.setValue(0)
        self.title_lbl.setText(f"Monitor: {title}")
        self.set_collapsed(False)
        self._render_frame()
        if auto_play and self._frames:
            self.play()

    def play(self) -> None:
        if not self._frames:
            return
        if self._frame_idx >= len(self._frames) - 1:
            self._frame_idx = 0
        self._playing = True
        self.play_btn.setText("⏸ Pause")
        self._play_timer.start(max(18, int(round(1000.0 / self._fps))))
        if self._wav_path and self._frame_idx == 0 and not self.mute_chk.isChecked():
            try:
                winsound.PlaySound(str(self._wav_path), winsound.SND_FILENAME | winsound.SND_ASYNC)
            except Exception:
                pass

    def stop(self) -> None:
        self._playing = False
        self._play_timer.stop()
        self.play_btn.setText("▶ Play")
        try:
            winsound.PlaySound(None, winsound.SND_PURGE)
        except Exception:
            pass

    def toggle_play(self) -> None:
        if self._playing:
            self.stop()
        else:
            self.play()

    def _on_scrub(self, val: int) -> None:
        if self._playing:
            self.stop()
        self._frame_idx = max(0, min(len(self._frames) - 1, int(val)))
        self._render_frame()

    def _on_tick(self) -> None:
        if not self._frames:
            self.stop()
            return
        if self._frame_idx + 1 >= len(self._frames):
            if self.loop_chk.isChecked():
                self._frame_idx = 0
                if self._wav_path and not self.mute_chk.isChecked():
                    try:
                        winsound.PlaySound(str(self._wav_path), winsound.SND_FILENAME | winsound.SND_ASYNC)
                    except Exception:
                        pass
            else:
                self.stop()
                return
        else:
            self._frame_idx += 1
        self._render_frame()

    def _render_frame(self) -> None:
        if not self._frames:
            self.time_lbl.setText("0.0s / 0.0s")
            return
        pm = self._frames[self._frame_idx]
        target_sz = self.video_lbl.size()
        if target_sz.width() > 20 and target_sz.height() > 20:
            self.video_lbl.setPixmap(pm.scaled(target_sz, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        else:
            self.video_lbl.setPixmap(pm)
        self.seek_slider.blockSignals(True)
        self.seek_slider.setValue(self._frame_idx)
        self.seek_slider.blockSignals(False)
        cur_s = self._frame_idx / self._fps
        tot_s = len(self._frames) / self._fps
        self.time_lbl.setText(f"{cur_s:.1f}s / {tot_s:.1f}s")

    def show_still_frame(self, image_path: Path, title: str) -> None:
        self.stop()
        pm = QPixmap(str(image_path))
        if pm.isNull():
            return
        self._frames = [pm]
        self._frame_idx = 0
        self.seek_slider.setRange(0, 0)
        self.title_lbl.setText(f"Scrub: {title}")
        self.set_collapsed(False)
        self._render_frame()


class TaskWorker(QThread):
    """Run blocking video/audio tasks off the GUI thread (with optional progress updates)."""

    finished_ok = Signal(object)
    failed = Signal(str)
    progress = Signal(str)

    def __init__(self, fn: Callable[..., Any], *, pass_progress: bool = False) -> None:
        super().__init__()
        self._fn = fn
        self._pass_progress = pass_progress

    def run(self) -> None:
        try:
            res = self._fn(self.progress.emit) if self._pass_progress else self._fn()
            self.finished_ok.emit(res)
        except Exception as exc:
            self.failed.emit(str(exc))


class PollWorker(QThread):
    """Non-blocking background probe for CapCut process, lock state, and window rect."""

    polled = Signal(bool, bool, object)

    def __init__(self, draft_dir: Path | None) -> None:
        super().__init__()
        self._draft_dir = draft_dir

    def run(self) -> None:
        try:
            running = ops.is_capcut_running()
            locked = bool(self._draft_dir and (self._draft_dir / ".locked").exists() and running)
            rect = ops.get_capcut_window_rect() if running else None
            self.polled.emit(running, locked, rect)
        except Exception:
            self.polled.emit(False, False, None)


class CapCutStudioDock(QWidget):
    """Coffee — Floating & Fullscreen CapCut AI companion studio."""

    TOOLS = [
        ("auto_editor", "Auto-Editor"),
        ("reframe", "Reframe"),
        ("naifu", "Naifu Zoom"),
        ("effects", "Claude FX"),
        ("sfx", "SFX Kit"),
        ("tscaps", "TS Caps"),
        ("refstyle", "Ref Style"),
        ("assets", "Assets & Auto"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Coffee — CapCut Studio")
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowMinMaxButtonsHint
            | Qt.WindowType.WindowCloseButtonHint
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setStyleSheet(STYLESHEET + "\nCapCutStudioDock { background-color: #111319; }")
        self._app_icon = self._make_tray_icon()
        self.setWindowIcon(self._app_icon)

        self._drag_pos: QPoint | None = None
        self._manual_moved = False
        self._snap_to_capcut = True
        self._is_fullscreen = False
        self._last_draft_mtime: float = 0.0
        self._scrub_timer = QTimer(self)
        self._scrub_timer.setSingleShot(True)
        self._scrub_timer.timeout.connect(self._flush_pending_scrub)
        self._pending_scrub_t: float | None = None
        self._active_worker: TaskWorker | None = None
        self._poll_worker: PollWorker | None = None
        self._capcut_running_cached = False
        self._last_draft_path: Path | None = None
        self._draft_action_buttons: list[QWidget] = []
        self._drafts: list[ops.DraftInfo] = []
        self._zoom_moments: list[ZoomMoment] = []
        self._fx_plan: list[dict[str, Any]] = []
        self._sfx_sounds: list[dict[str, Any]] = []
        self._srt_cues: list[ops.SRTCue] = []
        self._filler_hits: list[ops.FillerHit] = []
        self._template_clips: list[ops.TemplateTextClip] = []
        self._current_ref_sheet: dict[str, Any] | None = None
        self._asset_paths: list[Path] = []
        self._asset_placements: list[dict[str, Any]] = []
        self._brand_memory = pcat.BrandMemoryStore()
        self._sfx_bookmarks = pcat.SFXBookmarkStore()
        self._clone_packs = pcat.ClonePackStore()
        self._zoom_presets = pcat.ZoomCurvePresetStore()
        self._quick_palette: qbridge.CapCutQuickPalette | None = None
        self._quick_bridge: qbridge.CapCutQuickBridge | None = None
        self._catalog_baker_worker: TaskWorker | None = None
        self._tray: QSystemTrayIcon | None = None

        self._build_ui()
        self._init_tray()
        self._init_quick_bridge()
        self._refresh_drafts()
        self._load_static_libraries()
        self._anchor_window()

        self._poll_timer = QTimer(self)
        self._poll_timer.timeout.connect(self._on_poll_tick)
        self._poll_timer.start(1500)

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------

    def _make_tray_icon(self) -> QIcon:
        pm = QPixmap(64, 64)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor("#0F172A"))
        p.setPen(QColor("#38BDF8"))
        p.drawRoundedRect(3, 3, 58, 58, 14, 14)
        p.setPen(QColor("#38BDF8"))
        f = QFont("Segoe UI", 22, QFont.Weight.Bold)
        p.setFont(f)
        p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, "CF")
        p.end()
        return QIcon(pm)

    def _init_tray(self) -> None:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        tray = QSystemTrayIcon(self._app_icon, self)
        tray.setToolTip("Coffee (CapCut Studio) — click to show/raise tools")
        menu = QMenu()
        act_show = QAction("Show / Bring to Front", self)
        act_show.triggered.connect(self._bring_to_front)
        menu.addAction(act_show)
        act_quit = QAction("Exit Coffee", self)
        act_quit.triggered.connect(self.close)
        menu.addAction(act_quit)
        tray.setContextMenu(menu)
        tray.activated.connect(lambda reason: self._bring_to_front() if reason != QSystemTrayIcon.ActivationReason.Context else None)
        tray.show()
        self._tray = tray

    def _ensure_topmost(self) -> None:
        if os.environ.get("QT_QPA_PLATFORM") == "offscreen":
            return
        try:
            hwnd = int(self.winId())
            if hwnd:
                HWND_TOPMOST = -1
                SWP_NOSIZE = 0x0001
                SWP_NOMOVE = 0x0002
                SWP_NOACTIVATE = 0x0010
                SWP_SHOWWINDOW = 0x0040
                ctypes.windll.user32.SetWindowPos(
                    hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW
                )
        except Exception:
            pass

    def _bring_to_front(self) -> None:
        self.showNormal()
        self._anchor_window()
        self.raise_()
        self.activateWindow()
        self._ensure_topmost()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.adjustSize()
        self._anchor_window()
        self._ensure_topmost()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(2, 2, 2, 2)
        root.setSpacing(4)

        # 1. Floating Corner Pill Bar
        self.dock_bar = QFrame()
        self.dock_bar.setObjectName("DockBar")
        bar_lay = QHBoxLayout(self.dock_bar)
        bar_lay.setContentsMargins(10, 6, 10, 6)
        bar_lay.setSpacing(4)

        self.grip_label = QLabel("⋮⋮ Coffee")
        self.grip_label.setStyleSheet("color: #38BDF8; font-weight: 600; padding-right: 4px;")
        bar_lay.addWidget(self.grip_label)

        self.tab_buttons: dict[str, QPushButton] = {}
        for key, label in self.TOOLS:
            btn = QPushButton(label)
            btn.setObjectName("ToolTab")
            btn.setCheckable(True)
            btn.clicked.connect(lambda _chk=False, k=key: self._toggle_tool(k))
            self.tab_buttons[key] = btn
            bar_lay.addWidget(btn)

        self.fullscreen_btn = QPushButton("⛶")
        self.fullscreen_btn.setFixedWidth(28)
        self.fullscreen_btn.setCheckable(True)
        self.fullscreen_btn.setToolTip("Toggle Fullscreen / Expanded Coffee workspace (F11)")
        self.fullscreen_btn.clicked.connect(self._toggle_fullscreen)
        bar_lay.addWidget(self.fullscreen_btn)

        self.collapse_btn = QPushButton("—")
        self.collapse_btn.setFixedWidth(28)
        self.collapse_btn.setToolTip("Collapse / expand drawer")
        self.collapse_btn.clicked.connect(self._collapse_drawer)
        bar_lay.addWidget(self.collapse_btn)

        self.close_btn = QPushButton("✕")
        self.close_btn.setFixedWidth(28)
        self.close_btn.setToolTip("Close Coffee")
        self.close_btn.clicked.connect(self.close)
        bar_lay.addWidget(self.close_btn)

        QShortcut(QKeySequence("F11"), self).activated.connect(lambda: self.fullscreen_btn.click())
        root.addWidget(self.dock_bar)

        # 2. Expandable Pop-Up / Fullscreen Extension Drawer
        self.drawer = QFrame()
        self.drawer.setObjectName("DrawerPanel")
        self.drawer.setMinimumWidth(680)
        self.drawer.setMaximumWidth(960)
        d_lay = QVBoxLayout(self.drawer)
        d_lay.setContentsMargins(12, 8, 12, 10)
        d_lay.setSpacing(6)

        # Hover strip shown when Focus Mode auto-hides top draft/stack header
        self.top_hover_bar = QPushButton("⋯  Hover here for Draft Selector, Undo & Run Full Stack  ⋯")
        self.top_hover_bar.setFlat(True)
        self.top_hover_bar.setStyleSheet("color: #64748B; font-size: 11px; padding: 2px 6px; border: 1px dashed #282C37; border-radius: 5px;")
        self.top_hover_bar.setVisible(False)
        self.top_hover_bar.setMouseTracking(True)
        self.top_hover_bar.clicked.connect(lambda: self._set_chrome_collapsed(False))
        d_lay.addWidget(self.top_hover_bar)

        # Draft selector & CapCut status row
        hdr = QFrame()
        self.hdr_card = hdr
        hdr.setObjectName("Card")
        hdr_lay = QVBoxLayout(hdr)
        hdr_lay.setContentsMargins(10, 8, 10, 8)
        hdr_lay.setSpacing(6)

        row1 = QHBoxLayout()
        row1.addWidget(QLabel("CapCut Draft:"))
        self.draft_combo = QComboBox()
        self.draft_combo.setMinimumWidth(190)
        self.draft_combo.currentIndexChanged.connect(self._on_draft_changed)
        row1.addWidget(self.draft_combo, 1)

        ref_btn = QPushButton("↻")
        ref_btn.setFixedWidth(30)
        ref_btn.setToolTip("Refresh drafts")
        ref_btn.clicked.connect(self._refresh_drafts)
        row1.addWidget(ref_btn)

        new_btn = QPushButton("+ Video Draft")
        new_btn.clicked.connect(self._create_draft_dialog)
        row1.addWidget(new_btn)

        self.undo_btn = QPushButton("↩ Undo (0)")
        self.undo_btn.setToolTip("Undo last tool edit (Ctrl+Z)")
        self.undo_btn.clicked.connect(self._undo_last_snapshot)
        row1.addWidget(self.undo_btn)

        self.redo_btn = QPushButton("↪ Redo (0)")
        self.redo_btn.setToolTip("Redo undone tool edit (Ctrl+Y)")
        self.redo_btn.clicked.connect(self._redo_last_snapshot)
        row1.addWidget(self.redo_btn)
        hdr_lay.addLayout(row1)

        QShortcut(QKeySequence("Ctrl+Z"), self).activated.connect(self._shortcut_undo)
        QShortcut(QKeySequence("Ctrl+Y"), self).activated.connect(self._shortcut_redo)

        row2 = QHBoxLayout()
        self.lock_badge = QLabel("Checking CapCut...")
        self.lock_badge.setObjectName("Muted")
        row2.addWidget(self.lock_badge, 1)

        self.snap_chk = QCheckBox("Snap to CapCut")
        self.snap_chk.setChecked(True)
        self.snap_chk.toggled.connect(self._on_snap_toggled)
        row2.addWidget(self.snap_chk)

        self.auto_reload_chk = QCheckBox("Auto-Reload")
        self.auto_reload_chk.setChecked(True)
        self.auto_reload_chk.setToolTip("Automatically bounce to Home & reopen draft in ~2s after edits (no CapCut restart)")
        row2.addWidget(self.auto_reload_chk)

        self.quick_bridge_chk = QCheckBox("Quick Menu")
        self.quick_bridge_chk.setChecked(True)
        self.quick_bridge_chk.setToolTip("Enable floating 'Coffee' launcher & Alt+RightClick / MiddleClick / Ctrl+Shift+Space command menu inside CapCut")
        self.quick_bridge_chk.toggled.connect(self._on_quick_bridge_toggled)
        row2.addWidget(self.quick_bridge_chk)

        self.focus_chrome_chk = QCheckBox("Focus Mode")
        self.focus_chrome_chk.setChecked(False)
        self.focus_chrome_chk.setToolTip("Automatically minimize header & monitor chrome while working inside a tool; hover top edge to reveal again")
        self.focus_chrome_chk.toggled.connect(self._on_focus_chrome_toggled)
        row2.addWidget(self.focus_chrome_chk)

        sample_btn = QPushButton("Preview Photo...")
        sample_btn.setToolTip("Pick a custom photo or video to preview ALL effects, filters & captions on your real footage")
        sample_btn.clicked.connect(self._choose_preview_sample_media)
        row2.addWidget(sample_btn)

        quick_open_btn = QPushButton("Prompt")
        quick_open_btn.setToolTip("Open instant cursor Quick Command Palette right now")
        quick_open_btn.clicked.connect(lambda: self._open_quick_palette_at(self.mapToGlobal(self.rect().center())))
        row2.addWidget(quick_open_btn)

        self.batch_btn = QPushButton("Run Full Stack")
        self.batch_btn.setObjectName("PrimaryBtn")
        self.batch_btn.setToolTip("Run Auto-Editor + Fades/Transitions + Reframe (optional) + Naifu Zoom + SFX + TS Caps in one pass")
        self.batch_btn.clicked.connect(self._run_full_stack)
        self._draft_action_buttons.append(self.batch_btn)
        row2.addWidget(self.batch_btn)

        self.reload_capcut_btn = QPushButton("Quick Reload")
        self.reload_capcut_btn.setObjectName("WarnBtn")
        self.reload_capcut_btn.setToolTip("Refresh open draft inside CapCut without restarting CapCut.exe")
        self.reload_capcut_btn.clicked.connect(self._reload_capcut)
        row2.addWidget(self.reload_capcut_btn)
        hdr_lay.addLayout(row2)

        row2b = QHBoxLayout()
        row2b.addWidget(QLabel("Full Stack:"))
        self.batch_ae_chk = QCheckBox("Auto-Editor")
        self.batch_ae_chk.setChecked(True)
        row2b.addWidget(self.batch_ae_chk)
        self.batch_rf_chk = QCheckBox("Reframe")
        self.batch_rf_chk.setChecked(False)
        self.batch_rf_chk.setToolTip("Include AI Reframe subject tracking when clicking Run Full Stack")
        row2b.addWidget(self.batch_rf_chk)
        self.batch_nf_chk = QCheckBox("Naifu Zoom")
        self.batch_nf_chk.setChecked(True)
        row2b.addWidget(self.batch_nf_chk)
        self.batch_sfx_chk = QCheckBox("SFX")
        self.batch_sfx_chk.setChecked(True)
        row2b.addWidget(self.batch_sfx_chk)
        self.batch_cap_chk = QCheckBox("Captions")
        self.batch_cap_chk.setChecked(True)
        row2b.addWidget(self.batch_cap_chk)
        row2b.addStretch()
        hdr_lay.addLayout(row2b)

        row3 = QHBoxLayout()
        row3.addWidget(QLabel("Saved Preset:"))
        self.profile_combo = QComboBox()
        row3.addWidget(self.profile_combo, 1)
        load_prof_btn = QPushButton("Load")
        load_prof_btn.clicked.connect(self._load_selected_preset)
        row3.addWidget(load_prof_btn)
        save_prof_btn = QPushButton("Save Preset...")
        save_prof_btn.clicked.connect(self._save_preset_dialog)
        row3.addWidget(save_prof_btn)
        del_prof_btn = QPushButton("Del")
        del_prof_btn.clicked.connect(self._delete_selected_preset)
        row3.addWidget(del_prof_btn)
        hdr_lay.addLayout(row3)

        d_lay.addWidget(hdr)

        # Scrollable Stacked Tool Pages (Vertical + Horizontal scroll + WheelScrollGuard)
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_auto_editor_page())
        self.stack.addWidget(self._build_reframe_page())
        self.stack.addWidget(self._build_naifu_page())
        self.stack.addWidget(self._build_effects_page())
        self.stack.addWidget(self._build_sfx_page())
        self.stack.addWidget(self._build_tscaps_page())
        self.stack.addWidget(self._build_reference_page())
        self.stack.addWidget(self._build_assets_page())
        self.scroll_area.setWidget(self.stack)
        d_lay.addWidget(self.scroll_area, 1)

        # Interactive Multi-Track Timeline Strip + Live Playhead/Clip Readout
        self.timeline_cursor_lbl = QLabel("Timeline: Drag cursor across clips to sync active tool timing & preview frame live")
        self.timeline_cursor_lbl.setObjectName("Muted")
        d_lay.addWidget(self.timeline_cursor_lbl)

        self.timeline_strip = vw.InteractiveTimelineStripWidget()
        self.timeline_strip.timeSelected.connect(self._on_timeline_strip_selected)
        self.timeline_strip.quickActionRequested.connect(self._handle_quick_timeline_action)
        d_lay.addWidget(self.timeline_strip)

        # Collapsible Live 5s/10s/15s Studio Preview Monitor
        self.studio_monitor = LiveVideoPlayerWidget()
        self.studio_monitor.preview_draft_requested.connect(self._preview_saved_draft_timeline)
        self.studio_monitor.pointPicked.connect(self._on_monitor_point_picked)
        self.studio_monitor.zoomBoxPicked.connect(self._on_monitor_zoom_box_picked)
        self._draft_action_buttons.append(self.studio_monitor.prev_draft_btn)
        d_lay.addWidget(self.studio_monitor)

        self._wheel_guard = WheelScrollGuard(self.scroll_area, self.drawer)
        self._wheel_guard.install_on_children()
        self._tooltip_filter = DelayedRichTooltipFilter(self, delay_ms=1850)
        self._tooltip_filter.install()
        self.top_hover_bar.installEventFilter(self)
        self.scroll_area.viewport().installEventFilter(self)

        # Footer Status Bar (auto-compacts in Focus Mode)
        self.status_label = QLabel("Coffee ready. Select a tool above to edit your CapCut draft.")
        self.status_label.setObjectName("Muted")
        self.status_label.setWordWrap(True)
        self.status_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        d_lay.addWidget(self.status_label)

        root.addWidget(self.drawer)
        self.drawer.hide()
        self._fit_drawer_to_screen()
        self.adjustSize()

    # ------------------------------------------------------------------
    # Tool Panels
    # ------------------------------------------------------------------

    def _build_auto_editor_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        title = QLabel("Auto-Editor — Silences, Optional Filler Cuts & Clip Audio Fades")
        title.setObjectName("SectionTitle")
        lay.addWidget(title)

        tabs = QTabWidget()

        # Sub-tab 1: Silence Cut & Restore
        sil_w = QWidget()
        sil_lay = QVBoxLayout(sil_w)
        sil_lay.setSpacing(6)
        ctrl = QHBoxLayout()
        ctrl.addWidget(QLabel("Margin (s):"))
        self.ae_margin = QDoubleSpinBox()
        self.ae_margin.setRange(0.05, 1.0)
        self.ae_margin.setSingleStep(0.05)
        self.ae_margin.setValue(0.20)
        ctrl.addWidget(self.ae_margin)

        ctrl.addWidget(QLabel("Threshold:"))
        self.ae_thresh = QComboBox()
        self.ae_thresh.addItems(["Auto (Adaptive)", "4%", "6%", "8%", "10%", "14%"])
        self.ae_thresh.setToolTip("Auto (Adaptive) detects quiet pauses in room/mic audio so center clips split reliably")
        ctrl.addWidget(self.ae_thresh)

        self.ae_split_pauses = QCheckBox("Split Pauses")
        self.ae_split_pauses.setChecked(True)
        self.ae_split_pauses.setToolTip("Also split long continuous center segments at speech pauses for easy transitions")
        ctrl.addWidget(self.ae_split_pauses)

        self.ae_micro_fade_chk = QCheckBox("35ms Crossfade")
        self.ae_micro_fade_chk.setChecked(True)
        self.ae_micro_fade_chk.setToolTip("Apply smooth 35ms audio micro-fades on silence cut edges to eliminate pops")
        ctrl.addWidget(self.ae_micro_fade_chk)

        cut_btn = QPushButton("Cut Silences")
        cut_btn.setObjectName("PrimaryBtn")
        cut_btn.clicked.connect(self._run_auto_editor)
        self._draft_action_buttons.append(cut_btn)
        ctrl.addWidget(cut_btn)

        split_btn = QPushButton("Split Center Now")
        split_btn.setToolTip("Split uncut center clips at speech pauses right now without re-running Auto-Editor")
        split_btn.clicked.connect(self._split_pauses_now)
        self._draft_action_buttons.append(split_btn)
        ctrl.addWidget(split_btn)

        prev_ae_btn = QPushButton("▶ Preview Cuts")
        prev_ae_btn.setToolTip("Preview kept speech vs silence cuts & click red bars below to keep pauses (5s/10s/15s)")
        prev_ae_btn.clicked.connect(self._preview_auto_editor)
        self._draft_action_buttons.append(prev_ae_btn)
        ctrl.addWidget(prev_ae_btn)
        sil_lay.addLayout(ctrl)

        self.ae_wave_strip = WaveformCutStripWidget()
        self.ae_wave_strip.barToggled.connect(lambda _idx: self._preview_auto_editor())
        sil_lay.addWidget(self.ae_wave_strip)

        self.ae_table = QTableWidget(0, 4)
        self.ae_table.setHorizontalHeaderLabels(["#", "Source Range", "Duration", "Status"])
        self.ae_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.ae_table.verticalHeader().setVisible(False)
        self.ae_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.ae_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.ae_table.setMinimumHeight(145)
        sil_lay.addWidget(self.ae_table)

        act = QHBoxLayout()
        restore_sel_btn = QPushButton("Restore Selected Cut")
        restore_sel_btn.clicked.connect(self._restore_selected_gap)
        self._draft_action_buttons.append(restore_sel_btn)
        act.addWidget(restore_sel_btn)
        restore_all_btn = QPushButton("Restore All (Undo)")
        restore_all_btn.clicked.connect(self._undo_last_snapshot)
        self._draft_action_buttons.append(restore_all_btn)
        act.addWidget(restore_all_btn)
        act.addStretch()
        sil_lay.addLayout(act)
        tabs.addTab(sil_w, "Silences")

        # Sub-tab 2: Optional Filler Words & Repeats
        fil_w = QWidget()
        fil_lay = QVBoxLayout(fil_w)
        fil_lay.setSpacing(6)
        frow = QHBoxLayout()
        frow.addWidget(QLabel("Filler words:"))
        self.fil_terms = QLineEdit("um, uh, erm, er, ah, like, you know, basically")
        frow.addWidget(self.fil_terms, 1)
        self.fil_repeats = QCheckBox("Flag repeats")
        self.fil_repeats.setChecked(True)
        frow.addWidget(self.fil_repeats)
        fil_lay.addLayout(frow)

        fbtn_row = QHBoxLayout()
        scan_fil_btn = QPushButton("Scan Filler Words (Optional)")
        scan_fil_btn.clicked.connect(self._scan_fillers)
        self._draft_action_buttons.append(scan_fil_btn)
        fbtn_row.addWidget(scan_fil_btn)
        sel_all_fil = QPushButton("Check All")
        sel_all_fil.clicked.connect(lambda: self._toggle_filler_checks(True))
        fbtn_row.addWidget(sel_all_fil)
        clr_all_fil = QPushButton("Uncheck All")
        clr_all_fil.clicked.connect(lambda: self._toggle_filler_checks(False))
        fbtn_row.addWidget(clr_all_fil)
        cut_fil_btn = QPushButton("Cut Checked Fillers")
        cut_fil_btn.setObjectName("PrimaryBtn")
        cut_fil_btn.clicked.connect(self._cut_checked_fillers)
        self._draft_action_buttons.append(cut_fil_btn)
        fbtn_row.addWidget(cut_fil_btn)
        fil_lay.addLayout(fbtn_row)

        self.fil_list = QListWidget()
        self.fil_list.setMinimumHeight(140)
        fil_lay.addWidget(self.fil_list)
        tabs.addTab(fil_w, "Filler Words (Optional)")

        # Sub-tab 3: Individual / Bulk / All Audio Fades
        fade_w = QWidget()
        fade_lay = QVBoxLayout(fade_w)
        fade_lay.setSpacing(6)
        fd_ctrl = QHBoxLayout()
        fd_ctrl.addWidget(QLabel("Fade In (ms):"))
        self.fade_in_ms = QSpinBox()
        self.fade_in_ms.setRange(0, 3000)
        self.fade_in_ms.setSingleStep(10)
        self.fade_in_ms.setValue(40)
        fd_ctrl.addWidget(self.fade_in_ms)

        fd_ctrl.addWidget(QLabel("Fade Out (ms):"))
        self.fade_out_ms = QSpinBox()
        self.fade_out_ms.setRange(0, 3000)
        self.fade_out_ms.setSingleStep(10)
        self.fade_out_ms.setValue(40)
        fd_ctrl.addWidget(self.fade_out_ms)

        ref_clips_btn = QPushButton("↻ Clips")
        ref_clips_btn.clicked.connect(self._reload_clips_fade_table)
        fd_ctrl.addWidget(ref_clips_btn)
        fd_ctrl.addStretch()
        fade_lay.addLayout(fd_ctrl)

        self.fade_table = QTableWidget(0, 5)
        self.fade_table.setHorizontalHeaderLabels(["Apply", "Clip #", "Timeline", "Fade In", "Fade Out"])
        self.fade_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.fade_table.verticalHeader().setVisible(False)
        self.fade_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.fade_table.setMinimumHeight(130)
        fade_lay.addWidget(self.fade_table)

        fd_act = QHBoxLayout()
        chk_all_btn = QPushButton("Check All")
        chk_all_btn.clicked.connect(lambda: self._set_fade_checks(True))
        fd_act.addWidget(chk_all_btn)
        unchk_all_btn = QPushButton("Uncheck All")
        unchk_all_btn.clicked.connect(lambda: self._set_fade_checks(False))
        fd_act.addWidget(unchk_all_btn)

        app_sel_btn = QPushButton("Apply to Checked")
        app_sel_btn.clicked.connect(lambda: self._apply_fades(apply_all=False))
        self._draft_action_buttons.append(app_sel_btn)
        fd_act.addWidget(app_sel_btn)

        app_all_btn = QPushButton("Apply to ALL Clips")
        app_all_btn.setObjectName("PrimaryBtn")
        app_all_btn.clicked.connect(lambda: self._apply_fades(apply_all=True))
        self._draft_action_buttons.append(app_all_btn)
        fd_act.addWidget(app_all_btn)

        rm_fade_btn = QPushButton("Clear Fades (0ms)")
        rm_fade_btn.clicked.connect(self._clear_fades_checked_or_all)
        self._draft_action_buttons.append(rm_fade_btn)
        fd_act.addWidget(rm_fade_btn)
        fade_lay.addLayout(fd_act)
        tabs.addTab(fade_w, "Audio Fades")

        # Sub-tab 4: Transitions Between Cuts (Individual / Bulk / All)
        tr_w = QWidget()
        tr_lay = QVBoxLayout(tr_w)
        tr_lay.setSpacing(6)
        tr_row = QHBoxLayout()
        tr_row.addWidget(QLabel("Transition:"))
        self.tr_combo = QComboBox()
        self.tr_combo.addItem("(None)")
        tr_row.addWidget(self.tr_combo, 1)
        tr_row.addWidget(QLabel("Duration (ms):"))
        self.tr_dur_ms = QSpinBox()
        self.tr_dur_ms.setRange(100, 2000)
        self.tr_dur_ms.setSingleStep(50)
        self.tr_dur_ms.setValue(350)
        tr_row.addWidget(self.tr_dur_ms)
        tr_lay.addLayout(tr_row)

        tr_hint = QLabel("Uses checked clips in 'Audio Fades' tab for individual/bulk transitions, or apply to all cuts:")
        tr_hint.setObjectName("Muted")
        tr_hint.setWordWrap(True)
        tr_lay.addWidget(tr_hint)

        tr_btns = QHBoxLayout()
        tr_sel_btn = QPushButton("Apply After Checked Clips")
        tr_sel_btn.setToolTip("Requires one or more clips checked in the Audio Fades tab (excluding the final clip)")
        tr_sel_btn.clicked.connect(lambda: self._apply_transitions(apply_all=False))
        self._draft_action_buttons.append(tr_sel_btn)
        tr_btns.addWidget(tr_sel_btn)
        tr_all_btn = QPushButton("Apply Between ALL Cuts")
        tr_all_btn.setObjectName("PrimaryBtn")
        tr_all_btn.setToolTip("Applies the selected transition across every cut boundary in the timeline")
        tr_all_btn.clicked.connect(lambda: self._apply_transitions(apply_all=True))
        self._draft_action_buttons.append(tr_all_btn)
        tr_btns.addWidget(tr_all_btn)
        tr_clr_btn = QPushButton("Clear Transitions")
        tr_clr_btn.clicked.connect(self._clear_transitions)
        self._draft_action_buttons.append(tr_clr_btn)
        tr_btns.addWidget(tr_clr_btn)
        tr_lay.addLayout(tr_btns)
        tr_lay.addStretch()
        tabs.addTab(tr_w, "Transitions")

        lay.addWidget(tabs)
        return w

    def _build_reframe_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        title = QLabel("Reframe — Crop Aspect Ratio & Subject Center Lock (Stack Naifu Zoom for Punch-Ins)")
        title.setObjectName("SectionTitle")
        lay.addWidget(title)

        self.rf_visual_gallery = vw.VisualEffectGalleryWidget(show_bookmark=False, show_pinned_filter=False)
        self.rf_visual_gallery.setMinimumHeight(130)
        self.rf_visual_gallery.setMaximumHeight(150)
        self.rf_visual_gallery.itemSelected.connect(lambda iid, _m: self.rf_aspect.setCurrentText(iid))
        lay.addWidget(self.rf_visual_gallery)

        r1 = QHBoxLayout()
        r1.addWidget(QLabel("Aspect:"))
        self.rf_aspect = QComboBox()
        self.rf_aspect.addItems(["9:16", "4:5", "1:1", "16:9"])
        r1.addWidget(self.rf_aspect)

        r1.addWidget(QLabel("Tracking Feel:"))
        for lbl_s, dz, resp, damp in (("Gentle", 0.12, 0.035, 0.92), ("Balanced", 0.06, 0.055, 0.88), ("Tight Lock", 0.02, 0.11, 0.82)):
            pbtn = QPushButton(lbl_s)
            pbtn.clicked.connect(lambda _c=False, d=dz, rs=resp, dm=damp: (self.rf_deadzone.setValue(d), self.rf_resp.setValue(rs), self.rf_damp.setValue(dm)))
            r1.addWidget(pbtn)

        self.rf_face = QCheckBox("Face Lock")
        self.rf_face.setChecked(True)
        r1.addWidget(self.rf_face)

        rf_adv_btn = QPushButton("⚙ Numbers")
        rf_adv_btn.setCheckable(True)
        rf_adv_btn.setChecked(False)
        r1.addWidget(rf_adv_btn)
        lay.addLayout(r1)

        self.rf_adv_box = QWidget()
        rf_adv_lay = QVBoxLayout(self.rf_adv_box)
        rf_adv_lay.setContentsMargins(0, 0, 0, 0)
        rf_adv_lay.setSpacing(4)

        r_step = QHBoxLayout()
        r_step.addWidget(QLabel("Step (s):"))
        self.rf_step = QDoubleSpinBox()
        self.rf_step.setRange(0.10, 1.0)
        self.rf_step.setSingleStep(0.05)
        self.rf_step.setValue(0.25)
        r_step.addWidget(self.rf_step)

        r_step.addWidget(QLabel("Curve:"))
        self.rf_curve = QComboBox()
        self.rf_curve.addItems(list(CURVE_PROFILES.keys()))
        r_step.addWidget(self.rf_curve, 1)
        rf_adv_lay.addLayout(r_step)

        r2 = QHBoxLayout()
        r2.addWidget(QLabel("Min Zoom:"))
        self.rf_min_zoom = QDoubleSpinBox()
        self.rf_min_zoom.setRange(1.0, 2.0)
        self.rf_min_zoom.setSingleStep(0.05)
        self.rf_min_zoom.setValue(1.05)
        r2.addWidget(self.rf_min_zoom)

        r2.addWidget(QLabel("Max Zoom:"))
        self.rf_max_zoom = QDoubleSpinBox()
        self.rf_max_zoom.setRange(1.05, 3.0)
        self.rf_max_zoom.setSingleStep(0.05)
        self.rf_max_zoom.setValue(1.85)
        r2.addWidget(self.rf_max_zoom)

        r2.addWidget(QLabel("Deadzone:"))
        self.rf_deadzone = QDoubleSpinBox()
        self.rf_deadzone.setRange(0.0, 0.30)
        self.rf_deadzone.setSingleStep(0.01)
        self.rf_deadzone.setValue(0.06)
        self.rf_deadzone.setToolTip("Normalized frame margin (0.00–0.30) the subject can move before camera pans")
        r2.addWidget(self.rf_deadzone)
        rf_adv_lay.addLayout(r2)

        r3 = QHBoxLayout()
        r3.addWidget(QLabel("Response:"))
        self.rf_resp = QDoubleSpinBox()
        self.rf_resp.setRange(0.01, 0.5)
        self.rf_resp.setSingleStep(0.01)
        self.rf_resp.setDecimals(3)
        self.rf_resp.setValue(0.055)
        self.rf_resp.setToolTip("Spring stiffness toward tracked subject (0.01 gentle – 0.50 snappy)")
        r3.addWidget(self.rf_resp)

        r3.addWidget(QLabel("Damping:"))
        self.rf_damp = QDoubleSpinBox()
        self.rf_damp.setRange(0.50, 0.99)
        self.rf_damp.setSingleStep(0.02)
        self.rf_damp.setValue(0.88)
        self.rf_damp.setToolTip("Motion velocity retention (higher = heavier cinematic damping)")
        r3.addWidget(self.rf_damp)

        r3.addWidget(QLabel("Whip Frames:"))
        self.rf_switch = QSpinBox()
        self.rf_switch.setRange(0, 30)
        self.rf_switch.setValue(0)
        self.rf_switch.setToolTip("Frames of fast ease on speaker switch (0 = instant 1-frame snap cut)")
        r3.addWidget(self.rf_switch)
        rf_adv_lay.addLayout(r3)
        self.rf_adv_box.setVisible(False)
        rf_adv_btn.toggled.connect(self.rf_adv_box.setVisible)
        lay.addWidget(self.rf_adv_box)

        btn_row = QHBoxLayout()
        apply_btn = QPushButton("Apply Reframe Keyframes to CapCut")
        apply_btn.setObjectName("PrimaryBtn")
        apply_btn.clicked.connect(self._run_reframe)
        self._draft_action_buttons.append(apply_btn)
        btn_row.addWidget(apply_btn)

        clr_rf_btn = QPushButton("Clear Reframe")
        clr_rf_btn.clicked.connect(self._clear_reframe)
        self._draft_action_buttons.append(clr_rf_btn)
        btn_row.addWidget(clr_rf_btn)

        prev_rf_btn = QPushButton("▶ Preview Reframe")
        prev_rf_btn.setToolTip("Preview 5s/10s/15s face-locked crop box motion inside Studio Monitor")
        prev_rf_btn.clicked.connect(self._preview_reframe)
        self._draft_action_buttons.append(prev_rf_btn)
        btn_row.addWidget(prev_rf_btn)
        btn_row.addStretch()
        lay.addLayout(btn_row)

        self.rf_curve_graph = BezierCurveGraphWidget()
        self.rf_curve.currentTextChanged.connect(lambda c: self.rf_curve_graph.set_curve_state(c, self.rf_max_zoom.value() * 100.0))
        self.rf_max_zoom.valueChanged.connect(lambda v: self.rf_curve_graph.set_curve_state(self.rf_curve.currentText(), v * 100.0))
        self.rf_curve_graph.set_curve_state(self.rf_curve.currentText(), self.rf_max_zoom.value() * 100.0)
        lay.addWidget(self.rf_curve_graph)
        lay.addStretch()
        return w

    def _build_naifu_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        title = QLabel("Naifu Zoom — Visual Moves, Drag-Box Target & Custom Bezier Presets")
        title.setObjectName("SectionTitle")
        lay.addWidget(title)

        self.nf_visual_gallery = vw.VisualEffectGalleryWidget(show_bookmark=False, show_pinned_filter=False)
        self.nf_visual_gallery.setMinimumHeight(130)
        self.nf_visual_gallery.setMaximumHeight(150)
        self.nf_visual_gallery.itemSelected.connect(self._on_nf_gallery_selected)
        lay.addWidget(self.nf_visual_gallery)

        r1 = QHBoxLayout()
        r1.addWidget(QLabel("Trigger:"))
        self.nf_trigger = QComboBox()
        self.nf_trigger.addItems(["Loudness + Pause", "Captions / Keywords", "Manual Only"])
        r1.addWidget(self.nf_trigger)

        r1.addWidget(QLabel("Quick Strength:"))
        for lbl_z, z_val, r_val in (("Subtle", 110.0, 0.55), ("Viral", 118.0, 0.40), ("Punchy", 132.0, 0.25)):
            zbtn = QPushButton(lbl_z)
            zbtn.clicked.connect(lambda _c=False, zv=z_val, rv=r_val: (self.nf_amt.setValue(zv), self.nf_ramp.setValue(rv)))
            r1.addWidget(zbtn)

        drag_box_btn = QPushButton("⬜ Draw Zoom on Video")
        drag_box_btn.setToolTip("Open video preview monitor in Drag-Zoom Box mode so you can draw any zoom area directly")
        drag_box_btn.clicked.connect(self._activate_drag_zoom_box_mode)
        r1.addWidget(drag_box_btn)

        nf_adv_btn = QPushButton("⚙ Numbers")
        nf_adv_btn.setCheckable(True)
        nf_adv_btn.setChecked(False)
        r1.addWidget(nf_adv_btn)
        lay.addLayout(r1)

        self.nf_adv_box = QWidget()
        nf_adv_lay = QVBoxLayout(self.nf_adv_box)
        nf_adv_lay.setContentsMargins(0, 0, 0, 0)
        nf_adv_lay.setSpacing(4)

        r_dir = QHBoxLayout()
        r_dir.addWidget(QLabel("Director:"))
        self.nf_director = QComboBox()
        self.nf_director.addItems(list(DIRECTOR_MODES.keys()))
        self.nf_director.setToolTip("Smart Director mixes Whip Overshoot, Slow Creep Push, and Stair Escalation dynamically")
        r_dir.addWidget(self.nf_director)

        r_dir.addWidget(QLabel("Sens:"))
        self.nf_sens = QComboBox()
        self.nf_sens.addItems(["low", "medium", "high"])
        self.nf_sens.setCurrentText("medium")
        r_dir.addWidget(self.nf_sens)

        r_dir.addWidget(QLabel("Zoom %:"))
        self.nf_amt = QDoubleSpinBox()
        self.nf_amt.setRange(105.0, 180.0)
        self.nf_amt.setValue(115.0)
        r_dir.addWidget(self.nf_amt)

        r_dir.addWidget(QLabel("Esc %:"))
        self.nf_esc = QDoubleSpinBox()
        self.nf_esc.setRange(0.0, 25.0)
        self.nf_esc.setValue(8.0)
        self.nf_esc.setToolTip("Additional zoom % stepped up on consecutive rapid beats")
        r_dir.addWidget(self.nf_esc)
        nf_adv_lay.addLayout(r_dir)

        r2 = QHBoxLayout()
        r2.addWidget(QLabel("Axis:"))
        self.nf_axis = QComboBox()
        self.nf_axis.addItems(["Uniform (X+Y)", "Horizontal (X only)", "Vertical (Y only)", "Pan + Zoom (Focus X/Y)"])
        self.nf_axis.currentTextChanged.connect(self._sync_dependent_controls)
        r2.addWidget(self.nf_axis)

        r2.addWidget(QLabel("Curve Graph:"))
        self.nf_curve = QComboBox()
        self.nf_curve.addItems(list(CURVE_PROFILES.keys()))
        r2.addWidget(self.nf_curve)

        r2.addWidget(QLabel("Style:"))
        self.nf_style = QComboBox()
        self.nf_style.addItems(["ramp", "static"])
        r2.addWidget(self.nf_style)
        nf_adv_lay.addLayout(r2)

        r3 = QHBoxLayout()
        r3.addWidget(QLabel("Ramp (s):"))
        self.nf_ramp = QDoubleSpinBox()
        self.nf_ramp.setRange(0.05, 1.50)
        self.nf_ramp.setSingleStep(0.05)
        self.nf_ramp.setValue(0.45)
        r3.addWidget(self.nf_ramp)

        r3.addWidget(QLabel("Focus X:"))
        self.nf_fx = QDoubleSpinBox()
        self.nf_fx.setRange(-0.8, 0.8)
        self.nf_fx.setSingleStep(0.1)
        self.nf_fx.setValue(0.0)
        self.nf_fx.setToolTip("Horizontal target offset (-0.8 left to +0.8 right) in Pan + Zoom mode")
        r3.addWidget(self.nf_fx)

        r3.addWidget(QLabel("Focus Y:"))
        self.nf_fy = QDoubleSpinBox()
        self.nf_fy.setRange(-0.8, 0.8)
        self.nf_fy.setSingleStep(0.1)
        self.nf_fy.setValue(0.1)
        self.nf_fy.setToolTip("Vertical target offset (-0.8 bottom to +0.8 top) in Pan + Zoom mode")
        r3.addWidget(self.nf_fy)

        self.nf_hold = QCheckBox("Hold Pause")
        self.nf_hold.setChecked(True)
        r3.addWidget(self.nf_hold)

        self.nf_pull = QCheckBox("Intro Pull")
        self.nf_pull.setChecked(True)
        r3.addWidget(self.nf_pull)

        self.nf_face_track = QCheckBox("Face-Focus")
        self.nf_face_track.setChecked(True)
        self.nf_face_track.setToolTip("Automatically sample frames to anchor each zoom smoothly toward the speaker's face")
        r3.addWidget(self.nf_face_track)
        nf_adv_lay.addLayout(r3)
        self.nf_adv_box.setVisible(False)
        nf_adv_btn.toggled.connect(self.nf_adv_box.setVisible)
        lay.addWidget(self.nf_adv_box)

        scan_row = QHBoxLayout()
        scan_btn = QPushButton("1. Scan Moments")
        scan_btn.clicked.connect(self._scan_naifu)
        self._draft_action_buttons.append(scan_btn)
        scan_row.addWidget(scan_btn)

        self.nf_man_s = QDoubleSpinBox()
        self.nf_man_s.setRange(0.0, 3600.0)
        self.nf_man_s.setPrefix("t1:")
        self.nf_man_e = QDoubleSpinBox()
        self.nf_man_e.setRange(0.2, 3600.0)
        self.nf_man_e.setValue(2.5)
        self.nf_man_e.setPrefix("t2:")
        add_man_btn = QPushButton("+ Add")
        add_man_btn.clicked.connect(self._add_manual_zoom_moment)
        scan_row.addWidget(self.nf_man_s)
        scan_row.addWidget(self.nf_man_e)
        scan_row.addWidget(add_man_btn)

        apply_btn = QPushButton("2. Apply Zooms")
        apply_btn.setObjectName("PrimaryBtn")
        apply_btn.clicked.connect(self._apply_naifu)
        self._draft_action_buttons.append(apply_btn)
        scan_row.addWidget(apply_btn)

        clr_nf_btn = QPushButton("Clear")
        clr_nf_btn.clicked.connect(self._clear_zooms)
        self._draft_action_buttons.append(clr_nf_btn)
        scan_row.addWidget(clr_nf_btn)

        prev_nf_btn = QPushButton("▶ Preview Zoom")
        prev_nf_btn.setToolTip("Preview 5s/10s/15s keyframe zoom + focus crosshair inside Studio Monitor")
        prev_nf_btn.clicked.connect(self._preview_naifu_zoom)
        self._draft_action_buttons.append(prev_nf_btn)
        scan_row.addWidget(prev_nf_btn)
        lay.addLayout(scan_row)

        self.nf_curve_graph = BezierCurveGraphWidget()
        lay.addWidget(self.nf_curve_graph)

        # Custom Speed Handles (fine-tune acceleration & deceleration right on the curve)
        h_row = QHBoxLayout()
        h_row.addWidget(QLabel("Accel Out %:"))
        self.nf_accel_out = QSpinBox()
        self.nf_accel_out.setRange(0, 95)
        self.nf_accel_out.setValue(35)
        self.nf_accel_out.setToolTip("Outward handle % controlling initial launch acceleration speed")
        self.nf_accel_out.valueChanged.connect(lambda _: self._sync_nf_curve_graph())
        h_row.addWidget(self.nf_accel_out)

        h_row.addWidget(QLabel("Decel In %:"))
        self.nf_decel_in = QSpinBox()
        self.nf_decel_in.setRange(0, 95)
        self.nf_decel_in.setValue(35)
        self.nf_decel_in.setToolTip("Inward handle % controlling deceleration settle smoothness")
        self.nf_decel_in.valueChanged.connect(lambda _: self._sync_nf_curve_graph())
        h_row.addWidget(self.nf_decel_in)

        self.nf_curve.currentTextChanged.connect(self._on_nf_curve_preset_changed)
        self.nf_amt.valueChanged.connect(lambda _: self._sync_nf_curve_graph())
        self._on_nf_curve_preset_changed(self.nf_curve.currentText())

        h_row.addWidget(QLabel("Saved Curve:"))
        self.nf_curve_preset_combo = QComboBox()
        self.nf_curve_preset_combo.currentTextChanged.connect(self._load_named_zoom_curve_preset)
        h_row.addWidget(self.nf_curve_preset_combo)
        save_crv_btn = QPushButton("Save Curve...")
        save_crv_btn.clicked.connect(self._save_named_zoom_curve_preset)
        h_row.addWidget(save_crv_btn)
        lay.addLayout(h_row)

        # Zoom to Selected Caption / Graphic + Pan Sweep Choreography
        tgt_row = QHBoxLayout()
        tgt_row.addWidget(QLabel("Target:"))
        self.nf_target_combo = QComboBox()
        self.nf_target_combo.setToolTip("Pick a Caption or Graphic Overlay in your active CapCut draft to zoom into")
        tgt_row.addWidget(self.nf_target_combo, 1)

        ref_tgt_btn = QPushButton("↻")
        ref_tgt_btn.setFixedWidth(28)
        ref_tgt_btn.setToolTip("Refresh Captions & Graphic Overlays from active CapCut draft")
        ref_tgt_btn.clicked.connect(self._refresh_draft_targets)
        self._draft_action_buttons.append(ref_tgt_btn)
        tgt_row.addWidget(ref_tgt_btn)

        tgt_row.addWidget(QLabel("Sweep:"))
        self.nf_pan_sweep = QComboBox()
        self.nf_pan_sweep.addItems([
            "Hold Target",
            "Pan Right (+0.28)",
            "Pan Left (-0.28)",
            "Sweep Left → Right",
            "Rise Up & Settle",
        ])
        self.nf_pan_sweep.setToolTip("After zooming onto Caption/Graphic, smoothly pan across then zoom back out")
        tgt_row.addWidget(self.nf_pan_sweep)

        add_tgt_btn = QPushButton("+ Target Zoom")
        add_tgt_btn.clicked.connect(self._add_selected_target_zoom)
        self._draft_action_buttons.append(add_tgt_btn)
        tgt_row.addWidget(add_tgt_btn)

        auto_cap_zm_btn = QPushButton("Auto-Zoom Captions")
        auto_cap_zm_btn.setToolTip("Automatically build spaced Pan-Right zooms across your active CapCut captions")
        auto_cap_zm_btn.clicked.connect(self._auto_zoom_all_caption_targets)
        self._draft_action_buttons.append(auto_cap_zm_btn)
        tgt_row.addWidget(auto_cap_zm_btn)
        lay.addLayout(tgt_row)

        self.nf_list = QListWidget()
        self.nf_list.setMinimumHeight(105)
        lay.addWidget(self.nf_list)
        return w

    def _build_effects_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        title = QLabel("Effects Studio")
        title.setObjectName("SectionTitle")
        lay.addWidget(title)

        sub = QLabel("Pick an effect, customize your photos & labels, and edit every layer directly in CapCut.")
        sub.setObjectName("Muted")
        lay.addWidget(sub)

        fx_mode_tabs = QTabWidget()
        lay.addWidget(fx_mode_tabs, 1)

        # ---- Tab 1: Visual & Photo FX ----
        cl_tab = QWidget()
        cl_lay = QVBoxLayout(cl_tab)
        cl_lay.setContentsMargins(6, 8, 6, 6)
        cl_lay.setSpacing(8)

        step1_lbl = QLabel("1 · Pick Effect (hover any tile to preview motion)")
        step1_lbl.setObjectName("Muted")
        cl_lay.addWidget(step1_lbl)

        self.fx_visual_gallery = vw.VisualEffectGalleryWidget(show_bookmark=True, show_pinned_filter=True)
        self.fx_visual_gallery.setMinimumHeight(168)
        self.fx_visual_gallery.setMaximumHeight(205)
        self.fx_visual_gallery.itemSelected.connect(self._on_fx_gallery_selected)
        self.fx_visual_gallery.itemActivated.connect(lambda _iid, _m: self._add_fx_to_queue())
        cl_lay.addWidget(self.fx_visual_gallery)

        sel_row = QHBoxLayout()
        sel_row.setSpacing(6)
        sel_row.addWidget(QLabel("Selected:"))
        self.fx_combo = QComboBox()
        self.fx_combo.setMinimumWidth(220)
        self.fx_combo.currentIndexChanged.connect(self._on_fx_type_changed)
        sel_row.addWidget(self.fx_combo, 1)
        cl_lay.addLayout(sel_row)

        # Step 2: Calm Bento Customizer Card
        cust_card = QFrame()
        cust_card.setObjectName("Card")
        cust_lay = QVBoxLayout(cust_card)
        cust_lay.setContentsMargins(10, 8, 10, 10)
        cust_lay.setSpacing(8)

        step2_lbl = QLabel("2 · Customize")
        step2_lbl.setStyleSheet("color: #38BDF8; font-weight: 600; font-size: 12px;")
        cust_lay.addWidget(step2_lbl)

        # Timing + Snap row
        t_row = QHBoxLayout()
        t_row.setSpacing(6)
        t_row.addWidget(QLabel("Start:"))
        self.fx_start = QDoubleSpinBox()
        self.fx_start.setRange(0.0, 3600.0)
        self.fx_start.setSuffix(" s")
        self.fx_start.setValue(1.0)
        t_row.addWidget(self.fx_start)

        t_row.addWidget(QLabel("End:"))
        self.fx_end = QDoubleSpinBox()
        self.fx_end.setRange(0.1, 3600.0)
        self.fx_end.setSuffix(" s")
        self.fx_end.setValue(4.0)
        t_row.addWidget(self.fx_end)

        t_row.addWidget(QLabel("Snap:"))
        self.fx_target_combo = QComboBox()
        self.fx_target_combo.setToolTip("Snap effect Start/End/Text to a CapCut Caption or Graphic")
        t_row.addWidget(self.fx_target_combo, 1)
        snap_fx_btn = QPushButton("Snap")
        snap_fx_btn.setToolTip("Copy Start/End timing from the selected Caption or Graphic")
        snap_fx_btn.clicked.connect(self._snap_fx_to_selected_target)
        t_row.addWidget(snap_fx_btn)
        cust_lay.addLayout(t_row)

        # Headline & Accent Color row
        h_row = QHBoxLayout()
        h_row.setSpacing(6)
        h_row.addWidget(QLabel("Headline:"))
        self.fx_text = QLineEdit()
        self.fx_text.setPlaceholderText("Optional main headline above video (e.g. TOP 5 TOOLS)")
        self.fx_text.setClearButtonEnabled(True)
        h_row.addWidget(self.fx_text, 1)

        self._fx_accent_color = "#FFD60A"
        self.fx_color_btn = QPushButton("Accent")
        self.fx_color_btn.setFixedWidth(74)
        self.fx_color_btn.setToolTip("Pick accent color for headline & photo text labels")
        self._refresh_fx_color_btn()
        self.fx_color_btn.clicked.connect(self._pick_fx_color)
        h_row.addWidget(self.fx_color_btn)
        cust_lay.addLayout(h_row)

        # Conditional Photo Deck & Delivery Panel (shown for revolving/card FX only)
        self.fx_card_panel = QWidget()
        cp_lay = QVBoxLayout(self.fx_card_panel)
        cp_lay.setContentsMargins(0, 2, 0, 0)
        cp_lay.setSpacing(8)

        self.fx_photo_deck = vw.PhotoDeckEditorWidget()
        cp_lay.addWidget(self.fx_photo_deck)

        p_ctrl = QHBoxLayout()
        p_ctrl.setSpacing(6)
        p_ctrl.addWidget(QLabel("Speed:"))
        self.fx_speed_combo = QComboBox()
        self.fx_speed_combo.addItems(["Slow", "Normal", "Fast"])
        self.fx_speed_combo.setCurrentText("Normal")
        p_ctrl.addWidget(self.fx_speed_combo)

        p_ctrl.addWidget(QLabel("Size:"))
        self.fx_size_combo = QComboBox()
        self.fx_size_combo.addItems(["Small", "Medium", "Large"])
        self.fx_size_combo.setCurrentText("Medium")
        p_ctrl.addWidget(self.fx_size_combo)

        p_ctrl.addWidget(QLabel("Edit in:"))
        self.fx_delivery_combo = QComboBox()
        self.fx_delivery_combo.addItem("CapCut Timeline (Editable Photos & Text)", "capcut_layers")
        self.fx_delivery_combo.addItem("Single Baked Video Track", "baked")
        self.fx_delivery_combo.setToolTip("CapCut Timeline puts each photo & text on its own animated track so you can customize everything in CapCut")
        p_ctrl.addWidget(self.fx_delivery_combo, 1)

        self.fx_behind_person_chk = QCheckBox("3D Behind Person")
        self.fx_behind_person_chk.setChecked(True)
        self.fx_behind_person_chk.setToolTip("Photos weave behind your head and in front of your face using auto speaker cutout")
        p_ctrl.addWidget(self.fx_behind_person_chk)
        cp_lay.addLayout(p_ctrl)
        cust_lay.addWidget(self.fx_card_panel)

        # Collapsible Advanced & Multi-Effect Queue (tucked cleanly out of the way by default)
        self.fx_adv_toggle = QToolButton()
        self.fx_adv_toggle.setText("▸ Advanced & Multi-Effect Queue")
        self.fx_adv_toggle.setCheckable(True)
        self.fx_adv_toggle.setChecked(False)
        self.fx_adv_toggle.setStyleSheet(
            "QToolButton { border: none; color: #94A3B8; font-size: 11px; font-weight: 600; padding: 2px 0px; }"
            "QToolButton:hover { color: #F1F5F9; }"
        )
        self.fx_adv_toggle.toggled.connect(self._toggle_fx_advanced)
        cust_lay.addWidget(self.fx_adv_toggle)

        self.fx_adv_panel = QWidget()
        self.fx_adv_panel.setVisible(False)
        adv_lay = QVBoxLayout(self.fx_adv_panel)
        adv_lay.setContentsMargins(0, 4, 0, 0)
        adv_lay.setSpacing(6)

        adv_r1 = QHBoxLayout()
        adv_r1.addWidget(QLabel("Extra Opts:"))
        self.fx_opts = QLineEdit()
        self.fx_opts.setPlaceholderText("Optional key=value (e.g. look=sparkle, grade=moody, zoom=1.4)")
        adv_r1.addWidget(self.fx_opts, 1)

        adv_r1.addWidget(QLabel("Out:"))
        self.fx_width = QComboBox()
        self.fx_width.addItems(["1080p", "2160p (4K)"])
        adv_r1.addWidget(self.fx_width)
        adv_lay.addLayout(adv_r1)

        adv_r2 = QHBoxLayout()
        adv_r2.addWidget(QLabel("Folder:"))
        self.fx_images = QLineEdit()
        self.fx_images.setPlaceholderText("Optional images folder path")
        self.fx_images.textChanged.connect(lambda txt: self.fx_photo_deck.load_folder(txt) if Path(txt.strip()).is_dir() else None)
        adv_r2.addWidget(self.fx_images, 1)
        brw_img_btn = QPushButton("Browse...")
        brw_img_btn.clicked.connect(self._browse_fx_images)
        adv_r2.addWidget(brw_img_btn)

        self.fx_face_sync = QCheckBox("Face-Track")
        self.fx_face_sync.setChecked(True)
        adv_r2.addWidget(self.fx_face_sync)
        self.fx_editable_layers_chk = QCheckBox("Editable Text")
        self.fx_editable_layers_chk.setChecked(True)
        adv_r2.addWidget(self.fx_editable_layers_chk)
        adv_lay.addLayout(adv_r2)

        q_hdr = QHBoxLayout()
        add_fx_btn = QPushButton("+ Add to Queue")
        add_fx_btn.clicked.connect(self._add_fx_to_queue)
        q_hdr.addWidget(add_fx_btn)
        rm_btn = QPushButton("Remove Selected")
        rm_btn.clicked.connect(self._remove_selected_fx)
        q_hdr.addWidget(rm_btn)
        q_hdr.addStretch()
        adv_lay.addLayout(q_hdr)

        self.fx_queue = QListWidget()
        self.fx_queue.setMaximumHeight(82)
        adv_lay.addWidget(self.fx_queue)

        cust_lay.addWidget(self.fx_adv_panel)
        cl_lay.addWidget(cust_card)

        # Hidden until user renders a preview frame
        self.fx_still_label = QLabel()
        self.fx_still_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.fx_still_label.setMaximumHeight(130)
        self.fx_still_label.hide()
        cl_lay.addWidget(self.fx_still_label)

        r3 = QHBoxLayout()
        r3.setSpacing(6)
        still_btn = QPushButton("Preview Frame")
        still_btn.setToolTip("Render 1 fast still image at the effect's midpoint without changing your draft")
        still_btn.clicked.connect(self._preview_fx_still)
        self._draft_action_buttons.append(still_btn)
        r3.addWidget(still_btn)

        fx_vid_btn = QPushButton("▶ Play Preview")
        fx_vid_btn.setToolTip("Render a quick animated video preview with your photos & labels")
        fx_vid_btn.clicked.connect(self._preview_fx_video)
        self._draft_action_buttons.append(fx_vid_btn)
        r3.addWidget(fx_vid_btn)

        clr_fx_btn = QPushButton("Clear FX")
        clr_fx_btn.setToolTip("Remove Studio-added visual/photo/text FX tracks from the CapCut draft")
        clr_fx_btn.clicked.connect(self._clear_claude_fx_tracks)
        self._draft_action_buttons.append(clr_fx_btn)
        r3.addWidget(clr_fx_btn)

        run_fx_btn = QPushButton("Apply to CapCut Timeline")
        run_fx_btn.setObjectName("PrimaryBtn")
        run_fx_btn.clicked.connect(self._apply_effects)
        self._draft_action_buttons.append(run_fx_btn)
        r3.addWidget(run_fx_btn, 1)
        cl_lay.addLayout(r3)

        fx_mode_tabs.addTab(cl_tab, "Visual & Photo FX")

        # ---- Tab 2: CapCut Built-In Effects (kept clean & separated) ----
        cc_tab = QWidget()
        cc_lay = QVBoxLayout(cc_tab)
        cc_lay.setContentsMargins(6, 8, 6, 6)
        cc_lay.setSpacing(8)

        cc_hint = QLabel("Browse CapCut's built-in Face & Scene shaders and add them directly onto an editable CapCut Effect track.")
        cc_hint.setObjectName("Muted")
        cc_hint.setWordWrap(True)
        cc_lay.addWidget(cc_hint)

        self.fx_capcut_gallery = vw.VisualEffectGalleryWidget(show_bookmark=False, show_pinned_filter=False)
        self.fx_capcut_gallery.setMinimumHeight(210)
        self.fx_capcut_gallery.setMaximumHeight(260)
        self.fx_capcut_gallery.itemSelected.connect(self._on_capcut_fx_gallery_selected)
        self.fx_capcut_gallery.itemActivated.connect(lambda _iid, _m: self._add_native_capcut_fx_track())
        cc_lay.addWidget(self.fx_capcut_gallery)

        cc_card = QFrame()
        cc_card.setObjectName("Card")
        cc_cl = QVBoxLayout(cc_card)
        cc_cl.setContentsMargins(10, 8, 10, 10)
        cc_cl.setSpacing(8)

        nat_fx_row = QHBoxLayout()
        nat_fx_row.addWidget(QLabel("CapCut Effect:"))
        self.capcut_native_fx_combo = QComboBox()
        self.capcut_native_fx_combo.addItems(list(ops.FREE_CAPCUT_NATIVE_EFFECTS.keys()))
        self.capcut_native_fx_combo.setToolTip("Free CapCut built-in Face/Character-Tracked & Scene effects")
        nat_fx_row.addWidget(self.capcut_native_fx_combo, 1)
        cc_cl.addLayout(nat_fx_row)

        cc_time_row = QHBoxLayout()
        cc_time_row.addWidget(QLabel("Start:"))
        self.cc_fx_start = QDoubleSpinBox()
        self.cc_fx_start.setRange(0.0, 3600.0)
        self.cc_fx_start.setSuffix(" s")
        self.cc_fx_start.setValue(self.fx_start.value())
        self.cc_fx_start.valueChanged.connect(lambda v: self.fx_start.setValue(v) if abs(self.fx_start.value() - v) > 1e-3 else None)
        self.fx_start.valueChanged.connect(lambda v: self.cc_fx_start.setValue(v) if abs(self.cc_fx_start.value() - v) > 1e-3 else None)
        cc_time_row.addWidget(self.cc_fx_start)

        cc_time_row.addWidget(QLabel("End:"))
        self.cc_fx_end = QDoubleSpinBox()
        self.cc_fx_end.setRange(0.1, 3600.0)
        self.cc_fx_end.setSuffix(" s")
        self.cc_fx_end.setValue(self.fx_end.value())
        self.cc_fx_end.valueChanged.connect(lambda v: self.fx_end.setValue(v) if abs(self.fx_end.value() - v) > 1e-3 else None)
        self.fx_end.valueChanged.connect(lambda v: self.cc_fx_end.setValue(v) if abs(self.cc_fx_end.value() - v) > 1e-3 else None)
        cc_time_row.addWidget(self.cc_fx_end)
        cc_time_row.addStretch()

        clr_nat_fx_btn = QPushButton("Clear CapCut FX")
        clr_nat_fx_btn.clicked.connect(self._clear_native_capcut_fx)
        self._draft_action_buttons.append(clr_nat_fx_btn)
        cc_time_row.addWidget(clr_nat_fx_btn)

        add_nat_fx_btn = QPushButton("+ Add CapCut Effect")
        add_nat_fx_btn.setObjectName("PrimaryBtn")
        add_nat_fx_btn.clicked.connect(self._add_native_capcut_fx_track)
        self._draft_action_buttons.append(add_nat_fx_btn)
        cc_time_row.addWidget(add_nat_fx_btn)
        cc_cl.addLayout(cc_time_row)

        cc_lay.addWidget(cc_card)
        cc_lay.addStretch(1)
        fx_mode_tabs.addTab(cc_tab, "CapCut Built-In FX")

        return w

    def _build_sfx_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        title = QLabel("Sound Library — Trendy Custom SFX Folders, Bookmarks & Timeline Binder")
        title.setObjectName("SectionTitle")
        lay.addWidget(title)

        cust_row = QHBoxLayout()
        imp_sfx_btn = QPushButton("+ Import Trendy SFX Folder...")
        imp_sfx_btn.setObjectName("PrimaryBtn")
        imp_sfx_btn.setToolTip("Mount your own folder of trendy .wav/.mp3/.m4a/.ogg sound effects permanently")
        imp_sfx_btn.clicked.connect(self._import_custom_sfx_folder_dialog)
        cust_row.addWidget(imp_sfx_btn)

        self.sfx_hide_legacy_chk = QCheckBox("Hide Legacy SFX Kit")
        self.sfx_hide_legacy_chk.setToolTip("Show ONLY your imported Trendy SFX folders (hiding older default SFX Kit sounds)")
        self.sfx_hide_legacy_chk.toggled.connect(lambda _: self._reload_sfx_library())
        cust_row.addWidget(self.sfx_hide_legacy_chk)
        cust_row.addStretch()
        lay.addLayout(cust_row)

        pin_row = QHBoxLayout()
        self.sfx_bookmark_btn = QPushButton("★ Star Selected")
        self.sfx_bookmark_btn.clicked.connect(self._toggle_selected_sfx_bookmark)
        pin_row.addWidget(self.sfx_bookmark_btn)

        self.sfx_pin_only_chk = QCheckBox("★ Starred Only")
        self.sfx_pin_only_chk.toggled.connect(lambda _: self._filter_sfx_list())
        pin_row.addWidget(self.sfx_pin_only_chk)

        pin_cap_btn = QPushButton("Pin Default Caption SFX")
        pin_cap_btn.clicked.connect(lambda: self._pin_selected_sfx_slot("caption_sfx"))
        pin_row.addWidget(pin_cap_btn)

        pin_tr_btn = QPushButton("Pin Default Cut SFX")
        pin_tr_btn.clicked.connect(lambda: self._pin_selected_sfx_slot("transition_sfx"))
        pin_row.addWidget(pin_tr_btn)

        self.sfx_pin_auto_chk = QCheckBox("Always Apply Caption SFX")
        self.sfx_pin_auto_chk.setToolTip("Automatically attach your pinned Caption SFX whenever applying TS Caps")
        self.sfx_pin_auto_chk.toggled.connect(self._on_pinned_sfx_auto_toggled)
        pin_row.addWidget(self.sfx_pin_auto_chk)
        lay.addLayout(pin_row)

        self.sfx_pin_lbl = QLabel("Pinned: Caption=pop-small-in · Cut=whoosh-fast-soft")
        self.sfx_pin_lbl.setObjectName("Muted")
        lay.addWidget(self.sfx_pin_lbl)

        self.sfx_browser_stack = QStackedWidget()

        # Page 0: Category Navbar Folders
        cat_page = QWidget()
        cat_lay = QVBoxLayout(cat_page)
        cat_lay.setContentsMargins(0, 0, 0, 0)
        cat_lay.setSpacing(4)
        cat_hint = QLabel("Click a category below to browse & preview its sound effects:")
        cat_hint.setObjectName("Muted")
        cat_lay.addWidget(cat_hint)
        self.sfx_cat_list = QListWidget()
        self.sfx_cat_list.setMinimumHeight(135)
        self.sfx_cat_list.itemClicked.connect(self._open_sfx_category_item)
        cat_lay.addWidget(self.sfx_cat_list)
        self.sfx_browser_stack.addWidget(cat_page)

        # Page 1: Sounds in Selected Category with Back Navbar
        snd_page = QWidget()
        snd_lay = QVBoxLayout(snd_page)
        snd_lay.setContentsMargins(0, 0, 0, 0)
        snd_lay.setSpacing(5)

        nav = QHBoxLayout()
        self.sfx_back_btn = QPushButton("← Categories")
        self.sfx_back_btn.clicked.connect(lambda: self.sfx_browser_stack.setCurrentIndex(0))
        nav.addWidget(self.sfx_back_btn)

        self.sfx_cat = QComboBox()
        self.sfx_cat.addItem("all")
        self.sfx_cat.currentTextChanged.connect(self._filter_sfx_list)
        nav.addWidget(self.sfx_cat)

        self.sfx_search = QLineEdit()
        self.sfx_search.setPlaceholderText("Filter sounds...")
        self.sfx_search.textChanged.connect(self._filter_sfx_list)
        nav.addWidget(self.sfx_search, 1)
        snd_lay.addLayout(nav)

        self.sfx_visual_gallery = vw.VisualEffectGalleryWidget(show_bookmark=True, show_pinned_filter=False)
        self.sfx_visual_gallery.setMinimumHeight(140)
        self.sfx_visual_gallery.setMaximumHeight(175)
        self.sfx_visual_gallery.itemSelected.connect(self._on_sfx_gallery_selected)
        self.sfx_visual_gallery.itemActivated.connect(self._on_sfx_gallery_activated)
        snd_lay.addWidget(self.sfx_visual_gallery)

        self.sfx_list = QListWidget()
        self.sfx_list.setMinimumHeight(88)
        snd_lay.addWidget(self.sfx_list)

        act = QHBoxLayout()
        play_btn = QPushButton("▶ Preview WAV")
        play_btn.clicked.connect(self._preview_selected_sfx)
        act.addWidget(play_btn)

        act.addWidget(QLabel("At (s):"))
        self.sfx_time = QDoubleSpinBox()
        self.sfx_time.setRange(0.0, 3600.0)
        self.sfx_time.setValue(1.0)
        act.addWidget(self.sfx_time)

        place_btn = QPushButton("Place at Time")
        place_btn.setObjectName("PrimaryBtn")
        place_btn.clicked.connect(self._place_selected_sfx)
        self._draft_action_buttons.append(place_btn)
        act.addWidget(place_btn)
        snd_lay.addLayout(act)
        self.sfx_browser_stack.addWidget(snd_page)

        lay.addWidget(self.sfx_browser_stack)

        # Timeline Event Binder (Cuts, Zooms, Captions, Effects)
        evt_hdr = QHBoxLayout()
        evt_hdr.addWidget(QLabel("Events:"))
        self.sfx_evt_filter = QComboBox()
        self.sfx_evt_filter.addItems(["All Events", "Cut", "Zoom", "Caption", "Effect"])
        self.sfx_evt_filter.currentTextChanged.connect(self._refresh_sfx_events)
        evt_hdr.addWidget(self.sfx_evt_filter)

        evt_hdr.addWidget(QLabel("Tone:"))
        self.sfx_tone = QComboBox()
        self.sfx_tone.addItems(["Bold", "Clean", "Casual", "Playful", "Tender"])
        self.sfx_tone.setToolTip("tscaps-editor Tone budget & palette: caps SFX/30s, keeps >=2.0s spacing, and skips plain speaker cuts")
        evt_hdr.addWidget(self.sfx_tone)

        ref_evt_btn = QPushButton("↻ Refresh Events")
        ref_evt_btn.clicked.connect(self._refresh_sfx_events)
        self._draft_action_buttons.append(ref_evt_btn)
        evt_hdr.addWidget(ref_evt_btn)
        lay.addLayout(evt_hdr)

        self.sfx_evt_list = QListWidget()
        self.sfx_evt_list.setMinimumHeight(95)
        lay.addWidget(self.sfx_evt_list)

        auto_row = QHBoxLayout()
        bind_btn = QPushButton("Apply Sound to Checked Events")
        bind_btn.setObjectName("PrimaryBtn")
        bind_btn.clicked.connect(self._bind_sfx_to_checked_events)
        self._draft_action_buttons.append(bind_btn)
        auto_row.addWidget(bind_btn)

        auto_score_btn = QPushButton("Auto-Score Whole Video")
        auto_score_btn.setToolTip("Match Cuts, Zooms & Effects automatically from SFX Kit")
        auto_score_btn.clicked.connect(self._auto_score_whole_video_sfx)
        self._draft_action_buttons.append(auto_score_btn)
        auto_row.addWidget(auto_score_btn)

        clr_sfx_btn = QPushButton("Clear SFX")
        clr_sfx_btn.clicked.connect(self._clear_sfx)
        self._draft_action_buttons.append(clr_sfx_btn)
        auto_row.addWidget(clr_sfx_btn)

        prev_sfx_btn = QPushButton("▶ Preview SFX Mix")
        prev_sfx_btn.setToolTip("Hear & watch 5s/10s/15s of your video with planned SFX Cuts/Zooms/Captions mixed in")
        prev_sfx_btn.clicked.connect(self._preview_sfx_cuts_mix)
        self._draft_action_buttons.append(prev_sfx_btn)
        auto_row.addWidget(prev_sfx_btn)
        lay.addLayout(auto_row)
        return w

    def _build_tscaps_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        title = QLabel("TS Caps — Hover-Loop Visual Presets, Cue Overrides & Clone Packs")
        title.setObjectName("SectionTitle")
        lay.addWidget(title)

        tabs = QTabWidget()

        # Sub-tab 1: Visual Loop Gallery (Zero-wait hover & arrow-key loops for Presets + Spatial Perspectives)
        gal_w = QWidget()
        gal_lay = QVBoxLayout(gal_w)
        gal_lay.setSpacing(6)
        gal_hint = QLabel("Hover or use Up/Down/Left/Right keys on any tile to preview instantly (no render delay). Click to select.")
        gal_hint.setObjectName("Muted")
        gal_lay.addWidget(gal_hint)
        self.cap_preset_gallery = vw.VisualEffectGalleryWidget(show_bookmark=False, show_pinned_filter=False)
        self.cap_preset_gallery.setMinimumHeight(195)
        self.cap_preset_gallery.setMaximumHeight(240)
        self.cap_preset_gallery.itemSelected.connect(self._on_cap_gallery_selected)
        gal_lay.addWidget(self.cap_preset_gallery)
        tabs.addTab(gal_w, "Visual Loop Gallery")

        # Sub-tab 1: Segmentation & Editable SRT Table
        seg_w = QWidget()
        seg_lay = QVBoxLayout(seg_w)
        seg_lay.setSpacing(6)

        r1 = QHBoxLayout()
        load_srt_btn = QPushButton("Load .SRT...")
        load_srt_btn.clicked.connect(self._load_srt_dialog)
        r1.addWidget(load_srt_btn)

        gen_srt_btn = QPushButton("Whisper Transcribe")
        gen_srt_btn.clicked.connect(self._transcribe_for_captions)
        self._draft_action_buttons.append(gen_srt_btn)
        r1.addWidget(gen_srt_btn)

        reseg_btn = QPushButton("Re-Segment Words")
        reseg_btn.setToolTip("Regroup cached Whisper words using Words/Line below (instant)")
        reseg_btn.clicked.connect(self._resegment_captions)
        r1.addWidget(reseg_btn)

        exp_srt_btn = QPushButton("Export .SRT...")
        exp_srt_btn.clicked.connect(self._export_srt_dialog)
        r1.addWidget(exp_srt_btn)
        seg_lay.addLayout(r1)

        r_seg = QHBoxLayout()
        r_seg.addWidget(QLabel("Words / line:"))
        self.cap_words_per_seg = QSpinBox()
        self.cap_words_per_seg.setRange(1, 12)
        self.cap_words_per_seg.setValue(3)
        r_seg.addWidget(self.cap_words_per_seg)

        r_seg.addWidget(QLabel("Max dur (s):"))
        self.cap_max_dur = QDoubleSpinBox()
        self.cap_max_dur.setRange(0.4, 8.0)
        self.cap_max_dur.setSingleStep(0.2)
        self.cap_max_dur.setValue(1.8)
        self.cap_max_dur.setToolTip("Maximum seconds a single caption cue stays on screen before breaking")
        r_seg.addWidget(self.cap_max_dur)

        r_seg.addWidget(QLabel("Pause gap (s):"))
        self.cap_pause_gap = QDoubleSpinBox()
        self.cap_pause_gap.setRange(0.1, 2.0)
        self.cap_pause_gap.setSingleStep(0.05)
        self.cap_pause_gap.setValue(0.35)
        self.cap_pause_gap.setToolTip("Speech pause gap (seconds) that forces a new caption cue")
        r_seg.addWidget(self.cap_pause_gap)
        r_seg.addStretch()
        seg_lay.addLayout(r_seg)

        self.cap_box_list = QListWidget()
        self.cap_box_list.setMinimumHeight(135)
        self.cap_box_list.setSpacing(4)
        self.cap_box_list.setStyleSheet(
            "QListWidget::item { background-color: #1A1E29; border: 1px solid #2B3345; border-radius: 6px; padding: 6px 8px; margin: 1px 2px; }"
            "QListWidget::item:selected { background-color: #162B40; border: 1.5px solid #38BDF8; }"
        )
        self.cap_box_list.currentRowChanged.connect(self._on_cap_box_selected)
        seg_lay.addWidget(self.cap_box_list)

        box_edit = QHBoxLayout()
        self.cap_box_start = QDoubleSpinBox()
        self.cap_box_start.setRange(0.0, 3600.0)
        self.cap_box_start.setPrefix("Start ")
        box_edit.addWidget(self.cap_box_start)
        self.cap_box_end = QDoubleSpinBox()
        self.cap_box_end.setRange(0.1, 3600.0)
        self.cap_box_end.setPrefix("End ")
        box_edit.addWidget(self.cap_box_end)
        self.cap_box_text = QLineEdit()
        self.cap_box_text.setPlaceholderText("Click any caption box above to edit text here...")
        box_edit.addWidget(self.cap_box_text, 1)
        upd_box_btn = QPushButton("Save Box")
        upd_box_btn.clicked.connect(self._save_selected_cap_box)
        box_edit.addWidget(upd_box_btn)
        self.cap_show_table_chk = QCheckBox("Table View")
        self.cap_show_table_chk.setChecked(False)
        box_edit.addWidget(self.cap_show_table_chk)
        seg_lay.addLayout(box_edit)

        self.srt_table = QTableWidget(0, 3)
        self.srt_table.setHorizontalHeaderLabels(["Start (s)", "End (s)", "Caption Text (editable)"])
        self.srt_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.srt_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.srt_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.srt_table.setMinimumHeight(115)
        self.srt_table.setVisible(False)
        self.cap_show_table_chk.toggled.connect(self.srt_table.setVisible)
        seg_lay.addWidget(self.srt_table)

        t_tools = QHBoxLayout()
        add_row_btn = QPushButton("+ Cue")
        add_row_btn.clicked.connect(self._add_srt_row)
        t_tools.addWidget(add_row_btn)

        del_row_btn = QPushButton("- Del")
        del_row_btn.clicked.connect(self._delete_srt_row)
        t_tools.addWidget(del_row_btn)

        split_btn = QPushButton("Split Cue")
        split_btn.clicked.connect(self._split_srt_row)
        t_tools.addWidget(split_btn)

        merge_btn = QPushButton("Merge Next")
        merge_btn.clicked.connect(self._merge_srt_row)
        t_tools.addWidget(merge_btn)

        t_tools.addWidget(QLabel("Shift(s):"))
        self.srt_shift_sec = QDoubleSpinBox()
        self.srt_shift_sec.setRange(-60.0, 60.0)
        self.srt_shift_sec.setSingleStep(0.1)
        self.srt_shift_sec.setValue(0.0)
        t_tools.addWidget(self.srt_shift_sec)
        shift_btn = QPushButton("Shift All")
        shift_btn.clicked.connect(self._shift_srt_timings)
        t_tools.addWidget(shift_btn)
        seg_lay.addLayout(t_tools)
        tabs.addTab(seg_w, "SRT & Segments")

        # Sub-tab 2: Raw SRT Strategy Editor
        raw_w = QWidget()
        raw_lay = QVBoxLayout(raw_w)
        raw_lay.setSpacing(6)
        self.raw_srt_edit = QPlainTextEdit()
        self.raw_srt_edit.setPlaceholderText("1\n00:00:00,200 --> 00:00:01,500\nYour caption text here")
        self.raw_srt_edit.setStyleSheet("font-family: Consolas; font-size: 11px;")
        self.raw_srt_edit.setMinimumHeight(175)
        raw_lay.addWidget(self.raw_srt_edit)

        raw_btns = QHBoxLayout()
        from_tbl_btn = QPushButton("Load From Table → Raw SRT")
        from_tbl_btn.clicked.connect(self._sync_table_to_raw_srt)
        raw_btns.addWidget(from_tbl_btn)
        to_tbl_btn = QPushButton("Apply Raw SRT → Table")
        to_tbl_btn.setObjectName("PrimaryBtn")
        to_tbl_btn.clicked.connect(self._sync_raw_srt_to_table)
        raw_btns.addWidget(to_tbl_btn)
        raw_btns.addStretch()
        raw_lay.addLayout(raw_btns)
        tabs.addTab(raw_w, "Raw .SRT Editor")

        # Sub-tab 3: Style & Clone CapCut Caption Template
        sty_w = QWidget()
        sty_lay = QVBoxLayout(sty_w)
        sty_lay.setSpacing(6)

        hex_rx = QRegularExpressionValidator(QRegularExpression(r"^#?[0-9A-Fa-f]{0,6}$"), self)

        self.cap_preview = CaptionPreviewWidget()
        sty_lay.addWidget(self.cap_preview)

        mode_row = QHBoxLayout()
        self.cap_mode_preset = QRadioButton("Built-in Preset")
        self.cap_mode_clone = QRadioButton("Clone Your CapCut Draft Style")
        self.cap_mode_preset.setChecked(True)
        self.cap_mode_preset.toggled.connect(self._sync_dependent_controls)
        self.cap_mode_clone.toggled.connect(self._sync_dependent_controls)
        mode_row.addWidget(self.cap_mode_preset)
        mode_row.addWidget(self.cap_mode_clone)
        mode_row.addStretch()
        self.cap_motion_btn = QPushButton("▶ Preview Motion")
        self.cap_motion_btn.clicked.connect(lambda: self._update_caption_preview(animate=True))
        mode_row.addWidget(self.cap_motion_btn)

        cap_adv_btn = QPushButton("⚙ Numbers")
        cap_adv_btn.setCheckable(True)
        cap_adv_btn.setChecked(False)
        mode_row.addWidget(cap_adv_btn)
        sty_lay.addLayout(mode_row)

        # Quick interactive front-and-center controls
        nat_row = QHBoxLayout()
        nat_row.addWidget(QLabel("Perspective:"))
        self.cap_body_mode = QComboBox()
        self.cap_body_mode.addItems(list(bt.SPATIAL_MODES))
        self.cap_body_mode.setToolTip("Spatial anchor / perspective relative to speaker, hand, empty space, custom point, or behind subject cutout")
        nat_row.addWidget(self.cap_body_mode)

        pick_cap_pt_btn = QPushButton("📍 Pick Point on Video")
        pick_cap_pt_btn.setToolTip("Click directly on the video frame in Studio Monitor to set your Custom Origin (X, Y)")
        pick_cap_pt_btn.clicked.connect(self._activate_pick_point_mode)
        nat_row.addWidget(pick_cap_pt_btn)

        self.cap_word_pop = QCheckBox("1 Word / Clip")
        self.cap_word_pop.setChecked(False)
        self.cap_word_pop.setToolTip("Explode each cue into rapid single-word animated clips on the CapCut track")
        nat_row.addWidget(self.cap_word_pop)

        self.cap_inline_hl = QCheckBox("Inline Words")
        self.cap_inline_hl.setChecked(True)
        self.cap_inline_hl.setToolTip("Highlight keywords/numbers inline inside multi-word lines instead of coloring the whole line")
        self.cap_inline_hl.toggled.connect(lambda _: self._update_caption_preview(animate=False))
        nat_row.addWidget(self.cap_inline_hl)
        sty_lay.addLayout(nat_row)

        p_row = QHBoxLayout()
        p_row.addWidget(QLabel("Preset:"))
        prev_p_btn = QPushButton("◀")
        prev_p_btn.setFixedWidth(28)
        prev_p_btn.clicked.connect(lambda: self._step_caption_preset(-1))
        p_row.addWidget(prev_p_btn)
        self.cap_preset = QComboBox()
        self.cap_preset.addItems(list(ops.CAPTION_PRESETS.keys()))
        self.cap_preset.currentTextChanged.connect(lambda _: self._update_caption_preview(animate=True))
        p_row.addWidget(self.cap_preset, 1)
        next_p_btn = QPushButton("▶")
        next_p_btn.setFixedWidth(28)
        next_p_btn.clicked.connect(lambda: self._step_caption_preset(1))
        p_row.addWidget(next_p_btn)
        sty_lay.addLayout(p_row)

        cl_row1 = QHBoxLayout()
        cl_row1.addWidget(QLabel("Style Draft:"))
        self.tpl_draft_combo = QComboBox()
        self.tpl_draft_combo.currentIndexChanged.connect(self._refresh_template_clips)
        cl_row1.addWidget(self.tpl_draft_combo, 1)
        ref_tpl_btn = QPushButton("↻")
        ref_tpl_btn.setFixedWidth(28)
        ref_tpl_btn.clicked.connect(self._refresh_template_clips)
        cl_row1.addWidget(ref_tpl_btn)
        self.clone_copy_motion_chk = QCheckBox("Copy Exact CapCut Motion & Keyframes")
        self.clone_copy_motion_chk.setChecked(True)
        self.clone_copy_motion_chk.setToolTip("Preserve custom CapCut In/Out/Loop animations, Keyframes, Speed Graphs & Effects (★ marks animated clips)")
        cl_row1.addWidget(self.clone_copy_motion_chk)
        self.clone_behind_subj_chk = QCheckBox("Behind Subject Cutout (Clone)")
        self.clone_behind_subj_chk.setToolTip("Layer foreground person video above Cloned CapCut Template captions for between-layer pop-out")
        cl_row1.addWidget(self.clone_behind_subj_chk)
        sty_lay.addLayout(cl_row1)

        cl_row2 = QHBoxLayout()
        cl_row2.addWidget(QLabel("Animated Clip:"))
        self.tpl_clip_combo = QComboBox()
        self.tpl_clip_combo.currentIndexChanged.connect(lambda _: self._update_caption_preview(animate=True))
        cl_row2.addWidget(self.tpl_clip_combo, 1)
        cl_row2.addWidget(QLabel("Highlight Clip:"))
        self.tpl_hl_combo = QComboBox()
        self.tpl_hl_combo.currentIndexChanged.connect(lambda _: self._update_caption_preview(animate=False))
        cl_row2.addWidget(self.tpl_hl_combo, 1)
        prev_clone_btn = QPushButton("▶ Preview Clone")
        prev_clone_btn.setToolTip("Render 5s/10s/15s proxy video of cloned template animations, keyframes, glow, behind-subject & origin point")
        prev_clone_btn.clicked.connect(self._preview_clone_template_video)
        self._draft_action_buttons.append(prev_clone_btn)
        cl_row2.addWidget(prev_clone_btn)
        sty_lay.addLayout(cl_row2)

        pack_row = QHBoxLayout()
        pack_row.addWidget(QLabel("Clone Pack:"))
        self.clone_pack_combo = QComboBox()
        pack_row.addWidget(self.clone_pack_combo, 1)
        save_pack_btn = QPushButton("Extract Multi-Clip Pack...")
        save_pack_btn.setToolTip("Save repeating multi-caption beat styles & CapCut animations as a reusable .clonetpl.json pack")
        save_pack_btn.clicked.connect(self._save_clone_pack_dialog)
        pack_row.addWidget(save_pack_btn)
        app_pack_btn = QPushButton("Apply Pack")
        app_pack_btn.clicked.connect(self._apply_selected_clone_pack)
        self._draft_action_buttons.append(app_pack_btn)
        pack_row.addWidget(app_pack_btn)
        sty_lay.addLayout(pack_row)

        # Collapsible Fine-Tune Numbers & Colors Drawer
        self.cap_adv_box = QWidget()
        cap_adv_lay = QVBoxLayout(self.cap_adv_box)
        cap_adv_lay.setContentsMargins(0, 0, 0, 0)
        cap_adv_lay.setSpacing(4)

        f_row = QHBoxLayout()
        f_row.addWidget(QLabel("Font:"))
        self.cap_font_combo = QComboBox()
        self.cap_font_combo.addItem("(Preset Default)", "")
        self.cap_font_combo.currentIndexChanged.connect(lambda _: self._update_caption_preview(animate=False))
        f_row.addWidget(self.cap_font_combo, 1)

        f_row.addWidget(QLabel("HL Font:"))
        self.cap_hl_font_combo = QComboBox()
        self.cap_hl_font_combo.addItem("(Same as Base)", "")
        self.cap_hl_font_combo.currentIndexChanged.connect(lambda _: self._update_caption_preview(animate=False))
        f_row.addWidget(self.cap_hl_font_combo, 1)

        f_row.addWidget(QLabel("Anim:"))
        self.cap_anim_combo = QComboBox()
        self.cap_anim_combo.addItems(["(Preset Default)", "pop-in", "snap-in", "slam-in", "wobble-in", "rise-in", "slide-in", "scale-in", "fade-in", "none"])
        self.cap_anim_combo.currentTextChanged.connect(lambda _: self._update_caption_preview(animate=True))
        f_row.addWidget(self.cap_anim_combo)
        cap_adv_lay.addLayout(f_row)

        wf_row = QHBoxLayout()
        wf_row.addWidget(QLabel("Word Fonts:"))
        self.cap_word_fonts = QLineEdit()
        self.cap_word_fonts.setPlaceholderText("e.g. viral=PermanentMarker-Regular, #1=SpaceMono-Bold (per-word font overrides)")
        self.cap_word_fonts.setToolTip("Comma pairs word=FontName or #wordIndex=FontName to give individual words custom fonts")
        self.cap_word_fonts.textChanged.connect(lambda _: self._update_caption_preview(animate=False))
        wf_row.addWidget(self.cap_word_fonts, 1)
        add_wf_btn = QPushButton("+ Bind HL Font to Word")
        add_wf_btn.setToolTip("Assign the selected HL Font to a specific word or #wordIndex")
        add_wf_btn.clicked.connect(self._bind_word_font_dialog)
        wf_row.addWidget(add_wf_btn)
        cap_adv_lay.addLayout(wf_row)

        nat2_row = QHBoxLayout()
        nat2_row.addWidget(QLabel("Intro:"))
        self.cap_native_intro = QComboBox()
        intro_items = list(ops.FREE_CAPCUT_TEXT_INTROS.keys())
        for disp, _m in cat.list_all_free_text_intros():
            if disp not in intro_items:
                intro_items.append(disp)
        self.cap_native_intro.addItems(intro_items)
        nat2_row.addWidget(self.cap_native_intro, 1)

        nat2_row.addWidget(QLabel("Outro:"))
        self.cap_native_outro = QComboBox()
        outro_items = list(ops.FREE_CAPCUT_TEXT_OUTROS.keys())
        for disp, _m in cat.list_all_free_text_outros():
            if disp not in outro_items:
                outro_items.append(disp)
        self.cap_native_outro.addItems(outro_items)
        nat2_row.addWidget(self.cap_native_outro)

        nat2_row.addWidget(QLabel("Loop:"))
        self.cap_native_loop = QComboBox()
        loop_items = list(ops.FREE_CAPCUT_TEXT_LOOPS.keys())
        for disp, _m in cat.list_all_free_text_loops():
            if disp not in loop_items:
                loop_items.append(disp)
        self.cap_native_loop.addItems(loop_items)
        nat2_row.addWidget(self.cap_native_loop)
        cap_adv_lay.addLayout(nat2_row)

        sp_row = QHBoxLayout()
        sp_row.addWidget(QLabel("Fallback:"))
        self.cap_fallback_mode = QComboBox()
        self.cap_fallback_mode.addItems(["empty_space", "standard_overlay", "mouth_origin"])
        self.cap_fallback_mode.setToolTip("Automatic fallback perspective when hand/face landmark isn't visible in the clip")
        sp_row.addWidget(self.cap_fallback_mode)

        sp_row.addWidget(QLabel("Origin X:"))
        self.cap_origin_x = QDoubleSpinBox()
        self.cap_origin_x.setRange(-0.90, 0.90)
        self.cap_origin_x.setSingleStep(0.05)
        self.cap_origin_x.setValue(0.0)
        self.cap_origin_x.setToolTip("Custom start X (-0.9 left to +0.9 right) when using 'custom_point' or Clone pop-out")
        sp_row.addWidget(self.cap_origin_x)

        sp_row.addWidget(QLabel("Y:"))
        self.cap_origin_y = QDoubleSpinBox()
        self.cap_origin_y.setRange(-0.90, 0.90)
        self.cap_origin_y.setSingleStep(0.05)
        self.cap_origin_y.setValue(-0.25)
        sp_row.addWidget(self.cap_origin_y)
        sp_row.addStretch()
        cap_adv_lay.addLayout(sp_row)

        hl_row = QHBoxLayout()
        self.cap_hl_enabled = QCheckBox("Keyword Highlight:")
        self.cap_hl_enabled.setChecked(True)
        self.cap_hl_enabled.toggled.connect(self._sync_dependent_controls)
        hl_row.addWidget(self.cap_hl_enabled)
        self.cap_hl_keywords = QLineEdit("capcut, ai, viral, secret, free")
        self.cap_hl_keywords.setPlaceholderText("Comma keywords")
        hl_row.addWidget(self.cap_hl_keywords, 1)
        self.cap_hl_numbers = QCheckBox("123/%")
        self.cap_hl_numbers.setChecked(True)
        hl_row.addWidget(self.cap_hl_numbers)
        self.cap_hl_caps = QCheckBox("CAPS")
        self.cap_hl_caps.setChecked(True)
        hl_row.addWidget(self.cap_hl_caps)
        self.cap_hl_color = QLineEdit("#FFD60A")
        self.cap_hl_color.setValidator(hex_rx)
        self.cap_hl_color.setToolTip("Highlight text hex color (#RRGGBB)")
        self.cap_hl_color.setMaximumWidth(68)
        hl_row.addWidget(self.cap_hl_color)
        self.cap_hl_scale = QDoubleSpinBox()
        self.cap_hl_scale.setRange(0.9, 2.0)
        self.cap_hl_scale.setSingleStep(0.05)
        self.cap_hl_scale.setValue(1.18)
        self.cap_hl_scale.setSuffix("x")
        hl_row.addWidget(self.cap_hl_scale)
        cap_adv_lay.addLayout(hl_row)

        ov_row = QHBoxLayout()
        self.ov_size_chk = QCheckBox("Size:")
        self.ov_size_chk.toggled.connect(self._sync_dependent_controls)
        ov_row.addWidget(self.ov_size_chk)
        self.ov_size = QDoubleSpinBox()
        self.ov_size.setRange(2.0, 30.0)
        self.ov_size.setValue(9.0)
        ov_row.addWidget(self.ov_size)

        self.ov_y_chk = QCheckBox("Y-Pos:")
        self.ov_y_chk.toggled.connect(self._sync_dependent_controls)
        ov_row.addWidget(self.ov_y_chk)
        self.ov_y = QDoubleSpinBox()
        self.ov_y.setRange(-1.0, 1.0)
        self.ov_y.setSingleStep(0.05)
        self.ov_y.setValue(-0.50)
        self.ov_y.setToolTip("Vertical caption position (-1.0 bottom edge, 0.0 center, +1.0 top edge)")
        ov_row.addWidget(self.ov_y)

        self.ov_col_chk = QCheckBox("Color:")
        self.ov_col_chk.toggled.connect(self._sync_dependent_controls)
        ov_row.addWidget(self.ov_col_chk)
        self.ov_col = QLineEdit("#FFFFFF")
        self.ov_col.setValidator(hex_rx)
        self.ov_col.setToolTip("Override caption text hex color (#RRGGBB)")
        self.ov_col.setMaximumWidth(70)
        ov_row.addWidget(self.ov_col)

        ov_row.addWidget(QLabel("Glow:"))
        self.cap_glow_hex = QLineEdit("")
        self.cap_glow_hex.setValidator(hex_rx)
        self.cap_glow_hex.setPlaceholderText("none")
        self.cap_glow_hex.setToolTip("Optional outer neon glow hex (#00E5FF) using CapCut TextShadow diffuse glow")
        self.cap_glow_hex.setMaximumWidth(64)
        self.cap_glow_hex.textChanged.connect(lambda _: self._update_caption_preview(animate=False))
        ov_row.addWidget(self.cap_glow_hex)
        cap_adv_lay.addLayout(ov_row)
        self.cap_adv_box.setVisible(False)
        cap_adv_btn.toggled.connect(self.cap_adv_box.setVisible)
        sty_lay.addWidget(self.cap_adv_box)

        self.cap_hl_enabled.toggled.connect(lambda _: self._update_caption_preview(animate=False))
        self.cap_hl_keywords.textChanged.connect(lambda _: self._update_caption_preview(animate=False))
        self.cap_hl_numbers.toggled.connect(lambda _: self._update_caption_preview(animate=False))
        self.cap_hl_caps.toggled.connect(lambda _: self._update_caption_preview(animate=False))
        self.cap_hl_color.textChanged.connect(lambda _: self._update_caption_preview(animate=False))
        self.cap_hl_scale.valueChanged.connect(lambda _: self._update_caption_preview(animate=False))
        self.ov_size_chk.toggled.connect(lambda _: self._update_caption_preview(animate=False))
        self.ov_size.valueChanged.connect(lambda _: self._update_caption_preview(animate=False))
        self.ov_y_chk.toggled.connect(lambda _: self._update_caption_preview(animate=False))
        self.ov_y.valueChanged.connect(lambda _: self._update_caption_preview(animate=False))
        self.ov_col_chk.toggled.connect(lambda _: self._update_caption_preview(animate=False))
        self.ov_col.textChanged.connect(lambda _: self._update_caption_preview(animate=False))
        self._update_caption_preview(animate=False)

        tabs.addTab(sty_w, "Style & Clone Template")

        # Sub-tab: Per-Cue Overrides (Cue-by-Cue Perspective, Origin X/Y & Color)
        ovr_w = QWidget()
        ovr_lay = QVBoxLayout(ovr_w)
        ovr_lay.setSpacing(6)
        ovr_top = QHBoxLayout()
        ovr_lbl = QLabel("Customize Perspective / Origin / Color per caption cue (blank = inherit global setting):")
        ovr_lbl.setObjectName("Muted")
        ovr_top.addWidget(ovr_lbl, 1)
        sync_cue_btn = QPushButton("Sync Cues from SRT")
        sync_cue_btn.clicked.connect(self._sync_cue_override_rows)
        ovr_top.addWidget(sync_cue_btn)
        ovr_lay.addLayout(ovr_top)

        self.cap_cue_table = QTableWidget(0, 5)
        self.cap_cue_table.setHorizontalHeaderLabels(["Cue #", "Text", "Perspective (optional)", "Origin (x,y)", "Color #Hex"])
        self.cap_cue_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.cap_cue_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.cap_cue_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.cap_cue_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.cap_cue_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.cap_cue_table.setMinimumHeight(140)
        ovr_lay.addWidget(self.cap_cue_table)
        tabs.addTab(ovr_w, "Cue Overrides")
        lay.addWidget(tabs)

        r3 = QHBoxLayout()
        apply_cap_btn = QPushButton("Apply Editable Captions to CapCut")
        apply_cap_btn.setObjectName("PrimaryBtn")
        apply_cap_btn.clicked.connect(self._apply_captions)
        self._draft_action_buttons.append(apply_cap_btn)
        r3.addWidget(apply_cap_btn)

        prev_cap_vid_btn = QPushButton("▶ Preview Video")
        prev_cap_vid_btn.setToolTip("Render 5s/10s/15s video with animated captions, clone style, glow & body tracking")
        prev_cap_vid_btn.clicked.connect(self._preview_captions_video)
        self._draft_action_buttons.append(prev_cap_vid_btn)
        r3.addWidget(prev_cap_vid_btn)

        clr_cap_btn = QPushButton("Clear Captions")
        clr_cap_btn.clicked.connect(self._clear_captions)
        self._draft_action_buttons.append(clr_cap_btn)
        r3.addWidget(clr_cap_btn)

        img_ov_btn = QPushButton("+ Image Overlay...")
        img_ov_btn.setToolTip("Add a transparent PNG / Antigravity-generated graphic badge onto your CapCut draft")
        img_ov_btn.clicked.connect(self._add_image_overlay_dialog)
        self._draft_action_buttons.append(img_ov_btn)
        r3.addWidget(img_ov_btn)

        web_btn = QPushButton("TS Caps Web")
        web_btn.clicked.connect(lambda: webbrowser.open("https://tscaps.io/local"))
        r3.addWidget(web_btn)
        lay.addLayout(r3)
        self._sync_dependent_controls()
        self._update_caption_preview(animate=False)
        return w

    def _build_reference_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        title = QLabel("Reference Studio — Reel URL Downloader, Master Preset & Topic Swapper")
        title.setObjectName("SectionTitle")
        lay.addWidget(title)

        url_row = QHBoxLayout()
        self.ref_url_edit = QLineEdit()
        self.ref_url_edit.setPlaceholderText("Paste Instagram Reel / YouTube Short / TikTok / direct MP4 link...")
        url_row.addWidget(self.ref_url_edit, 1)
        dl_ref_btn = QPushButton("Download Reel")
        dl_ref_btn.setObjectName("PrimaryBtn")
        dl_ref_btn.setToolTip("Download Reel or Short directly into Reference Studio and populate its path automatically")
        dl_ref_btn.clicked.connect(self._download_reference_from_url)
        url_row.addWidget(dl_ref_btn)
        lay.addLayout(url_row)

        src_row = QHBoxLayout()
        self.ref_video_path = QLineEdit()
        self.ref_video_path.setPlaceholderText("Choose a reference .MP4/.MOV to learn captions, timing & SFX locks...")
        src_row.addWidget(self.ref_video_path, 1)
        brw_btn = QPushButton("Browse MP4...")
        brw_btn.clicked.connect(self._browse_reference_video)
        src_row.addWidget(brw_btn)
        self.ref_name_edit = QLineEdit()
        self.ref_name_edit.setPlaceholderText("Style Name")
        self.ref_name_edit.setMaximumWidth(120)
        src_row.addWidget(self.ref_name_edit)
        self.ref_scan_mode = QComboBox()
        self.ref_scan_mode.addItems([
            "Every 1 Frame (Max Precision)",
            "24 FPS (Smooth)",
            "12 FPS (Fast)",
            "1 FPS (Macro Overview)",
        ])
        self.ref_scan_mode.setCurrentIndex(2)
        self.ref_scan_mode.setToolTip("Every 1 Frame scans 100% of frames; 12 FPS + Pass-2 auto-refines caption entrances at 1-frame fidelity")
        src_row.addWidget(self.ref_scan_mode)
        analyze_btn = QPushButton("Deep Analyze Reference")
        analyze_btn.setObjectName("PrimaryBtn")
        analyze_btn.clicked.connect(self._analyze_reference_video)
        src_row.addWidget(analyze_btn)
        lay.addLayout(src_row)

        bridge_row = QHBoxLayout()
        export_pack_btn = QPushButton("Export Antigravity Vision Pack")
        export_pack_btn.setToolTip("Create storyboard_grid.png + caption_crops/ + stylesheet.ref.json + ANTIGRAVITY_BRIEF.md for AI vision refinement in chat")
        export_pack_btn.clicked.connect(self._export_antigravity_pack)
        bridge_row.addWidget(export_pack_btn)
        import_ref_btn = QPushButton("Import .ref.json...")
        import_ref_btn.setToolTip("Load an Antigravity-refined .ref.json stylesheet directly into CapCut Studio")
        import_ref_btn.clicked.connect(self._import_ref_json_dialog)
        bridge_row.addWidget(import_ref_btn)
        bridge_note = QLabel("Hybrid AI: share Vision Pack or MP4 with Antigravity -> import refined .ref.json + overlays")
        bridge_note.setObjectName("Muted")
        bridge_row.addWidget(bridge_note, 1)
        lay.addLayout(bridge_row)

        mem_card = QFrame()
        mem_card.setObjectName("Card")
        mem_lay = QHBoxLayout(mem_card)
        mem_lay.setContentsMargins(8, 6, 8, 6)
        self.brand_memory_lbl = QLabel("Brand Memory: learning automatically from your references & edits...")
        self.brand_memory_lbl.setObjectName("Muted")
        self.brand_memory_lbl.setWordWrap(True)
        mem_lay.addWidget(self.brand_memory_lbl, 1)
        self.brand_apply_btn = QPushButton("⚡ Auto-Edit in My Learned Style")
        self.brand_apply_btn.setObjectName("PrimaryBtn")
        self.brand_apply_btn.clicked.connect(self._apply_learned_brand_style)
        self._draft_action_buttons.append(self.brand_apply_btn)
        mem_lay.addWidget(self.brand_apply_btn)
        lay.addWidget(mem_card)

        self.ref_visual_gallery = vw.VisualEffectGalleryWidget(show_bookmark=False, show_pinned_filter=False)
        self.ref_visual_gallery.setMinimumHeight(130)
        self.ref_visual_gallery.setMaximumHeight(155)
        self.ref_visual_gallery.itemSelected.connect(self._on_ref_gallery_selected)
        lay.addWidget(self.ref_visual_gallery)

        saved_row = QHBoxLayout()
        saved_row.addWidget(QLabel("Saved Stylesheet:"))
        self.ref_saved_combo = QComboBox()
        saved_row.addWidget(self.ref_saved_combo, 1)
        load_ref_btn = QPushButton("Load")
        load_ref_btn.clicked.connect(self._load_selected_reference)
        saved_row.addWidget(load_ref_btn)
        save_ref_btn = QPushButton("Save Edits")
        save_ref_btn.clicked.connect(self._save_edited_reference)
        saved_row.addWidget(save_ref_btn)
        del_ref_btn = QPushButton("Del")
        del_ref_btn.clicked.connect(self._delete_selected_reference)
        saved_row.addWidget(del_ref_btn)
        apply_ref_btn = QPushButton("Apply Ref Style to Draft")
        apply_ref_btn.setObjectName("PrimaryBtn")
        apply_ref_btn.clicked.connect(self._apply_selected_reference_to_draft)
        self._draft_action_buttons.append(apply_ref_btn)
        saved_row.addWidget(apply_ref_btn)

        prev_ref_vid_btn = QPushButton("▶ Preview Video")
        prev_ref_vid_btn.setToolTip("Preview 5s/10s/15s of your draft using this Reference Style + SFX mix")
        prev_ref_vid_btn.clicked.connect(self._preview_ref_style_video)
        self._draft_action_buttons.append(prev_ref_vid_btn)
        saved_row.addWidget(prev_ref_vid_btn)
        lay.addLayout(saved_row)

        self.ref_preview = CaptionPreviewWidget()
        lay.addWidget(self.ref_preview)

        tabs = QTabWidget()

        # Tab 1: Caption & Motion Stylesheet
        cm_w = QWidget()
        cm_lay = QVBoxLayout(cm_w)
        cm_lay.setSpacing(5)
        r1 = QHBoxLayout()
        r1.addWidget(QLabel("Anim:"))
        self.ref_kf_anim = QComboBox()
        self.ref_kf_anim.addItems(["pop-in", "snap-in", "slam-in", "wobble-in", "rise-in", "slide-in", "scale-in", "fade-in", "none"])
        self.ref_kf_anim.currentTextChanged.connect(lambda _: self._update_ref_preview(animate=True))
        r1.addWidget(self.ref_kf_anim)
        r1.addWidget(QLabel("Enter(ms):"))
        self.ref_enter_ms = QSpinBox()
        self.ref_enter_ms.setRange(40, 800)
        self.ref_enter_ms.setValue(140)
        r1.addWidget(self.ref_enter_ms)
        r1.addWidget(QLabel("Overshoot:"))
        self.ref_overshoot = QDoubleSpinBox()
        self.ref_overshoot.setRange(1.00, 1.50)
        self.ref_overshoot.setSingleStep(0.02)
        self.ref_overshoot.setValue(1.10)
        r1.addWidget(self.ref_overshoot)
        r1.addWidget(QLabel("Body:"))
        self.ref_body_mode = QComboBox()
        self.ref_body_mode.addItems(list(bt.SPATIAL_MODES))
        r1.addWidget(self.ref_body_mode)
        cm_lay.addLayout(r1)

        r2 = QHBoxLayout()
        r2.addWidget(QLabel("Font:"))
        self.ref_font_combo = QComboBox()
        self.ref_font_combo.currentIndexChanged.connect(lambda _: self._update_ref_preview(animate=False))
        r2.addWidget(self.ref_font_combo, 1)
        r2.addWidget(QLabel("Wds:"))
        self.ref_words_line = QSpinBox()
        self.ref_words_line.setRange(1, 10)
        self.ref_words_line.setValue(3)
        r2.addWidget(self.ref_words_line)
        r2.addWidget(QLabel("Sz:"))
        self.ref_size = QDoubleSpinBox()
        self.ref_size.setRange(4.0, 20.0)
        self.ref_size.setValue(8.5)
        self.ref_size.valueChanged.connect(lambda _: self._update_ref_preview(animate=False))
        r2.addWidget(self.ref_size)
        r2.addWidget(QLabel("Y:"))
        self.ref_y = QDoubleSpinBox()
        self.ref_y.setRange(-1.0, 1.0)
        self.ref_y.setSingleStep(0.05)
        self.ref_y.setValue(-0.52)
        r2.addWidget(self.ref_y)
        cm_lay.addLayout(r2)

        r3 = QHBoxLayout()
        r3.addWidget(QLabel("Text:"))
        self.ref_pri_hex = QLineEdit("#FFFFFF")
        self.ref_pri_hex.setMaximumWidth(70)
        self.ref_pri_hex.textChanged.connect(lambda _: self._update_ref_preview(animate=False))
        r3.addWidget(self.ref_pri_hex)
        r3.addWidget(QLabel("HL:"))
        self.ref_hl_hex = QLineEdit("#FFD60A")
        self.ref_hl_hex.setMaximumWidth(70)
        self.ref_hl_hex.textChanged.connect(lambda _: self._update_ref_preview(animate=False))
        r3.addWidget(self.ref_hl_hex)
        r3.addWidget(QLabel("Stroke:"))
        self.ref_brd_hex = QLineEdit("#000000")
        self.ref_brd_hex.setMaximumWidth(70)
        self.ref_brd_hex.textChanged.connect(lambda _: self._update_ref_preview(animate=False))
        r3.addWidget(self.ref_brd_hex)
        r3.addWidget(QLabel("Pill BG:"))
        self.ref_bg_hex = QLineEdit("")
        self.ref_bg_hex.setPlaceholderText("none")
        self.ref_bg_hex.setMaximumWidth(64)
        self.ref_bg_hex.textChanged.connect(lambda _: self._update_ref_preview(animate=False))
        r3.addWidget(self.ref_bg_hex)
        r3.addWidget(QLabel("Glow:"))
        self.ref_glow_hex = QLineEdit("")
        self.ref_glow_hex.setPlaceholderText("none")
        self.ref_glow_hex.setMaximumWidth(64)
        self.ref_glow_hex.textChanged.connect(lambda _: self._update_ref_preview(animate=False))
        r3.addWidget(self.ref_glow_hex)
        self.ref_inline_chk = QCheckBox("Inline HL")
        self.ref_inline_chk.setChecked(True)
        self.ref_inline_chk.toggled.connect(lambda _: self._update_ref_preview(animate=False))
        r3.addWidget(self.ref_inline_chk)
        cm_lay.addLayout(r3)
        self.ref_capcut_match_lbl = QLabel("CapCut Auto-Match: Ready after analyzing a reference video")
        self.ref_capcut_match_lbl.setObjectName("Muted")
        cm_lay.addWidget(self.ref_capcut_match_lbl)
        tabs.addTab(cm_w, "Caption & Motion")

        # Tab 2: Learned SFX & Transition Rules
        sf_w = QWidget()
        sf_lay = QVBoxLayout(sf_w)
        sf_lay.setSpacing(6)
        sr1 = QHBoxLayout()
        sr1.addWidget(QLabel("Tone:"))
        self.ref_tone = QComboBox()
        self.ref_tone.addItems(["Bold", "Clean", "Casual", "Playful", "Tender"])
        sr1.addWidget(self.ref_tone)
        sr1.addWidget(QLabel("Lock Offset(ms):"))
        self.ref_lock_ms = QSpinBox()
        self.ref_lock_ms.setRange(-300, 300)
        self.ref_lock_ms.setValue(0)
        sr1.addWidget(self.ref_lock_ms)
        self.ref_tr_summary = QLabel("Cuts: —")
        self.ref_tr_summary.setObjectName("Muted")
        sr1.addWidget(self.ref_tr_summary, 1)
        sf_lay.addLayout(sr1)

        sr2 = QHBoxLayout()
        sr2.addWidget(QLabel("Caption SFX:"))
        self.ref_cap_sfx = QComboBox()
        sr2.addWidget(self.ref_cap_sfx, 1)
        play_cap_sfx = QPushButton("▶")
        play_cap_sfx.setFixedWidth(28)
        play_cap_sfx.clicked.connect(lambda: self._play_sfx_by_id(self.ref_cap_sfx.currentText()))
        sr2.addWidget(play_cap_sfx)

        sr2.addWidget(QLabel("Cut/Trans SFX:"))
        self.ref_tr_sfx = QComboBox()
        sr2.addWidget(self.ref_tr_sfx, 1)
        play_tr_sfx = QPushButton("▶")
        play_tr_sfx.setFixedWidth(28)
        play_tr_sfx.clicked.connect(lambda: self._play_sfx_by_id(self.ref_tr_sfx.currentText()))
        sr2.addWidget(play_tr_sfx)
        sf_lay.addLayout(sr2)
        tabs.addTab(sf_w, "SFX & Cuts")

        # Tab 3: Timeline Evidence Log
        self.ref_obs_table = QTableWidget(0, 5)
        self.ref_obs_table.setHorizontalHeaderLabels(["Time", "Kind", "Extracted Caption / Cut", "Curve & Body", "Locked SFX"])
        self.ref_obs_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.ref_obs_table.verticalHeader().setVisible(False)
        self.ref_obs_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.ref_obs_table.setMinimumHeight(115)
        tabs.addTab(self.ref_obs_table, "Evidence Log")

        # Tab 4: Preset Fusion (combine Motion/Timing + Typography/Colors + SFX/Cuts from 2-3 references)
        fu_w = QWidget()
        fu_lay = QVBoxLayout(fu_w)
        fu_lay.setSpacing(6)
        fu_hint = QLabel("Fuse attributes from 2-3 saved Reference Stylesheets into one custom preset:")
        fu_hint.setObjectName("Muted")
        fu_lay.addWidget(fu_hint)

        fu_r1 = QHBoxLayout()
        fu_r1.addWidget(QLabel("Motion / Timing:"))
        self.fuse_motion_combo = QComboBox()
        fu_r1.addWidget(self.fuse_motion_combo, 1)
        fu_r1.addWidget(QLabel("Font / Colors:"))
        self.fuse_color_combo = QComboBox()
        fu_r1.addWidget(self.fuse_color_combo, 1)
        fu_lay.addLayout(fu_r1)

        fu_r2 = QHBoxLayout()
        fu_r2.addWidget(QLabel("SFX / Cuts:"))
        self.fuse_sfx_combo = QComboBox()
        fu_r2.addWidget(self.fuse_sfx_combo, 1)
        fu_r2.addWidget(QLabel("Name:"))
        self.fuse_name_edit = QLineEdit("Fused_Style")
        self.fuse_name_edit.setMaximumWidth(140)
        fu_r2.addWidget(self.fuse_name_edit)
        fuse_btn = QPushButton("Fuse & Preview")
        fuse_btn.setObjectName("PrimaryBtn")
        fuse_btn.clicked.connect(self._fuse_references)
        fu_r2.addWidget(fuse_btn)
        fu_lay.addLayout(fu_r2)
        fu_lay.addStretch()
        tabs.addTab(fu_w, "Preset Fusion")

        # Tab 5: Master Reel Breakdown & Topic Asset Swapper
        mp_w = QWidget()
        mp_lay = QVBoxLayout(mp_w)
        mp_lay.setSpacing(5)
        mp_hint = QLabel("One Reel -> Multi-Style Captions + Motions + Swappable Topic Graphics (e.g. Petrol Pump -> WhatsApp):")
        mp_hint.setObjectName("Muted")
        mp_hint.setWordWrap(True)
        mp_lay.addWidget(mp_hint)

        sw_row = QHBoxLayout()
        sw_row.addWidget(QLabel("New Topic:"))
        self.master_topic_edit = QLineEdit()
        self.master_topic_edit.setPlaceholderText("e.g. WhatsApp, Coffee Shop, AI Trading...")
        sw_row.addWidget(self.master_topic_edit, 1)
        sw_row.addWidget(QLabel("Swap Assets:"))
        self.master_assets_dir = QLineEdit()
        self.master_assets_dir.setPlaceholderText("Optional folder of PNG/JPG/MP4 for new topic")
        sw_row.addWidget(self.master_assets_dir, 1)
        brw_mp_btn = QPushButton("Folder...")
        brw_mp_btn.clicked.connect(self._browse_master_assets_folder)
        sw_row.addWidget(brw_mp_btn)
        mp_lay.addLayout(sw_row)

        lists_row = QHBoxLayout()
        self.master_substyles_list = QListWidget()
        self.master_substyles_list.setMinimumHeight(92)
        self.master_substyles_list.setToolTip("Tiny caption styles & effects extracted inside this Master Reel Preset")
        lists_row.addWidget(self.master_substyles_list, 1)

        self.master_slots_list = QListWidget()
        self.master_slots_list.setMinimumHeight(92)
        self.master_slots_list.setToolTip("Visual/entity graphic slots detected in reel — swapped automatically when applying new topic")
        lists_row.addWidget(self.master_slots_list, 1)
        mp_lay.addLayout(lists_row)

        mp_act = QHBoxLayout()
        remap_btn = QPushButton("Preview Topic Swap")
        remap_btn.clicked.connect(self._preview_master_topic_swap)
        mp_act.addWidget(remap_btn)
        app_mp_btn = QPushButton("Apply Master Preset + Topic Swap to Draft")
        app_mp_btn.setObjectName("PrimaryBtn")
        app_mp_btn.clicked.connect(self._apply_master_reel_preset)
        self._draft_action_buttons.append(app_mp_btn)
        mp_act.addWidget(app_mp_btn, 1)
        mp_lay.addLayout(mp_act)
        tabs.addTab(mp_w, "Master & Topic Swap")

        lay.addWidget(tabs)
        return w

    def _build_assets_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        title = QLabel("Smart Asset Analyzer & Universal CapCut Automator")
        title.setObjectName("SectionTitle")
        lay.addWidget(title)

        ar1 = QHBoxLayout()
        add_as_btn = QPushButton("+ Add Assets (PNG / MP4 / WAV)...")
        add_as_btn.clicked.connect(self._add_smart_assets_dialog)
        ar1.addWidget(add_as_btn)

        plan_as_btn = QPushButton("Auto-Analyze & Plan Places")
        plan_as_btn.setObjectName("PrimaryBtn")
        plan_as_btn.clicked.connect(self._auto_plan_smart_assets)
        self._draft_action_buttons.append(plan_as_btn)
        ar1.addWidget(plan_as_btn)

        prev_as_btn = QPushButton("▶ Preview Assets (5s/10s/15s)")
        prev_as_btn.clicked.connect(self._preview_planned_assets)
        self._draft_action_buttons.append(prev_as_btn)
        ar1.addWidget(prev_as_btn)

        app_as_btn = QPushButton("Apply Assets to CapCut")
        app_as_btn.setObjectName("PrimaryBtn")
        app_as_btn.clicked.connect(self._apply_planned_assets)
        self._draft_action_buttons.append(app_as_btn)
        ar1.addWidget(app_as_btn)

        clr_as_btn = QPushButton("Clear")
        clr_as_btn.clicked.connect(lambda: (self._asset_paths.clear(), self._asset_placements.clear(), self.asset_table.setRowCount(0)))
        ar1.addWidget(clr_as_btn)
        lay.addLayout(ar1)

        self.asset_table = QTableWidget(0, 6)
        self.asset_table.setHorizontalHeaderLabels(["File", "Role", "Time (s)", "Pos (X,Y)", "Layer", "AI Placement Rationale"])
        self.asset_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.asset_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.asset_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.asset_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.asset_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.asset_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        self.asset_table.setMinimumHeight(130)
        lay.addWidget(self.asset_table)

        auto_hdr = QLabel("Universal CapCut Draft Automator & Natural-Language Prompt Engine")
        auto_hdr.setObjectName("SectionTitle")
        lay.addWidget(auto_hdr)

        pr_row = QHBoxLayout()
        pr_row.addWidget(QLabel("Quick Prompt:"))
        self.auto_prompt_edit = QLineEdit()
        self.auto_prompt_edit.setPlaceholderText("e.g. 'zoom 125% punch, warm filter, circle mask, behind subject'")
        pr_row.addWidget(self.auto_prompt_edit, 1)
        run_pr_btn = QPushButton("Run Prompt")
        run_pr_btn.setObjectName("PrimaryBtn")
        run_pr_btn.clicked.connect(self._run_automator_prompt)
        self._draft_action_buttons.append(run_pr_btn)
        pr_row.addWidget(run_pr_btn)
        lay.addLayout(pr_row)

        self.auto_visual_gallery = vw.VisualEffectGalleryWidget(show_bookmark=False, show_pinned_filter=False)
        self.auto_visual_gallery.setMinimumHeight(145)
        self.auto_visual_gallery.setMaximumHeight(170)
        self.auto_visual_gallery.itemSelected.connect(self._on_auto_gallery_selected)
        lay.addWidget(self.auto_visual_gallery)

        ut1 = QHBoxLayout()
        ut1.addWidget(QLabel("Filter:"))
        self.auto_filter_combo = QComboBox()
        ut1.addWidget(self.auto_filter_combo, 1)
        app_flt_btn = QPushButton("Add Filter Track")
        app_flt_btn.clicked.connect(self._auto_add_filter)
        self._draft_action_buttons.append(app_flt_btn)
        ut1.addWidget(app_flt_btn)

        ut1.addWidget(QLabel("Mask:"))
        self.auto_mask_combo = QComboBox()
        ut1.addWidget(self.auto_mask_combo)
        app_msk_btn = QPushButton("Mask Clip #0")
        app_msk_btn.clicked.connect(self._auto_add_mask)
        self._draft_action_buttons.append(app_msk_btn)
        ut1.addWidget(app_msk_btn)
        lay.addLayout(ut1)

        ut2 = QHBoxLayout()
        ut2.addWidget(QLabel("Clip #0 Speed:"))
        self.auto_speed_spin = QDoubleSpinBox()
        self.auto_speed_spin.setRange(0.25, 4.0)
        self.auto_speed_spin.setSingleStep(0.1)
        self.auto_speed_spin.setValue(1.0)
        ut2.addWidget(self.auto_speed_spin)
        app_spd_btn = QPushButton("Set Speed")
        app_spd_btn.clicked.connect(self._auto_set_speed)
        self._draft_action_buttons.append(app_spd_btn)
        ut2.addWidget(app_spd_btn)

        prev_auto_btn = QPushButton("▶ Preview Filter/Mask/Speed")
        prev_auto_btn.setToolTip("Preview 5s/10s/15s proxy of selected Filter, Mask, Speed & Before/After split")
        prev_auto_btn.clicked.connect(self._preview_automator_fx)
        self._draft_action_buttons.append(prev_auto_btn)
        ut2.addWidget(prev_auto_btn)

        cut_on_btn = QPushButton("+ Subject Cutout")
        cut_on_btn.clicked.connect(lambda: self._auto_toggle_cutout(True))
        self._draft_action_buttons.append(cut_on_btn)
        ut2.addWidget(cut_on_btn)

        recipe_btn = QPushButton("Run .recipe.json...")
        recipe_btn.clicked.connect(self._run_automation_recipe_dialog)
        self._draft_action_buttons.append(recipe_btn)
        ut2.addWidget(recipe_btn)
        lay.addLayout(ut2)
        lay.addStretch()
        return w

    # ------------------------------------------------------------------
    # Window Docking & Dragging
    # ------------------------------------------------------------------

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event) -> None:
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self._manual_moved = True
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:
        self._drag_pos = None

    def _fit_drawer_to_screen(self) -> None:
        screen = QApplication.primaryScreen()
        if not screen:
            return
        avail = screen.availableGeometry()
        if self._is_fullscreen:
            self.drawer.setMaximumHeight(16777215)
            self.drawer.setMaximumWidth(16777215)
            self.drawer.setMinimumWidth(680)
            if hasattr(self, "stack"):
                self.stack.setMinimumWidth(650)
            return
        max_h = max(380, avail.height() - self.dock_bar.sizeHint().height() - 48)
        max_w = max(620, min(920, avail.width() - 40))
        self.drawer.setMaximumHeight(max_h)
        self.drawer.setMinimumWidth(min(680, max_w))
        self.drawer.setMaximumWidth(max_w)
        if hasattr(self, "stack"):
            self.stack.setMinimumWidth(650)

    def _toggle_fullscreen(self) -> None:
        self._is_fullscreen = not self._is_fullscreen
        if hasattr(self, "fullscreen_btn"):
            self.fullscreen_btn.blockSignals(True)
            self.fullscreen_btn.setChecked(self._is_fullscreen)
            self.fullscreen_btn.blockSignals(False)
        if self._is_fullscreen:
            if not self.drawer.isVisible():
                self._toggle_tool("effects")
            self._fit_drawer_to_screen()
            self.showMaximized()
            self.status_label.setText("Fullscreen Coffee workspace active (press F11 or click ⛶ to return to floating dock).")
        else:
            self.showNormal()
            self._fit_drawer_to_screen()
            self.adjustSize()
            self._anchor_window()

    def _set_chrome_collapsed(self, collapsed: bool) -> None:
        if not hasattr(self, "hdr_card") or not hasattr(self, "top_hover_bar"):
            return
        want = bool(collapsed and self.focus_chrome_chk.isChecked() and self.drawer.isVisible())
        self.hdr_card.setVisible(not want)
        self.top_hover_bar.setVisible(want)

    def _on_focus_chrome_toggled(self, checked: bool) -> None:
        self._set_chrome_collapsed(checked)

    def _choose_preview_sample_media(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Choose Sample Photo or Video for Coffee Previews",
            str(ops.ROOT),
            "Media (*.jpg *.jpeg *.png *.webp *.mp4 *.mov *.mkv)",
        )
        if not path:
            return
        pcat.set_custom_sample_media(Path(path))
        pcat._preview_v2_dirty = True
        import shutil
        shutil.rmtree(pcat.LOOP_PREVIEW_DIR, ignore_errors=True)
        pcat.ensure_real_preview_cache_version()
        self._start_background_catalog_bake()
        self.status_label.setText(f"✓ Re-rendering real effect & caption previews using '{Path(path).name}'...")

    def eventFilter(self, watched, event) -> bool:
        if hasattr(self, "focus_chrome_chk") and self.focus_chrome_chk.isChecked():
            et = event.type()
            if watched is getattr(self, "top_hover_bar", None) and et in (QEvent.Type.Enter, QEvent.Type.HoverEnter):
                self._set_chrome_collapsed(False)
            elif watched is self.scroll_area.viewport() and et in (QEvent.Type.MouseButtonPress, QEvent.Type.Enter):
                self._set_chrome_collapsed(True)
        return super().eventFilter(watched, event)

    def _sync_dependent_controls(self) -> None:
        clone_mode = self.cap_mode_clone.isChecked()
        self.cap_preset.setEnabled(not clone_mode)
        self.tpl_draft_combo.setEnabled(clone_mode)
        self.tpl_clip_combo.setEnabled(clone_mode)
        self.tpl_hl_combo.setEnabled(clone_mode and self.cap_hl_enabled.isChecked())

        hl_on = self.cap_hl_enabled.isChecked()
        self.cap_hl_keywords.setEnabled(hl_on)
        self.cap_hl_numbers.setEnabled(hl_on)
        self.cap_hl_caps.setEnabled(hl_on)
        self.cap_hl_color.setEnabled(hl_on)
        self.cap_hl_scale.setEnabled(hl_on)

        self.ov_size.setEnabled(self.ov_size_chk.isChecked())
        self.ov_y.setEnabled(self.ov_y_chk.isChecked())
        self.ov_col.setEnabled(self.ov_col_chk.isChecked())

        is_pan = self.nf_axis.currentText() == "Pan + Zoom (Focus X/Y)"
        self.nf_fx.setEnabled(is_pan)
        self.nf_fy.setEnabled(is_pan)
        if hasattr(self, "cap_preview"):
            self._update_caption_preview(animate=False)

    def _sync_draft_action_buttons(self) -> None:
        has_draft = self._current_draft() is not None
        busy = bool(self._active_worker and self._active_worker.isRunning())
        enable = has_draft and not busy
        for btn in self._draft_action_buttons:
            btn.setEnabled(enable)

    def closeEvent(self, event) -> None:
        if self._active_worker and self._active_worker.isRunning():
            QMessageBox.information(
                self,
                "Task Running",
                "A CapCut Studio task is currently running. Wait a moment for it to finish before closing.",
            )
            event.ignore()
            return
        self._poll_timer.stop()
        if self._poll_worker and self._poll_worker.isRunning():
            self._poll_worker.wait(1000)
        if getattr(self, "_catalog_baker_worker", None) and self._catalog_baker_worker.isRunning():
            self._catalog_baker_worker.wait(800)
        if getattr(self, "_wheel_guard", None) is not None:
            self._wheel_guard.uninstall()
        if getattr(self, "_tooltip_filter", None) is not None:
            self._tooltip_filter.uninstall()
        if getattr(self, "_quick_bridge", None) is not None:
            self._quick_bridge.set_enabled(False)
        if self._tray:
            self._tray.hide()
        if hasattr(self, "studio_monitor"):
            self.studio_monitor.stop()
        try:
            winsound.PlaySound(None, winsound.SND_PURGE)
        except Exception:
            pass
        event.accept()

    def _focus_is_text_input(self) -> bool:
        fw = QApplication.focusWidget()
        return isinstance(fw, (QLineEdit, QPlainTextEdit, QTextEdit, QAbstractSpinBox))

    def _shortcut_undo(self) -> None:
        if self._focus_is_text_input():
            fw = QApplication.focusWidget()
            if hasattr(fw, "undo"):
                fw.undo()
            return
        self._undo_last_snapshot()

    def _shortcut_redo(self) -> None:
        if self._focus_is_text_input():
            fw = QApplication.focusWidget()
            if hasattr(fw, "redo"):
                fw.redo()
            return
        self._redo_last_snapshot()

    def _on_snap_toggled(self, checked: bool) -> None:
        self._snap_to_capcut = checked
        if checked:
            self._manual_moved = False
            self._anchor_window()

    def _anchor_window(self, rect: tuple[int, int, int, int] | None = None) -> None:
        if self._is_fullscreen or not self._snap_to_capcut or self._manual_moved:
            return
        try:
            screen = QApplication.primaryScreen()
            if not screen:
                return
            avail = screen.availableGeometry()
            if rect is None:
                rect = ops.get_capcut_window_rect()
            if rect:
                _, top, right, _ = rect
                x = right - self.width() - 18
                y = top + 46
            else:
                x = avail.right() - self.width() - 24
                y = avail.top() + 24
            x = max(avail.left() + 8, min(x, avail.right() - self.width() - 8))
            y = max(avail.top() + 8, min(y, avail.bottom() - self.height() - 8))
            self.move(x, y)
            if self.isVisible():
                self._ensure_topmost()
        except Exception:
            pass

    def _on_poll_tick(self) -> None:
        if self._poll_worker and self._poll_worker.isRunning():
            return
        d = self._current_draft()
        pw = PollWorker(d)
        pw.polled.connect(self._on_poll_result)
        pw.finished.connect(lambda w=pw: (setattr(self, "_poll_worker", None) if self._poll_worker is w else None, w.deleteLater()))
        self._poll_worker = pw
        pw.start()

    def _on_poll_result(self, running: bool, locked: bool, rect: Any) -> None:
        self._capcut_running_cached = running
        self._update_lock_badge(running=running, locked=locked)
        d = self._current_draft()
        if d is not None:
            try:
                p_json = ops._get_primary_timeline_json(d)
                mt = p_json.stat().st_mtime if p_json.exists() else 0.0
                if mt and self._last_draft_mtime and abs(mt - self._last_draft_mtime) > 0.05:
                    self._last_draft_mtime = mt
                    self._refresh_timeline_strip()
                    self._refresh_draft_targets()
                elif mt:
                    self._last_draft_mtime = mt
            except Exception:
                pass
        if not self._is_fullscreen and not self._manual_moved and self._snap_to_capcut:
            self._anchor_window(rect if isinstance(rect, tuple) else None)

    def _toggle_tool(self, key: str) -> None:
        idx = [k for k, _ in self.TOOLS].index(key)
        was_open = self.drawer.isVisible() and self.stack.currentIndex() == idx
        for k, btn in self.tab_buttons.items():
            btn.setChecked(not was_open and k == key)

        if was_open and not self._is_fullscreen:
            self.drawer.hide()
        else:
            self._fit_drawer_to_screen()
            self.stack.setCurrentIndex(idx)
            self.drawer.show()
            if hasattr(self, "focus_chrome_chk") and self.focus_chrome_chk.isChecked():
                self._set_chrome_collapsed(True)
        if not self._is_fullscreen:
            self.adjustSize()
            self._anchor_window()

    def _collapse_drawer(self) -> None:
        for btn in self.tab_buttons.values():
            btn.setChecked(False)
        self.drawer.hide()
        self.adjustSize()
        self._anchor_window()

    # ------------------------------------------------------------------
    # Draft & Library Helpers
    # ------------------------------------------------------------------

    def _current_draft(self) -> Path | None:
        idx = self.draft_combo.currentIndex()
        if idx < 0 or idx >= len(self._drafts):
            return None
        return self._drafts[idx].path

    def _refresh_drafts(self) -> None:
        prev_path = self.draft_combo.currentData()
        self._drafts = ops.list_capcut_drafts()
        self.draft_combo.blockSignals(True)
        self.draft_combo.clear()
        for d in self._drafts:
            self.draft_combo.addItem(f"{d.name}  ({d.duration_sec:.1f}s)", d.path)
        if prev_path is not None:
            for i, d in enumerate(self._drafts):
                if d.path == prev_path:
                    self.draft_combo.setCurrentIndex(i)
                    break
        self.draft_combo.blockSignals(False)
        self._refresh_template_draft_combo()
        self._on_draft_changed()

    def _refresh_template_draft_combo(self) -> None:
        cur = self.tpl_draft_combo.currentText()
        self.tpl_draft_combo.blockSignals(True)
        self.tpl_draft_combo.clear()
        for d in self._drafts:
            self.tpl_draft_combo.addItem(d.name, d.path)
        if cur:
            idx = self.tpl_draft_combo.findText(cur)
            if idx >= 0:
                self.tpl_draft_combo.setCurrentIndex(idx)
        self.tpl_draft_combo.blockSignals(False)
        self._refresh_template_clips()

    def _on_draft_changed(self) -> None:
        d = self._current_draft()
        if d != self._last_draft_path:
            self._last_draft_path = d
            self._zoom_moments = []
            self.nf_list.clear()
            self._filler_hits = []
            self.fil_list.clear()
        self._update_lock_badge()
        self._update_history_buttons()
        self._sync_draft_action_buttons()
        self._reload_ae_gaps_table()
        self._reload_clips_fade_table()
        self._refresh_sfx_events()
        self._refresh_draft_targets()
        self._refresh_timeline_strip()
        self._refresh_brand_memory_ui()

    def _update_history_buttons(self) -> None:
        d = self._current_draft()
        busy = bool(self._active_worker and self._active_worker.isRunning())
        if not d:
            self.undo_btn.setText("↩ Undo (0)")
            self.redo_btn.setText("↪ Redo (0)")
            self.undo_btn.setEnabled(False)
            self.redo_btn.setEnabled(False)
            return
        u, r = ops.history_counts(d)
        self.undo_btn.setText(f"↩ Undo ({u})")
        self.redo_btn.setText(f"↪ Redo ({r})")
        self.undo_btn.setEnabled(u > 0 and not busy)
        self.redo_btn.setEnabled(r > 0 and not busy)

    def _update_lock_badge(self, *, running: bool | None = None, locked: bool | None = None) -> None:
        d = self._current_draft()
        if not d:
            self.lock_badge.setText("No CapCut drafts found — click '+ Video Draft'")
            self.lock_badge.setStyleSheet("color: #9CA3AF; font-size: 11px;")
            return
        is_run = self._capcut_running_cached if running is None else running
        is_lock = ((d / ".locked").exists() and is_run) if locked is None else locked
        if is_lock:
            self.lock_badge.setText("⚠ Open in CapCut (Auto-Reloads)")
            self.lock_badge.setStyleSheet("color: #FBBF24; font-size: 11px;")
        elif is_run:
            self.lock_badge.setText("● CapCut idle on Home")
            self.lock_badge.setStyleSheet("color: #22C55E; font-size: 11px;")
        else:
            self.lock_badge.setText("● CapCut closed — direct write")
            self.lock_badge.setStyleSheet("color: #38BDF8; font-size: 11px;")

    def _load_static_libraries(self) -> None:
        try:
            for name, desc in ops.list_claude_effects():
                self.fx_combo.addItem(f"{name} — {desc[:48]}", name)
            self._on_fx_type_changed()
        except Exception:
            pass

        self._reload_sfx_library()

        try:
            self.tr_combo.addItems(ops.list_transition_names())
        except Exception:
            pass

        try:
            self._populate_font_combos()
        except Exception:
            pass

        try:
            if hasattr(self, "capcut_native_fx_combo"):
                existing_fx = {self.capcut_native_fx_combo.itemText(i) for i in range(self.capcut_native_fx_combo.count())}
                for disp, _m in cat.list_all_free_character_effects() + cat.list_all_free_scene_effects():
                    if disp not in existing_fx:
                        self.capcut_native_fx_combo.addItem(disp)
            if hasattr(self, "auto_filter_combo"):
                for disp, _m in cat.list_all_free_filters():
                    self.auto_filter_combo.addItem(disp)
            if hasattr(self, "auto_mask_combo"):
                for disp, _m in cat.list_all_free_masks():
                    self.auto_mask_combo.addItem(disp)
        except Exception:
            pass

        self._refresh_preset_combo()
        self._refresh_reference_combo()
        self._refresh_clone_packs_combo()
        self._refresh_zoom_curve_presets_combo()
        self._refresh_sfx_pins_ui()
        self._refresh_brand_memory_ui()
        self._populate_visual_galleries()

    def _refresh_preset_combo(self) -> None:
        cur = self.profile_combo.currentText()
        self.profile_combo.blockSignals(True)
        self.profile_combo.clear()
        for name in ops.list_studio_presets():
            self.profile_combo.addItem(name)
        if cur:
            idx = self.profile_combo.findText(cur)
            if idx >= 0:
                self.profile_combo.setCurrentIndex(idx)
        self.profile_combo.blockSignals(False)

    def _gather_preset_config(self) -> dict[str, Any]:
        return {
            "ae_margin": self.ae_margin.value(),
            "ae_thresh": self.ae_thresh.currentText(),
            "ae_split_pauses": self.ae_split_pauses.isChecked(),
            "fade_in_ms": self.fade_in_ms.value(),
            "fade_out_ms": self.fade_out_ms.value(),
            "fil_terms": self.fil_terms.text(),
            "fil_repeats": self.fil_repeats.isChecked(),
            "tr_combo": self.tr_combo.currentText(),
            "tr_dur_ms": self.tr_dur_ms.value(),
            "rf_aspect": self.rf_aspect.currentText(),
            "rf_min_zoom": self.rf_min_zoom.value(),
            "rf_max_zoom": self.rf_max_zoom.value(),
            "rf_deadzone": self.rf_deadzone.value(),
            "rf_step": self.rf_step.value(),
            "rf_resp": self.rf_resp.value(),
            "rf_damp": self.rf_damp.value(),
            "rf_switch": self.rf_switch.value(),
            "rf_face": self.rf_face.isChecked(),
            "rf_curve": self.rf_curve.currentText(),
            "nf_trigger": self.nf_trigger.currentText(),
            "nf_director": self.nf_director.currentText(),
            "nf_face_track": self.nf_face_track.isChecked(),
            "nf_sens": self.nf_sens.currentText(),
            "nf_amt": self.nf_amt.value(),
            "nf_esc": self.nf_esc.value(),
            "nf_ramp": self.nf_ramp.value(),
            "nf_style": self.nf_style.currentText(),
            "nf_curve": self.nf_curve.currentText(),
            "nf_axis": self.nf_axis.currentText(),
            "nf_fx": self.nf_fx.value(),
            "nf_fy": self.nf_fy.value(),
            "nf_hold": self.nf_hold.isChecked(),
            "nf_pull": self.nf_pull.isChecked(),
            "sfx_tone": self.sfx_tone.currentText(),
            "cap_words_per_seg": self.cap_words_per_seg.value(),
            "cap_max_dur": self.cap_max_dur.value(),
            "cap_pause_gap": self.cap_pause_gap.value(),
            "cap_word_pop": self.cap_word_pop.isChecked(),
            "cap_inline_hl": self.cap_inline_hl.isChecked(),
            "cap_mode_clone": self.cap_mode_clone.isChecked(),
            "cap_preset": self.cap_preset.currentText(),
            "cap_font": self.cap_font_combo.currentText(),
            "cap_hl_font": self.cap_hl_font_combo.currentText(),
            "cap_anim": self.cap_anim_combo.currentText(),
            "cap_word_fonts": self.cap_word_fonts.text(),
            "cap_body_mode": self.cap_body_mode.currentText(),
            "cap_native_intro": self.cap_native_intro.currentText(),
            "cap_native_outro": self.cap_native_outro.currentText(),
            "cap_native_loop": self.cap_native_loop.currentText(),
            "cap_hl_enabled": self.cap_hl_enabled.isChecked(),
            "cap_hl_keywords": self.cap_hl_keywords.text(),
            "cap_hl_numbers": self.cap_hl_numbers.isChecked(),
            "cap_hl_caps": self.cap_hl_caps.isChecked(),
            "cap_hl_color": self.cap_hl_color.text(),
            "cap_hl_scale": self.cap_hl_scale.value(),
            "ov_size_chk": self.ov_size_chk.isChecked(),
            "ov_size": self.ov_size.value(),
            "ov_y_chk": self.ov_y_chk.isChecked(),
            "ov_y": self.ov_y.value(),
            "ov_col_chk": self.ov_col_chk.isChecked(),
            "ov_col": self.ov_col.text(),
            "cap_glow_hex": self.cap_glow_hex.text().strip(),
        }

    def _apply_preset_config(self, cfg: dict[str, Any]) -> None:
        if "ae_margin" in cfg: self.ae_margin.setValue(float(cfg["ae_margin"]))
        if "ae_thresh" in cfg: self.ae_thresh.setCurrentText(str(cfg["ae_thresh"]))
        if "ae_split_pauses" in cfg: self.ae_split_pauses.setChecked(bool(cfg["ae_split_pauses"]))
        if "fade_in_ms" in cfg: self.fade_in_ms.setValue(int(cfg["fade_in_ms"]))
        if "fade_out_ms" in cfg: self.fade_out_ms.setValue(int(cfg["fade_out_ms"]))
        if "fil_terms" in cfg: self.fil_terms.setText(str(cfg["fil_terms"]))
        if "fil_repeats" in cfg: self.fil_repeats.setChecked(bool(cfg["fil_repeats"]))
        if "tr_combo" in cfg: self.tr_combo.setCurrentText(str(cfg["tr_combo"]))
        if "tr_dur_ms" in cfg: self.tr_dur_ms.setValue(int(cfg["tr_dur_ms"]))
        if "rf_aspect" in cfg: self.rf_aspect.setCurrentText(str(cfg["rf_aspect"]))
        if "rf_min_zoom" in cfg: self.rf_min_zoom.setValue(float(cfg["rf_min_zoom"]))
        if "rf_max_zoom" in cfg: self.rf_max_zoom.setValue(float(cfg["rf_max_zoom"]))
        if "rf_deadzone" in cfg: self.rf_deadzone.setValue(float(cfg["rf_deadzone"]))
        if "rf_step" in cfg: self.rf_step.setValue(float(cfg["rf_step"]))
        if "rf_resp" in cfg: self.rf_resp.setValue(float(cfg["rf_resp"]))
        if "rf_damp" in cfg: self.rf_damp.setValue(float(cfg["rf_damp"]))
        if "rf_switch" in cfg: self.rf_switch.setValue(int(cfg["rf_switch"]))
        if "rf_face" in cfg: self.rf_face.setChecked(bool(cfg["rf_face"]))
        if "rf_curve" in cfg: self.rf_curve.setCurrentText(str(cfg["rf_curve"]))
        if "nf_trigger" in cfg: self.nf_trigger.setCurrentText(str(cfg["nf_trigger"]))
        if "nf_director" in cfg: self.nf_director.setCurrentText(str(cfg["nf_director"]))
        if "nf_face_track" in cfg: self.nf_face_track.setChecked(bool(cfg["nf_face_track"]))
        if "nf_sens" in cfg: self.nf_sens.setCurrentText(str(cfg["nf_sens"]))
        if "nf_amt" in cfg: self.nf_amt.setValue(float(cfg["nf_amt"]))
        if "nf_esc" in cfg: self.nf_esc.setValue(float(cfg["nf_esc"]))
        if "nf_ramp" in cfg: self.nf_ramp.setValue(float(cfg["nf_ramp"]))
        if "nf_style" in cfg: self.nf_style.setCurrentText(str(cfg["nf_style"]))
        if "nf_curve" in cfg: self.nf_curve.setCurrentText(str(cfg["nf_curve"]))
        if "nf_axis" in cfg: self.nf_axis.setCurrentText(str(cfg["nf_axis"]))
        if "nf_fx" in cfg: self.nf_fx.setValue(float(cfg["nf_fx"]))
        if "nf_fy" in cfg: self.nf_fy.setValue(float(cfg["nf_fy"]))
        if "nf_hold" in cfg: self.nf_hold.setChecked(bool(cfg["nf_hold"]))
        if "nf_pull" in cfg: self.nf_pull.setChecked(bool(cfg["nf_pull"]))
        if "sfx_tone" in cfg: self.sfx_tone.setCurrentText(str(cfg["sfx_tone"]))
        if "cap_words_per_seg" in cfg: self.cap_words_per_seg.setValue(int(cfg["cap_words_per_seg"]))
        if "cap_max_dur" in cfg: self.cap_max_dur.setValue(float(cfg["cap_max_dur"]))
        if "cap_pause_gap" in cfg: self.cap_pause_gap.setValue(float(cfg["cap_pause_gap"]))
        if "cap_word_pop" in cfg: self.cap_word_pop.setChecked(bool(cfg["cap_word_pop"]))
        if "cap_inline_hl" in cfg: self.cap_inline_hl.setChecked(bool(cfg["cap_inline_hl"]))
        if "cap_mode_clone" in cfg:
            clone_on = bool(cfg["cap_mode_clone"])
            self.cap_mode_clone.setChecked(clone_on)
            self.cap_mode_preset.setChecked(not clone_on)
        if "cap_preset" in cfg: self.cap_preset.setCurrentText(str(cfg["cap_preset"]))
        if "cap_font" in cfg: self.cap_font_combo.setCurrentText(str(cfg["cap_font"]))
        if "cap_hl_font" in cfg: self.cap_hl_font_combo.setCurrentText(str(cfg["cap_hl_font"]))
        if "cap_anim" in cfg: self.cap_anim_combo.setCurrentText(str(cfg["cap_anim"]))
        if "cap_word_fonts" in cfg: self.cap_word_fonts.setText(str(cfg["cap_word_fonts"]))
        if "cap_body_mode" in cfg: self.cap_body_mode.setCurrentText(str(cfg["cap_body_mode"]))
        if "cap_native_intro" in cfg: self.cap_native_intro.setCurrentText(str(cfg["cap_native_intro"]))
        if "cap_native_outro" in cfg: self.cap_native_outro.setCurrentText(str(cfg["cap_native_outro"]))
        if "cap_native_loop" in cfg: self.cap_native_loop.setCurrentText(str(cfg["cap_native_loop"]))
        if "cap_hl_enabled" in cfg: self.cap_hl_enabled.setChecked(bool(cfg["cap_hl_enabled"]))
        if "cap_hl_keywords" in cfg: self.cap_hl_keywords.setText(str(cfg["cap_hl_keywords"]))
        if "cap_hl_numbers" in cfg: self.cap_hl_numbers.setChecked(bool(cfg["cap_hl_numbers"]))
        if "cap_hl_caps" in cfg: self.cap_hl_caps.setChecked(bool(cfg["cap_hl_caps"]))
        if "cap_hl_color" in cfg: self.cap_hl_color.setText(str(cfg["cap_hl_color"]))
        if "cap_hl_scale" in cfg: self.cap_hl_scale.setValue(float(cfg["cap_hl_scale"]))
        if "ov_size_chk" in cfg: self.ov_size_chk.setChecked(bool(cfg["ov_size_chk"]))
        if "ov_size" in cfg: self.ov_size.setValue(float(cfg["ov_size"]))
        if "ov_y_chk" in cfg: self.ov_y_chk.setChecked(bool(cfg["ov_y_chk"]))
        if "ov_y" in cfg: self.ov_y.setValue(float(cfg["ov_y"]))
        if "ov_col_chk" in cfg: self.ov_col_chk.setChecked(bool(cfg["ov_col_chk"]))
        if "ov_col" in cfg: self.ov_col.setText(str(cfg["ov_col"]))
        if "cap_glow_hex" in cfg: self.cap_glow_hex.setText(str(cfg["cap_glow_hex"]))
        self._sync_dependent_controls()
        self._update_caption_preview(animate=False)

    def _load_selected_preset(self) -> None:
        name = self.profile_combo.currentText()
        if not name:
            return
        try:
            cfg = ops.load_studio_preset(name)
            self._apply_preset_config(cfg)
            self.status_label.setText(f"✓ Loaded Studio Preset '{name}'.")
        except Exception as exc:
            QMessageBox.warning(self, "Preset Load Error", f"Failed to load preset '{name}': {exc}")

    def _save_preset_dialog(self) -> None:
        name, ok = QInputDialog.getText(self, "Save Studio Preset", "Preset name:", text=self.profile_combo.currentText() or "MyPreset")
        if not ok or not name.strip():
            return
        p = ops.save_studio_preset(name.strip(), self._gather_preset_config())
        self._refresh_preset_combo()
        self.profile_combo.setCurrentText(p.stem)
        self.status_label.setText(f"✓ Saved Studio Preset '{p.stem}'.")

    def _delete_selected_preset(self) -> None:
        name = self.profile_combo.currentText()
        if name and ops.delete_studio_preset(name):
            self._refresh_preset_combo()
            self.status_label.setText(f"Deleted preset '{name}'.")

    def _run_async(self, busy_msg: str, fn: Callable[..., Any], on_ok: Callable[[Any], None], *, pass_progress: bool = False) -> None:
        if self._active_worker and self._active_worker.isRunning():
            QMessageBox.information(self, "Busy", "Another task is currently running. Please wait.")
            return
        self.status_label.setText(f"⏳ {busy_msg}")
        worker = TaskWorker(fn, pass_progress=pass_progress)
        worker.progress.connect(lambda msg: self.status_label.setText(f"⏳ {msg}"))

        def _cleanup(w=worker) -> None:
            if self._active_worker is w:
                self._active_worker = None
            self._sync_draft_action_buttons()
            self._update_history_buttons()
            w.deleteLater()

        worker.finished_ok.connect(on_ok)
        worker.failed.connect(
            lambda err: (
                self.status_label.setText(f"Error: {err}"),
                QMessageBox.warning(self, "CapCut Studio Error", err),
            )
        )
        worker.finished.connect(_cleanup)
        self._active_worker = worker
        self._sync_draft_action_buttons()
        self._update_history_buttons()
        worker.start()

    def _require_draft(self) -> Path | None:
        d = self._current_draft()
        if not d:
            QMessageBox.warning(self, "No Draft", "Select or create a CapCut draft first.")
            return None
        return d

    def _create_draft_dialog(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Choose Video for New CapCut Draft",
            str(ops.ROOT / "input"),
            "Videos (*.mp4 *.mov *.mkv *.webm)",
        )
        if not path:
            return
        src = Path(path)
        name = f"{src.stem}_studio"
        self._run_async(
            f"Creating CapCut draft '{name}'...",
            lambda: ops.create_draft_from_video(src, name),
            lambda _res: (self._refresh_drafts(), self.status_label.setText(f"✓ Created draft '{name}'.")),
        )

    def _undo_last_snapshot(self) -> None:
        d = self._require_draft()
        if not d:
            return
        u, _ = ops.history_counts(d)
        if u == 0:
            QMessageBox.information(self, "Nothing to Undo", "No previous tool edits to undo for this draft.")
            return
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            "Undoing last edit...",
            lambda: ops.run_with_safe_capcut_reload(d, lambda: ops.undo_last_edit(d), auto_reload=auto),
            lambda res: (
                self._refresh_drafts(),
                self.status_label.setText(f"↩ Undid step ({res[0]}). Undo: {res[1]} | Redo: {res[2]}"),
            ),
        )

    def _redo_last_snapshot(self) -> None:
        d = self._require_draft()
        if not d:
            return
        _, r = ops.history_counts(d)
        if r == 0:
            QMessageBox.information(self, "Nothing to Redo", "No undone edits to redo for this draft.")
            return
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            "Redoing edit...",
            lambda: ops.run_with_safe_capcut_reload(d, lambda: ops.redo_last_edit(d), auto_reload=auto),
            lambda res: (
                self._refresh_drafts(),
                self.status_label.setText(f"↪ Redid step ({res[0]}). Undo: {res[1]} | Redo: {res[2]}"),
            ),
        )

    def _clear_reframe(self) -> None:
        d = self._require_draft()
        if not d:
            return
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            "Clearing Reframe keyframes...",
            lambda: ops.run_with_safe_capcut_reload(d, lambda: ops.clear_reframe_keyframes(d), auto_reload=auto),
            lambda n: (self._refresh_drafts(), self.status_label.setText(f"✓ Cleared Reframe keyframes from {n} clip(s).")),
        )

    def _clear_zooms(self) -> None:
        d = self._require_draft()
        if not d:
            return
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            "Clearing zoom keyframes...",
            lambda: ops.run_with_safe_capcut_reload(d, lambda: ops.clear_zoom_keyframes(d), auto_reload=auto),
            lambda n: (self._refresh_drafts(), self.status_label.setText(f"✓ Cleared zoom keyframes from {n} clip(s).")),
        )

    def _clear_sfx(self) -> None:
        d = self._require_draft()
        if not d:
            return
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            "Clearing SFX tracks...",
            lambda: ops.run_with_safe_capcut_reload(d, lambda: ops.clear_sfx_tracks(d), auto_reload=auto),
            lambda n: (self._refresh_drafts(), self.status_label.setText(f"✓ Removed {n} SFX audio track(s).")),
        )

    def _clear_captions(self) -> None:
        d = self._require_draft()
        if not d:
            return
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            "Clearing Studio captions track...",
            lambda: ops.run_with_safe_capcut_reload(d, lambda: ops.clear_captions_track(d), auto_reload=auto),
            lambda n: (self._refresh_drafts(), self.status_label.setText(f"✓ Removed {n} Studio caption track(s).")),
        )

    def _reload_capcut(self) -> None:
        d = self._current_draft()
        if not d:
            self._run_async(
                "Opening CapCut...",
                ops.launch_capcut,
                lambda ok: self.status_label.setText("✓ CapCut launched." if ok else "CapCut.exe not found."),
            )
            return
        self._run_async(
            "Quick-reloading draft in CapCut (no app restart)...",
            lambda: ops.quick_reload_draft(d),
            lambda ok: self.status_label.setText(
                "✓ Draft reloaded inside CapCut!" if ok else "Switch CapCut to Home and click your draft."
            ),
        )

    def _validate_hex_inputs(self) -> tuple[str | None, str | None] | None:
        ov_col = None
        if self.ov_col_chk.isChecked():
            raw = self.ov_col.text().strip()
            if not re.fullmatch(r"#?[0-9A-Fa-f]{6}", raw):
                QMessageBox.warning(self, "Invalid Color", "Override caption color must be a 6-digit hex code like #FFFFFF.")
                return None
            ov_col = raw if raw.startswith("#") else f"#{raw}"
            self.ov_col.setText(ov_col.upper())

        hl_col = None
        if self.cap_hl_enabled.isChecked():
            raw = self.cap_hl_color.text().strip()
            if not re.fullmatch(r"#?[0-9A-Fa-f]{6}", raw):
                QMessageBox.warning(self, "Invalid Color", "Highlight color must be a 6-digit hex code like #FFD60A.")
                return None
            hl_col = raw if raw.startswith("#") else f"#{raw}"
            self.cap_hl_color.setText(hl_col.upper())

        return ov_col, hl_col

    def _run_full_stack(self) -> None:
        d = self._require_draft()
        if not d:
            return
        if self.batch_rf_chk.isChecked() and self.rf_min_zoom.value() > self.rf_max_zoom.value():
            QMessageBox.warning(self, "Invalid Reframe Range", "Reframe Min Zoom cannot exceed Max Zoom.")
            return
        cols = self._validate_hex_inputs()
        if cols is None:
            return
        ov_col, hl_col = cols

        clone_tpl = None
        hl_tpl = None
        if self.batch_cap_chk.isChecked() and self.cap_mode_clone.isChecked():
            tpl_dir = self.tpl_draft_combo.currentData()
            c_idx = self.tpl_clip_combo.currentIndex()
            if not tpl_dir or c_idx < 0 or c_idx >= len(self._template_clips):
                QMessageBox.warning(self, "Select Template Clip", "Pick a CapCut Style Draft clip to clone or switch to Built-in Preset.")
                return
            clip = self._template_clips[c_idx]
            clone_tpl = (Path(tpl_dir), clip.track_index, clip.seg_index)
            hl_tpl = self.tpl_hl_combo.currentData() if self.cap_hl_enabled.isChecked() else None

        existing_cues = self._collect_table_cues(quiet_if_empty=True) if self.srt_table.rowCount() > 0 else []
        if existing_cues is None:
            return

        auto = self.auto_reload_chk.isChecked()
        kwargs: dict[str, Any] = {
            "do_auto_editor": self.batch_ae_chk.isChecked(),
            "ae_margin": f"{self.ae_margin.value():.2f}s",
            "ae_threshold_pct": self.ae_thresh.currentText(),
            "ae_split_pauses": self.ae_split_pauses.isChecked(),
            "fade_in_ms": self.fade_in_ms.value(),
            "fade_out_ms": self.fade_out_ms.value(),
            "transition_name": self.tr_combo.currentText(),
            "transition_dur_ms": self.tr_dur_ms.value(),
            "do_reframe": self.batch_rf_chk.isChecked(),
            "aspect": self.rf_aspect.currentText(),
            "rf_curve_profile": self.rf_curve.currentText(),
            "rf_no_face": not self.rf_face.isChecked(),
            "rf_overrides": {
                "min_zoom": self.rf_min_zoom.value(),
                "max_zoom": self.rf_max_zoom.value(),
                "deadzone": self.rf_deadzone.value(),
                "motion_response": self.rf_resp.value(),
                "motion_damping": self.rf_damp.value(),
                "switch_boost": self.rf_switch.value(),
            },
            "do_naifu": self.batch_nf_chk.isChecked(),
            "zoom_trigger": self.nf_trigger.currentText(),
            "zoom_sensitivity": self.nf_sens.currentText(),
            "zoom_director_mode": DIRECTOR_MODES.get(self.nf_director.currentText(), "smart"),
            "zoom_track_face": self.nf_face_track.isChecked(),
            "zoom_amount": self.nf_amt.value(),
            "zoom_escalation_pct": self.nf_esc.value(),
            "zoom_ramp_sec": self.nf_ramp.value(),
            "zoom_style": self.nf_style.currentText(),
            "zoom_curve_profile": self.nf_curve.currentText(),
            "zoom_axis_mode": self.nf_axis.currentText(),
            "zoom_focus_x": self.nf_fx.value(),
            "zoom_focus_y": self.nf_fy.value(),
            "zoom_hold_until_pause": self.nf_hold.isChecked(),
            "camera_pull": self.nf_pull.isChecked(),
            "do_sfx": self.batch_sfx_chk.isChecked(),
            "sfx_tone": self.sfx_tone.currentText(),
            "do_captions": self.batch_cap_chk.isChecked(),
            "caption_preset": self.cap_preset.currentText(),
            "word_by_word": self.cap_word_pop.isChecked(),
            "inline_word_highlights": self.cap_inline_hl.isChecked(),
            "cap_words_per_seg": self.cap_words_per_seg.value(),
            "cap_max_dur_sec": self.cap_max_dur.value(),
            "cap_pause_gap_sec": self.cap_pause_gap.value(),
            "cap_cues_override": existing_cues or None,
            "clone_template": clone_tpl,
            "highlight_template_clip": hl_tpl,
            "override_size": self.ov_size.value() if self.ov_size_chk.isChecked() else None,
            "override_y": self.ov_y.value() if self.ov_y_chk.isChecked() else None,
            "override_color_hex": ov_col,
            "glow_color_hex": self._normalized_glow_hex(),
            "override_font_path": self.cap_font_combo.currentData() or None,
            "override_kf_anim": None if self.cap_anim_combo.currentText() == "(Preset Default)" else self.cap_anim_combo.currentText(),
            "highlight_keywords": [k.strip() for k in self.cap_hl_keywords.text().split(",") if k.strip()] if self.cap_hl_enabled.isChecked() else [],
            "highlight_numbers": self.cap_hl_numbers.isChecked() if self.cap_hl_enabled.isChecked() else False,
            "highlight_caps": self.cap_hl_caps.isChecked() if self.cap_hl_enabled.isChecked() else False,
            "highlight_color_hex": hl_col,
            "highlight_font_path": self.cap_hl_font_combo.currentData() or None,
            "word_font_overrides": self._parse_word_font_overrides() or None,
            "highlight_scale_mult": self.cap_hl_scale.value() if self.cap_hl_enabled.isChecked() else 1.0,
            "body_engagement": self.cap_body_mode.currentText(),
            "native_intro": self.cap_native_intro.currentText(),
            "native_outro": self.cap_native_outro.currentText(),
            "native_loop": self.cap_native_loop.currentText(),
        }

        self._run_async(
            "Running Full Stack...",
            lambda: ops.run_with_safe_capcut_reload(
                d,
                lambda: ops.run_batch_stack(d, **kwargs),
                auto_reload=auto,
            ),
            lambda res: (
                self._refresh_drafts(),
                self.status_label.setText("✓ Full Stack applied: " + ", ".join(f"{k}={v}" for k, v in res.items())),
            ),
        )

    # ------------------------------------------------------------------
    # Tool Handlers
    # ------------------------------------------------------------------

    def _preview_saved_draft_timeline(self) -> None:
        d = self._require_draft()
        if not d:
            return
        start_s = self.studio_monitor.start_seconds()
        dur_s = self.studio_monitor.duration_seconds()
        self._run_async(
            f"Rendering {dur_s:.0f}s draft timeline preview from {start_s:.1f}s...",
            lambda: sprev.render_draft_timeline_preview(d, start_sec=start_s, duration_sec=dur_s),
            lambda res: (
                self.studio_monitor.load_video(res[0], res[1], f"Saved Draft ({dur_s:.0f}s @ {start_s:.1f}s)"),
                self.status_label.setText(f"▶ Playing {dur_s:.0f}s Saved Draft preview."),
            ),
        )

    def _preview_auto_editor(self) -> None:
        d = self._require_draft()
        if not d:
            return
        start_s = self.studio_monitor.start_seconds()
        dur_s = self.studio_monitor.duration_seconds()
        thresh = self.ae_thresh.currentText()
        keeps = self.ae_wave_strip.kept_overrides() if hasattr(self, "ae_wave_strip") else None
        fade_ms = 35 if (hasattr(self, "ae_micro_fade_chk") and self.ae_micro_fade_chk.isChecked()) else 0
        self._run_async(
            f"Analyzing {dur_s:.0f}s Auto-Editor cuts preview from {start_s:.1f}s...",
            lambda: sprev.render_auto_editor_preview(
                d, start_sec=start_s, duration_sec=dur_s, threshold_pct=thresh, keep_bars=keeps, micro_fade_ms=fade_ms
            ),
            lambda res: (
                self.ae_wave_strip.set_bars(res[2]),
                self.studio_monitor.load_video(res[0], res[1], f"Auto-Editor Cuts ({dur_s:.0f}s, {thresh})"),
                self.status_label.setText(f"▶ Previewed {dur_s:.0f}s Auto-Editor keep/silence cut map (click red bars to keep pauses)."),
            ),
        )

    def _preview_reframe(self) -> None:
        d = self._require_draft()
        if not d:
            return
        start_s = self.studio_monitor.start_seconds()
        dur_s = self.studio_monitor.duration_seconds()
        aspect = self.rf_aspect.currentText()
        min_z = self.rf_min_zoom.value()
        max_z = self.rf_max_zoom.value()
        deadz = self.rf_deadzone.value()
        resp = self.rf_resp.value()
        damp = self.rf_damp.value()
        tface = self.rf_face.isChecked()
        self._run_async(
            f"Rendering {dur_s:.0f}s Reframe crop preview ({aspect})...",
            lambda: sprev.render_reframe_preview(
                d,
                aspect=aspect,
                start_sec=start_s,
                duration_sec=dur_s,
                min_zoom=min_z,
                max_zoom=max_z,
                deadzone=deadz,
                response=resp,
                damping=damp,
                track_face=tface,
            ),
            lambda res: (
                self.studio_monitor.load_video(res[0], res[1], f"Reframe {aspect} ({dur_s:.0f}s)"),
                self.status_label.setText(f"▶ Playing {dur_s:.0f}s Reframe subject-lock preview."),
            ),
        )

    def _on_nf_curve_preset_changed(self, curve_name: str) -> None:
        spec = CURVE_PROFILES.get(curve_name, CURVE_PROFILES["Ease In-Out"])
        if hasattr(self, "nf_accel_out") and hasattr(self, "nf_decel_in"):
            self.nf_accel_out.blockSignals(True)
            self.nf_decel_in.blockSignals(True)
            self.nf_accel_out.setValue(int(round(spec[1] * 100.0)))
            self.nf_decel_in.setValue(int(round(spec[2] * 100.0)))
            self.nf_accel_out.blockSignals(False)
            self.nf_decel_in.blockSignals(False)
        self._sync_nf_curve_graph()

    def _current_nf_handles(self) -> tuple[float, float] | None:
        if not (hasattr(self, "nf_accel_out") and hasattr(self, "nf_decel_in")):
            return None
        return (self.nf_accel_out.value() / 100.0, self.nf_decel_in.value() / 100.0)

    def _sync_nf_curve_graph(self) -> None:
        if hasattr(self, "nf_curve_graph"):
            self.nf_curve_graph.set_curve_state(self.nf_curve.currentText(), self.nf_amt.value(), self._current_nf_handles())

    def _refresh_draft_targets(self) -> None:
        d = self._current_draft()
        for combo_name in ("nf_target_combo", "fx_target_combo"):
            cb = getattr(self, combo_name, None)
            if cb is not None:
                cb.clear()
        if not d:
            return
        try:
            targets = ops.list_draft_zoom_targets(d)
        except Exception:
            targets = []
        for t in targets:
            for combo_name in ("nf_target_combo", "fx_target_combo"):
                cb = getattr(self, combo_name, None)
                if cb is not None:
                    cb.addItem(t["label"], t)
        if targets:
            self.status_label.setText(f"✓ Loaded {len(targets)} Caption/Graphic target(s) from active CapCut draft.")

    def _build_sweep_moment_from_target(self, tgt: dict[str, Any], sweep_mode: str) -> ZoomMoment:
        s = float(tgt.get("start_sec", 0.0))
        e = max(s + 0.8, float(tgt.get("end_sec", s + 1.5)))
        fx0 = max(-0.85, min(0.85, float(tgt.get("x", 0.0))))
        fy0 = max(-0.85, min(0.85, float(tgt.get("y", -0.45))))
        fx1: float | None = None
        fy1: float | None = None
        if "Pan Right" in sweep_mode:
            fx1 = min(0.85, fx0 + 0.28)
            fy1 = fy0
        elif "Pan Left" in sweep_mode:
            fx1 = max(-0.85, fx0 - 0.28)
            fy1 = fy0
        elif "Sweep Left" in sweep_mode:
            fx0 = max(-0.85, fx0 - 0.20)
            fx1 = min(0.85, fx0 + 0.40)
            fy1 = fy0
        elif "Rise Up" in sweep_mode:
            fx1 = fx0
            fy1 = min(0.85, fy0 + 0.20)
        return ZoomMoment(
            round(s, 3),
            round(e, 3),
            0.0,
            str(tgt.get("text", "")),
            move_style="pan_sweep" if fx1 is not None else "whip",
            focus_x=round(fx0, 3),
            focus_y=round(fy0, 3),
            pan_end_x=round(fx1, 3) if fx1 is not None else None,
            pan_end_y=round(fy1, 3) if fy1 is not None else None,
            target_kind=str(tgt.get("kind", "caption")).lower(),
        )

    def _add_selected_target_zoom(self) -> None:
        if self.nf_target_combo.count() == 0:
            self._refresh_draft_targets()
        tgt = self.nf_target_combo.currentData()
        if not isinstance(tgt, dict):
            QMessageBox.information(self, "No Draft Targets", "Apply Captions or Graphic Overlays to the draft first, then click ↻.")
            return
        sweep = self.nf_pan_sweep.currentText()
        m = self._build_sweep_moment_from_target(tgt, sweep)
        self._zoom_moments.append(m)
        pan_txt = f" -> ({m.pan_end_x:+.2f},{m.pan_end_y:+.2f})" if m.pan_end_x is not None else ""
        it = QListWidgetItem(f'{m.start:.2f}s → {m.end:.2f}s [{m.target_kind.title()}] ({m.focus_x:+.2f},{m.focus_y:+.2f}{pan_txt}) — "{m.words[:24]}"')
        it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        it.setCheckState(Qt.CheckState.Checked)
        self.nf_list.addItem(it)
        if hasattr(self, "studio_monitor"):
            self.studio_monitor.start_spin.setValue(max(0.0, round(m.start - 0.35, 1)))
        self.status_label.setText(f'✓ Added {m.target_kind} zoom [{sweep}] for "{m.words[:22]}" — click ▶ Preview Zoom!')

    def _auto_zoom_all_caption_targets(self) -> None:
        d = self._require_draft()
        if not d:
            return
        targets = [t for t in ops.list_draft_zoom_targets(d) if t.get("kind") == "Caption"]
        if not targets:
            QMessageBox.information(self, "No Captions in Draft", "Apply TS Caps captions to the CapCut draft first.")
            return
        sweep = self.nf_pan_sweep.currentText()
        added = 0
        last_e = -1e9
        for tgt in targets:
            if float(tgt["start_sec"]) < last_e + 1.2:
                continue
            m = self._build_sweep_moment_from_target(tgt, sweep)
            self._zoom_moments.append(m)
            pan_txt = f" -> ({m.pan_end_x:+.2f},{m.pan_end_y:+.2f})" if m.pan_end_x is not None else ""
            it = QListWidgetItem(f'{m.start:.2f}s → {m.end:.2f}s [Caption] ({m.focus_x:+.2f},{m.focus_y:+.2f}{pan_txt}) — "{m.words[:24]}"')
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked)
            self.nf_list.addItem(it)
            last_e = m.end
            added += 1
        self.status_label.setText(f"✓ Added {added} spaced Caption Target Zoom(s) [{sweep}]. Click ▶ Preview Zoom or 2. Apply Zooms!")

    def _preview_naifu_zoom(self) -> None:
        d = self._require_draft()
        if not d:
            return
        start_s = self.studio_monitor.start_seconds()
        dur_s = self.studio_monitor.duration_seconds()
        amt = self.nf_amt.value()
        curve = self.nf_curve.currentText()
        handles = self._current_nf_handles()
        axis = self.nf_axis.currentText()
        fx, fy = self.nf_fx.value(), self.nf_fy.value()
        ramp = self.nf_ramp.value()
        moments = list(self._zoom_moments) if self._zoom_moments else None
        safe_z = self.studio_monitor.safe_zone_chk.isChecked() if hasattr(self.studio_monitor, "safe_zone_chk") else False
        split_cmp = self.studio_monitor.split_cmp_chk.isChecked() if hasattr(self.studio_monitor, "split_cmp_chk") else False
        self._run_async(
            f"Rendering {dur_s:.0f}s Naifu Zoom preview ({curve}, {amt:.0f}%)...",
            lambda: sprev.render_zoom_preview(
                d,
                start_sec=start_s,
                duration_sec=dur_s,
                zoom_amount=amt,
                curve_profile=curve,
                custom_handles=handles,
                axis_mode=axis,
                focus_x=fx,
                focus_y=fy,
                ramp_sec=ramp,
                moments=moments,
                safe_zones=safe_z,
                split_compare=split_cmp,
            ),
            lambda res: (
                self.studio_monitor.load_video(res[0], res[1], f"Naifu Zoom {amt:.0f}% ({curve})"),
                self.status_label.setText(f"▶ Playing {dur_s:.0f}s Keyframe Zoom preview."),
            ),
        )

    def _run_auto_editor(self) -> None:
        d = self._require_draft()
        if not d:
            return
        margin = f"{self.ae_margin.value():.2f}s"
        thresh = self.ae_thresh.currentText()
        split_pauses = self.ae_split_pauses.isChecked()
        fade_ms = 35 if (hasattr(self, "ae_micro_fade_chk") and self.ae_micro_fade_chk.isChecked()) else 0
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            "Running Auto-Editor adaptive cut & pause splitter...",
            lambda: ops.run_with_safe_capcut_reload(
                d,
                lambda: ops.run_auto_editor_cut(
                    d, margin=margin, threshold_pct=thresh, split_pauses=split_pauses, micro_fade_ms=fade_ms
                ),
                auto_reload=auto,
            ),
            lambda res: (
                self._refresh_drafts(),
                self._reload_ae_gaps_table(),
                self.status_label.setText(f"✓ Split into {res[0]} visible timeline clips ({len(res[1])} cut silence gaps)."),
            ),
        )

    def _split_pauses_now(self) -> None:
        d = self._require_draft()
        if not d:
            return
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            "Splitting continuous center clips at speech pauses...",
            lambda: ops.run_with_safe_capcut_reload(d, lambda: ops.split_video_at_pauses(d), auto_reload=auto),
            lambda n: (
                self._refresh_drafts(),
                self.status_label.setText(f"✓ Split video track into {n} visible clips ready for transitions."),
            ),
        )

    def _reload_ae_gaps_table(self) -> None:
        d = self._current_draft()
        self.ae_table.setRowCount(0)
        if not d:
            return
        gaps = ops.list_deleted_silence_gaps(d)
        self.ae_table.setRowCount(len(gaps))
        for r, g in enumerate(gaps):
            idx_it = QTableWidgetItem(str(g.index))
            idx_it.setData(Qt.ItemDataRole.UserRole, int(g.index))
            self.ae_table.setItem(r, 0, idx_it)
            self.ae_table.setItem(r, 1, QTableWidgetItem(f"{g.source_start_sec:.2f}s → {g.source_end_sec:.2f}s"))
            self.ae_table.setItem(r, 2, QTableWidgetItem(f"{g.duration_sec:.2f}s"))
            self.ae_table.setItem(r, 3, QTableWidgetItem("Restored" if g.restored else "Cut"))

    def _restore_selected_gap(self) -> None:
        d = self._require_draft()
        if not d:
            return
        row = self.ae_table.currentRow()
        it = self.ae_table.item(row, 0) if row >= 0 else None
        if not it:
            QMessageBox.information(self, "Select Row", "Select a cut silence row to restore.")
            return
        gap_val = it.data(Qt.ItemDataRole.UserRole)
        gap_idx = int(gap_val) if gap_val is not None else int(it.text())
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Restoring deleted silence #{gap_idx}...",
            lambda: ops.run_with_safe_capcut_reload(d, lambda: ops.restore_silence_gap(d, gap_idx), auto_reload=auto),
            lambda ok: (
                self._refresh_drafts(),
                self._reload_ae_gaps_table(),
                self.status_label.setText(
                    f"✓ Restored deleted silence #{gap_idx} onto CapCut timeline."
                    if ok else "Selected gap was already restored or unavailable."
                ),
            ),
        )

    def _scan_fillers(self) -> None:
        d = self._require_draft()
        if not d:
            return
        terms = [t.strip() for t in self.fil_terms.text().split(",") if t.strip()]
        rep = self.fil_repeats.isChecked()
        self._run_async(
            "Scanning speech for filler words...",
            lambda: ops.detect_filler_words(d, terms, include_repeats=rep),
            self._on_fillers_scanned,
        )

    def _on_fillers_scanned(self, hits: list[ops.FillerHit]) -> None:
        self._filler_hits = hits
        self.fil_list.clear()
        for h in hits:
            it = QListWidgetItem(f'[{h.kind}] "{h.word}"  ({h.start_sec:.2f}s → {h.end_sec:.2f}s)')
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked)
            self.fil_list.addItem(it)
        self.status_label.setText(f"✓ Found {len(hits)} filler/repeat hit(s). Uncheck any to keep, then click Cut Checked Fillers.")

    def _toggle_filler_checks(self, checked: bool) -> None:
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        for i in range(self.fil_list.count()):
            self.fil_list.item(i).setCheckState(state)

    def _cut_checked_fillers(self) -> None:
        d = self._require_draft()
        if not d:
            return
        intervals = [
            (self._filler_hits[i].start_sec, self._filler_hits[i].end_sec)
            for i in range(self.fil_list.count())
            if self.fil_list.item(i).checkState() == Qt.CheckState.Checked
        ]
        if not intervals:
            QMessageBox.information(self, "None Checked", "Check at least one filler word to cut.")
            return
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Cutting {len(intervals)} filler word(s) non-destructively...",
            lambda: ops.run_with_safe_capcut_reload(
                d, lambda: ops.cut_source_intervals_in_draft(d, intervals), auto_reload=auto
            ),
            lambda res: (
                self._refresh_drafts(),
                self.status_label.setText(f"✓ Cut fillers into {res[0]} clips (restorable in Silences tab or Undo)."),
            ),
        )

    def _reload_clips_fade_table(self) -> None:
        d = self._current_draft()
        self.fade_table.setRowCount(0)
        if not d:
            return
        try:
            clips = ops.list_timeline_clips(d)
        except Exception:
            return
        self.fade_table.setRowCount(len(clips))
        for r, c in enumerate(clips):
            chk = QTableWidgetItem("")
            chk.setFlags((chk.flags() & ~Qt.ItemFlag.ItemIsEditable) | Qt.ItemFlag.ItemIsUserCheckable)
            chk.setCheckState(Qt.CheckState.Checked)
            chk.setData(Qt.ItemDataRole.UserRole, int(c.index))
            self.fade_table.setItem(r, 0, chk)
            self.fade_table.setItem(r, 1, QTableWidgetItem(str(c.index)))
            self.fade_table.setItem(r, 2, QTableWidgetItem(f"{c.timeline_start_sec:.2f}s → {c.timeline_end_sec:.2f}s"))
            self.fade_table.setItem(r, 3, QTableWidgetItem(f"{c.fade_in_ms} ms"))
            self.fade_table.setItem(r, 4, QTableWidgetItem(f"{c.fade_out_ms} ms"))

    def _set_fade_checks(self, checked: bool) -> None:
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        for r in range(self.fade_table.rowCount()):
            it = self.fade_table.item(r, 0)
            if it is not None:
                it.setCheckState(state)

    def _checked_fade_indices(self) -> list[int]:
        out: list[int] = []
        for r in range(self.fade_table.rowCount()):
            chk = self.fade_table.item(r, 0)
            idx_it = self.fade_table.item(r, 1)
            if chk is not None and chk.checkState() == Qt.CheckState.Checked:
                val = chk.data(Qt.ItemDataRole.UserRole)
                if val is not None:
                    out.append(int(val))
                elif idx_it is not None:
                    out.append(int(idx_it.text()))
        return out

    def _apply_fades(self, *, apply_all: bool, force_zero: bool = False) -> None:
        d = self._require_draft()
        if not d:
            return
        indices = None if apply_all else self._checked_fade_indices()
        if indices is not None and not indices:
            QMessageBox.information(self, "No Clips Checked", "Check at least one clip row or click Apply to ALL Clips.")
            return
        f_in = 0 if force_zero else self.fade_in_ms.value()
        f_out = 0 if force_zero else self.fade_out_ms.value()
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Applying audio fades ({f_in}ms in / {f_out}ms out)...",
            lambda: ops.run_with_safe_capcut_reload(
                d, lambda: ops.apply_audio_fades(d, f_in, f_out, clip_indices=indices), auto_reload=auto
            ),
            lambda n: (
                self._refresh_drafts(),
                self.status_label.setText(f"✓ Updated audio fades on {n} clip(s) ({f_in}ms in / {f_out}ms out)."),
            ),
        )

    def _clear_fades_checked_or_all(self) -> None:
        checked = self._checked_fade_indices()
        if not checked:
            ans = QMessageBox.question(
                self,
                "Clear ALL Fades?",
                "No individual clips are checked. Clear fades from ALL clips in this draft?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if ans != QMessageBox.StandardButton.Yes:
                return
        self._apply_fades(apply_all=not bool(checked), force_zero=True)

    def _apply_transitions(self, *, apply_all: bool) -> None:
        d = self._require_draft()
        if not d:
            return
        tname = self.tr_combo.currentText()
        if not tname or tname == "(None)":
            QMessageBox.information(self, "Select Transition", "Choose a CapCut transition effect first.")
            return
        indices = None if apply_all else self._checked_fade_indices()
        if indices is not None and not indices:
            QMessageBox.information(self, "No Clips Checked", "Check clips in Audio Fades tab or click Apply Between ALL Cuts.")
            return
        dur_ms = self.tr_dur_ms.value()
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Adding {tname} transitions ({dur_ms}ms)...",
            lambda: ops.run_with_safe_capcut_reload(
                d, lambda: ops.apply_transitions_to_cuts(d, tname, dur_ms, clip_indices=indices), auto_reload=auto
            ),
            lambda n: (self._refresh_drafts(), self.status_label.setText(f"✓ Added {tname} to {n} cut boundary(s).")),
        )

    def _clear_transitions(self) -> None:
        d = self._require_draft()
        if not d:
            return
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            "Clearing transitions...",
            lambda: ops.run_with_safe_capcut_reload(
                d, lambda: ops.apply_transitions_to_cuts(d, None), auto_reload=auto
            ),
            lambda n: (self._refresh_drafts(), self.status_label.setText(f"✓ Cleared transitions on {n} clip(s).")),
        )

    def _run_reframe(self) -> None:
        d = self._require_draft()
        if not d:
            return
        if self.rf_min_zoom.value() > self.rf_max_zoom.value():
            QMessageBox.warning(self, "Invalid Zoom Range", "Min Zoom cannot be greater than Max Zoom.")
            return
        aspect = self.rf_aspect.currentText()
        step = self.rf_step.value()
        curve = self.rf_curve.currentText()
        no_face = not self.rf_face.isChecked()
        overrides = {
            "min_zoom": self.rf_min_zoom.value(),
            "max_zoom": self.rf_max_zoom.value(),
            "deadzone": self.rf_deadzone.value(),
            "motion_response": self.rf_resp.value(),
            "motion_damping": self.rf_damp.value(),
            "switch_boost": self.rf_switch.value(),
        }
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Running Reframe ({aspect}, {curve}) & generating CapCut keyframes...",
            lambda: ops.run_with_safe_capcut_reload(
                d,
                lambda: ops.apply_reframe_keyframes(
                    d,
                    aspect=aspect,
                    sample_interval_sec=step,
                    curve_profile=curve,
                    no_face=no_face,
                    overrides=overrides,
                ),
                auto_reload=auto,
            ),
            lambda count: (
                self._refresh_drafts(),
                self.status_label.setText(f"✓ Applied {count} Reframe keyframes ({curve}) in CapCut."),
            ),
        )

    def _scan_naifu(self) -> None:
        d = self._require_draft()
        if not d:
            return
        trig = self.nf_trigger.currentText()
        if trig == "Manual Only":
            self.status_label.setText("Manual mode: enter t1/t2 and click + Add.")
            return
        d_mode = DIRECTOR_MODES.get(self.nf_director.currentText(), "smart")
        track_face = self.nf_face_track.isChecked()

        if trig == "Captions / Keywords":
            cues = self._collect_table_cues(quiet_if_empty=True)
            if cues is None:
                return
            if not cues:
                cues = ops.resegment_draft_words(d, words_per_segment=self.cap_words_per_seg.value()) or []
            if not cues:
                QMessageBox.information(self, "Need Captions / SRT", "Load an .SRT or run Whisper Transcribe in TS Caps first.")
                return
            kws = [k.strip() for k in self.cap_hl_keywords.text().split(",") if k.strip()]
            moments = detect_caption_zoom_moments(
                cues,
                keywords=kws,
                match_numbers=self.cap_hl_numbers.isChecked(),
                match_uppercase=self.cap_hl_caps.isChecked(),
            )
            if track_face and moments:
                info = ops.get_primary_video_info(d)
                if info["media_path"] and info["media_path"].exists():
                    moments = ops._detect_face_focus_points(info["media_path"], moments, info["segments"])
            self._on_naifu_scanned((moments, 0.0))
            return

        sens = self.nf_sens.currentText()
        hold = self.nf_hold.isChecked()
        self._run_async(
            "Scanning audio emphasis, hooks & speaker face coordinates...",
            lambda: ops.scan_naifu_zooms(
                d, sensitivity=sens, hold_until_pause=hold, director_mode=d_mode, track_face=track_face
            ),
            self._on_naifu_scanned,
        )

    def _add_manual_zoom_moment(self) -> None:
        s, e = round(self.nf_man_s.value(), 2), round(self.nf_man_e.value(), 2)
        if e <= s:
            QMessageBox.warning(self, "Invalid Range", "t2 must be greater than t1.")
            return
        m = ZoomMoment(s, e, 0.0, "manual")
        self._zoom_moments.append(m)
        item = QListWidgetItem(f"{m.start:.2f}s → {m.end:.2f}s  (manual)")
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        item.setCheckState(Qt.CheckState.Checked)
        self.nf_list.addItem(item)

    def _on_naifu_scanned(self, res: tuple[list[ZoomMoment], float]) -> None:
        moments, _ = res
        self._zoom_moments = moments
        self.nf_list.clear()
        for m in moments:
            words_txt = f' — "{m.words}"' if m.words else ""
            tag = f"{m.peak_db:.0f} dB" if m.peak_db else "caption"
            face_tag = " · Face✓" if m.focus_x is not None else ""
            item = QListWidgetItem(f"{m.start:.2f}s → {m.end:.2f}s  ({tag} · {m.move_style}{face_tag}){words_txt}")
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked)
            self.nf_list.addItem(item)
        self.status_label.setText(f"✓ Found {len(moments)} zoom moment(s) with director pacing. Uncheck any you don't want, then Apply Zooms.")

    def _apply_naifu(self) -> None:
        d = self._require_draft()
        if not d:
            return
        chosen = [
            self._zoom_moments[i]
            for i in range(self.nf_list.count())
            if self.nf_list.item(i).checkState() == Qt.CheckState.Checked
        ]
        pull = self.nf_pull.isChecked()
        if not chosen and not pull:
            QMessageBox.information(self, "No Zoom Moments", "Scan moments (or check Intro Pull / add a manual range) before applying zooms.")
            return
        amt = self.nf_amt.value()
        esc = self.nf_esc.value()
        ramp = self.nf_ramp.value()
        style = self.nf_style.currentText()
        curve = self.nf_curve.currentText()
        axis = self.nf_axis.currentText()
        fx, fy = self.nf_fx.value(), self.nf_fy.value()
        pull = self.nf_pull.isChecked()
        d_mode = DIRECTOR_MODES.get(self.nf_director.currentText(), "smart")
        handles = self._current_nf_handles()
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Writing Director zoom keyframes ({axis}, {curve}) to CapCut...",
            lambda: ops.run_with_safe_capcut_reload(
                d,
                lambda: ops.apply_naifu_zooms(
                    d,
                    chosen,
                    amount_pct=amt,
                    ramp_sec=ramp,
                    escalation_pct=esc,
                    style=style,
                    curve_profile=curve,
                    axis_mode=axis,
                    focus_x=fx,
                    focus_y=fy,
                    camera_pull=pull,
                    director_mode=d_mode,
                    custom_handles=handles,
                ),
                auto_reload=auto,
            ),
            lambda evs: (
                self._refresh_drafts(),
                self.status_label.setText(f"✓ Applied {len(evs)} zoom event(s) ({axis} · {d_mode}) to CapCut."),
            ),
        )

    def _browse_fx_images(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select Images Folder for Effect", str(Path.home()))
        if folder:
            self.fx_images.setText(folder)

    def _refresh_fx_color_btn(self) -> None:
        if not hasattr(self, "fx_color_btn"):
            return
        hex_c = str(getattr(self, "_fx_accent_color", "#FFD60A") or "#FFD60A")
        qc = QColor(hex_c)
        lum = (0.299 * qc.red() + 0.587 * qc.green() + 0.114 * qc.blue()) if qc.isValid() else 180
        fg = "#111318" if lum > 145 else "#F4F4F5"
        self.fx_color_btn.setStyleSheet(
            f"QPushButton {{ background-color: {hex_c}; color: {fg}; border: 1px solid #3B4761; border-radius: 6px; font-weight: 600; }}"
        )

    def _pick_fx_color(self) -> None:
        chosen = QColorDialog.getColor(QColor(self._fx_accent_color), self, "Pick Accent Color")
        if chosen.isValid():
            self._fx_accent_color = chosen.name().upper()
            self._refresh_fx_color_btn()

    def _toggle_fx_advanced(self, checked: bool) -> None:
        if hasattr(self, "fx_adv_panel"):
            self.fx_adv_panel.setVisible(checked)
        if hasattr(self, "fx_adv_toggle"):
            self.fx_adv_toggle.setText("▾ Advanced & Multi-Effect Queue" if checked else "▸ Advanced & Multi-Effect Queue")

    def _on_fx_type_changed(self) -> None:
        fx_id = str(self.fx_combo.currentData() or "").lower()
        is_card = fx_id in ops.CARD_EDITABLE_FX
        if hasattr(self, "fx_card_panel"):
            self.fx_card_panel.setVisible(is_card)

    def _build_fx_item_from_ui(self) -> dict[str, Any] | None:
        fx = self.fx_combo.currentData()
        if not fx:
            return None
        s = round(self.fx_start.value(), 2)
        e = round(max(s + 0.5, self.fx_end.value()), 2)
        item: dict[str, Any] = {"fx": fx, "start": s, "end": e}
        txt = self.fx_text.text().strip()
        if txt:
            item["text"] = txt
        if getattr(self, "_fx_accent_color", None):
            item["color"] = self._fx_accent_color
        fx_low = str(fx).lower()
        if fx_low in ops.CARD_EDITABLE_FX:
            cards = self.fx_photo_deck.get_cards() if hasattr(self, "fx_photo_deck") else []
            if cards:
                item["cards"] = cards
            elif self.fx_images.text().strip():
                item["images"] = self.fx_images.text().strip()
            if hasattr(self, "fx_speed_combo"):
                sp_lbl = self.fx_speed_combo.currentText()
                if fx_low == "carousel-spin":
                    item["speed"] = {"Slow": 0.65, "Normal": 1.0, "Fast": 1.5}.get(sp_lbl, 1.0)
                else:
                    item["speed"] = {"Slow": 1.1, "Normal": 1.9, "Fast": 2.9}.get(sp_lbl, 1.9)
            if hasattr(self, "fx_size_combo"):
                sz_lbl = self.fx_size_combo.currentText()
                item["size"] = {"Small": 0.18, "Medium": 0.24, "Large": 0.31}.get(sz_lbl, 0.24)
            if hasattr(self, "fx_delivery_combo"):
                item["delivery"] = str(self.fx_delivery_combo.currentData() or "capcut_layers")
            if hasattr(self, "fx_behind_person_chk"):
                item["behind_person"] = bool(self.fx_behind_person_chk.isChecked())
        else:
            imgs = self.fx_images.text().strip()
            if imgs:
                item["images"] = imgs
        opts_raw = self.fx_opts.text().strip()
        if opts_raw:
            for part in opts_raw.split(","):
                if "=" not in part:
                    continue
                k, v = part.split("=", 1)
                k, v = k.strip(), v.strip()
                if not k:
                    continue
                try:
                    item[k] = float(v) if "." in v else int(v)
                except ValueError:
                    item[k] = v
        return item

    def _add_fx_to_queue(self) -> None:
        item = self._build_fx_item_from_ui()
        if not item:
            return
        s, e = float(item["start"]), float(item["end"])
        if round(self.fx_end.value(), 2) <= round(self.fx_start.value(), 2):
            QMessageBox.warning(self, "Invalid Range", "End time must be greater than Start time.")
            return
        self._fx_plan.append(item)
        txt = str(item.get("text") or "")
        n_cards = len(item.get("cards") or [])
        card_note = f" [{n_cards} photos]" if n_cards else ""
        opts_raw = self.fx_opts.text().strip()
        extra = f" [{opts_raw}]" if opts_raw else ""
        self.fx_queue.addItem(f"{item['fx']}  [{s:.2f}s → {e:.2f}s]{card_note}" + (f'  "{txt}"' if txt else "") + extra)
        if hasattr(self, "fx_adv_toggle") and not self.fx_adv_toggle.isChecked():
            self.fx_adv_toggle.setChecked(True)

    def _remove_selected_fx(self) -> None:
        row = self.fx_queue.currentRow()
        if row >= 0:
            self._fx_plan.pop(row)
            self.fx_queue.takeItem(row)

    def _current_fx_plan_or_single(self) -> list[dict[str, Any]]:
        if self._fx_plan:
            return list(self._fx_plan)
        item = self._build_fx_item_from_ui()
        return [item] if item else []

    def _preview_fx_still(self) -> None:
        d = self._require_draft()
        if not d:
            return
        plan = self._current_fx_plan_or_single()
        if not plan:
            return
        t_sec = round(0.5 * (float(plan[0]["start"]) + float(plan[0]["end"])), 2)
        self._run_async(
            f"Rendering preview still at {t_sec:.2f}s...",
            lambda: ops.preview_claude_effect_still(d, plan, t_sec, output_width=720),
            lambda png: (
                self.fx_still_label.setPixmap(
                    QPixmap(str(png)).scaledToHeight(120, Qt.TransformationMode.SmoothTransformation)
                ) if png.exists() else None,
                self.fx_still_label.show() if png.exists() else None,
                self.status_label.setText(f"✓ Previewed effect frame @ {t_sec:.2f}s."),
            ),
        )

    def _preview_fx_video(self) -> None:
        d = self._require_draft()
        if not d:
            return
        plan = self._current_fx_plan_or_single()
        if not plan:
            QMessageBox.information(self, "Select Effect", "Pick or add at least one effect first.")
            return
        start_s = max(0.0, round(float(plan[0].get("start", 0.0)) - 0.2, 2))
        if hasattr(self, "studio_monitor"):
            self.studio_monitor.start_spin.setValue(start_s)
        dur_s = self.studio_monitor.duration_seconds()
        fx_label = ", ".join(str(p.get("fx", "")) for p in plan[:2])
        self._run_async(
            f"Rendering {dur_s:.0f}s video preview ({fx_label})...",
            lambda: sprev.render_claude_fx_preview(d, plan, start_sec=start_s, duration_sec=dur_s, output_width=480),
            lambda res: (
                self.studio_monitor.load_video(res[0], res[1], f"FX Preview: {fx_label} ({dur_s:.0f}s)"),
                self.status_label.setText(f"▶ Playing {dur_s:.0f}s animated preview ({fx_label})."),
            ),
        )

    def _clear_claude_fx_tracks(self) -> None:
        d = self._require_draft()
        if not d:
            return
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            "Clearing Studio FX photo & text tracks...",
            lambda: ops.run_with_safe_capcut_reload(d, lambda: ops.clear_claude_effects_from_draft(d), auto_reload=auto),
            lambda n: (self._refresh_drafts(), self.status_label.setText(f"✓ Cleared {n} Studio FX track(s).")),
        )

    def _snap_fx_to_selected_target(self) -> None:
        if self.fx_target_combo.count() == 0:
            self._refresh_draft_targets()
        tgt = self.fx_target_combo.currentData()
        if not isinstance(tgt, dict):
            return
        self.fx_start.setValue(float(tgt.get("start_sec", 0.0)))
        self.fx_end.setValue(max(float(tgt.get("start_sec", 0.0)) + 0.5, float(tgt.get("end_sec", 2.0))))
        if tgt.get("kind") == "Caption" and not self.fx_text.text().strip():
            self.fx_text.setText(str(tgt.get("text", "")))
        if hasattr(self, "studio_monitor"):
            self.studio_monitor.start_spin.setValue(max(0.0, round(float(tgt.get("start_sec", 0.0)) - 0.2, 1)))
        self.status_label.setText(f'✓ Snapped Claude FX timing to {tgt.get("kind")}: "{tgt.get("text")}"')

    def _add_native_capcut_fx_track(self) -> None:
        d = self._require_draft()
        if not d:
            return
        ekey = self.capcut_native_fx_combo.currentText()
        s = round(self.fx_start.value(), 2)
        e = round(max(s + 0.5, self.fx_end.value()), 2)
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Adding editable CapCut Effect '{ekey}' ({s:.2f}s–{e:.2f}s)...",
            lambda: ops.run_with_safe_capcut_reload(
                d, lambda: ops.add_native_capcut_effect_to_draft(d, ekey, s, e), auto_reload=auto
            ),
            lambda res: (
                self._refresh_drafts(),
                self.status_label.setText(f"✓ Added editable CapCut {res['kind']} effect '{res['effect']}' ({res['start_sec']}s–{res['end_sec']}s)."),
            ),
        )

    def _clear_native_capcut_fx(self) -> None:
        d = self._require_draft()
        if not d:
            return
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            "Clearing Studio CapCut Effect track...",
            lambda: ops.run_with_safe_capcut_reload(d, lambda: ops.clear_native_capcut_effects(d), auto_reload=auto),
            lambda n: (self._refresh_drafts(), self.status_label.setText(f"✓ Cleared {n} CapCut Effect track(s).")),
        )

    def _apply_effects(self) -> None:
        d = self._require_draft()
        if not d:
            return
        plan = list(self._fx_plan) if self._fx_plan else self._current_fx_plan_or_single()
        if not plan:
            QMessageBox.information(self, "Empty Effects Plan", "Pick or add at least one effect first.")
            return
        out_w = 2160 if "2160" in self.fx_width.currentText() else 1080
        face_sync = self.fx_face_sync.isChecked() if hasattr(self, "fx_face_sync") else False
        editable = self.fx_editable_layers_chk.isChecked() if hasattr(self, "fx_editable_layers_chk") else True
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Fast-rendering {len(plan)} Effect(s) ({out_w}p + editable CapCut layers)...",
            lambda emit: ops.run_with_safe_capcut_reload(
                d,
                lambda: ops.apply_claude_effects_to_draft(
                    d,
                    plan,
                    output_width=out_w,
                    sync_face_anchors=face_sync,
                    editable_layers=editable,
                    progress_cb=emit,
                ),
                auto_reload=auto,
            ),
            lambda out_mp4: (
                self._refresh_drafts(),
                self.status_label.setText(
                    f"✓ Applied {len(plan)} Effect(s) to CapCut timeline ({out_w}p — editable photo & text tracks ready)."
                ),
            ),
            pass_progress=True,
        )

    def _open_sfx_category_item(self, item: QListWidgetItem) -> None:
        cat = item.data(Qt.ItemDataRole.UserRole) or "all"
        self.sfx_cat.setCurrentText(str(cat))
        self.sfx_search.clear()
        self._filter_sfx_list()
        self.sfx_browser_stack.setCurrentIndex(1)

    def _filter_sfx_list(self) -> None:
        q = self.sfx_search.text().strip().lower()
        cat_f = self.sfx_cat.currentText()
        pin_only = bool(getattr(self, "sfx_pin_only_chk", None) and self.sfx_pin_only_chk.isChecked())
        bm_set = set(self._sfx_bookmarks.list_bookmarks()) if hasattr(self, "_sfx_bookmarks") else set()
        self.sfx_list.clear()
        gal_items: list[dict[str, Any]] = []
        for s in self._sfx_sounds:
            is_bm = s["id"] in bm_set
            if pin_only and not is_bm:
                continue
            if cat_f != "all" and s["category"] != cat_f:
                continue
            hay = " ".join([s["id"], s["category"], s.get("description", ""), " ".join(s.get("tags", []))]).lower()
            if q and q not in hay:
                continue
            star = "★ " if is_bm else ""
            item = QListWidgetItem(f"{star}{s['id']}  ({s['duration']:.2f}s · {s['category']}) — {s['description'][:55]}")
            item.setData(Qt.ItemDataRole.UserRole, s)
            self.sfx_list.addItem(item)
            if len(gal_items) < 36:
                gal_items.append(
                    {
                        "id": s["id"],
                        "label": s["id"].replace("custom:", "")[:18],
                        "badge": f"{s['duration']:.1f}s",
                        "strip_path": pcat.get_cached_strip_path("sfx", s["id"]),
                        "meta": s,
                    }
                )
        if hasattr(self, "sfx_visual_gallery"):
            self.sfx_visual_gallery.set_items(gal_items, bookmarked_ids=bm_set, columns=4)
            if os.environ.get("QT_QPA_PLATFORM") != "offscreen" and gal_items:
                QTimer.singleShot(80, self._bake_visible_sfx_strips)

    def _bake_visible_sfx_strips(self) -> None:
        if not hasattr(self, "sfx_visual_gallery"):
            return
        for s in self._sfx_sounds[:36]:
            sid = str(s.get("id") or "")
            if not sid:
                continue
            if pcat.get_cached_strip_path("sfx", sid) is None:
                try:
                    sp_p = pcat.bake_preview_strip("sfx", sid, s)
                    self.sfx_visual_gallery.update_item_strip(sid, sp_p)
                except Exception:
                    pass

    def _on_sfx_gallery_selected(self, item_id: str, meta: dict[str, Any]) -> None:
        for i in range(self.sfx_list.count()):
            it = self.sfx_list.item(i)
            s = it.data(Qt.ItemDataRole.UserRole)
            if isinstance(s, dict) and s.get("id") == item_id:
                self.sfx_list.setCurrentRow(i)
                break
        if isinstance(meta, dict):
            self.status_label.setText(f"Selected SFX '{item_id}' — double-click card or click Play to audition.")

    def _on_sfx_gallery_activated(self, item_id: str, meta: dict[str, Any]) -> None:
        self._on_sfx_gallery_selected(item_id, meta)
        if isinstance(meta, dict):
            self._play_sfx_entry(meta)

    def _refresh_sfx_events(self) -> None:
        self.sfx_evt_list.clear()
        d = self._current_draft()
        if not d:
            return
        flt = self.sfx_evt_filter.currentText()
        try:
            events = ops.list_draft_timeline_events(d)
        except Exception:
            return
        for ev in events:
            if flt != "All Events" and ev["category"] != flt:
                continue
            it = QListWidgetItem(f"[{ev['category']}] {ev['label']}  → {ev['suggested_sfx']}")
            it.setData(Qt.ItemDataRole.UserRole, ev)
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Unchecked)
            self.sfx_evt_list.addItem(it)

    def _bind_sfx_to_checked_events(self) -> None:
        d = self._require_draft()
        if not d:
            return
        checked_evs: list[dict[str, Any]] = []
        for i in range(self.sfx_evt_list.count()):
            it = self.sfx_evt_list.item(i)
            if it.checkState() == Qt.CheckState.Checked:
                ev = it.data(Qt.ItemDataRole.UserRole)
                if isinstance(ev, dict):
                    checked_evs.append(ev)
        if not checked_evs:
            QMessageBox.information(self, "Check Events", "Check at least one timeline event below (or click 'Auto-Score Whole Video').")
            return
        cur_item = self.sfx_list.currentItem()
        chosen_sound = cur_item.data(Qt.ItemDataRole.UserRole) if cur_item else None
        cues = [
            {
                "sound_id": chosen_sound["id"] if isinstance(chosen_sound, dict) else ev["suggested_sfx"],
                "moment_sec": ev["time_sec"],
                "volume": 0.85,
            }
            for ev in checked_evs
        ]
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Binding {len(cues)} sound effect(s) to checked timeline events...",
            lambda: ops.run_with_safe_capcut_reload(
                d, lambda: ops.add_sfx_cues_to_draft(d, cues, replace_existing=False), auto_reload=auto
            ),
            lambda n: (self._refresh_drafts(), self.status_label.setText(f"✓ Bound {n} SFX cue(s) onto CapCut timeline.")),
        )

    def _auto_score_whole_video_sfx(self) -> None:
        d = self._require_draft()
        if not d:
            return
        tone = self.sfx_tone.currentText()
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Auto-scoring with tscaps '{tone}' rules + speech-aware SFX...",
            lambda: ops.run_with_safe_capcut_reload(
                d,
                lambda: ops.auto_score_sfx_for_draft(
                    d,
                    tone=tone,
                    editorial_mode=True,
                    include_cuts=False,
                    include_transitions=True,
                    include_zooms=True,
                    include_captions=True,
                    include_effects=True,
                    replace_existing=True,
                ),
                auto_reload=auto,
            ),
            lambda n: (
                self._refresh_drafts(),
                self.status_label.setText(f"✓ Auto-scored {n} speech-safe SFX cue(s) ({tone} tone, >=2s spacing)."),
            ),
        )

    def _preview_sfx_cuts_mix(self) -> None:
        d = self._require_draft()
        if not d:
            return
        start_s = self.studio_monitor.start_seconds()
        dur_s = self.studio_monitor.duration_seconds()
        tone = self.sfx_tone.currentText()

        def _build_and_render():
            from sfx_planner import plan_sfx_cues
            info = ops.get_primary_video_info(d)
            speech = ops._speech_intervals_for_draft(d, info)
            events = ops.list_draft_timeline_events(d)
            # If user checked events explicitly, prioritize those; else preview planner Auto-Score cues
            checked_cues: list[dict[str, Any]] = []
            cur_item = self.sfx_list.currentItem()
            sel_sid = (cur_item.data(Qt.ItemDataRole.UserRole) or {}).get("id") if cur_item else None
            for i in range(self.sfx_evt_list.count()):
                it = self.sfx_evt_list.item(i)
                if it.checkState() == Qt.CheckState.Checked:
                    ev = it.data(Qt.ItemDataRole.UserRole)
                    if isinstance(ev, dict):
                        checked_cues.append({"sound_id": sel_sid or ev["suggested_sfx"], "moment_sec": ev["time_sec"], "volume": 0.90})
            if checked_cues:
                cues = checked_cues
            else:
                planner_evs = [{"time": ev["time_sec"], "kind": ev["kind"], "reason": ev["label"]} for ev in events]
                if not planner_evs:
                    # Fallback beat at start_s + 0.5 so user always hears a sample cut SFX mix
                    planner_evs = [{"time": start_s + 0.5, "kind": "transition", "reason": "Preview Transition"}]
                planned = plan_sfx_cues(ops.SFX_KIT_DIR, planner_evs, video_duration_sec=info["duration_sec"], tone=tone, speech_intervals=speech)
                cues = [{"sound_id": p.sound_id, "moment_sec": p.moment_sec, "volume": 0.92, "rate": p.playback_rate} for p in planned]
            return sprev.render_sfx_preview(d, cues, start_sec=start_s, duration_sec=dur_s), len(cues)

        self._run_async(
            f"Mixing {dur_s:.0f}s SFX Cuts preview ({tone})...",
            _build_and_render,
            lambda out: (
                self.studio_monitor.load_video(out[0][0], out[0][1], f"SFX Mix ({tone}, {out[1]} cue(s))"),
                self.status_label.setText(f"▶ Playing {dur_s:.0f}s video + mixed SFX preview ({out[1]} planned cue(s))."),
            ),
        )

    def _preview_selected_sfx(self) -> None:
        item = self.sfx_list.currentItem()
        if not item:
            return
        s = item.data(Qt.ItemDataRole.UserRole)
        if not isinstance(s, dict):
            return
        self._play_sfx_entry(s)

    def _place_selected_sfx(self) -> None:
        d = self._require_draft()
        if not d:
            return
        item = self.sfx_list.currentItem()
        if not item:
            QMessageBox.information(self, "Select Sound", "Pick a sound from the SFX Kit list first.")
            return
        s = item.data(Qt.ItemDataRole.UserRole)
        t = self.sfx_time.value()
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Adding {s['id']} at {t:.2f}s to CapCut...",
            lambda: ops.run_with_safe_capcut_reload(
                d, lambda: ops.add_sfx_cues_to_draft(d, [{"sound_id": s["id"], "moment_sec": t, "volume": 0.9}]), auto_reload=auto
            ),
            lambda n: (self._refresh_drafts(), self.status_label.setText(f"✓ Placed {s['id']} onto CapCut SFX audio track.")),
        )

    def _auto_sync_sfx_to_zooms(self) -> None:
        d = self._require_draft()
        if not d:
            return
        if not self._zoom_moments:
            QMessageBox.information(self, "Scan Zooms First", "Run 'Naifu Zoom -> Scan Emphasis Moments' first (or place sounds manually).")
            return
        cues = []
        for m in self._zoom_moments:
            cues.append({"sound_id": "move-zoom-in", "moment_sec": m.start, "volume": 0.85})
            cues.append({"sound_id": "move-zoom-out", "moment_sec": m.end, "volume": 0.80})
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            "Syncing zoom SFX cues to CapCut audio tracks...",
            lambda: ops.run_with_safe_capcut_reload(
                d, lambda: ops.add_sfx_cues_to_draft(d, cues, replace_existing=True), auto_reload=auto
            ),
            lambda n: (self._refresh_drafts(), self.status_label.setText(f"✓ Synced {n} SFX cues onto CapCut audio tracks.")),
        )

    def _populate_srt_table(self, cues: list[ops.SRTCue]) -> None:
        self._srt_cues = cues
        self.srt_table.setRowCount(len(cues))
        if hasattr(self, "cap_box_list"):
            self.cap_box_list.clear()
        for r, c in enumerate(cues):
            self.srt_table.setItem(r, 0, QTableWidgetItem(f"{c.start_sec:.2f}"))
            self.srt_table.setItem(r, 1, QTableWidgetItem(f"{c.end_sec:.2f}"))
            self.srt_table.setItem(r, 2, QTableWidgetItem(c.text))
            if hasattr(self, "cap_box_list"):
                box_it = QListWidgetItem(f"#{r + 1:02d}  [{c.start_sec:.2f}s → {c.end_sec:.2f}s]   {c.text}")
                box_it.setData(Qt.ItemDataRole.UserRole, r)
                self.cap_box_list.addItem(box_it)
        self.raw_srt_edit.setPlainText(ops.cues_to_srt_text(cues))
        self.raw_srt_edit.document().setModified(False)

    def _on_cap_box_selected(self, row: int) -> None:
        if row < 0 or row >= self.srt_table.rowCount():
            return
        self.srt_table.setCurrentCell(row, 2)
        try:
            s_v = float((self.srt_table.item(row, 0).text() or "0"))
            e_v = float((self.srt_table.item(row, 1).text() or "1"))
            t_v = self.srt_table.item(row, 2).text() or ""
            self.cap_box_start.setValue(s_v)
            self.cap_box_end.setValue(e_v)
            self.cap_box_text.setText(t_v)
        except Exception:
            pass
        self._update_caption_preview(animate=False)

    def _save_selected_cap_box(self) -> None:
        row = self.cap_box_list.currentRow() if hasattr(self, "cap_box_list") else self.srt_table.currentRow()
        if row < 0 or row >= self.srt_table.rowCount():
            return
        s_v = round(self.cap_box_start.value(), 2)
        e_v = round(max(s_v + 0.08, self.cap_box_end.value()), 2)
        txt = self.cap_box_text.text().strip()
        self.srt_table.setItem(row, 0, QTableWidgetItem(f"{s_v:.2f}"))
        self.srt_table.setItem(row, 1, QTableWidgetItem(f"{e_v:.2f}"))
        self.srt_table.setItem(row, 2, QTableWidgetItem(txt))
        it = self.cap_box_list.item(row)
        if it:
            it.setText(f"#{row + 1:02d}  [{s_v:.2f}s → {e_v:.2f}s]   {txt}")
        cues = self._collect_table_cues(quiet_if_empty=True)
        if cues is not None:
            self._srt_cues = cues
            self.raw_srt_edit.setPlainText(ops.cues_to_srt_text(cues))
        self._update_caption_preview(animate=True)
        self.status_label.setText(f"✓ Updated caption box #{row + 1}.")

    def _collect_table_cues(self, *, quiet_if_empty: bool = False) -> list[ops.SRTCue] | None:
        cues: list[ops.SRTCue] = []
        for r in range(self.srt_table.rowCount()):
            s_it = self.srt_table.item(r, 0)
            e_it = self.srt_table.item(r, 1)
            t_it = self.srt_table.item(r, 2)
            txt = (t_it.text() if t_it else "").strip()
            s_raw = (s_it.text() if s_it else "").strip()
            e_raw = (e_it.text() if e_it else "").strip()
            if not txt and not s_raw and not e_raw:
                continue
            try:
                s = float(s_raw)
                e = float(e_raw)
                if not (math.isfinite(s) and math.isfinite(e)) or s < 0.0:
                    raise ValueError("negative or non-finite")
            except ValueError:
                QMessageBox.warning(
                    self,
                    "Invalid Timestamp",
                    f"Row {r + 1} has an invalid Start/End number ('{s_raw}' / '{e_raw}'). Fix it before continuing.",
                )
                return None
            if txt:
                cues.append(ops.SRTCue(len(cues) + 1, s, max(s + 0.08, e), txt))
        if not cues and not quiet_if_empty:
            pass
        return cues

    def _load_srt_dialog(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Open SRT File", str(ops.ROOT), "Subtitles (*.srt)")
        if not path:
            return
        try:
            cues = ops.parse_srt_file(Path(path))
        except Exception as exc:
            QMessageBox.warning(self, "SRT Parse Error", f"Could not parse '{Path(path).name}':\n{exc}")
            return
        self._populate_srt_table(cues)
        self.status_label.setText(f"✓ Loaded {len(cues)} SRT cue(s). Edit table or Raw SRT, then Apply.")

    def _export_srt_dialog(self) -> None:
        cues = self._collect_table_cues()
        if cues is None:
            return
        if not cues:
            QMessageBox.information(self, "Empty", "No caption cues to export.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save SRT File", str(ops.ROOT / "output" / "captions.srt"), "Subtitles (*.srt)")
        if not path:
            return
        try:
            out_p = Path(path)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(ops.cues_to_srt_text(cues), encoding="utf-8")
            self.status_label.setText(f"✓ Exported {len(cues)} cues to {out_p.name}")
        except Exception as exc:
            QMessageBox.warning(self, "Export Error", f"Failed to export SRT: {exc}")

    def _transcribe_for_captions(self) -> None:
        d = self._require_draft()
        if not d:
            return
        wps = self.cap_words_per_seg.value()
        mdur = self.cap_max_dur.value()
        pgap = self.cap_pause_gap.value()
        self._run_async(
            "Transcribing draft with Whisper...",
            lambda: ops.transcribe_to_srt_cues(d, max_words=wps, max_dur_sec=mdur, pause_gap_sec=pgap),
            lambda res: (
                self._populate_srt_table(res[0]),
                self.status_label.setText(f"✓ Generated {len(res[0])} SRT cues ({wps} words/line). Ready to customize or apply!"),
            ),
        )

    def _resegment_captions(self) -> None:
        wps = self.cap_words_per_seg.value()
        mdur = self.cap_max_dur.value()
        pgap = self.cap_pause_gap.value()
        d = self._current_draft()
        cues = (
            ops.resegment_draft_words(d, words_per_segment=wps, max_dur_sec=mdur, pause_gap_sec=pgap)
            if d else None
        )
        if cues is None:
            existing = self._collect_table_cues()
            if existing is None:
                return
            if not existing:
                QMessageBox.information(self, "Load SRT or Transcribe", "Upload an .SRT file or run Whisper Transcribe first.")
                return
            cues = ops.resegment_cues(existing, words_per_segment=wps, max_dur_sec=mdur, pause_gap_sec=pgap)
        self._populate_srt_table(cues)
        self.status_label.setText(f"✓ Regrouped into {len(cues)} cues ({wps} words/line).")

    def _add_srt_row(self) -> None:
        cues = self._collect_table_cues()
        if cues is None:
            return
        start = cues[-1].end_sec if cues else 0.0
        cues.append(ops.SRTCue(len(cues) + 1, round(start, 2), round(start + 1.5, 2), "New caption"))
        self._populate_srt_table(cues)

    def _delete_srt_row(self) -> None:
        row = self.srt_table.currentRow()
        if row < 0:
            return
        cues = self._collect_table_cues()
        if cues is None:
            return
        if 0 <= row < len(cues):
            cues.pop(row)
            self._populate_srt_table(cues)

    def _split_srt_row(self) -> None:
        row = self.srt_table.currentRow()
        cues = self._collect_table_cues()
        if cues is None:
            return
        if row < 0 or row >= len(cues):
            return
        c = cues[row]
        toks = c.text.split()
        if len(toks) < 2:
            return
        mid_i = len(toks) // 2
        mid_t = round((c.start_sec + c.end_sec) / 2.0, 2)
        c1 = ops.SRTCue(0, c.start_sec, mid_t, " ".join(toks[:mid_i]))
        c2 = ops.SRTCue(0, mid_t, c.end_sec, " ".join(toks[mid_i:]))
        cues[row : row + 1] = [c1, c2]
        self._populate_srt_table(cues)

    def _merge_srt_row(self) -> None:
        row = self.srt_table.currentRow()
        cues = self._collect_table_cues()
        if cues is None:
            return
        if row < 0 or row >= len(cues) - 1:
            return
        a, b = cues[row], cues[row + 1]
        merged = ops.SRTCue(0, a.start_sec, max(a.end_sec, b.end_sec), f"{a.text} {b.text}".strip())
        cues[row : row + 2] = [merged]
        self._populate_srt_table(cues)

    def _shift_srt_timings(self) -> None:
        delta = self.srt_shift_sec.value()
        if abs(delta) < 1e-4:
            return
        cues = self._collect_table_cues()
        if cues is None:
            return
        shifted = [
            ops.SRTCue(c.index, round(max(0.0, c.start_sec + delta), 2), round(max(0.1, c.end_sec + delta), 2), c.text)
            for c in cues
        ]
        self._populate_srt_table(shifted)
        self.status_label.setText(f"✓ Shifted all cue timings by {delta:+.2f}s.")

    def _sync_table_to_raw_srt(self) -> None:
        cues = self._collect_table_cues()
        if cues is None:
            return
        self.raw_srt_edit.setPlainText(ops.cues_to_srt_text(cues))
        self.raw_srt_edit.document().setModified(False)
        self.status_label.setText("✓ Synced table into Raw .SRT editor.")

    def _sync_raw_srt_to_table(self) -> None:
        try:
            cues = ops.parse_srt_text(self.raw_srt_edit.toPlainText())
        except Exception as exc:
            QMessageBox.warning(self, "Invalid Raw SRT", f"Could not parse Raw .SRT:\n{exc}")
            return
        self._populate_srt_table(cues)
        self.status_label.setText(f"✓ Parsed {len(cues)} cues from Raw .SRT editor.")

    def _refresh_template_clips(self) -> None:
        self.tpl_clip_combo.clear()
        self.tpl_hl_combo.clear()
        self.tpl_hl_combo.addItem("(Color + Scale Pop Only)", None)
        self._template_clips = []
        tpl_dir = self.tpl_draft_combo.currentData()
        if not tpl_dir:
            return
        try:
            clips = ops.list_template_text_clips(Path(tpl_dir))
            self._template_clips = clips
            first_anim_idx = -1
            for i_c, c in enumerate(clips):
                star = "★ " if getattr(c, "has_anim", False) else ""
                anim_tag = f" [{c.anim_summary}]" if getattr(c, "anim_summary", "") else ""
                tr_tag = "Comp" if getattr(c, "is_compound", False) else f"T{c.track_index}"
                label = f'{star}{tr_tag}#{c.seg_index}{anim_tag}: "{c.preview_text}" (sz={c.font_size:.0f})'
                self.tpl_clip_combo.addItem(label)
                self.tpl_hl_combo.addItem(label, (c.track_index, c.seg_index))
                if first_anim_idx < 0 and getattr(c, "has_anim", False):
                    first_anim_idx = i_c
            if first_anim_idx >= 0:
                self.tpl_clip_combo.setCurrentIndex(first_anim_idx)
            if hasattr(self, "cap_mode_clone") and self.cap_mode_clone.isChecked():
                self._update_caption_preview(animate=False)
        except Exception:
            pass

    def _populate_font_combos(self) -> None:
        fonts = ops.list_available_local_fonts()
        for combo, keep_first in ((self.cap_font_combo, True), (self.cap_hl_font_combo, True), (self.ref_font_combo, False)):
            combo.blockSignals(True)
            start_rm = 1 if keep_first else 0
            while combo.count() > start_rm:
                combo.removeItem(start_rm)
            for disp, fpath in fonts:
                idx = combo.count()
                combo.addItem(disp, fpath)
                fam = CaptionPreviewWidget._font_family_for_file(fpath)
                combo.setItemData(idx, QFont(fam, 10), Qt.ItemDataRole.FontRole)
            combo.blockSignals(False)

    def _parse_word_font_overrides(self) -> dict[str, str]:
        out: dict[str, str] = {}
        raw = self.cap_word_fonts.text().strip() if hasattr(self, "cap_word_fonts") else ""
        if not raw:
            return out
        for part in raw.split(","):
            if "=" not in part:
                continue
            k, v = part.split("=", 1)
            k, v = k.strip(), v.strip()
            if k and v:
                out[k] = v
        return out

    def _bind_word_font_dialog(self) -> None:
        f_ref = self.cap_hl_font_combo.currentData() or self.cap_font_combo.currentData()
        f_name = self.cap_hl_font_combo.currentText() if self.cap_hl_font_combo.currentData() else self.cap_font_combo.currentText()
        if not f_ref:
            QMessageBox.information(self, "Pick a Font First", "Choose a font in 'HL Font' or 'Font' dropdown first.")
            return
        word, ok = QInputDialog.getText(
            self,
            "Assign Word Font",
            f"Word (e.g. 'viral') or #index (e.g. '#2') to style with {f_name}:",
        )
        if not ok or not word.strip():
            return
        cur = self.cap_word_fonts.text().strip()
        entry = f"{word.strip()}={Path(str(f_ref)).name}"
        self.cap_word_fonts.setText(f"{cur}, {entry}" if cur else entry)

    def _step_caption_preset(self, delta: int) -> None:
        n = self.cap_preset.count()
        if n <= 0:
            return
        idx = (self.cap_preset.currentIndex() + delta) % n
        self.cap_preset.setCurrentIndex(idx)

    def _update_caption_preview(self, *, animate: bool = False) -> None:
        if not hasattr(self, "cap_preview"):
            return
        sample = "Your 3X VIRAL Edit!"
        row = self.srt_table.currentRow()
        if row < 0 and self.srt_table.rowCount() > 0:
            row = 0
        if row >= 0:
            it = self.srt_table.item(row, 2)
            if it and it.text().strip():
                sample = it.text().strip()
        ov_col = self.ov_col.text().strip() if self.ov_col_chk.isChecked() else None
        if ov_col and not re.fullmatch(r"#?[0-9A-Fa-f]{6}", ov_col):
            ov_col = None
        hl_col = self.cap_hl_color.text().strip() or "#FFD60A"
        if not re.fullmatch(r"#?[0-9A-Fa-f]{6}", hl_col):
            hl_col = "#FFD60A"
        anim_txt = self.cap_anim_combo.currentText() if hasattr(self, "cap_anim_combo") else "(Preset Default)"
        glow_col = self._normalized_glow_hex()
        preset_name = self.cap_preset.currentText()
        ov_border = None
        ov_bg = None
        eff_font = self.cap_font_combo.currentData() if hasattr(self, "cap_font_combo") else None
        eff_size = self.ov_size.value() if self.ov_size_chk.isChecked() else None
        eff_y = self.ov_y.value() if self.ov_y_chk.isChecked() else None
        eff_col = ("#" + ov_col.lstrip("#") if ov_col else None)

        if hasattr(self, "cap_mode_clone") and self.cap_mode_clone.isChecked():
            tpl_dir = self.tpl_draft_combo.currentData()
            c_idx = self.tpl_clip_combo.currentIndex()
            if tpl_dir and 0 <= c_idx < len(self._template_clips):
                tpl_clip = self._template_clips[c_idx]
                tpl_vis = sprev.read_template_clip_visual_style(Path(tpl_dir), tpl_clip.track_index, tpl_clip.seg_index)
                if tpl_vis:
                    if not eff_col:
                        eff_col = tpl_vis.get("primary_color_hex") or "#FFFFFF"
                    if not glow_col:
                        glow_col = tpl_vis.get("glow_color_hex") or None
                    ov_border = tpl_vis.get("border_color_hex", "")
                    ov_bg = tpl_vis.get("bg_color_hex", "")
                    if not eff_font and tpl_vis.get("font_path"):
                        eff_font = tpl_vis["font_path"]
                    if eff_size is None:
                        eff_size = tpl_vis.get("size", 8.5)
                    if eff_y is None:
                        eff_y = tpl_vis.get("y_pos", -0.52)

        self.cap_preview.set_preview_state(
            preset_name=preset_name,
            sample_text=sample,
            override_color=eff_col,
            override_border=ov_border,
            override_bg=ov_bg,
            glow_color=glow_col,
            override_size=eff_size,
            override_y=eff_y,
            override_font=eff_font,
            override_kf_anim=None if anim_txt == "(Preset Default)" else anim_txt,
            hl_font=self.cap_hl_font_combo.currentData() if hasattr(self, "cap_hl_font_combo") else None,
            word_fonts=self._parse_word_font_overrides(),
            hl_enabled=self.cap_hl_enabled.isChecked(),
            inline_hl=self.cap_inline_hl.isChecked(),
            hl_keywords=[k.strip() for k in self.cap_hl_keywords.text().split(",") if k.strip()],
            hl_numbers=self.cap_hl_numbers.isChecked(),
            hl_caps=self.cap_hl_caps.isChecked(),
            hl_color="#" + hl_col.lstrip("#"),
            hl_scale=self.cap_hl_scale.value(),
            animate=animate,
        )

    def _preview_captions_video(self) -> None:
        d = self._require_draft()
        if not d:
            return
        cues = self._collect_table_cues(quiet_if_empty=True) or []
        cols = self._validate_hex_inputs()
        if cols is None:
            return
        ov_col, hl_col = cols
        start_s = self.studio_monitor.start_seconds()
        dur_s = self.studio_monitor.duration_seconds()

        preset = ops.CAPTION_PRESETS.get(self.cap_preset.currentText(), next(iter(ops.CAPTION_PRESETS.values())))
        font_p = self.cap_font_combo.currentData() or preset.get("font_file")
        border_h = "#000000" if preset.get("border_color") else ""
        bg_h = preset.get("bg_color")
        glow_h = self._normalized_glow_hex()
        sz_v = self.ov_size.value() if self.ov_size_chk.isChecked() else float(preset.get("size", 8.5))
        y_v = self.ov_y.value() if self.ov_y_chk.isChecked() else float(preset.get("y", -0.52))
        col_h = ov_col or "#FFFFFF"

        clone_kf_hint = None
        if self.cap_mode_clone.isChecked():
            tpl_dir = self.tpl_draft_combo.currentData()
            c_idx = self.tpl_clip_combo.currentIndex()
            if tpl_dir and 0 <= c_idx < len(self._template_clips):
                tpl_clip = self._template_clips[c_idx]
                tv = sprev.read_template_clip_visual_style(Path(tpl_dir), tpl_clip.track_index, tpl_clip.seg_index)
                if tv:
                    if not ov_col: col_h = tv.get("primary_color_hex") or "#FFFFFF"
                    if not glow_h: glow_h = tv.get("glow_color_hex") or None
                    border_h = tv.get("border_color_hex", "")
                    bg_h = tv.get("bg_color_hex", "")
                    if tv.get("font_path") and not self.cap_font_combo.currentData(): font_p = tv["font_path"]
                    if not self.ov_size_chk.isChecked(): sz_v = tv.get("size", sz_v)
                    if not self.ov_y_chk.isChecked(): y_v = tv.get("y_pos", y_v)
                    clone_kf_hint = tv.get("kf_hint")

        if self.cap_mode_clone.isChecked() and self.cap_anim_combo.currentText() == "(Preset Default)":
            anim_v = str(clone_kf_hint or "none")
        else:
            anim_v = preset.get("kf_anim", "pop-in") if self.cap_anim_combo.currentText() == "(Preset Default)" else self.cap_anim_combo.currentText()
        hl_on = self.cap_hl_enabled.isChecked()
        hl_kws = [k.strip() for k in self.cap_hl_keywords.text().split(",") if k.strip()] if hl_on else []
        hl_nums = self.cap_hl_numbers.isChecked() if hl_on else False
        hl_caps = self.cap_hl_caps.isChecked() if hl_on else False
        wbw = self.cap_word_pop.isChecked()
        inl = self.cap_inline_hl.isChecked()
        bmode = self.cap_body_mode.currentText()
        fmode = self.cap_fallback_mode.currentText() if hasattr(self, "cap_fallback_mode") else "empty_space"
        opt = (self.cap_origin_x.value(), self.cap_origin_y.value()) if hasattr(self, "cap_origin_x") else (0.0, -0.25)
        cue_ovrs = self._gather_cue_overrides()
        safe_z = self.studio_monitor.safe_zone_chk.isChecked() if hasattr(self.studio_monitor, "safe_zone_chk") else False

        self._run_async(
            f"Rendering {dur_s:.0f}s Captions Video preview...",
            lambda: sprev.render_captions_preview(
                d,
                cues,
                start_sec=start_s,
                duration_sec=dur_s,
                font_path=font_p,
                color_hex=col_h,
                border_hex=border_h,
                bg_hex=bg_h,
                glow_hex=glow_h,
                hl_color_hex=hl_col or "#FFD60A",
                size=sz_v,
                y_pos=y_v,
                kf_anim=anim_v,
                word_by_word=wbw,
                inline_hl=inl,
                hl_keywords=hl_kws,
                hl_numbers=hl_nums,
                hl_caps=hl_caps,
                body_mode=bmode,
                fallback_mode=fmode,
                origin_point=opt if bmode == "custom_point" else None,
                cue_overrides=cue_ovrs or None,
                safe_zones=safe_z,
            ),
            lambda res: (
                self.studio_monitor.load_video(res[0], res[1], f"TS Caps ({bmode}, {dur_s:.0f}s)"),
                self.status_label.setText(f"▶ Playing {dur_s:.0f}s TS Caps preview on actual video."),
            ),
        )

    def _apply_captions(self) -> None:
        d = self._require_draft()
        if not d:
            return
        if self.raw_srt_edit.document().isModified() and self.raw_srt_edit.toPlainText().strip():
            try:
                parsed = ops.parse_srt_text(self.raw_srt_edit.toPlainText())
                if parsed:
                    self._populate_srt_table(parsed)
            except Exception as exc:
                QMessageBox.warning(self, "Invalid Raw SRT", f"Could not parse Raw .SRT edits:\n{exc}")
                return
        cues = self._collect_table_cues()
        if cues is None:
            return
        if not cues:
            QMessageBox.information(self, "No Captions", "Load an .SRT or run Whisper Transcribe first.")
            return
        cols = self._validate_hex_inputs()
        if cols is None:
            return
        ov_col, hl_col = cols

        wbw = self.cap_word_pop.isChecked()
        ov_size = self.ov_size.value() if self.ov_size_chk.isChecked() else None
        ov_y = self.ov_y.value() if self.ov_y_chk.isChecked() else None

        hl_on = self.cap_hl_enabled.isChecked()
        hl_kws = [k.strip() for k in self.cap_hl_keywords.text().split(",") if k.strip()] if hl_on else []
        hl_nums = self.cap_hl_numbers.isChecked() if hl_on else False
        hl_caps = self.cap_hl_caps.isChecked() if hl_on else False
        hl_scale = self.cap_hl_scale.value() if hl_on else 1.0
        auto = self.auto_reload_chk.isChecked()

        if self.cap_mode_clone.isChecked():
            tpl_dir = self.tpl_draft_combo.currentData()
            c_idx = self.tpl_clip_combo.currentIndex()
            if not tpl_dir or c_idx < 0 or c_idx >= len(self._template_clips):
                QMessageBox.warning(self, "Select Template Clip", "Pick a CapCut Style Draft that has at least one styled text clip.")
                return
            tpl_clip = self._template_clips[c_idx]
            hl_tpl = self.tpl_hl_combo.currentData() if hl_on else None
            clone_bg = self.clone_behind_subj_chk.isChecked() if hasattr(self, "clone_behind_subj_chk") else False
            clone_motion = self.clone_copy_motion_chk.isChecked() if hasattr(self, "clone_copy_motion_chk") else True
            clone_origin = (self.cap_origin_x.value(), self.cap_origin_y.value()) if (hasattr(self, "cap_body_mode") and self.cap_body_mode.currentText() == "custom_point") else None
            self._run_async(
                "Cloning your CapCut caption style across all cues...",
                lambda: ops.run_with_safe_capcut_reload(
                    d,
                    lambda: ops.apply_cloned_template_captions(
                        d,
                        Path(tpl_dir),
                        tpl_clip.track_index,
                        tpl_clip.seg_index,
                        cues,
                        word_by_word=wbw,
                        override_size=ov_size,
                        override_y=ov_y,
                        override_color_hex=ov_col,
                        highlight_template_clip=hl_tpl,
                        highlight_keywords=hl_kws,
                        highlight_numbers=hl_nums,
                        highlight_caps=hl_caps,
                        highlight_color_hex=hl_col,
                        highlight_scale_mult=hl_scale,
                        behind_subject=clone_bg,
                        origin_point=clone_origin,
                        copy_motion=clone_motion,
                    ),
                    auto_reload=auto,
                ),
                lambda n: (
                    self._refresh_drafts(),
                    self.status_label.setText(f"✓ Cloned CapCut animations & style onto {n} editable caption clip(s)!"),
                ),
            )
            return

        preset = self.cap_preset.currentText()
        ov_font = self.cap_font_combo.currentData() or None
        hl_font = self.cap_hl_font_combo.currentData() or None
        ov_anim = None if self.cap_anim_combo.currentText() == "(Preset Default)" else self.cap_anim_combo.currentText()
        wf_overrides = self._parse_word_font_overrides() or None
        b_mode = self.cap_body_mode.currentText()
        fb_mode = self.cap_fallback_mode.currentText() if hasattr(self, "cap_fallback_mode") else "empty_space"
        orig_pt = (self.cap_origin_x.value(), self.cap_origin_y.value()) if (b_mode == "custom_point" and hasattr(self, "cap_origin_x")) else None
        n_in = self.cap_native_intro.currentText()
        n_out = self.cap_native_outro.currentText()
        n_loop = self.cap_native_loop.currentText()
        cue_ovrs = self._gather_cue_overrides() or None
        pin_cfg = self._sfx_bookmarks.get_pinned_defaults()
        auto_pin_sfx = bool(pin_cfg.get("always_apply_caption_sfx"))
        pinned_cap_sfx_id = str(pin_cfg.get("caption_sfx") or "")

        def _do_apply_caps() -> int:
            cnt = ops.apply_captions_to_draft(
                d,
                cues,
                preset,
                word_by_word=wbw,
                override_size=ov_size,
                override_y=ov_y,
                override_color_hex=ov_col,
                glow_color_hex=self._normalized_glow_hex(),
                override_font_path=ov_font,
                override_kf_anim=ov_anim,
                highlight_keywords=hl_kws,
                highlight_numbers=hl_nums,
                highlight_caps=hl_caps,
                highlight_color_hex=hl_col,
                highlight_font_path=hl_font,
                word_font_overrides=wf_overrides,
                highlight_scale_mult=hl_scale,
                inline_word_highlights=self.cap_inline_hl.isChecked(),
                body_engagement=b_mode,
                fallback_mode=fb_mode,
                origin_point=orig_pt,
                native_intro=n_in,
                native_outro=n_out,
                native_loop=n_loop,
                cue_overrides=cue_ovrs,
            )
            if auto_pin_sfx and pinned_cap_sfx_id:
                sfx_list = [{"sound_id": pinned_cap_sfx_id, "moment_sec": c.start_sec, "volume": 0.72} for c in cues[:8]]
                ops.add_sfx_cues_to_draft(d, sfx_list, replace_existing=False)
            return cnt

        self._brand_memory.record_observation(
            "caption_apply",
            {
                "caption_preset": preset,
                "font": ov_font or "",
                "glow_color": self._normalized_glow_hex() or "",
                "spatial_mode": b_mode,
                "fallback_mode": fb_mode,
            },
        )
        self._run_async(
            "Applying editable animated captions to CapCut...",
            lambda: ops.run_with_safe_capcut_reload(d, _do_apply_caps, auto_reload=auto),
            lambda n: (
                self._refresh_drafts(),
                self.status_label.setText(f"✓ Added {n} editable animated caption clip(s) to CapCut!"),
            ),
        )

    # ------------------------------------------------------------------
    # Reference Studio Handlers
    # ------------------------------------------------------------------

    def _refresh_reference_combo(self) -> None:
        if not hasattr(self, "ref_saved_combo"):
            return
        names = ref_ana.list_reference_styles()
        combos = [self.ref_saved_combo]
        for attr in ("fuse_motion_combo", "fuse_color_combo", "fuse_sfx_combo"):
            if hasattr(self, attr):
                combos.append(getattr(self, attr))
        for combo in combos:
            cur = combo.currentText()
            combo.blockSignals(True)
            combo.clear()
            for name in names:
                combo.addItem(name)
            if cur and combo.findText(cur) >= 0:
                combo.setCurrentText(cur)
            combo.blockSignals(False)
        if hasattr(self, "ref_visual_gallery"):
            ref_items = []
            for name in names:
                strip_p = pcat.get_cached_strip_path("ref_style", name)
                if strip_p is None:
                    try:
                        strip_p = pcat.bake_preview_strip("ref_style", name, ref_ana.load_reference_style(name))
                    except Exception:
                        strip_p = None
                ref_items.append({"id": name, "label": name, "badge": "Ref", "strip_path": strip_p, "meta": {"name": name}})
            self.ref_visual_gallery.set_items(ref_items, columns=4)

    def _play_sfx_entry(self, entry: dict[str, Any]) -> None:
        from sfx_planner import ensure_wav_for_playback
        raw_p = Path(str(entry.get("abs_path") or (ops.SFX_KIT_DIR / str(entry.get("file", "")))))
        if not raw_p.exists():
            return
        wav = ensure_wav_for_playback(raw_p)
        if wav.exists():
            try:
                winsound.PlaySound(str(wav), winsound.SND_FILENAME | winsound.SND_ASYNC)
            except Exception as exc:
                self.status_label.setText(f"Audio preview failed: {exc}")

    def _play_sfx_by_id(self, sound_id: str) -> None:
        s = next((x for x in self._sfx_sounds if x["id"] == sound_id), None)
        if s:
            self._play_sfx_entry(s)

    def _reload_sfx_library(self) -> None:
        hide_legacy = bool(getattr(self, "sfx_hide_legacy_chk", None) and self.sfx_hide_legacy_chk.isChecked())
        try:
            self._sfx_sounds = ops.load_sfx_catalogue(include_custom=True, include_legacy=not hide_legacy)
            cats = sorted({s["category"] for s in self._sfx_sounds})
            self.sfx_cat_list.clear()
            all_it = QListWidgetItem(f"All Sounds  ({len(self._sfx_sounds)} sounds)")
            all_it.setData(Qt.ItemDataRole.UserRole, "all")
            self.sfx_cat_list.addItem(all_it)
            for c, cnt in ops.list_sfx_categories(include_custom=True, include_legacy=not hide_legacy):
                star_c = "✨ " if c.startswith("trendy/") else ""
                it = QListWidgetItem(f"{star_c}{c}  ({cnt} sounds)")
                it.setData(Qt.ItemDataRole.UserRole, c)
                self.sfx_cat_list.addItem(it)
            cur_cat = self.sfx_cat.currentText()
            self.sfx_cat.blockSignals(True)
            self.sfx_cat.clear()
            self.sfx_cat.addItem("all")
            for c in cats:
                self.sfx_cat.addItem(c)
            if cur_cat and self.sfx_cat.findText(cur_cat) >= 0:
                self.sfx_cat.setCurrentText(cur_cat)
            self.sfx_cat.blockSignals(False)
            self._filter_sfx_list()
            s_ids = sorted(s["id"] for s in self._sfx_sounds)
            if hasattr(self, "ref_cap_sfx"):
                self.ref_cap_sfx.clear()
                self.ref_tr_sfx.clear()
                self.ref_cap_sfx.addItems(s_ids)
                self.ref_tr_sfx.addItems(s_ids)
        except Exception:
            pass

    def _import_custom_sfx_folder_dialog(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Choose Your Trendy SFX Folder (.wav / .mp3 / .m4a / .ogg)", str(ops.ROOT))
        if not folder:
            return
        from sfx_planner import add_custom_sfx_folder
        add_custom_sfx_folder(Path(folder))
        self._reload_sfx_library()
        self.status_label.setText(f"✓ Imported Trendy SFX Folder '{Path(folder).name}' ({len(self._sfx_sounds)} total sounds loaded).")

    def _activate_pick_point_mode(self) -> None:
        self.cap_body_mode.setCurrentText("custom_point")
        self.studio_monitor.canvas_mode_combo.setCurrentText("📍 Pick Point")
        self.studio_monitor.set_collapsed(False)
        if not getattr(self.studio_monitor, "_frames", None) and self._current_draft():
            self._preview_saved_draft_timeline()
        self.status_label.setText("📍 Click anywhere on the Studio Monitor video frame below to set Custom Caption Origin (X, Y)!")

    def _activate_drag_zoom_box_mode(self) -> None:
        self.studio_monitor.canvas_mode_combo.setCurrentText("⬜ Drag Zoom")
        self.studio_monitor.set_collapsed(False)
        if not getattr(self.studio_monitor, "_frames", None) and self._current_draft():
            self._preview_saved_draft_timeline()
        self.status_label.setText("⬜ Drag a rectangle on the Studio Monitor video frame below to zoom directly into that region!")

    def _normalized_glow_hex(self) -> str | None:
        raw = self.cap_glow_hex.text().strip() if hasattr(self, "cap_glow_hex") else ""
        if raw and re.fullmatch(r"#?[0-9A-Fa-f]{6}", raw):
            return "#" + raw.lstrip("#").upper()
        return None

    def _add_image_overlay_dialog(self) -> None:
        d = self._require_draft()
        if not d:
            return
        img_p, _ = QFileDialog.getOpenFileName(
            self,
            "Choose Overlay Graphic (.PNG / .WebP / .JPG)",
            str(ref_ana.REFERENCES_DIR if ref_ana.REFERENCES_DIR.exists() else Path.home()),
            "Images (*.png *.webp *.jpg *.jpeg)",
        )
        if not img_p:
            return
        t_start, ok1 = QInputDialog.getDouble(self, "Overlay Start Time", "Start time on timeline (seconds):", 0.5, 0.0, 600.0, 2)
        if not ok1:
            return
        t_end, ok2 = QInputDialog.getDouble(self, "Overlay End Time", "End time on timeline (seconds):", max(t_start + 1.5, 2.5), t_start + 0.2, 600.0, 2)
        if not ok2:
            return
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Adding overlay '{Path(img_p).name}' to CapCut draft...",
            lambda: ops.run_with_safe_capcut_reload(
                d,
                lambda: ops.add_overlay_image_to_draft(d, Path(img_p), t_start, t_end),
                auto_reload=auto,
            ),
            lambda res: (
                self._refresh_drafts(),
                self.status_label.setText(f"✓ Added graphic overlay '{res['image']}' ({res['start_sec']}s–{res['end_sec']}s)."),
            ),
        )

    def _browse_reference_video(self) -> None:
        p, _ = QFileDialog.getOpenFileName(
            self, "Select Reference Video", str(Path.home() / "Downloads"), "Videos (*.mp4 *.mov *.mkv *.webm)"
        )
        if p:
            self.ref_video_path.setText(p)
            if not self.ref_name_edit.text().strip():
                self.ref_name_edit.setText(Path(p).stem[:28])

    def _download_reference_from_url(self) -> None:
        url = self.ref_url_edit.text().strip() if hasattr(self, "ref_url_edit") else ""
        if not url:
            QMessageBox.information(self, "Paste Reel URL", "Paste an Instagram Reel, YouTube Short, TikTok, or direct MP4 URL first.")
            return
        self._run_async(
            f"Downloading Reel from URL...",
            lambda: ref_ana.download_reference_video(url),
            lambda mp4_p: (
                self.ref_video_path.setText(str(mp4_p)),
                self.ref_name_edit.setText(self.ref_name_edit.text().strip() or Path(mp4_p).stem[:28]),
                self.status_label.setText(f"✓ Downloaded '{Path(mp4_p).name}'. Click 'Deep Analyze Reference' next."),
            ),
        )

    def _browse_master_assets_folder(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Choose Folder with Replacement Topic Graphics/Clips", str(ops.ROOT))
        if d and hasattr(self, "master_assets_dir"):
            self.master_assets_dir.setText(d)

    def _refresh_master_preset_lists(self, sheet: dict[str, Any], *, new_topic: str = "") -> None:
        if not hasattr(self, "master_substyles_list"):
            return
        master = sheet.get("master_preset") or ref_ana.build_master_reel_preset(sheet)
        self.master_substyles_list.clear()
        for st in master.get("sub_styles") or []:
            tags = ", ".join(st.get("tiny_effects") or [])
            self.master_substyles_list.addItem(
                f"{st.get('name', 'Style')} | sz {st.get('size', 8.5)} · {st.get('primary_color_hex', '#FFFFFF')} | {tags}"
            )
        for m in (master.get("motion_timeline") or [])[:5]:
            self.master_substyles_list.addItem(f"[Motion @ {m.get('time_sec', 0):.1f}s] {m.get('move_style', 'whip')} — {m.get('detail', '')}")

        self.master_slots_list.clear()
        slots = master.get("entity_asset_slots") or []
        for sl in slots:
            src_kw = sl.get("source_keyword", "")
            tgt_kw = sl.get("target_keyword", src_kw)
            rep = Path(str(sl.get("replacement_asset") or "")).name if sl.get("replacement_asset") else "Auto Badge PNG"
            self.master_slots_list.addItem(
                f"{sl.get('slot_id', 'slot')}: [{sl.get('start_sec', 0):.1f}s] '{src_kw}' -> '{tgt_kw}' ({rep})"
            )

    def _preview_master_topic_swap(self) -> None:
        sheet = self._current_ref_sheet
        if not sheet:
            QMessageBox.information(self, "Load Reference", "Analyze or load a Reference Style first.")
            return
        topic = self.master_topic_edit.text().strip() if hasattr(self, "master_topic_edit") else ""
        adir_s = self.master_assets_dir.text().strip() if hasattr(self, "master_assets_dir") else ""
        adir = Path(adir_s) if adir_s and Path(adir_s).is_dir() else None
        rm = ref_ana.remap_master_preset_for_topic(sheet, new_topic=topic, assets_folder=adir, target_cues=self._srt_cues or None)
        sheet["master_preset"] = rm["master_preset"]
        self._refresh_master_preset_lists(sheet, new_topic=topic)
        self.status_label.setText(f"✓ Topic swapped to '{topic or 'original'}' across {len(rm.get('remapped_slots', []))} asset slot(s).")

    def _apply_master_reel_preset(self) -> None:
        d = self._require_draft()
        if not d:
            return
        sheet = self._gather_edited_ref_sheet() if self._current_ref_sheet else None
        if not sheet:
            QMessageBox.information(self, "Load Reference", "Analyze or load a Reference Style first.")
            return
        topic = self.master_topic_edit.text().strip() if hasattr(self, "master_topic_edit") else ""
        adir_s = self.master_assets_dir.text().strip() if hasattr(self, "master_assets_dir") else ""
        adir = Path(adir_s) if adir_s and Path(adir_s).is_dir() else None
        cues = self._collect_table_cues(quiet_if_empty=True) if self.srt_table.rowCount() > 0 else None
        auto = self.auto_reload_chk.isChecked()
        pt = (round(self.cap_origin_x.value(), 3), round(self.cap_origin_y.value(), 3)) if hasattr(self, "cap_origin_x") else None
        self._run_async(
            f"Applying Master Reel Preset (Topic: {topic or 'Original'})...",
            lambda: ops.run_with_safe_capcut_reload(
                d,
                lambda: ops.apply_master_reel_preset_to_draft(
                    d,
                    sheet,
                    cues=cues,
                    new_topic=topic,
                    assets_folder=adir,
                    origin_point=pt,
                ),
                auto_reload=auto,
            ),
            lambda res: (
                self._refresh_drafts(),
                self.status_label.setText(
                    f"✓ Master Reel Applied: {res.get('sub_styles_applied', 1)} sub-style(s), "
                    f"{res.get('zooms', 0)} zoom beat(s), {res.get('topic_assets', 0)} swapped '{res.get('topic', '')}' graphic(s)."
                ),
            ),
        )

    def _analyze_reference_video(self) -> None:
        raw_p = self.ref_video_path.text().strip()
        if not raw_p or not Path(raw_p).is_file():
            QMessageBox.information(self, "Select Reference Video", "Browse and choose a valid reference video (.mp4/.mov) first.")
            return
        ref_name = self.ref_name_edit.text().strip() or Path(raw_p).stem
        mode_txt = self.ref_scan_mode.currentText() if hasattr(self, "ref_scan_mode") else "12 FPS (Fast)"
        frame_step = 1 if "Every 1 Frame" in mode_txt else None
        sample_fps = 24.0 if "24 FPS" in mode_txt else (1.0 if "1 FPS" in mode_txt else 12.0)

        def _do_analyze() -> dict[str, Any]:
            sheet = ref_ana.analyze_reference_video(
                Path(raw_p),
                preset_name=ref_name,
                sample_fps=sample_fps,
                frame_step=frame_step,
                refine_full_fps=True,
            )
            ref_ana.save_reference_style(sheet)
            return sheet

        self._run_async(
            f"Deep-analyzing '{Path(raw_p).name}' [{mode_txt}]...",
            _do_analyze,
            lambda sheet: (
                self._refresh_reference_combo(),
                self.ref_saved_combo.setCurrentText(sheet["name"]),
                self._populate_reference_inspector(sheet),
                self.status_label.setText(
                    f"✓ Learned '{sheet['name']}' [{sheet.get('scan_mode', mode_txt)}] ({len(sheet.get('observations', []))} events)."
                ),
            ),
        )

    def _populate_reference_inspector(self, sheet: dict[str, Any]) -> None:
        self._current_ref_sheet = sheet
        cs = sheet.get("caption_style") or {}
        sr = sheet.get("sfx_rules") or {}
        be = sheet.get("body_engagement") or {}
        tr = sheet.get("transition_rules") or {}

        self.ref_name_edit.setText(str(sheet.get("name", "")))
        self.ref_kf_anim.setCurrentText(str(cs.get("kf_anim", "pop-in")))
        self.ref_enter_ms.setValue(int(cs.get("enter_ms", 140)))
        self.ref_overshoot.setValue(float(cs.get("overshoot_ratio", 1.10)))
        self.ref_body_mode.setCurrentText(str(be.get("mode", "standard_overlay")))

        font_target = Path(str(cs.get("font_file", "Anton-Regular.ttf"))).stem.lower()
        for i in range(self.ref_font_combo.count()):
            if Path(str(self.ref_font_combo.itemData(i) or "")).stem.lower() == font_target:
                self.ref_font_combo.setCurrentIndex(i)
                break
        self.ref_words_line.setValue(int(cs.get("words_per_line", 3)))
        self.ref_size.setValue(float(cs.get("size", 8.5)))
        self.ref_y.setValue(float(cs.get("y_pos", -0.52)))
        self.ref_pri_hex.setText(str(cs.get("primary_color_hex", "#FFFFFF")))
        self.ref_hl_hex.setText(str(cs.get("highlight_color_hex", "#FFD60A")))
        self.ref_brd_hex.setText(str(cs.get("border_color_hex", "")))
        self.ref_bg_hex.setText(str(cs.get("bg_color_hex", "")))
        if hasattr(self, "ref_glow_hex"):
            self.ref_glow_hex.setText(str(cs.get("glow_color_hex", "")))
        self.ref_inline_chk.setChecked(bool(cs.get("inline_word_highlights", True)))

        self.ref_tone.setCurrentText(str(sr.get("tone", "Bold")))
        self.ref_lock_ms.setValue(int(sr.get("lock_offset_ms", 0)))
        self.ref_cap_sfx.setCurrentText(str(sr.get("caption_enter_sfx", "pop-small-in")))
        self.ref_tr_sfx.setCurrentText(str(sr.get("transition_sfx", "whoosh-fast-soft")))
        self.ref_tr_summary.setText(
            f"Cuts/min: {tr.get('cuts_per_min', 0)} · {tr.get('dominant_type', 'hard_cut')} ({tr.get('avg_transition_ms', 0)}ms)"
        )
        if hasattr(self, "ref_capcut_match_lbl"):
            nf = sheet.get("capcut_native_effects") or {}
            fb_m = be.get("fallback_mode", "empty_space")
            self.ref_capcut_match_lbl.setText(
                f"CapCut Match: Intro={cs.get('native_intro', '(None)')} | CharFX={nf.get('character_effect') or 'none'} | SceneFX={nf.get('scene_effect') or 'none'} | Fallback={fb_m}"
            )

        obs = sheet.get("observations") or []
        self.ref_obs_table.setRowCount(len(obs))
        for r, o in enumerate(obs):
            self.ref_obs_table.setItem(r, 0, QTableWidgetItem(f"{o.get('time_sec', 0):.2f}s"))
            self.ref_obs_table.setItem(r, 1, QTableWidgetItem(str(o.get("kind", ""))))
            self.ref_obs_table.setItem(r, 2, QTableWidgetItem(str(o.get("text", ""))))
            self.ref_obs_table.setItem(r, 3, QTableWidgetItem(f"{o.get('curve', '')} · {o.get('body_anchor', '')}"))
            self.ref_obs_table.setItem(r, 4, QTableWidgetItem(str(o.get("matched_sfx", ""))))

        self._refresh_master_preset_lists(sheet)
        self._update_ref_preview(animate=True)

    def _gather_edited_ref_sheet(self) -> dict[str, Any]:
        sheet = dict(self._current_ref_sheet or {})
        cs = dict(sheet.get("caption_style") or {})
        sr = dict(sheet.get("sfx_rules") or {})
        be = dict(sheet.get("body_engagement") or {})

        cs.update(
            {
                "kf_anim": self.ref_kf_anim.currentText(),
                "enter_ms": self.ref_enter_ms.value(),
                "overshoot_ratio": self.ref_overshoot.value(),
                "font_file": str(self.ref_font_combo.currentData() or "Anton-Regular.ttf"),
                "words_per_line": self.ref_words_line.value(),
                "word_by_word": self.ref_words_line.value() == 1,
                "size": self.ref_size.value(),
                "y_pos": self.ref_y.value(),
                "primary_color_hex": self.ref_pri_hex.text().strip() or "#FFFFFF",
                "highlight_color_hex": self.ref_hl_hex.text().strip() or "#FFD60A",
                "border_color_hex": self.ref_brd_hex.text().strip(),
                "border_width": 52.0 if self.ref_brd_hex.text().strip() else 0.0,
                "bg_color_hex": self.ref_bg_hex.text().strip(),
                "glow_color_hex": self.ref_glow_hex.text().strip() if hasattr(self, "ref_glow_hex") else "",
                "glow_diffuse": 52.0 if (hasattr(self, "ref_glow_hex") and self.ref_glow_hex.text().strip()) else 0.0,
                "inline_word_highlights": self.ref_inline_chk.isChecked(),
            }
        )
        be["mode"] = self.ref_body_mode.currentText()
        sr.update(
            {
                "tone": self.ref_tone.currentText(),
                "lock_offset_ms": self.ref_lock_ms.value(),
                "caption_enter_sfx": self.ref_cap_sfx.currentText(),
                "transition_sfx": self.ref_tr_sfx.currentText(),
            }
        )
        sheet["name"] = self.ref_name_edit.text().strip() or self.ref_saved_combo.currentText() or "ReferenceStyle"
        sheet["caption_style"] = cs
        sheet["sfx_rules"] = sr
        sheet["body_engagement"] = be
        return sheet

    def _update_ref_preview(self, *, animate: bool = False) -> None:
        if not hasattr(self, "ref_preview"):
            return
        pri = self.ref_pri_hex.text().strip() or "#FFFFFF"
        hl = self.ref_hl_hex.text().strip() or "#FFD60A"
        brd = self.ref_brd_hex.text().strip()
        bg = self.ref_bg_hex.text().strip()
        glow = self.ref_glow_hex.text().strip() if hasattr(self, "ref_glow_hex") else ""
        self.ref_preview.set_preview_state(
            preset_name="TS Pop Bold (White + Black Stroke)",
            sample_text="LEARNED 3X STYLE!",
            override_color=pri if re.fullmatch(r"#[0-9A-Fa-f]{6}", pri) else "#FFFFFF",
            override_border=brd if re.fullmatch(r"#[0-9A-Fa-f]{6}", brd) else "",
            override_bg=bg if re.fullmatch(r"#[0-9A-Fa-f]{6}", bg) else "",
            glow_color=("#" + glow.lstrip("#")) if re.fullmatch(r"#?[0-9A-Fa-f]{6}", glow) else None,
            override_size=self.ref_size.value(),
            override_y=self.ref_y.value(),
            override_font=self.ref_font_combo.currentData() or None,
            override_kf_anim=self.ref_kf_anim.currentText(),
            hl_enabled=True,
            inline_hl=self.ref_inline_chk.isChecked(),
            hl_keywords=["learned", "style"],
            hl_numbers=True,
            hl_caps=True,
            hl_color=hl if re.fullmatch(r"#[0-9A-Fa-f]{6}", hl) else "#FFD60A",
            animate=animate,
        )

    def _export_antigravity_pack(self) -> None:
        sheet = self._gather_edited_ref_sheet()
        if not sheet.get("caption_style"):
            QMessageBox.information(self, "Analyze or Load First", "Analyze a reference video or load a saved Stylesheet first.")
            return
        vpath = Path(self.ref_video_path.text().strip() or str(sheet.get("source_video", "")))
        try:
            pack_dir = ref_ana.export_antigravity_vision_pack(vpath, sheet)
            self.status_label.setText(f"✓ Exported Antigravity Vision Pack -> {pack_dir}")
            try:
                os.startfile(str(pack_dir))
            except Exception:
                pass
        except Exception as exc:
            QMessageBox.warning(self, "Vision Pack Error", str(exc))

    def _import_ref_json_dialog(self) -> None:
        p, _ = QFileDialog.getOpenFileName(
            self,
            "Import Refined Antigravity .ref.json Stylesheet",
            str(ref_ana.REFERENCES_DIR),
            "Reference Stylesheet (*.json)",
        )
        if not p:
            return
        try:
            sheet = json.loads(Path(p).read_text(encoding="utf-8"))
            if "caption_style" not in sheet:
                raise ValueError("Selected JSON does not contain a valid 'caption_style' schema.")
            ref_ana.save_reference_style(sheet)
            self._refresh_reference_combo()
            self.ref_saved_combo.setCurrentText(sheet.get("name", ""))
            self._populate_reference_inspector(sheet)
            self.status_label.setText(f"✓ Imported Antigravity-refined stylesheet '{sheet.get('name', Path(p).stem)}'.")
        except Exception as exc:
            QMessageBox.warning(self, "Import Error", str(exc))

    def _load_selected_reference(self) -> None:
        name = self.ref_saved_combo.currentText()
        if not name:
            return
        try:
            sheet = ref_ana.load_reference_style(name)
            self._populate_reference_inspector(sheet)
            self.status_label.setText(f"✓ Loaded Reference Stylesheet '{name}'.")
        except Exception as exc:
            QMessageBox.warning(self, "Reference Load Error", str(exc))

    def _save_edited_reference(self) -> None:
        sheet = self._gather_edited_ref_sheet()
        p = ref_ana.save_reference_style(sheet)
        self._refresh_reference_combo()
        self.ref_saved_combo.setCurrentText(p.stem.replace(".ref", ""))
        self.status_label.setText(f"✓ Saved Reference Stylesheet '{sheet['name']}'.")

    def _delete_selected_reference(self) -> None:
        name = self.ref_saved_combo.currentText()
        if name and ref_ana.delete_reference_style(name):
            self._refresh_reference_combo()
            self.status_label.setText(f"Deleted reference stylesheet '{name}'.")

    def _preview_ref_style_video(self) -> None:
        d = self._require_draft()
        if not d:
            return
        sheet = self._gather_edited_ref_sheet()
        cs = sheet.get("caption_style") or {}
        be = sheet.get("body_engagement") or {}
        cues = (self._collect_table_cues(quiet_if_empty=True) if self.srt_table.rowCount() > 0 else []) or []
        start_s = self.studio_monitor.start_seconds()
        dur_s = self.studio_monitor.duration_seconds()
        self._run_async(
            f"Rendering {dur_s:.0f}s Ref Style preview '{sheet.get('name', 'Ref')}'...",
            lambda: sprev.render_captions_preview(
                d,
                cues,
                start_sec=start_s,
                duration_sec=dur_s,
                font_path=cs.get("font_file"),
                color_hex=cs.get("primary_color_hex", "#FFFFFF"),
                border_hex=cs.get("border_color_hex", ""),
                bg_hex=cs.get("bg_color_hex", ""),
                glow_hex=cs.get("glow_color_hex") or None,
                hl_color_hex=cs.get("highlight_color_hex", "#FFD60A"),
                size=float(cs.get("size", 8.5)),
                y_pos=float(cs.get("y_pos", -0.52)),
                kf_anim=str(cs.get("kf_anim", "pop-in")),
                word_by_word=bool(cs.get("word_by_word", False)),
                inline_hl=bool(cs.get("inline_word_highlights", True)),
                hl_numbers=True,
                hl_caps=True,
                body_mode=str(be.get("mode", "standard_overlay")),
            ),
            lambda res: (
                self.studio_monitor.load_video(res[0], res[1], f"Ref Style: {sheet.get('name')} ({dur_s:.0f}s)"),
                self.status_label.setText(f"▶ Playing {dur_s:.0f}s Reference Style video preview."),
            ),
        )

    def _apply_selected_reference_to_draft(self) -> None:
        d = self._require_draft()
        if not d:
            return
        sheet = self._gather_edited_ref_sheet()
        cues = self._collect_table_cues(quiet_if_empty=True) if self.srt_table.rowCount() > 0 else None
        if cues is None and self.srt_table.rowCount() > 0:
            return
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Applying Reference Style '{sheet['name']}' to CapCut...",
            lambda: ops.run_with_safe_capcut_reload(
                d,
                lambda: ops.apply_reference_stylesheet(d, sheet, cues=cues or None),
                auto_reload=auto,
            ),
            lambda res: (
                self._refresh_drafts(),
                self.status_label.setText(
                    f"✓ Applied Ref '{res['style']}': {res.get('captions', 0)} captions, {res.get('sfx', 0)} locked SFX."
                ),
            ),
        )

    def _fuse_references(self) -> None:
        m_name = self.fuse_motion_combo.currentText()
        c_name = self.fuse_color_combo.currentText()
        s_name = self.fuse_sfx_combo.currentText()
        if not m_name or not c_name:
            QMessageBox.information(self, "Need Saved References", "Analyze and save at least 2 Reference Videos first to fuse them.")
            return
        try:
            m_ref = ref_ana.load_reference_style(m_name)
            c_ref = ref_ana.load_reference_style(c_name)
            s_ref = ref_ana.load_reference_style(s_name) if s_name else None
            fused = ref_ana.fuse_reference_styles(
                m_ref,
                c_ref,
                s_ref,
                name=self.fuse_name_edit.text().strip() or None,
            )
            ref_ana.save_reference_style(fused)
            self._refresh_reference_combo()
            self.ref_saved_combo.setCurrentText(fused["name"])
            self._populate_reference_inspector(fused)
            self.status_label.setText(
                f"✓ Fused '{fused['name']}' (Motion={m_name}, Look={c_name}, SFX={s_name or c_name})."
            )
        except Exception as exc:
            QMessageBox.warning(self, "Fusion Error", str(exc))

    # ------------------------------------------------------------------
    # Smart Asset Analyzer & Universal CapCut Automator Handlers
    # ------------------------------------------------------------------

    def _add_smart_assets_dialog(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Overlay Images / B-Roll Clips / SFX Audio",
            str(Path.home() / "Downloads"),
            "Assets (*.png *.webp *.jpg *.jpeg *.mp4 *.mov *.wav *.mp3)",
        )
        if not files:
            return
        for f in files:
            p = Path(f)
            if p not in self._asset_paths:
                self._asset_paths.append(p)
        self._auto_plan_smart_assets()

    def _auto_plan_smart_assets(self) -> None:
        d = self._require_draft()
        if not d:
            return
        if not self._asset_paths:
            QMessageBox.information(self, "No Assets", "Click '+ Add Assets' to select PNG/MP4/WAV files first.")
            return
        ref_sheet = self._current_ref_sheet
        paths = list(self._asset_paths)
        self._run_async(
            f"Analyzing {len(paths)} asset(s) & planning open-space / timing placements...",
            lambda: asset_ana.plan_asset_placements(d, paths, ref_sheet=ref_sheet),
            self._on_assets_planned,
        )

    def _on_assets_planned(self, placements: list[dict[str, Any]]) -> None:
        self._asset_placements = placements
        self.asset_table.setRowCount(len(placements))
        for r, pl in enumerate(placements):
            fname = str(pl.get("asset_name") or Path(str(pl.get("asset_path") or pl.get("path") or "")).name)
            self.asset_table.setItem(r, 0, QTableWidgetItem(fname))
            self.asset_table.setItem(r, 1, QTableWidgetItem(str(pl.get("role", ""))))
            self.asset_table.setItem(r, 2, QTableWidgetItem(f"{pl.get('start_sec', 0):.2f}–{pl.get('end_sec', 0):.2f}s"))
            self.asset_table.setItem(r, 3, QTableWidgetItem(f"({pl.get('pos_x', 0):+.2f}, {pl.get('pos_y', 0):+.2f})"))
            self.asset_table.setItem(r, 4, QTableWidgetItem(str(pl.get("layer", ""))))
            self.asset_table.setItem(r, 5, QTableWidgetItem(str(pl.get("rationale", ""))))
        self.status_label.setText(f"✓ Analyzed & planned {len(placements)} asset placement(s). Preview or Apply!")

    def _preview_planned_assets(self) -> None:
        d = self._require_draft()
        if not d or not self._asset_placements:
            QMessageBox.information(self, "Plan Assets First", "Add and analyze assets first before previewing.")
            return
        start_s = self.studio_monitor.start_seconds()
        dur_s = self.studio_monitor.duration_seconds()
        pls = list(self._asset_placements)
        self._run_async(
            f"Rendering {dur_s:.0f}s Smart Assets preview...",
            lambda: sprev.render_asset_placements_preview(d, pls, start_sec=start_s, duration_sec=dur_s),
            lambda res: (
                self.studio_monitor.load_video(res[0], res[1], f"Smart Assets ({len(pls)} items, {dur_s:.0f}s)"),
                self.status_label.setText(f"▶ Playing {dur_s:.0f}s Smart Assets placement preview."),
            ),
        )

    def _apply_planned_assets(self) -> None:
        d = self._require_draft()
        if not d or not self._asset_placements:
            QMessageBox.information(self, "Plan Assets First", "Add and analyze assets first before applying.")
            return
        pls = list(self._asset_placements)
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Placing {len(pls)} planned asset(s) onto CapCut timeline...",
            lambda: ops.run_with_safe_capcut_reload(d, lambda: asset_ana.apply_planned_assets_to_draft(d, pls), auto_reload=auto),
            lambda res: (
                self._refresh_drafts(),
                self.status_label.setText(f"✓ Applied {res.get('applied_count', len(pls))} asset(s) to CapCut."),
            ),
        )

    def _auto_add_filter(self) -> None:
        d = self._require_draft()
        if not d:
            return
        flt = self.auto_filter_combo.currentText()
        if not flt:
            return
        dur = ops.get_primary_video_info(d).get("duration_sec") or 3.0
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Adding CapCut filter '{flt}'...",
            lambda: ops.run_with_safe_capcut_reload(d, lambda: auto_eng.add_filter_to_draft(d, flt, 0.0, dur), auto_reload=auto),
            lambda res: (self._refresh_drafts(), self.status_label.setText(f"✓ Added filter '{res.get('filter', flt)}'.")),
        )

    def _auto_add_mask(self) -> None:
        d = self._require_draft()
        if not d:
            return
        msk = self.auto_mask_combo.currentText()
        if not msk:
            return
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Applying Mask '{msk}' to Clip #0...",
            lambda: ops.run_with_safe_capcut_reload(d, lambda: auto_eng.add_mask_to_video_clip(d, 0, msk), auto_reload=auto),
            lambda res: (self._refresh_drafts(), self.status_label.setText(f"✓ Applied Mask '{msk}' to Clip #0.")),
        )

    def _auto_set_speed(self) -> None:
        d = self._require_draft()
        if not d:
            return
        spd = self.auto_speed_spin.value()
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Setting Clip #0 speed to {spd:.2f}x...",
            lambda: ops.run_with_safe_capcut_reload(d, lambda: auto_eng.set_clip_speed(d, 0, spd), auto_reload=auto),
            lambda res: (self._refresh_drafts(), self.status_label.setText(f"✓ Set Clip #0 speed to {spd:.2f}x.")),
        )

    def _auto_toggle_cutout(self, enable: bool) -> None:
        d = self._require_draft()
        if not d:
            return
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            "Rendering foreground Subject Cutout overlay track..." if enable else "Removing cutout track...",
            lambda: ops.run_with_safe_capcut_reload(d, lambda: auto_eng.set_clip_behind_subject(d, enable_cutout=enable), auto_reload=auto),
            lambda res: (self._refresh_drafts(), self.status_label.setText("✓ Updated foreground Subject Cutout layer in CapCut.")),
        )

    def _run_automation_recipe_dialog(self) -> None:
        d = self._require_draft()
        if not d:
            return
        p, _ = QFileDialog.getOpenFileName(self, "Choose CapCut Automation .recipe.json", str(ops.ROOT), "Recipe JSON (*.json)")
        if not p:
            return
        try:
            recipe = json.loads(Path(p).read_text(encoding="utf-8"))
            if isinstance(recipe, dict) and "steps" in recipe:
                recipe = recipe["steps"]
            if not isinstance(recipe, list):
                raise ValueError("Recipe JSON must be a list of action steps or {'steps': [...]}.")
        except Exception as exc:
            QMessageBox.warning(self, "Invalid Recipe JSON", str(exc))
            return
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Executing {len(recipe)}-step CapCut automation recipe...",
            lambda: ops.run_with_safe_capcut_reload(d, lambda: auto_eng.execute_automation_recipe(d, recipe), auto_reload=auto),
            lambda res: (self._refresh_drafts(), self.status_label.setText(f"✓ Recipe executed cleanly: {res.get('completed_steps', len(recipe))} step(s).")),
        )

    # ------------------------------------------------------------------
    # Hover-Loop Visual Galleries, Timeline Strip, Brand Memory & Quick Bridge
    # ------------------------------------------------------------------

    def _populate_visual_galleries(self) -> None:
        if hasattr(self, "rf_visual_gallery"):
            rf_items = [
                {"id": asp, "label": f"Reframe {asp}", "badge": "Aspect", "strip_path": pcat.get_cached_strip_path("reframe_style", asp), "meta": {"aspect": asp}}
                for asp in ("9:16", "4:5", "1:1", "16:9")
            ]
            self.rf_visual_gallery.set_items(rf_items, columns=4)

        if hasattr(self, "nf_visual_gallery"):
            nf_specs = [
                ("smart", "Smart Mix"),
                ("whip", "Whip Overshoot"),
                ("creep", "Slow Creep"),
                ("stair", "Stair Step"),
                ("punch", "Hard Punch"),
                ("pan_sweep", "Pan Sweep"),
            ]
            nf_items = [
                {"id": mid, "label": lbl, "badge": "Zoom", "strip_path": pcat.get_cached_strip_path("zoom_move", mid), "meta": {"mode": mid}}
                for mid, lbl in nf_specs
            ]
            self.nf_visual_gallery.set_items(nf_items, columns=4)

        if hasattr(self, "fx_visual_gallery"):
            bm = set(self._sfx_bookmarks.list_bookmarks())
            fx_items = []
            for idx_i in range(self.fx_combo.count()):
                fx_id = str(self.fx_combo.itemData(idx_i) or "")
                fx_desc = self.fx_combo.itemText(idx_i)
                fx_items.append(
                    {
                        "id": fx_id,
                        "label": fx_id,
                        "badge": "Claude FX",
                        "strip_path": pcat.get_cached_strip_path("claude_fx", fx_id),
                        "meta": {"index": idx_i, "desc": fx_desc},
                    }
                )
            self.fx_visual_gallery.set_items(fx_items, bookmarked_ids=bm, columns=4)

        if hasattr(self, "fx_capcut_gallery"):
            cc_items = []
            try:
                off = cat.load_official_capcut_catalog(limit_per_kind=36)
                for off_it in off.get("video_fx", [])[:24]:
                    cc_items.append(
                        {
                            "id": f"cc_official::{off_it['title']}",
                            "label": off_it["title"],
                            "badge": "Official GIF",
                            "strip_path": pcat.get_cached_strip_path("capcut_official", f"cc_official::{off_it['title']}"),
                            "meta": {"official": True, "cover_url": off_it["cover_url"], "title": off_it["title"]},
                        }
                    )
            except Exception:
                pass
            for idx_i in range(min(30, self.capcut_native_fx_combo.count())):
                disp = self.capcut_native_fx_combo.itemText(idx_i)
                if disp.startswith("("):
                    continue
                kind = "Face" if "[Face]" in disp or idx_i < 10 else "Scene"
                cc_items.append(
                    {
                        "id": disp,
                        "label": disp.split("(")[0].strip(),
                        "badge": kind,
                        "strip_path": pcat.get_cached_strip_path("capcut_fx", disp),
                        "meta": {"index": idx_i, "disp": disp},
                    }
                )
            self.fx_capcut_gallery.set_items(cc_items, columns=4)

        if hasattr(self, "cap_preset_gallery"):
            cap_items = []
            for pname in ops.CAPTION_PRESETS.keys():
                cap_items.append(
                    {
                        "id": f"preset::{pname}",
                        "label": pname.replace("TS ", ""),
                        "badge": "Caption",
                        "strip_path": pcat.get_cached_strip_path("caption_preset", pname),
                        "meta": {"kind": "preset", "name": pname},
                    }
                )
            for smode in bt.SPATIAL_MODES:
                cap_items.append(
                    {
                        "id": f"spatial::{smode}",
                        "label": smode.replace("_", " "),
                        "badge": "Perspective",
                        "strip_path": pcat.get_cached_strip_path("spatial_mode", smode),
                        "meta": {"kind": "spatial", "name": smode},
                    }
                )
            self.cap_preset_gallery.set_items(cap_items, columns=4)

        if hasattr(self, "auto_visual_gallery"):
            auto_items = []
            for i in range(min(12, self.auto_filter_combo.count())):
                fn = self.auto_filter_combo.itemText(i)
                auto_items.append({"id": f"flt::{fn}", "label": fn, "badge": "Filter", "strip_path": pcat.get_cached_strip_path("filter", fn), "meta": {"kind": "filter", "name": fn}})
            for i in range(min(6, self.auto_mask_combo.count())):
                mn = self.auto_mask_combo.itemText(i)
                auto_items.append({"id": f"msk::{mn}", "label": mn, "badge": "Mask", "strip_path": pcat.get_cached_strip_path("mask", mn), "meta": {"kind": "mask", "name": mn}})
            self.auto_visual_gallery.set_items(auto_items, columns=4)

        if os.environ.get("QT_QPA_PLATFORM") != "offscreen":
            QTimer.singleShot(350, self._start_background_catalog_bake)

    def _start_background_catalog_bake(self) -> None:
        if getattr(self, "_catalog_baker_worker", None) and self._catalog_baker_worker.isRunning():
            return

        def _bake_job() -> dict[str, dict[str, Path]]:
            pcat.ensure_real_preview_cache_version()
            out: dict[str, dict[str, Path]] = {}
            out["reframe_style"] = pcat.bake_category_items(
                "reframe_style", [{"id": a} for a in ("9:16", "4:5", "1:1", "16:9")]
            )
            out["zoom_move"] = pcat.bake_category_items(
                "zoom_move", [{"id": m} for m in ("smart", "whip", "creep", "stair", "punch", "pan_sweep")]
            )
            out["claude_fx"] = pcat.bake_category_items(
                "claude_fx", [{"id": n, "desc": d} for n, d in ops.list_claude_effects()]
            )
            out["caption_preset"] = pcat.bake_category_items(
                "caption_preset", [{"id": k, **v} for k, v in ops.CAPTION_PRESETS.items()]
            )
            out["spatial_mode"] = pcat.bake_category_items(
                "spatial_mode", [{"id": m} for m in bt.SPATIAL_MODES]
            )
            try:
                off = cat.load_official_capcut_catalog(limit_per_kind=24)
                off_specs = [
                    {"id": f"cc_official::{x['title']}", "cover_url": x["cover_url"]}
                    for x in off.get("video_fx", [])[:24]
                ]
                out["capcut_official"] = pcat.bake_category_items("capcut_official", off_specs)
            except Exception:
                out["capcut_official"] = {}
            out["capcut_fx"] = pcat.bake_category_items(
                "capcut_fx", [{"id": self.capcut_native_fx_combo.itemText(i)} for i in range(min(24, self.capcut_native_fx_combo.count()))]
            )
            out["filter"] = pcat.bake_category_items(
                "filter", [{"id": self.auto_filter_combo.itemText(i)} for i in range(min(12, self.auto_filter_combo.count()))]
            )
            out["mask"] = pcat.bake_category_items(
                "mask", [{"id": self.auto_mask_combo.itemText(i)} for i in range(min(6, self.auto_mask_combo.count()))]
            )
            if self._sfx_sounds:
                out["sfx"] = pcat.bake_category_items("sfx", self._sfx_sounds[:28])
            return out

        def _on_baked(res: dict[str, dict[str, Path]]) -> None:
            for iid, sp in (res.get("reframe_style") or {}).items():
                self.rf_visual_gallery.update_item_strip(iid, sp)
            for iid, sp in (res.get("zoom_move") or {}).items():
                self.nf_visual_gallery.update_item_strip(iid, sp)
            for iid, sp in (res.get("claude_fx") or {}).items():
                self.fx_visual_gallery.update_item_strip(iid, sp)
            for iid, sp in (res.get("capcut_official") or {}).items():
                self.fx_capcut_gallery.update_item_strip(iid, sp)
            for iid, sp in (res.get("capcut_fx") or {}).items():
                self.fx_capcut_gallery.update_item_strip(iid, sp)
            for iid, sp in (res.get("caption_preset") or {}).items():
                self.cap_preset_gallery.update_item_strip(f"preset::{iid}", sp)
            for iid, sp in (res.get("spatial_mode") or {}).items():
                self.cap_preset_gallery.update_item_strip(f"spatial::{iid}", sp)
            for iid, sp in (res.get("filter") or {}).items():
                self.auto_visual_gallery.update_item_strip(f"flt::{iid}", sp)
            for iid, sp in (res.get("mask") or {}).items():
                self.auto_visual_gallery.update_item_strip(f"msk::{iid}", sp)
            if hasattr(self, "sfx_visual_gallery"):
                for iid, sp in (res.get("sfx") or {}).items():
                    self.sfx_visual_gallery.update_item_strip(iid, sp)

        w = TaskWorker(_bake_job)
        w.finished_ok.connect(_on_baked)
        self._catalog_baker_worker = w
        w.start()

    def _on_nf_gallery_selected(self, item_id: str, _meta: dict[str, Any]) -> None:
        from naifu_zoom_port import DIRECTOR_MODES
        for label, key in DIRECTOR_MODES.items():
            if key == item_id or item_id in label.lower():
                self.nf_director.setCurrentText(label)
                break
        if item_id == "pan_sweep":
            self.nf_axis.setCurrentText("Pan + Zoom (Focus X/Y)")

    def _on_fx_gallery_selected(self, _item_id: str, meta: dict[str, Any]) -> None:
        idx = int(meta.get("index", -1))
        if 0 <= idx < self.fx_combo.count():
            self.fx_combo.setCurrentIndex(idx)
            self._brand_memory.record_observation("fx_select", {"claude_fx": _item_id})

    def _on_capcut_fx_gallery_selected(self, _item_id: str, meta: dict[str, Any]) -> None:
        if meta.get("official"):
            t_low = str(meta.get("title") or "").strip().lower()
            matched_idx = -1
            for i in range(self.capcut_native_fx_combo.count()):
                if t_low and t_low in self.capcut_native_fx_combo.itemText(i).lower():
                    matched_idx = i
                    break
            if matched_idx >= 0:
                self.capcut_native_fx_combo.setCurrentIndex(matched_idx)
            self.status_label.setText(f"Official CapCut FX '{meta.get('title', _item_id)}' selected.")
            return
        idx = int(meta.get("index", -1))
        if 0 <= idx < self.capcut_native_fx_combo.count():
            self.capcut_native_fx_combo.setCurrentIndex(idx)

    def _on_cap_gallery_selected(self, _item_id: str, meta: dict[str, Any]) -> None:
        kind = meta.get("kind")
        name = str(meta.get("name", ""))
        if kind == "preset":
            self.cap_mode_preset.setChecked(True)
            self.cap_preset.setCurrentText(name)
        elif kind == "spatial":
            self.cap_body_mode.setCurrentText(name)
        self._update_caption_preview(animate=True)

    def _on_ref_gallery_selected(self, item_id: str, _meta: dict[str, Any]) -> None:
        self.ref_saved_combo.setCurrentText(item_id)
        self._load_selected_reference()

    def _on_auto_gallery_selected(self, _item_id: str, meta: dict[str, Any]) -> None:
        if meta.get("kind") == "filter":
            self.auto_filter_combo.setCurrentText(str(meta.get("name", "")))
        elif meta.get("kind") == "mask":
            self.auto_mask_combo.setCurrentText(str(meta.get("name", "")))

    def _refresh_timeline_strip(self) -> None:
        if not hasattr(self, "timeline_strip"):
            return
        d = self._current_draft()
        if not d:
            self.timeline_strip.set_timeline_data(0.0, [], [], [], [])
            return
        try:
            data = ops._load_draft_json(d)
            dur_s = max(0.5, float(data.get("duration", 0)) / 1_000_000.0)
            v_clips, c_cues, s_cues, a_cues = [], [], [], []
            for trk in data.get("tracks") or []:
                ttype = str(trk.get("type") or "")
                tname = str(trk.get("name") or "")
                for idx_s, seg in enumerate(trk.get("segments") or []):
                    tr = seg.get("target_timerange") or {}
                    s0 = float(tr.get("start", 0)) / 1_000_000.0
                    s1 = s0 + float(tr.get("duration", 0)) / 1_000_000.0
                    span = {"start_sec": round(s0, 3), "end_sec": round(s1, 3), "label": tname or f"Clip {idx_s + 1}"}
                    if ttype == "video" and not tname.startswith("studio_") and tname != "subject_cutout_overlay":
                        v_clips.append(span)
                    elif ttype == "text":
                        c_cues.append(span)
                    elif ttype == "audio":
                        s_cues.append(span)
                    else:
                        a_cues.append(span)
            self.timeline_strip.set_timeline_data(dur_s, v_clips, c_cues, s_cues, a_cues)
        except Exception:
            pass

    def _on_timeline_strip_selected(self, t_sec: float, clip_idx: int) -> None:
        clip_s, clip_e = round(max(0.0, t_sec), 2), round(t_sec + 2.5, 2)
        if hasattr(self, "timeline_strip") and 0 <= clip_idx < len(getattr(self.timeline_strip, "_video_clips", [])):
            sp_c = self.timeline_strip._video_clips[clip_idx]
            clip_s, clip_e = round(sp_c.start_sec, 2), round(sp_c.end_sec, 2)

        if hasattr(self, "studio_monitor"):
            self.studio_monitor.start_spin.setValue(max(0.0, round(t_sec, 2)))
        if hasattr(self, "fx_start"):
            self.fx_start.setValue(max(0.0, round(t_sec, 2)))
            self.fx_end.setValue(max(round(t_sec + 0.8, 2), clip_e))
        if hasattr(self, "nf_man_s"):
            self.nf_man_s.setValue(max(0.0, round(t_sec, 2)))
            self.nf_man_e.setValue(max(round(t_sec + 0.6, 2), min(round(t_sec + 3.0, 2), clip_e)))
        if hasattr(self, "sfx_time"):
            self.sfx_time.setValue(max(0.0, round(t_sec, 2)))
        if hasattr(self, "cap_box_list") and self.srt_table.rowCount() > 0:
            for r in range(self.srt_table.rowCount()):
                try:
                    cs0 = float(self.srt_table.item(r, 0).text() or 0)
                    cs1 = float(self.srt_table.item(r, 1).text() or 0)
                    if cs0 <= t_sec <= cs1:
                        self.cap_box_list.setCurrentRow(r)
                        break
                except Exception:
                    pass
        if hasattr(self, "timeline_cursor_lbl"):
            self.timeline_cursor_lbl.setText(
                f"Playhead {t_sec:.2f}s · Clip #{max(0, clip_idx)} ({clip_s:.2f}s → {clip_e:.2f}s) — synced across FX, Zoom, SFX & Caps"
            )
        if self._quick_bridge is not None:
            self._quick_bridge.set_context(time_sec=t_sec, clip_index=max(0, clip_idx))
        self.status_label.setText(f"Timeline @ {t_sec:.2f}s (Clip #{max(0, clip_idx)}: {clip_s:.2f}s–{clip_e:.2f}s) — synced live.")
        if os.environ.get("QT_QPA_PLATFORM") != "offscreen" and self._current_draft():
            self._pending_scrub_t = t_sec
            self._scrub_timer.start(130)

    def _flush_pending_scrub(self) -> None:
        t_sec = self._pending_scrub_t
        self._pending_scrub_t = None
        d = self._current_draft()
        if t_sec is None or not d:
            return
        try:
            info = ops.get_primary_video_info(d)
            media = info.get("media_path")
            if not media or not Path(media).exists():
                return
            cdir = sprev._preview_cache_dir(d)
            still_jpg = cdir / "scrub_live.jpg"
            cmd = [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-ss", f"{max(0.0, t_sec):.3f}", "-i", str(media),
                "-frames:v", "1", "-vf", "scale=480:-2", "-q:v", "4", str(still_jpg),
            ]
            proc = subprocess.run(cmd, capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), check=False)
            if proc.returncode == 0 and still_jpg.exists() and hasattr(self, "studio_monitor"):
                self.studio_monitor.show_still_frame(still_jpg, f"Playhead {t_sec:.2f}s")
        except Exception:
            pass

    def _on_monitor_point_picked(self, cx: float, cy: float) -> None:
        if hasattr(self, "cap_origin_x"):
            self.cap_origin_x.setValue(round(cx, 2))
            self.cap_origin_y.setValue(round(cy, 2))
        if hasattr(self, "nf_fx"):
            self.nf_fx.setValue(round(max(-0.8, min(0.8, cx)), 2))
            self.nf_fy.setValue(round(max(-0.8, min(0.8, cy)), 2))
        self.status_label.setText(f"📍 Picked frame coordinate ({cx:+.2f}, {cy:+.2f}) -> synced to Custom Origin & Zoom Focus.")

    def _on_monitor_zoom_box_picked(self, cx: float, cy: float, zoom_pct: float) -> None:
        self.nf_fx.setValue(round(max(-0.8, min(0.8, cx)), 2))
        self.nf_fy.setValue(round(max(-0.8, min(0.8, cy)), 2))
        self.nf_amt.setValue(round(max(105.0, min(180.0, zoom_pct)), 1))
        self.nf_axis.setCurrentText("Pan + Zoom (Focus X/Y)")
        t0 = round(self.studio_monitor.start_seconds(), 2)
        m = ZoomMoment(t0, round(t0 + 2.0, 2), 0.0, "drag-box", move_style="whip", focus_x=round(cx, 3), focus_y=round(cy, 3))
        self._zoom_moments.append(m)
        it = QListWidgetItem(f"{m.start:.2f}s → {m.end:.2f}s  [Drag-Box {zoom_pct:.0f}% @ ({cx:+.2f},{cy:+.2f})]")
        it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        it.setCheckState(Qt.CheckState.Checked)
        self.nf_list.addItem(it)
        self.status_label.setText(f"⬜ Drag-Zoom box set: {zoom_pct:.0f}% at ({cx:+.2f}, {cy:+.2f}). Click ▶ Preview Zoom or 2. Apply Zooms.")

    def _refresh_zoom_curve_presets_combo(self) -> None:
        if not hasattr(self, "nf_curve_preset_combo"):
            return
        cur = self.nf_curve_preset_combo.currentText()
        self.nf_curve_preset_combo.blockSignals(True)
        self.nf_curve_preset_combo.clear()
        for name in self._zoom_presets.list_presets().keys():
            self.nf_curve_preset_combo.addItem(name)
        if cur and self.nf_curve_preset_combo.findText(cur) >= 0:
            self.nf_curve_preset_combo.setCurrentText(cur)
        self.nf_curve_preset_combo.blockSignals(False)

    def _save_named_zoom_curve_preset(self) -> None:
        name, ok = QInputDialog.getText(self, "Save Curve Preset", "Name for this Bezier zoom curve:")
        if not ok or not name.strip():
            return
        self._zoom_presets.save_preset(
            name.strip(),
            self.nf_accel_out.value() / 100.0,
            self.nf_decel_in.value() / 100.0,
            amount_pct=self.nf_amt.value(),
            move_mode=self.nf_director.currentText(),
        )
        self._refresh_zoom_curve_presets_combo()
        self.nf_curve_preset_combo.setCurrentText(name.strip())
        self.status_label.setText(f"✓ Saved Bezier Zoom Curve Preset '{name.strip()}'.")

    def _load_named_zoom_curve_preset(self, name: str) -> None:
        pres = self._zoom_presets.list_presets().get(name)
        if not pres:
            return
        self.nf_accel_out.setValue(int(round(float(pres.get("out_r", 0.35)) * 100.0)))
        self.nf_decel_in.setValue(int(round(float(pres.get("in_r", 0.35)) * 100.0)))
        if pres.get("amount_pct"):
            self.nf_amt.setValue(float(pres["amount_pct"]))
        self._sync_nf_curve_graph()

    def _refresh_sfx_pins_ui(self) -> None:
        cfg = self._sfx_bookmarks.get_pinned_defaults()
        if hasattr(self, "sfx_pin_auto_chk"):
            self.sfx_pin_auto_chk.blockSignals(True)
            self.sfx_pin_auto_chk.setChecked(bool(cfg.get("always_apply_caption_sfx")))
            self.sfx_pin_auto_chk.blockSignals(False)
        if hasattr(self, "sfx_pin_lbl"):
            self.sfx_pin_lbl.setText(f"Pinned: Caption={cfg.get('caption_sfx')} · Cut={cfg.get('transition_sfx')} | Starred: {len(self._sfx_bookmarks.list_bookmarks())}")

    def _toggle_selected_sfx_bookmark(self) -> None:
        cur = self.sfx_list.currentItem()
        if not cur:
            return
        s = cur.data(Qt.ItemDataRole.UserRole)
        if isinstance(s, dict) and s.get("id"):
            state = self._sfx_bookmarks.toggle_bookmark(s["id"])
            self._brand_memory.record_observation("sfx_bookmark", {"sfx_bookmark": s["id"]})
            self._filter_sfx_list()
            self._refresh_sfx_pins_ui()
            self.status_label.setText(f"{'⭐ Starred' if state else 'Unstarred'} SFX '{s['id']}'.")

    def _pin_selected_sfx_slot(self, slot: str) -> None:
        cur = self.sfx_list.currentItem()
        if not cur:
            QMessageBox.information(self, "Select Sound First", "Select a sound effect in the list above first.")
            return
        s = cur.data(Qt.ItemDataRole.UserRole)
        if isinstance(s, dict) and s.get("id"):
            self._sfx_bookmarks.set_pinned_default(slot, s["id"], always_apply=True if slot == "caption_sfx" else None)
            self._refresh_sfx_pins_ui()
            self.status_label.setText(f"📌 Pinned '{s['id']}' as default {slot.replace('_', ' ')}.")

    def _on_pinned_sfx_auto_toggled(self, checked: bool) -> None:
        cfg = self._sfx_bookmarks.get_pinned_defaults()
        self._sfx_bookmarks.set_pinned_default("caption_sfx", str(cfg.get("caption_sfx") or "pop-small-in"), always_apply=checked)
        self._refresh_sfx_pins_ui()

    def _refresh_clone_packs_combo(self) -> None:
        if not hasattr(self, "clone_pack_combo"):
            return
        self.clone_pack_combo.clear()
        for pk in self._clone_packs.list_clone_packs():
            self.clone_pack_combo.addItem(f"{pk['name']} ({pk.get('beat_count', 1)} beats)", pk["path"])

    def _save_clone_pack_dialog(self) -> None:
        tpl_dir = self.tpl_draft_combo.currentData()
        if not tpl_dir:
            QMessageBox.information(self, "Select Style Draft", "Select a Style Draft with styled captions first.")
            return
        name, ok = QInputDialog.getText(self, "Save Multi-Clip Clone Pack", "Pack name:")
        if not ok or not name.strip():
            return
        try:
            p = self._clone_packs.save_clone_pack(name.strip(), Path(tpl_dir))
            self._refresh_clone_packs_combo()
            self.status_label.setText(f"✓ Saved Multi-Clip Clone Pack '{p.stem}'.")
        except Exception as exc:
            QMessageBox.warning(self, "Clone Pack Error", str(exc))

    def _apply_selected_clone_pack(self) -> None:
        d = self._require_draft()
        if not d:
            return
        p_path = self.clone_pack_combo.currentData()
        if not p_path:
            QMessageBox.information(self, "No Clone Pack", "Save a Multi-Clip Clone Pack first.")
            return
        cues = self._collect_table_cues()
        if not cues:
            QMessageBox.information(self, "No Captions", "Load an .SRT or transcribe captions first.")
            return
        pack = self._clone_packs.load_clone_pack(p_path)
        bg = self.clone_behind_subj_chk.isChecked() if hasattr(self, "clone_behind_subj_chk") else False
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            "Applying Multi-Clip Clone Pack...",
            lambda: ops.run_with_safe_capcut_reload(d, lambda: self._clone_packs.apply_clone_pack_to_draft(d, pack, cues, behind_subject=bg), auto_reload=auto),
            lambda n: (self._refresh_drafts(), self.status_label.setText(f"✓ Applied Multi-Clip Clone Pack onto {n} cues.")),
        )

    def _preview_clone_template_video(self) -> None:
        d = self._require_draft()
        if not d:
            return
        tpl_dir = self.tpl_draft_combo.currentData()
        c_idx = self.tpl_clip_combo.currentIndex()
        if not tpl_dir or c_idx < 0 or c_idx >= len(self._template_clips):
            QMessageBox.information(self, "Select Template Clip", "Select a Style Draft + Base Clip first.")
            return
        clip = self._template_clips[c_idx]
        cues = (self._collect_table_cues(quiet_if_empty=True) if self.srt_table.rowCount() > 0 else []) or []
        bg = self.clone_behind_subj_chk.isChecked() if hasattr(self, "clone_behind_subj_chk") else False
        opt = (self.cap_origin_x.value(), self.cap_origin_y.value()) if (self.cap_body_mode.currentText() == "custom_point") else None
        start_s = self.studio_monitor.start_seconds()
        dur_s = self.studio_monitor.duration_seconds()
        self._run_async(
            f"Rendering {dur_s:.0f}s Clone Template preview...",
            lambda: sprev.render_clone_preview(
                d, Path(tpl_dir), clip.track_index, clip.seg_index, cues, start_sec=start_s, duration_sec=dur_s, behind_subject=bg, origin_point=opt
            ),
            lambda res: (
                self.studio_monitor.load_video(res[0], res[1], f"Clone Preview ({dur_s:.0f}s)"),
                self.status_label.setText(f"▶ Playing {dur_s:.0f}s Clone Template preview."),
            ),
        )

    def _sync_cue_override_rows(self) -> None:
        if not hasattr(self, "cap_cue_table"):
            return
        cues = self._collect_table_cues(quiet_if_empty=True) or []
        self.cap_cue_table.setRowCount(len(cues))
        for r, c in enumerate(cues):
            self.cap_cue_table.setItem(r, 0, QTableWidgetItem(str(c.index)))
            txt_it = QTableWidgetItem(c.text)
            txt_it.setFlags(txt_it.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.cap_cue_table.setItem(r, 1, txt_it)
            cmb = QComboBox()
            cmb.addItem("(Inherit)")
            cmb.addItems(list(bt.SPATIAL_MODES))
            self.cap_cue_table.setCellWidget(r, 2, cmb)
            self.cap_cue_table.setItem(r, 3, QTableWidgetItem(""))
            self.cap_cue_table.setItem(r, 4, QTableWidgetItem(""))

    def _gather_cue_overrides(self) -> list[dict[str, Any]]:
        if not hasattr(self, "cap_cue_table") or self.cap_cue_table.rowCount() == 0:
            return []
        out: list[dict[str, Any]] = []
        for r in range(self.cap_cue_table.rowCount()):
            idx_it = self.cap_cue_table.item(r, 0)
            if not idx_it:
                continue
            try:
                c_idx = int(idx_it.text())
            except Exception:
                c_idx = r + 1
            cmb = self.cap_cue_table.cellWidget(r, 2)
            bmode = cmb.currentText() if isinstance(cmb, QComboBox) else "(Inherit)"
            orig_txt = (self.cap_cue_table.item(r, 3).text().strip() if self.cap_cue_table.item(r, 3) else "")
            col_txt = (self.cap_cue_table.item(r, 4).text().strip() if self.cap_cue_table.item(r, 4) else "")
            entry: dict[str, Any] = {"cue_index": c_idx}
            if bmode and bmode != "(Inherit)":
                entry["body_engagement"] = bmode
            if orig_txt and "," in orig_txt:
                try:
                    parts = [float(x.strip()) for x in orig_txt.split(",")[:2]]
                    entry["origin_point"] = (parts[0], parts[1])
                except Exception:
                    pass
            if col_txt and re.fullmatch(r"#?[0-9A-Fa-f]{6}", col_txt):
                entry["color_hex"] = "#" + col_txt.lstrip("#").upper()
            if len(entry) > 1:
                out.append(entry)
        return out

    def _refresh_brand_memory_ui(self) -> None:
        if not hasattr(self, "brand_memory_lbl"):
            return
        sig = self._brand_memory.get_brand_signature()
        self.brand_memory_lbl.setText(str(sig.get("summary_text") or "Brand Memory: ready to learn."))

    def _apply_learned_brand_style(self) -> None:
        d = self._require_draft()
        if not d:
            return
        sig = self._brand_memory.get_brand_signature()
        cues = self._collect_table_cues(quiet_if_empty=True) if self.srt_table.rowCount() > 0 else None
        sheet = {
            "name": "Learned_Brand_Style",
            "caption_style": sig.get("caption_style") or {},
            "body_engagement": sig.get("body_engagement") or {},
            "sfx_rules": sig.get("sfx_rules") or {},
            "transition_rules": {"cuts_per_min": 20.0},
            "capcut_native_effects": sig.get("recommended_fx") or [],
        }
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            "Applying your Learned Brand Memory Style...",
            lambda: ops.run_with_safe_capcut_reload(d, lambda: ops.apply_reference_stylesheet(d, sheet, cues=cues or None), auto_reload=auto),
            lambda res: (
                self._refresh_drafts(),
                self.status_label.setText(f"✓ Applied Learned Brand Style: {res.get('captions', 0)} captions, {res.get('sfx', 0)} SFX."),
            ),
        )

    def _preview_automator_fx(self) -> None:
        d = self._require_draft()
        if not d:
            return
        start_s = self.studio_monitor.start_seconds()
        dur_s = self.studio_monitor.duration_seconds()
        flt = self.auto_filter_combo.currentText()
        msk = self.auto_mask_combo.currentText()
        spd = self.auto_speed_spin.value()
        split_c = self.studio_monitor.split_cmp_chk.isChecked() if hasattr(self.studio_monitor, "split_cmp_chk") else False
        self._run_async(
            f"Rendering {dur_s:.0f}s Automator Filter/Mask/Speed preview...",
            lambda: sprev.render_automator_preview(d, start_sec=start_s, duration_sec=dur_s, filter_name=flt, mask_name=msk, speed=spd, split_compare=split_c),
            lambda res: (
                self.studio_monitor.load_video(res[0], res[1], f"Automator Proxy ({dur_s:.0f}s)"),
                self.status_label.setText(f"▶ Playing {dur_s:.0f}s Filter/Mask/Speed proxy preview."),
            ),
        )

    def _run_automator_prompt(self, prompt_override: str | None = None, at_sec: float | None = None) -> None:
        d = self._require_draft()
        if not d:
            return
        txt = (prompt_override if prompt_override is not None else self.auto_prompt_edit.text()).strip()
        if not txt:
            return
        t_s = float(at_sec if at_sec is not None else self.studio_monitor.start_seconds())
        steps = qbridge.parse_prompt_to_recipe(txt, time_sec=t_s, dur_sec=2.0, clip_index=0)
        if not steps:
            QMessageBox.information(self, "Unrecognized Command", "Try e.g. 'zoom 125% punch, warm filter, circle mask, speed 1.25x, behind subject'.")
            return
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Running prompt '{txt[:32]}'...",
            lambda: ops.run_with_safe_capcut_reload(d, lambda: auto_eng.execute_automation_recipe(d, steps), auto_reload=auto),
            lambda res: (
                self._refresh_drafts(),
                self.status_label.setText(f"✓ Executed prompt ({res.get('completed_steps', len(steps))} step(s)): '{txt}'"),
            ),
        )

    def _init_quick_bridge(self) -> None:
        self._quick_palette = qbridge.CapCutQuickPalette()
        self._quick_bridge = qbridge.CapCutQuickBridge(
            palette=self._quick_palette,
            hijack_plain_right_click=False,
            parent=self,
        )
        self._quick_bridge.promptSubmitted.connect(lambda p, t: self._run_automator_prompt(p, t))
        self._quick_bridge.actionTriggered.connect(lambda a, t: self._handle_quick_timeline_action(a, t, 0))
        if os.environ.get("QT_QPA_PLATFORM") != "offscreen" and hasattr(self, "quick_bridge_chk") and self.quick_bridge_chk.isChecked():
            self._quick_bridge.set_enabled(True)

    def _on_quick_bridge_toggled(self, checked: bool) -> None:
        if self._quick_bridge is not None and os.environ.get("QT_QPA_PLATFORM") != "offscreen":
            self._quick_bridge.set_enabled(checked)

    def _open_quick_palette_at(self, gpos: QPoint) -> None:
        if self._quick_palette is None:
            return
        t0 = self.studio_monitor.start_seconds() if hasattr(self, "studio_monitor") else 0.0
        self._quick_palette.popup_at(gpos, time_sec=t0, clip_index=0)

    def _handle_quick_timeline_action(self, action_id: str, t_sec: float, clip_idx: int) -> None:
        if hasattr(self, "studio_monitor"):
            self.studio_monitor.start_spin.setValue(max(0.0, round(t_sec, 2)))
        act_low = str(action_id or "").strip().lower()
        if act_low in ("zoom_here", "punch_zoom") or "drag-zoom / punch" in act_low:
            m = ZoomMoment(round(t_sec, 2), round(t_sec + 1.6, 2), 0.0, "quick", move_style="whip")
            self._zoom_moments.append(m)
            it = QListWidgetItem(f"{m.start:.2f}s → {m.end:.2f}s  [Quick Punch]")
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked)
            self.nf_list.addItem(it)
            self._apply_naifu()
        elif act_low == "zoom_to_caption" or "zoom to clip" in act_low:
            self._toggle_tool("naifu")
            self._add_selected_target_zoom()
        elif act_low in ("add_behind_caption", "behind_caption", "behind_subject_cap") or "behind speaker" in act_low:
            self.cap_body_mode.setCurrentText("behind_subject")
            self._apply_captions()
        elif act_low in ("add_hand_caption", "hand_caption", "hand_empty_cap") or "@ hand" in act_low:
            self.cap_body_mode.setCurrentText("hand_origin")
            self._apply_captions()
        elif act_low == "add_custom_point_caption" or "@ custom point" in act_low:
            self.cap_body_mode.setCurrentText("custom_point")
            self._apply_captions()
        elif act_low in ("apply_pinned_sfx", "pinned_sfx") or "pinned sfx" in act_low:
            d = self._require_draft()
            if d:
                sid = str(self._sfx_bookmarks.get_pinned_defaults().get("caption_sfx") or "pop-small-in")
                auto = self.auto_reload_chk.isChecked()
                self._run_async(
                    f"Adding pinned SFX '{sid}' @ {t_sec:.2f}s...",
                    lambda: ops.run_with_safe_capcut_reload(d, lambda: ops.add_sfx_cues_to_draft(d, [{"sound_id": sid, "moment_sec": t_sec, "volume": 0.85}], replace_existing=False), auto_reload=auto),
                    lambda _n: (self._refresh_drafts(), self.status_label.setText(f"✓ Placed pinned SFX '{sid}' @ {t_sec:.2f}s.")),
                )
        elif act_low in ("apply_selected_fx", "run_claude_fx", "run_selected_fx") or "claude fx" in act_low:
            self.fx_start.setValue(max(0.0, round(t_sec, 2)))
            self.fx_end.setValue(round(t_sec + 3.0, 2))
            self._add_fx_to_queue()
            self._apply_effects()
        elif act_low == "add_filter_here" or "filter / mask" in act_low:
            self._auto_add_filter()
        elif act_low in ("brand_style", "apply_brand_style"):
            self._apply_learned_brand_style()
        elif act_low == "preview_5s":
            self._preview_saved_draft_timeline()
        elif act_low == "focus_dock":
            self.show()
            self._bring_to_front()
        elif act_low == "run_prompt_here" or "quick ai command" in act_low:
            txt, ok = QInputDialog.getText(self, "Quick Automator Prompt", f"Command for timeline @ {t_sec:.2f}s (e.g. 'zoom 125%, warm filter'):")
            if ok and txt.strip():
                self._run_automator_prompt(txt.strip(), t_sec)


_DOCK_MUTEX_HANDLE: int | None = None


def _acquire_dock_mutex() -> bool:
    global _DOCK_MUTEX_HANDLE
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.argtypes = [ctypes.wintypes.LPVOID, ctypes.wintypes.BOOL, ctypes.wintypes.LPCWSTR]
    k32.CreateMutexW.restype = ctypes.wintypes.HANDLE
    k32.CloseHandle.argtypes = [ctypes.wintypes.HANDLE]
    k32.CloseHandle.restype = ctypes.wintypes.BOOL
    handle = k32.CreateMutexW(None, False, "Local\\CapCutStudioDockMutex")
    err = ctypes.get_last_error()
    if not handle:
        return True
    if err == 183:  # ERROR_ALREADY_EXISTS
        k32.CloseHandle(handle)
        return False
    _DOCK_MUTEX_HANDLE = handle
    return True


def _focus_existing_dock() -> None:
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.FindWindowW(None, "CapCut Studio Dock")
        if hwnd:
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE
            user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0043)  # HWND_TOPMOST | NOSIZE | NOMOVE | SHOWWINDOW
            user32.SetForegroundWindow(hwnd)
    except Exception:
        pass


def main() -> None:
    if os.environ.get("QT_QPA_PLATFORM") != "offscreen" and not _acquire_dock_mutex():
        _focus_existing_dock()
        return
    app = QApplication(sys.argv)
    dock = CapCutStudioDock()
    dock.show()
    dock._bring_to_front()
    sys.exit(app.exec())


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log_path = ops.ROOT / "work" / "studio_dock.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(traceback.format_exc() + "\n")
        raise
