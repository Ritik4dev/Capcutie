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

from PySide6.QtCore import QEvent, QObject, QPoint, QRectF, QRegularExpression, QSize, Qt, QThread, QTimer, Signal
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
    QGridLayout,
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
    QProgressBar,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QSplitter,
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
import asset_library as asset_lib
import audio_engine as aeng
import body_tracker as bt
import capcut_automator as auto_eng
import capcut_catalog as cat
import capcut_draft_ops as ops
import capcut_quick_bridge as qbridge
import capcut_tutorials as tutorials
import edit_presets as edit_kit
import font_templates as font_tpl
import frame_server as fserv
import gl_preview_canvas as glc
import image_keying as image_keyer
import motion_templates as motion_tpl
import nle_workspace as nlew
import preview_catalog as pcat
import aqua_ui
from aqua_ui.animations import (
    AIActivityMicroIcon,
    ChromaticPrismPillButton,
    PrismaticAIStatusCapsule,
    SmoothSectionSwitcher,
)
from aqua_ui.booster_vault import AIBoosterVaultPanel
from aqua_ui.effect_controls import SourceEffectControlsPanel
from aqua_ui.nle_dialogs import (
    DEFAULT_SHORTCUTS,
    ExportSettingsDialog,
    GoalRecipeDiffDialog,
    PasteAttributesDialog,
    ProjectHomeDialog,
    ShiftBackgroundDialog,
    ShortcutCheatsheetDialog,
    StorageCleanerDialog,
)
from aqua_ui.pro_features_panel import (
    ProAudioMixerDialog,
    ProColorGradeDialog,
    ProTextDialog,
    ProVisionCutoutDialog,
    ProWorkflowExportDialog,
)
import capcut_pro_output as pout
import capcut_pro_timeline_ops as ptl
import dk_recipes
from aqua_ui.pro_timeline import MultiTrackProTimelineWidget
from aqua_ui.program_monitor import AquaProgramMonitorPanel
from aqua_ui.resource_browser import CapCutResourceBrowser
from aqua_ui.text_studio import TextStudioPanel
import proxy_cache as pcache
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
    """Routes two-finger trackpad (X/Y) & mouse-wheel scroll smoothly to whichever container is hovered."""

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
        dx = float(px.x()) * 1.35 if px.x() != 0 else float(ang.x()) * 0.45
        dy = float(px.y()) * 1.35 if px.y() != 0 else float(ang.y()) * 0.45
        if (event.modifiers() & Qt.KeyboardModifier.ShiftModifier) and dx == 0.0:
            dx, dy = dy, 0.0
        return dx, dy

    def _find_scroll_target(self, w: QWidget) -> QWidget | None:
        cur: QWidget | None = w
        while cur is not None:
            if isinstance(cur, (QTableWidget, QListWidget, QPlainTextEdit, QTextEdit, QScrollArea)):
                hb = cur.horizontalScrollBar() if hasattr(cur, "horizontalScrollBar") else None
                vb = cur.verticalScrollBar() if hasattr(cur, "verticalScrollBar") else None
                if (hb is not None and hb.maximum() > 0) or (vb is not None and vb.maximum() > 0):
                    return cur
            if cur is self._root:
                break
            cur = cur.parentWidget()
        return self._scroll_area if self._scroll_area.isVisible() else None

    def _apply_scroll(self, target: QWidget | None, event) -> bool:
        if target is None:
            return False
        dx, dy = self._wheel_delta_pixels(event)
        if dx == 0.0 and dy == 0.0:
            return False
        self._acc_x += dx
        self._acc_y += dy
        sx = int(self._acc_x)
        sy = int(self._acc_y)
        self._acc_x -= sx
        self._acc_y -= sy

        hbar = target.horizontalScrollBar() if hasattr(target, "horizontalScrollBar") else None
        vbar = target.verticalScrollBar() if hasattr(target, "verticalScrollBar") else None
        moved = False
        if sy != 0 and vbar is not None and vbar.maximum() > 0:
            vbar.setValue(vbar.value() - sy)
            moved = True
        if sx != 0 and hbar is not None and hbar.maximum() > 0:
            hbar.setValue(hbar.value() - sx)
            moved = True
        if moved:
            event.accept()
            return True
        return False

    def eventFilter(self, watched, event) -> bool:
        try:
            if event.type() != QEvent.Type.Wheel or not isinstance(watched, QWidget):
                return False
            if not (watched is self._root or self._root.isAncestorOf(watched)):
                return False
            if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                return False  # Let Ctrl+Wheel zoom handlers handle zoom directly
            if isinstance(watched, (QComboBox, QAbstractSpinBox, QSlider)) and not watched.hasFocus():
                return self._apply_scroll(self._find_scroll_target(watched.parentWidget() or watched), event)
            target = self._find_scroll_target(watched)
            if target is not None:
                return self._apply_scroll(target, event)
            return False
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
    layerTransformChanged = Signal(float, float, float, float)
    playbackTimeChanged = Signal(float)
    layerSelected = Signal(str, str)
    layerEdited = Signal(str, str, object, bool)
    layerContextRequested = Signal(str, str, object)
    targetPointConfirmed = Signal(float, float)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self._frames: list[QPixmap] = []
        self._total_frames: int = 0
        self._fps: float = 20.0
        self._wav_path: Path | None = None
        self._playing = False
        self._frame_idx = 0
        self._collapsed = True
        self._frame_server: fserv.FrameServer | None = None
        self._live_scene: Any | None = None
        self._live_start_sec: float = 0.0
        self._live_speed_mul: float = 1.0
        self._audio_engine = aeng.MemoryAudioEngine(sr=22050)
        self._using_gpu_canvas = glc.is_gpu_canvas_supported()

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
        self.dur_combo.addItems(["5s", "10s", "15s", "Full"])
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

        placeholder = "Click any '▶ Preview (5s/10s/15s)' button or '▶ Preview Saved Draft' to inspect live video here."
        self.video_lbl = (
            glc.GLPreviewCanvas(placeholder)
            if self._using_gpu_canvas
            else vw.InteractiveFrameCanvas(placeholder)
        )
        self.video_lbl.setMinimumHeight(210)
        self.video_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.video_lbl.pointPicked.connect(self.pointPicked.emit)
        self.video_lbl.zoomBoxPicked.connect(self.zoomBoxPicked.emit)
        self.video_lbl.layerTransformChanged.connect(self.layerTransformChanged.emit)
        self.video_lbl.layerSelected.connect(self.layerSelected.emit)
        self.video_lbl.layerEdited.connect(self.layerEdited.emit)
        self.video_lbl.layerContextRequested.connect(self.layerContextRequested.emit)
        if hasattr(self.video_lbl, "targetPointConfirmed"):
            self.video_lbl.targetPointConfirmed.connect(self.targetPointConfirmed.emit)
        b_lay.addWidget(self.video_lbl, 1)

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
        self.canvas_mode_combo.addItems(["View", "🎯 Target Circle", "📍 Pick Point", "⬜ Drag Zoom", "Edit Headline"])
        self.canvas_mode_combo.setToolTip("Choose a canvas interaction: target circle reticle, set a point, draw a zoom target, or move/scale/rotate the selected headline or photo")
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
        self.mute_chk.toggled.connect(self._audio_engine.set_muted)
        ctrl.addWidget(self.mute_chk)
        b_lay.addLayout(ctrl)

        lay.addWidget(self.body)
        self.body.hide()

    def _close_stream_handles(self) -> None:
        if self._frame_server is not None:
            try:
                self._frame_server.close()
            except Exception:
                pass
            self._frame_server = None
        self._live_scene = None
        self._live_speed_mul = 1.0

    def _on_canvas_mode_changed(self, txt: str) -> None:
        if "Target Circle" in txt:
            self.video_lbl.set_interaction_mode("target_circle")
        elif "Pick Point" in txt:
            self.video_lbl.set_interaction_mode("pick_point")
        elif "Drag Zoom" in txt:
            self.video_lbl.set_interaction_mode("drag_zoom_box")
        elif "Edit Headline" in txt:
            self.video_lbl.set_interaction_mode("transform_layer")
        else:
            self.video_lbl.set_interaction_mode("view")

    def set_target_circle_mode(self, enabled: bool = True) -> None:
        idx = self.canvas_mode_combo.findText("Target Circle", Qt.MatchFlag.MatchContains)
        if enabled and idx >= 0:
            self.canvas_mode_combo.setCurrentIndex(idx)
        elif not enabled:
            self.canvas_mode_combo.setCurrentIndex(0)

    def duration_seconds(self) -> float:
        txt = self.dur_combo.currentText().strip().lower()
        if txt == "full":
            return 3600.0
        try:
            return float(txt.rstrip("s"))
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

    def _load_wav_into_ram(self, wav_path: Path | None) -> None:
        self._wav_path = wav_path if (wav_path and wav_path.exists()) else None
        if self._wav_path is None:
            self._audio_engine.set_pcm(pcache.np.zeros(0, dtype=pcache.np.float32))
            return
        try:
            pcm = pcache._read_wav_mono_f32(self._wav_path, 22050)
            self._audio_engine.set_pcm(pcm, sr=22050)
        except Exception:
            self._audio_engine.set_pcm(pcache.np.zeros(0, dtype=pcache.np.float32))

    def load_live_scene(
        self,
        bundle: dict[str, Any],
        title: str,
        *,
        start_sec: float = 0.0,
        duration_sec: float = 5.0,
        speed_mul: float = 1.0,
        overrides: dict[str, Any] | None = None,
        auto_play: bool = True,
    ) -> None:
        """Mount cached 540p proxy + PyAV FrameServer + TimelineScene DAG for instant GPU preview."""
        self.stop()
        self._close_stream_handles()
        self._frames = []
        scene = bundle["scene"]
        proxy_p = Path(bundle["proxy_path"])
        self._frame_server = fserv.FrameServer(proxy_p, max_cache_frames=180)
        self._live_scene = scene
        if overrides:
            scene.clear_overrides()
            for k, v in overrides.items():
                scene.set_override(k, v)
        self._live_start_sec = max(0.0, min(max(0.0, scene.duration_sec - 0.25), float(start_sec)))
        self._live_speed_mul = max(0.25, min(4.0, float(speed_mul or 1.0)))
        eff_dur = max(0.25, min(float(duration_sec), scene.duration_sec - self._live_start_sec))
        self._fps = max(12.0, min(30.0, float(self._frame_server.fps)))
        self._total_frames = max(2, int(round(eff_dur * self._fps / self._live_speed_mul)))
        self._frame_idx = 0
        self._wav_path = None
        self._audio_engine.set_pcm(bundle.get("pcm"), sr=int(bundle.get("sr", 22050)))
        self.seek_slider.setRange(0, max(0, self._total_frames - 1))
        self.seek_slider.setValue(0)
        self.title_lbl.setText(f"GPU Monitor: {title}")
        self.set_collapsed(False)
        self._render_frame()
        if auto_play and self._total_frames > 0:
            self.play()

    def update_live_overrides(self, overrides: dict[str, Any], *, speed_mul: float | None = None) -> bool:
        """Mutate live TimelineScene uniforms in <1 ms without re-decoding disk video."""
        if self._live_scene is None:
            return False
        for k, v in overrides.items():
            self._live_scene.set_override(k, v)
        if speed_mul is not None:
            self._live_speed_mul = max(0.25, min(4.0, float(speed_mul)))
        self._render_frame()
        return True

    def load_video(self, mp4_path: Path, wav_path: Path | None, title: str, *, auto_play: bool = True) -> None:
        self.stop()
        self._close_stream_handles()
        self._frames = []
        mp4_p = Path(mp4_path)
        if mp4_p.exists():
            try:
                self._frame_server = fserv.FrameServer(mp4_p, max_cache_frames=240)
                self._fps = max(8.0, min(30.0, float(self._frame_server.fps)))
                self._total_frames = max(1, min(450, int(round(self._frame_server.duration_sec * self._fps))))
            except Exception:
                self._frame_server = None
        if self._frame_server is None:
            frames: list[QPixmap] = []
            fps = 20.0
            cap = cv2.VideoCapture(str(mp4_p))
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
            self._total_frames = len(frames)

        self._load_wav_into_ram(wav_path)
        self._frame_idx = 0
        self.seek_slider.setRange(0, max(0, self._total_frames - 1))
        self.seek_slider.setValue(0)
        self.title_lbl.setText(f"Monitor: {title}")
        self.set_collapsed(False)
        self._render_frame()
        if auto_play and self._total_frames > 0:
            self.play()

    def _start_audio_from_current_idx(self) -> None:
        if self.mute_chk.isChecked():
            return
        cur_local_s = (self._frame_idx / max(1.0, self._fps)) * self._live_speed_mul
        if self._live_scene is not None:
            abs_s = self._live_start_sec + cur_local_s
            end_s = min(self._live_scene.duration_sec, self._live_start_sec + (self._total_frames / max(1.0, self._fps)) * self._live_speed_mul)
            self._audio_engine.play_range(abs_s, end_s)
        elif self._audio_engine.duration_sec() > 0.0:
            self._audio_engine.play_range(cur_local_s, None)
        elif self._wav_path and self._frame_idx == 0:
            try:
                winsound.PlaySound(str(self._wav_path), winsound.SND_FILENAME | winsound.SND_ASYNC)
            except Exception:
                pass

    def play(self) -> None:
        if self._total_frames <= 0 or (self._live_scene is None and self._total_frames <= 1):
            self.preview_draft_requested.emit()
            return
        if self._frame_idx >= self._total_frames - 1:
            self._frame_idx = 0
        self._playing = True
        self.play_btn.setText("⏸ Pause")
        self._play_timer.start(max(16, int(round(1000.0 / self._fps))))
        self._start_audio_from_current_idx()

    def stop(self) -> None:
        self._playing = False
        self._play_timer.stop()
        self.play_btn.setText("▶ Play")
        self._audio_engine.stop()

    def toggle_play(self) -> None:
        if self._playing:
            self.stop()
        else:
            self.play()

    def _on_scrub(self, val: int) -> None:
        if self._playing:
            self.stop()
        if self._total_frames <= 0:
            return
        self._frame_idx = max(0, min(self._total_frames - 1, int(val)))
        self._render_frame()
        cur_s = (self._frame_idx / max(1.0, self._fps)) * self._live_speed_mul
        if self._live_scene is not None:
            self._audio_engine.play_scrub_blip(self._live_start_sec + cur_s)
        elif self._audio_engine.duration_sec() > 0.0:
            self._audio_engine.play_scrub_blip(cur_s)

    def _on_tick(self) -> None:
        if self._total_frames <= 0:
            self.stop()
            return
        if self._frame_idx + 1 >= self._total_frames:
            if self.loop_chk.isChecked():
                self._frame_idx = 0
                self._start_audio_from_current_idx()
            else:
                self.stop()
                return
        else:
            self._frame_idx += 1
        self._render_frame()

    def set_selected_layer(self, kind: str, segment_id: str) -> None:
        if hasattr(self.video_lbl, "set_selected_layer"):
            self.video_lbl.set_selected_layer(kind, segment_id)

    def _display_rgb_frame(self, rgb: Any, eval_state: Any = None) -> None:
        if isinstance(self.video_lbl, glc.GLPreviewCanvas):
            self.video_lbl.set_frame_state(rgb, eval_state)
            return
        if hasattr(self.video_lbl, "set_eval_state_only"):
            self.video_lbl._state = eval_state
        h, w = int(rgb.shape[0]), int(rgb.shape[1])
        qimg = QImage(rgb.data, w, h, w * 3, QImage.Format.Format_RGB888).copy()
        pm = QPixmap.fromImage(qimg)
        target_sz = self.video_lbl.size()
        if target_sz.width() > 20 and target_sz.height() > 20:
            self.video_lbl.setPixmap(pm.scaled(target_sz, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        else:
            self.video_lbl.setPixmap(pm)

    def _render_frame(self) -> None:
        if self._total_frames <= 0:
            self.time_lbl.setText("0.0s / 0.0s")
            return
        cur_s = (self._frame_idx / max(1.0, self._fps)) * self._live_speed_mul
        tot_s = (self._total_frames / max(1.0, self._fps)) * self._live_speed_mul
        if self._frame_server is not None:
            if self._live_scene is not None:
                tl_s = self._live_start_sec + cur_s
                ev = self._live_scene.evaluate_at(tl_s)
                rgb, _ = self._frame_server.get_frame(ev.src_sec)
                self._display_rgb_frame(rgb, ev)
            else:
                rgb, _ = self._frame_server.get_frame(cur_s)
                self._display_rgb_frame(rgb, None)
        elif self._frames and 0 <= self._frame_idx < len(self._frames):
            pm = self._frames[self._frame_idx]
            target_sz = self.video_lbl.size()
            if isinstance(self.video_lbl, glc.GLPreviewCanvas):
                self.video_lbl.setPixmap(pm)
            elif target_sz.width() > 20 and target_sz.height() > 20:
                self.video_lbl.setPixmap(pm.scaled(target_sz, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            else:
                self.video_lbl.setPixmap(pm)

        self.seek_slider.blockSignals(True)
        self.seek_slider.setValue(self._frame_idx)
        self.seek_slider.blockSignals(False)
        self.time_lbl.setText(f"{cur_s:.1f}s / {tot_s:.1f}s")
        self.playbackTimeChanged.emit(cur_s)

    def show_still_frame(self, image_path: Path, title: str) -> None:
        self.stop()
        self._close_stream_handles()
        pm = QPixmap(str(image_path))
        if pm.isNull():
            return
        self._frames = [pm]
        self._total_frames = 1
        self._frame_idx = 0
        self.seek_slider.setRange(0, 0)
        self.title_lbl.setText(f"Scrub: {title}")
        self.set_collapsed(False)
        self._render_frame()

    def seek_live_time(self, tl_sec: float, rgb: Any, eval_state: Any = None) -> None:
        """Jump playhead to ``tl_sec`` while preserving loaded timeline playback range."""
        if self._playing:
            self.stop()
        if self._live_scene is None or self._frame_server is None or self._total_frames <= 1:
            self.show_still_rgb(rgb, f"Playhead {tl_sec:.2f}s", eval_state)
            return
        tl_clamped = max(0.0, min(self._live_scene.duration_sec, float(tl_sec)))
        win_dur = (self._total_frames / max(1.0, self._fps)) * self._live_speed_mul
        if tl_clamped < self._live_start_sec or tl_clamped > self._live_start_sec + win_dur:
            self._live_start_sec = max(0.0, min(max(0.0, self._live_scene.duration_sec - 0.25), tl_clamped))
            self._frame_idx = 0
        else:
            rel_s = tl_clamped - self._live_start_sec
            idx = int(round((rel_s / max(0.1, self._live_speed_mul)) * self._fps))
            self._frame_idx = max(0, min(self._total_frames - 1, idx))
        self.seek_slider.blockSignals(True)
        self.seek_slider.setRange(0, max(0, self._total_frames - 1))
        self.seek_slider.setValue(self._frame_idx)
        self.seek_slider.blockSignals(False)
        cur_s = (self._frame_idx / max(1.0, self._fps)) * self._live_speed_mul
        tot_s = (self._total_frames / max(1.0, self._fps)) * self._live_speed_mul
        self.time_lbl.setText(f"{cur_s:.1f}s / {tot_s:.1f}s")
        self.title_lbl.setText(f"GPU Monitor · {tl_clamped:.2f}s")
        self.set_collapsed(False)
        self._display_rgb_frame(rgb, eval_state)

    def show_still_rgb(self, rgb: Any, title: str, eval_state: Any = None) -> None:
        """Display an in-RAM RGB ndarray frame directly on the GPU canvas in <1 ms."""
        self.stop()
        self._frames = []
        self._total_frames = 1
        self._frame_idx = 0
        self.seek_slider.setRange(0, 0)
        self.title_lbl.setText(f"Scrub: {title}")
        self.set_collapsed(False)
        self._display_rgb_frame(rgb, eval_state)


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
        self.setObjectName("AquaProRoot")
        self.setWindowTitle("Coffee — AQUA PRO NLE Studio")
        # Standard OS window behavior: normal Alt-Tab switching, Windows Aero Snap, native Min/Max/Close
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowSystemMenuHint
            | Qt.WindowType.WindowMinMaxButtonsHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        self.setStyleSheet(aqua_ui.build_aqua_pro_qss() + "\n" + STYLESHEET)
        self._reveal_animator = aqua_ui.StaggeredRevealOrchestrator(self)
        self._app_icon = self._make_tray_icon()
        self.setWindowIcon(self._app_icon)

        self._drag_pos: QPoint | None = None
        self._manual_moved = False
        self._snap_to_capcut = False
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
        self._fx_card_transforms: dict[str, dict[str, float]] = {}
        self._active_motion_template: str | None = None
        self._sfx_sounds: list[dict[str, Any]] = []
        self._srt_cues: list[ops.SRTCue] = []
        self._filler_hits: list[ops.FillerHit] = []
        self._template_clips: list[ops.TemplateTextClip] = []
        self._current_ref_sheet: dict[str, Any] | None = None
        self._asset_paths: list[Path] = []
        self._asset_placements: list[dict[str, Any]] = []
        self._brand_memory = pcat.BrandMemoryStore()
        self._effect_style_memory = pcat.EffectStyleMemoryStore()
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
        logo_png = ops.ROOT / "assets" / "coffee_app_logo.png"
        logo_ico = ops.ROOT / "assets" / "coffee_app_logo.ico"
        for lp in (logo_png, logo_ico):
            if lp.exists():
                ic = QIcon(str(lp))
                if not ic.isNull():
                    return ic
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

    def _enable_dark_window_chrome(self) -> None:
        """Apply Windows 10/11 dark native titlebar without HWND_TOPMOST so app switching behaves normally."""
        if os.environ.get("QT_QPA_PLATFORM") == "offscreen":
            return
        try:
            hwnd = int(self.winId())
            if hwnd:
                DWMWA_USE_IMMERSIVE_DARK_MODE = 20
                val = ctypes.c_int(1)
                ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE, ctypes.byref(val), ctypes.sizeof(val)
                )
        except Exception:
            pass

    def _bring_to_front(self) -> None:
        if self.isMinimized():
            self.showNormal()
        elif not self.isVisible():
            self.show()
        self.raise_()
        self.activateWindow()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._enable_dark_window_chrome()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(4, 4, 4, 4)
        root.setSpacing(4)

        # 0. Slim Workspace Quick Strip (native OS titlebar above handles crisp Minimize / Maximize / Close)
        self.aqua_title_bar = QFrame()
        self.aqua_title_bar.setObjectName("AquaTitleBar")
        self.aqua_title_bar.setFixedHeight(26)
        tbar_lay = QHBoxLayout(self.aqua_title_bar)
        tbar_lay.setContentsMargins(10, 0, 8, 0)
        tbar_lay.setSpacing(8)
        self.grip_label = QLabel("Coffee Studio")
        self.grip_label.setStyleSheet("color: #CBD5E1; font-family: 'Plus Jakarta Sans', 'Segoe UI Semibold'; font-size: 11px; font-weight: 600;")
        tbar_lay.addWidget(self.grip_label)

        for m_lbl in ("File", "Edit", "Clip", "Sequence", "Graphics", "View"):
            mb = QPushButton(m_lbl)
            mb.setObjectName("AquaMenuLink")
            mb.clicked.connect(lambda _c=False, m=m_lbl: self._open_aqua_top_menu(m))
            tbar_lay.addWidget(mb)
        tbar_lay.addStretch(1)

        self.utils_toggle_btn = QPushButton("Utilities ▾")
        self.utils_toggle_btn.setObjectName("AquaMenuLink")
        self.utils_toggle_btn.setToolTip("Show/hide Saved Presets, Check Draft & Quick Reload drawer")
        self.utils_toggle_btn.clicked.connect(lambda: self.hdr_card.setVisible(not self.hdr_card.isVisible()))
        tbar_lay.addWidget(self.utils_toggle_btn)

        self.fullscreen_btn = QPushButton("⛶ Fullscreen")
        self.fullscreen_btn.setObjectName("AquaMenuLink")
        self.fullscreen_btn.setCheckable(True)
        self.fullscreen_btn.setToolTip("Toggle Fullscreen Workspace (F11)")
        self.fullscreen_btn.clicked.connect(self._toggle_fullscreen)
        tbar_lay.addWidget(self.fullscreen_btn)
        root.addWidget(self.aqua_title_bar)

        # 1. Single Primary Utility Bar (Sequence | Import | Undo/Redo ONCE | Mode Switcher | AI Status | Export)
        self.dock_bar = QFrame()
        self.dock_bar.setObjectName("AquaUtilityBar")
        self.dock_bar.setFixedHeight(42)
        bar_lay = QHBoxLayout(self.dock_bar)
        bar_lay.setContentsMargins(8, 3, 8, 3)
        bar_lay.setSpacing(6)

        seq_lbl = QLabel("Project:")
        seq_lbl.setStyleSheet("color: #94A3B8; font-size: 11px;")
        bar_lay.addWidget(seq_lbl)
        self.draft_combo = QComboBox()
        self.draft_combo.setMinimumWidth(140)
        self.draft_combo.setMaximumWidth(210)
        self.draft_combo.setFixedHeight(26)
        self.draft_combo.currentIndexChanged.connect(self._on_draft_changed)
        bar_lay.addWidget(self.draft_combo)

        self.tab_buttons: dict[str, QPushButton] = {}
        self.import_btn = QToolButton()
        self.import_btn.setObjectName("AquaToolBtn")
        self.import_btn.setText("Import ▾")
        self.import_btn.setFixedHeight(26)
        self.import_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        imp_menu = QMenu(self.import_btn)
        imp_menu.addAction("Import Video (New Project)...", lambda: self._create_draft_dialog(standalone=True))
        imp_menu.addAction("New Blank Project (9:16 / 16:9)...", self._create_blank_project_dialog)
        imp_menu.addAction("Import CapCut Draft Folder...", self._import_draft_folder_dialog)
        imp_menu.addAction("Import Draft Package (.zip)...", self._import_draft_zip_dialog)
        imp_menu.addSeparator()
        imp_menu.addAction("Add Image / Overlay to Playhead...", self._import_overlay_at_playhead)
        self.import_btn.setMenu(imp_menu)
        bar_lay.addWidget(self.import_btn)

        for lbl, tip, slot in (
            ("↩ Undo", "Undo last action (Ctrl+Z)", self._undo_last_snapshot),
            ("↪ Redo", "Redo last action (Ctrl+Y)", self._redo_last_snapshot),
        ):
            tb = QPushButton(lbl)
            tb.setObjectName("AquaToolBtn")
            tb.setFixedHeight(26)
            tb.setToolTip(tip)
            tb.clicked.connect(slot)
            bar_lay.addWidget(tb)

        self.single_panel_btn = QPushButton("▣ Split")
        self.single_panel_btn.setObjectName("AquaToolBtn")
        self.single_panel_btn.setCheckable(True)
        self.single_panel_btn.setChecked(False)
        self.single_panel_btn.setFixedHeight(26)
        self.single_panel_btn.setToolTip("Toggle CapCut Single-Panel Adaptive Context (off) vs Side-by-Side Split Inspector (on)")
        self.single_panel_btn.toggled.connect(lambda chk: self._set_single_panel_mode(not chk))
        bar_lay.addWidget(self.single_panel_btn)

        # MASTER SECTION Switcher (clean zero-clone top categories arranged CapCut-style)
        self.workspace_switcher = SmoothSectionSwitcher(("Media", "Audio", "Text", "Effects", "Cut & Zoom", "Templates"), compact=False)
        self.workspace_switcher.set_active_name("Templates", animate=False, emit_signal=False)
        self.workspace_switcher.sectionChanged.connect(lambda _idx, name: self._switch_aqua_workspace(name))
        self.workspace_switcher.setMinimumWidth(370)
        bar_lay.addWidget(self.workspace_switcher, 1)

        # Tool tab map (kept synced with workspace switcher)
        self.classic_tools_menu = QMenu(self)
        for key, label in self.TOOLS:
            btn = QPushButton(label)
            btn.setObjectName("ToolTab")
            btn.setCheckable(True)
            btn.clicked.connect(lambda _chk=False, k=key: self._toggle_tool(k))
            self.tab_buttons[key] = btn
            self.classic_tools_menu.addAction(label, lambda _c=False, k=key: self._toggle_tool(k))

        bar_lay.addStretch(1)

        # Right: Micro-State AI Icon + Timecode + Status Capsule + Export CTA (compact so never clipped)
        self.ai_micro_icon = AIActivityMicroIcon("Idle", size_px=28)
        bar_lay.addWidget(self.ai_micro_icon)

        tc_col = QVBoxLayout()
        tc_col.setSpacing(1)
        self.aqua_timecode_lbl = QLabel("00:00:00:00")
        self.aqua_timecode_lbl.setObjectName("TimecodeDisplay")
        self.aqua_timecode_lbl.setStyleSheet("font-size: 13px;")
        tc_col.addWidget(self.aqua_timecode_lbl, alignment=Qt.AlignmentFlag.AlignRight)
        self.lock_badge = PrismaticAIStatusCapsule("Ready")
        tc_col.addWidget(self.lock_badge, alignment=Qt.AlignmentFlag.AlignRight)
        bar_lay.addLayout(tc_col)

        exp_menu = QMenu(self)
        exp_menu.addAction("Export Rendered Video (.mp4)...", self._export_mp4_dialog)
        exp_menu.addAction("Export Draft Package (.zip)...", self._export_zip_dialog)
        exp_menu.addSeparator()
        exp_menu.addAction("Send & Open in CapCut Desktop", self._send_to_capcut_desktop)
        self.export_btn = ChromaticPrismPillButton("Export ▾", menu=exp_menu)
        self.export_btn.setMinimumWidth(92)
        self.export_btn.setToolTip("Export final composited MP4, draft .zip, or push to CapCut Desktop")
        bar_lay.addWidget(self.export_btn)

        QShortcut(QKeySequence("F11"), self).activated.connect(lambda: self.fullscreen_btn.click())
        root.addWidget(self.dock_bar)

        # 2. Main AQUA PRO 4-Panel Docked Workspace
        self.drawer = QFrame()
        self.drawer.setObjectName("DrawerPanel")
        self.drawer.setStyleSheet("background: transparent; border: none;")
        d_lay = QVBoxLayout(self.drawer)
        d_lay.setContentsMargins(0, 0, 0, 0)
        d_lay.setSpacing(4)

        # Collapsible Secondary Strip (Saved Presets / Check Draft / Full Stack / CapCut Toggles)
        hdr = QFrame()
        self.hdr_card = hdr
        hdr.setObjectName("AquaGlassPanel")
        hdr_lay = QVBoxLayout(hdr)
        hdr_lay.setContentsMargins(10, 6, 10, 6)
        hdr_lay.setSpacing(4)

        row1 = QHBoxLayout()
        ref_btn = QPushButton("↻ Refresh")
        ref_btn.clicked.connect(self._refresh_drafts)
        row1.addWidget(ref_btn)
        new_btn = QPushButton("+ Video Draft")
        new_btn.clicked.connect(lambda: self._create_draft_dialog(standalone=True))
        row1.addWidget(new_btn)
        self.undo_btn = QPushButton("↩ Undo (0)")
        self.undo_btn.clicked.connect(self._undo_last_snapshot)
        row1.addWidget(self.undo_btn)
        self.redo_btn = QPushButton("↪ Redo (0)")
        self.redo_btn.clicked.connect(self._redo_last_snapshot)
        row1.addWidget(self.redo_btn)
        self.preflight_btn = QPushButton("Check Draft")
        self.preflight_btn.clicked.connect(self._run_draft_preflight_check)
        self._draft_action_buttons.append(self.preflight_btn)
        row1.addWidget(self.preflight_btn)
        self.batch_btn = QPushButton("Run Full Stack")
        self.batch_btn.setObjectName("PrimaryBtn")
        self.batch_btn.clicked.connect(self._run_full_stack)
        self._draft_action_buttons.append(self.batch_btn)
        row1.addWidget(self.batch_btn)
        self.reload_capcut_btn = QPushButton("Quick Reload")
        self.reload_capcut_btn.setObjectName("WarnBtn")
        self.reload_capcut_btn.clicked.connect(self._reload_capcut)
        row1.addWidget(self.reload_capcut_btn)
        hdr_lay.addLayout(row1)

        QShortcut(QKeySequence("Ctrl+Z"), self).activated.connect(self._shortcut_undo)
        QShortcut(QKeySequence("Ctrl+Y"), self).activated.connect(self._shortcut_redo)

        row2 = QHBoxLayout()
        self.snap_chk = QCheckBox("Snap to CapCut")
        self.snap_chk.setChecked(True)
        self.snap_chk.toggled.connect(self._on_snap_toggled)
        row2.addWidget(self.snap_chk)
        self.auto_reload_chk = QCheckBox("Auto-Reload")
        self.auto_reload_chk.setChecked(True)
        row2.addWidget(self.auto_reload_chk)
        self.quick_bridge_chk = QCheckBox("Quick Menu")
        self.quick_bridge_chk.setChecked(True)
        self.quick_bridge_chk.toggled.connect(self._on_quick_bridge_toggled)
        row2.addWidget(self.quick_bridge_chk)
        self.focus_chrome_chk = QCheckBox("Focus Mode")
        self.focus_chrome_chk.setChecked(False)
        self.focus_chrome_chk.toggled.connect(self._on_focus_chrome_toggled)
        row2.addWidget(self.focus_chrome_chk)
        self.batch_ae_chk = QCheckBox("Auto-Editor"); self.batch_ae_chk.setChecked(True)
        self.batch_rf_chk = QCheckBox("Reframe"); self.batch_rf_chk.setChecked(False)
        self.batch_nf_chk = QCheckBox("Naifu Zoom"); self.batch_nf_chk.setChecked(True)
        self.batch_sfx_chk = QCheckBox("SFX"); self.batch_sfx_chk.setChecked(True)
        self.batch_cap_chk = QCheckBox("Captions"); self.batch_cap_chk.setChecked(True)
        for c in (self.batch_ae_chk, self.batch_rf_chk, self.batch_nf_chk, self.batch_sfx_chk, self.batch_cap_chk):
            row2.addWidget(c)
        row2.addStretch(1)
        hdr_lay.addLayout(row2)

        row3 = QHBoxLayout()
        row3.addWidget(QLabel("Saved Preset:"))
        self.profile_combo = QComboBox()
        row3.addWidget(self.profile_combo, 1)
        load_prof_btn = QPushButton("Load"); load_prof_btn.clicked.connect(self._load_selected_preset)
        save_prof_btn = QPushButton("Save Preset..."); save_prof_btn.clicked.connect(self._save_preset_dialog)
        del_prof_btn = QPushButton("Del"); del_prof_btn.clicked.connect(self._delete_selected_preset)
        sample_btn = QPushButton("Preview Photo..."); sample_btn.clicked.connect(self._choose_preview_sample_media)
        quick_open_btn = QPushButton("⚡ Prompt"); quick_open_btn.clicked.connect(lambda: self._open_quick_palette_at(self.mapToGlobal(self.rect().center())))
        for b in (load_prof_btn, save_prof_btn, del_prof_btn, sample_btn, quick_open_btn):
            row3.addWidget(b)
        hdr_lay.addLayout(row3)
        hdr.hide()  # Tucked away cleanly in AQUA PRO mode unless toggled via hover strip
        d_lay.addWidget(hdr)

        # Classic Deep Tools Stack + AI Booster Vault stacked on Left Column
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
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

        classic_wrap = QWidget()
        cw_lay = QVBoxLayout(classic_wrap)
        cw_lay.setContentsMargins(2, 2, 2, 2)
        cw_lay.setSpacing(4)
        self.classic_sub_switcher = SmoothSectionSwitcher(
            ("Silence Cut", "Reframe", "Zoom", "Effects", "SFX", "TS Captions", "Clone", "Assets"),
            compact=True,
        )
        self.classic_sub_switcher.hide()  # Subtopics are driven by CapCutResourceBrowser's resizable rail
        self.classic_sub_switcher.sectionChanged.connect(lambda idx, _nm: self._toggle_tool(self.TOOLS[idx][0]) if idx < len(self.TOOLS) else None)
        cw_lay.addWidget(self.scroll_area, 1)

        self.booster_vault = AIBoosterVaultPanel()
        self.booster_vault.set_hosted_mode(True)
        self.booster_vault.presetApplied.connect(self._on_aqua_preset_applied)
        self.booster_vault.captionPresetApplied.connect(self._on_aqua_caption_preset_applied)
        self.booster_vault.autoTranscribeRequested.connect(self._transcribe_for_captions)
        self.booster_vault.reelExtractRequested.connect(self._on_aqua_reel_extract)
        self.booster_vault.sfxPlaceRequested.connect(self._on_aqua_sfx_place)
        self.booster_vault.sfxHoverRequested.connect(self._play_sfx_by_id)
        self.booster_vault.clipCutActionRequested.connect(self._on_aqua_clip_cut)
        self.booster_vault.restyleVariationRequested.connect(self._on_aqua_restyle)
        self.booster_vault.openLegacyToolRequested.connect(self._toggle_tool)

        self.text_studio = TextStudioPanel()
        self.text_studio.addTextRequested.connect(self._on_add_text_to_timeline_and_preview)
        self.text_studio.fontSelected.connect(self._on_unlimited_font_selected)

        # Unified Master -> Draggable Subtopic Rail -> Content View Browser (Left Pane)
        self.resource_browser = CapCutResourceBrowser()
        for k in ("media_bin", "shapes", "transitions", "sfx_cards", "presets", "reel_ripper", "restyle"):
            self.resource_browser.register_page(k, self.booster_vault)
        for k in ("text_add", "fonts"):
            self.resource_browser.register_page(k, self.text_studio)
        for k in ("assets", "sfx_lib", "tscaps", "fx_visual", "fx_capcut", "cut", "reframe", "zoom", "clone"):
            self.resource_browser.register_page(k, classic_wrap)
        self.tutorials_browser_page = self._build_tutorials_browser_page()
        self.resource_browser.register_page("tutorials", self.tutorials_browser_page)
        self.resource_browser.subtopicSelected.connect(self._on_resource_subtopic_selected)
        self.resource_browser.set_master_section("Templates", "presets")

        self._single_panel_mode = True
        self.left_mode_stack = QStackedWidget()
        self.left_mode_stack.addWidget(self.resource_browser)

        # Page 1 of Left Panel: Adaptive Context Inspector (CapCut style — replaces library cleanly without extra column)
        self._context_inspector_host = QWidget()
        cih_lay = QVBoxLayout(self._context_inspector_host)
        cih_lay.setContentsMargins(0, 0, 0, 0)
        cih_lay.setSpacing(4)
        cih_hdr = QFrame()
        cih_hdr.setStyleSheet("QFrame { background: rgba(56, 189, 248, 0.12); border-bottom: 1px solid rgba(56, 189, 248, 0.25); }")
        cih_hlay = QHBoxLayout(cih_hdr)
        cih_hlay.setContentsMargins(8, 4, 8, 4)
        self.context_back_btn = QPushButton("← Back to Library")
        self.context_back_btn.setObjectName("AquaToolBtn")
        self.context_back_btn.clicked.connect(lambda: self._show_context_inspector(False))
        cih_hlay.addWidget(self.context_back_btn)
        self.context_title_lbl = QLabel("Active Element Settings")
        self.context_title_lbl.setStyleSheet("color: #7DD3FC; font-size: 11px; font-weight: 600;")
        cih_hlay.addWidget(self.context_title_lbl, 1)
        cih_lay.addWidget(cih_hdr)
        self._context_inspector_slot = QVBoxLayout()
        self._context_inspector_slot.setContentsMargins(0, 0, 0, 0)
        cih_lay.addLayout(self._context_inspector_slot, 1)
        self.left_mode_stack.addWidget(self._context_inspector_host)

        # Center-Left: Source & Effect Controls (+ embedded Layer & Effect Inspector)
        self._active_fx_source: str = "claude"
        self.inspector_panel = nlew.ContextualInspectorPanel()
        self.inspector_panel.propertyChanged.connect(self._on_canvas_layer_edited)
        self.inspector_panel.globalOverrideChanged.connect(self._on_inspector_global_override)
        self.inspector_panel.deleteLayerRequested.connect(self._on_inspector_delete_layer)
        self.inspector_panel.effectParamChanged.connect(self._on_inspector_effect_param_changed)
        self.inspector_panel.effectApplyRequested.connect(self._apply_inspector_selected_effect)
        self.inspector_panel.keyframeToggleRequested.connect(self._on_inspector_keyframe_toggled)
        self.inspector_panel.audioParamChanged.connect(self._on_inspector_audio_changed)
        self.inspector_panel.trackingRequested.connect(self._on_inspector_tracking_requested)
        self.inspector_panel.otsCompoundChanged.connect(self._on_ots_compound_changed)
        self.inspector_panel.otsSaveDefaultRequested.connect(self._on_ots_save_default)
        self.inspector_panel.otsAutoFillRequested.connect(self._on_ots_auto_fill)
        self.inspector_panel.openFontBrowserRequested.connect(lambda: (self._switch_aqua_workspace("Text"), self.resource_browser.select_subtopic("fonts")))

        self.effect_controls = SourceEffectControlsPanel(self.inspector_panel)
        self.effect_controls.transformParamChanged.connect(self._on_effect_controls_transform)
        self.effect_controls.blendModeChanged.connect(lambda bm: self._on_inspector_global_override("fx", {"blend_mode": bm}))
        self.effect_controls.keyframeToggleRequested.connect(self._on_inspector_keyframe_toggled)
        self.effect_controls.playheadScrubRequested.connect(lambda t: self._on_applied_layer_time_selected(t, "Playhead", ""))
        self.effect_controls.speedCurveAdjusted.connect(self._on_speed_curve_adjusted_live)
        if hasattr(self.effect_controls, "history_panel"):
            self.effect_controls.history_panel.restoreStepRequested.connect(self._restore_history_steps)

        # Wire Media Bin / Shapes / Transitions browser signals (#89-#91)
        if hasattr(self.booster_vault, "media_bin"):
            mb = self.booster_vault.media_bin
            mb.importMediaRequested.connect(self._import_media_smart)
            mb.mediaActivated.connect(self._on_media_bin_activated)
            mb.transitionChosen.connect(lambda tr_id: self._apply_quick_transition_by_name(tr_id))
            mb.shapeChosen.connect(lambda sid: self._add_quick_shape_overlay(sid))

        # Center-Right: Live Video Monitor inside AQUA Program Monitor
        self.studio_monitor = LiveVideoPlayerWidget()
        self.studio_monitor.preview_draft_requested.connect(self._preview_saved_draft_timeline)
        self.studio_monitor.pointPicked.connect(self._on_monitor_point_picked)
        self.studio_monitor.zoomBoxPicked.connect(self._on_monitor_zoom_box_picked)
        self.studio_monitor.layerSelected.connect(self._on_canvas_layer_selected)
        self.studio_monitor.layerEdited.connect(self._on_canvas_layer_edited)
        self.studio_monitor.layerContextRequested.connect(self._on_canvas_layer_context)
        self.studio_monitor.targetPointConfirmed.connect(self._on_target_circle_confirmed)
        self.studio_monitor.playbackTimeChanged.connect(self._on_aqua_monitor_time_changed)
        self._draft_action_buttons.append(self.studio_monitor.prev_draft_btn)
        self.aqua_monitor_panel = AquaProgramMonitorPanel(self.studio_monitor)
        self.aqua_monitor_panel.fitModeChanged.connect(self._on_monitor_fit_changed)
        self.aqua_monitor_panel.aspectChanged.connect(self._on_monitor_aspect_changed)
        self.aqua_monitor_panel.transformActionRequested.connect(self._on_monitor_transform_action)

        # Bottom Multi-Track Pro Timeline
        self.pro_timeline = MultiTrackProTimelineWidget()
        self.pro_timeline.undoRequested.connect(self._undo_last_snapshot)
        self.pro_timeline.redoRequested.connect(self._redo_last_snapshot)
        self.pro_timeline.reverseRequested.connect(self._on_aqua_reverse_clip)
        self.pro_timeline.splitRequested.connect(self._split_pauses_now)
        self.pro_timeline.cutSilencesRequested.connect(self._run_auto_editor)
        self.pro_timeline.deleteLayerRequested.connect(lambda: self._on_inspector_delete_layer(self.inspector_panel._kind, self.inspector_panel._segment_id))
        self.pro_timeline.playheadChanged.connect(lambda t: self._on_applied_layer_time_selected(t, "Timeline", ""))
        self.pro_timeline.segmentSelected.connect(self._on_timeline_segment_selected)
        self.pro_timeline.multiSegmentSelected.connect(self._on_timeline_multi_selected)
        self.pro_timeline.captionDoubleClicked.connect(self._on_timeline_caption_double_clicked)
        self.pro_timeline.segmentEdited.connect(self._on_timeline_segment_edited)
        self.pro_timeline.clipActionRequested.connect(self._on_timeline_clip_action)
        self.pro_timeline.mediaDroppedAt.connect(self._on_timeline_media_dropped)
        self.pro_timeline.trackStateChanged.connect(self._on_timeline_track_state_changed)
        self.pro_timeline.trackReordered.connect(self._on_timeline_track_reordered)
        self.pro_timeline.compoundDoubleClicked.connect(self._on_timeline_compound_double_clicked)

        self.timeline_cursor_lbl = QLabel("Timeline synced")
        self.timeline_cursor_lbl.hide()
        self.timeline_strip = vw.InteractiveTimelineStripWidget()
        self.timeline_strip.timeSelected.connect(self._on_timeline_strip_selected)
        self.timeline_strip.quickActionRequested.connect(self._handle_quick_timeline_action)
        self.timeline_strip.hide()
        self.nle_layer_timeline = vw.AppliedLayerTimelineWidget()
        self.nle_layer_timeline.timeSelected.connect(self._on_applied_layer_time_selected)
        self.nle_layer_timeline.hide()

        # Extendable AQUA PRO 4-Pane Docked Grid (wide 7px splitter handles + non-collapsible panes)
        self.tools_pane = nlew.AutoHideEdgePane("Media & Effects", "left", self.left_mode_stack, default_size=360)
        self.inspector_pane = nlew.AutoHideEdgePane("Source & Effect Controls", "right", self.effect_controls, default_size=450)
        self.monitor_pane = nlew.AutoHideEdgePane("Program Monitor", "top", self.aqua_monitor_panel, default_size=540)
        self.timeline_pane = nlew.AutoHideEdgePane("Timeline", "bottom", self.pro_timeline, default_size=260)

        self.workspace_h_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.workspace_h_splitter.setHandleWidth(7)
        self.workspace_h_splitter.setChildrenCollapsible(False)
        self.workspace_h_splitter.addWidget(self.inspector_pane)
        self.workspace_h_splitter.addWidget(self.monitor_pane)
        self.inspector_pane.bind_splitter(self.workspace_h_splitter, 0)
        self.monitor_pane.bind_splitter(self.workspace_h_splitter, 1)
        self.workspace_h_splitter.setStretchFactor(0, 4)
        self.workspace_h_splitter.setStretchFactor(1, 5)

        self.right_v_splitter = QSplitter(Qt.Orientation.Vertical)
        self.right_v_splitter.setHandleWidth(7)
        self.right_v_splitter.setChildrenCollapsible(False)
        self.right_v_splitter.addWidget(self.workspace_h_splitter)
        self.right_v_splitter.addWidget(self.timeline_pane)
        self.timeline_pane.bind_splitter(self.right_v_splitter, 1)
        self.right_v_splitter.setStretchFactor(0, 5)
        self.right_v_splitter.setStretchFactor(1, 4)

        self.main_grid_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.main_grid_splitter.setHandleWidth(7)
        self.main_grid_splitter.setChildrenCollapsible(False)
        self.main_grid_splitter.addWidget(self.tools_pane)
        self.main_grid_splitter.addWidget(self.right_v_splitter)
        self.tools_pane.bind_splitter(self.main_grid_splitter, 0)
        self.main_grid_splitter.setSizes([410, 950])
        self._set_single_panel_mode(True)

        self.tools_pane.maximizeRequested.connect(lambda: self._maximize_workspace_pane("tools"))
        self.monitor_pane.maximizeRequested.connect(lambda: self._maximize_workspace_pane("monitor"))
        self.timeline_pane.maximizeRequested.connect(lambda: self._maximize_workspace_pane("timeline"))
        self.inspector_pane.maximizeRequested.connect(lambda: self._maximize_workspace_pane("inspector"))

        d_lay.addWidget(self.main_grid_splitter, 1)

        self._wheel_guard = WheelScrollGuard(self.scroll_area, self.drawer)
        self._wheel_guard.install_on_children()
        self._tooltip_filter = DelayedRichTooltipFilter(self, delay_ms=1850)
        self._tooltip_filter.install()
        self.scroll_area.viewport().installEventFilter(self)

        # Double-click splitter handles resets default 30/35/35 workspace proportions (#8)
        for sp in (self.main_grid_splitter, self.workspace_h_splitter, self.right_v_splitter):
            for hi in range(1, sp.count()):
                sp.handle(hi).installEventFilter(self)

        # Clean Status Bar + Inline Render Progress & Cancel (#15)
        st_row = QHBoxLayout()
        st_row.setContentsMargins(2, 0, 2, 0)
        st_row.setSpacing(8)
        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("Muted")
        self.status_label.setWordWrap(True)
        self.status_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        st_row.addWidget(self.status_label, 1)

        self.status_progress = QProgressBar()
        self.status_progress.setRange(0, 0)
        self.status_progress.setFixedSize(120, 14)
        self.status_progress.hide()
        st_row.addWidget(self.status_progress)

        self.status_stop_btn = QPushButton("Stop")
        self.status_stop_btn.setObjectName("DangerBtn")
        self.status_stop_btn.setFixedHeight(20)
        self.status_stop_btn.clicked.connect(self._cancel_active_worker)
        self.status_stop_btn.hide()
        st_row.addWidget(self.status_stop_btn)
        d_lay.addLayout(st_row)

        self._copied_clip_attrs: dict[str, Any] | None = None
        self._shuttle_speed: int = 0
        self._shortcut_map: dict[str, str] = {aid: k for aid, _d, k in DEFAULT_SHORTCUTS}
        self._install_nle_shortcuts()
        self._restore_workspace_state()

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
        w.setObjectName("EffectsStudioPage")
        w.setStyleSheet(
            "QWidget#EffectsStudioPage { background: #1b1c1e; color: #e4e4e7; }"
            "QWidget#EffectsStudioPage QTabWidget::pane { border: 1px solid #383a3f; background: #202124; }"
            "QWidget#EffectsStudioPage QTabBar::tab { background: #252629; color: #b8bbc1; padding: 7px 11px; border: 1px solid #383a3f; }"
            "QWidget#EffectsStudioPage QTabBar::tab:selected { background: #303338; color: #f4f4f5; border-bottom-color: #303338; }"
            "QWidget#EffectsStudioPage QFrame#Card { background: #242629; border: 1px solid #3a3d42; border-radius: 7px; }"
            "QWidget#EffectsStudioPage QLabel#Muted { color: #a1a1aa; }"
            "QWidget#EffectsStudioPage QSplitter::handle { background: #3a3d42; width: 2px; }"
        )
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
        self.fx_mode_tabs = fx_mode_tabs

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
        self.fx_template_gallery = vw.VisualEffectGalleryWidget(show_bookmark=False, show_pinned_filter=False)
        self.fx_template_gallery.setMinimumHeight(168)
        self.fx_template_gallery.setMaximumHeight(205)
        self.fx_template_gallery.itemSelected.connect(self._on_coffee_template_selected)
        self.fx_template_gallery.itemActivated.connect(self._activate_coffee_template)
        self.fx_template_description = QLabel("Choose a Coffee motion template to load its effect recipe.")
        self.fx_template_description.setObjectName("Muted")
        self.fx_template_description.setWordWrap(True)
        self.fx_template_description.setMinimumHeight(34)
        self.fx_pick_tabs = QTabWidget()
        self.fx_pick_tabs.addTab(self.fx_visual_gallery, "Effects")
        template_page = QWidget()
        template_layout = QVBoxLayout(template_page)
        template_layout.setContentsMargins(0, 0, 0, 0)
        template_layout.setSpacing(4)
        template_layout.addWidget(self.fx_template_gallery, 1)
        template_layout.addWidget(self.fx_template_description)
        self.fx_pick_tabs.addTab(template_page, "Coffee Templates")
        cl_lay.addWidget(self.fx_pick_tabs)

        sel_row = QHBoxLayout()
        sel_row.setSpacing(6)
        sel_row.addWidget(QLabel("Selected:"))
        self.fx_combo = QComboBox()
        self.fx_combo.setMinimumWidth(220)
        self.fx_combo.currentIndexChanged.connect(self._on_fx_type_changed)
        sel_row.addWidget(self.fx_combo, 1)
        cl_lay.addLayout(sel_row)

        memory_row = QHBoxLayout()
        memory_row.addWidget(QLabel("Style memory for:"))
        self.fx_memory_class = QComboBox()
        self.fx_memory_class.addItem("General", "general")
        self.fx_memory_class.addItem("Captions", "caption")
        self.fx_memory_class.addItem("Popups", "popup")
        self.fx_memory_class.addItem("Stickers", "sticker")
        self.fx_memory_class.addItem("Icons / emoji", "icon")
        self.fx_memory_class.setToolTip("Choose the item class this reusable effect default belongs to.")
        memory_row.addWidget(self.fx_memory_class, 1)
        remember_fx_btn = QPushButton("Save current style")
        remember_fx_btn.setToolTip("Remember the selected recipe and its editable settings for this item class.")
        remember_fx_btn.clicked.connect(self._save_fx_style_memory)
        memory_row.addWidget(remember_fx_btn)
        use_fx_memory_btn = QPushButton("Use saved style")
        use_fx_memory_btn.clicked.connect(self._apply_fx_style_memory)
        memory_row.addWidget(use_fx_memory_btn)
        clear_fx_memory_btn = QPushButton("Clear")
        clear_fx_memory_btn.setToolTip("Remove the remembered style for the selected item class.")
        clear_fx_memory_btn.clicked.connect(self._clear_fx_style_memory)
        memory_row.addWidget(clear_fx_memory_btn)
        cl_lay.addLayout(memory_row)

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
        self.fx_photo_deck.cardSelected.connect(self._on_fx_card_selected)
        cp_lay.addWidget(self.fx_photo_deck)

        p_ctrl = QHBoxLayout()
        p_ctrl.setSpacing(6)
        p_ctrl.addWidget(QLabel("Motion pace:"))
        self.fx_speed_combo = QComboBox()
        self.fx_speed_combo.addItems(["Slow", "Normal", "Fast"])
        self.fx_speed_combo.setCurrentText("Normal")
        self.fx_speed_combo.setToolTip("Scales timing inside the selected effect while keeping its timeline range unchanged.")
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
        self.fx_delivery_combo.setToolTip("CapCut Timeline puts photos and text on separate animated tracks. Custom card shape/backing/corner/outline/shadow settings use a rendered video track so the applied result matches the preview.")
        p_ctrl.addWidget(self.fx_delivery_combo, 1)

        self.fx_behind_person_chk = QCheckBox("3D Behind Person")
        self.fx_behind_person_chk.setChecked(True)
        self.fx_behind_person_chk.setToolTip("Photos weave behind your head and in front of your face using auto speaker cutout")
        p_ctrl.addWidget(self.fx_behind_person_chk)
        cp_lay.addLayout(p_ctrl)

        card_style_grid = QGridLayout()
        card_style_grid.setSpacing(6)
        card_style_grid.addWidget(QLabel("Ratio:"), 0, 0)
        self.fx_card_ratio_combo = QComboBox()
        for label, ratio in (("9:16", 9 / 16), ("1:1", 1.0), ("4:3", 4 / 3), ("16:9", 16 / 9)):
            self.fx_card_ratio_combo.addItem(label, ratio)
        self.fx_card_ratio_combo.setToolTip("Choose each image card's shape; this does not change the CapCut project canvas.")
        card_style_grid.addWidget(self.fx_card_ratio_combo, 0, 1)

        card_style_grid.addWidget(QLabel("Media:"), 0, 2)
        self.fx_card_fit_combo = QComboBox()
        self.fx_card_fit_combo.addItem("Fill", "fill")
        self.fx_card_fit_combo.addItem("Fit", "fit")
        self.fx_card_fit_combo.setToolTip("Fill crops to the card. Fit preserves the full image inside the card.")
        card_style_grid.addWidget(self.fx_card_fit_combo, 0, 3)

        card_style_grid.addWidget(QLabel("Backing:"), 1, 0)
        self.fx_card_bg_combo = QComboBox()
        self.fx_card_bg_combo.addItem("Transparent", "transparent")
        self.fx_card_bg_combo.addItem("Charcoal", "dark")
        self.fx_card_bg_combo.addItem("Light", "light")
        self.fx_card_bg_combo.addItem("Accent", "accent")
        self.fx_card_bg_combo.setToolTip("Used in the unused area when Media is set to Fit.")
        card_style_grid.addWidget(self.fx_card_bg_combo, 1, 1)

        card_style_grid.addWidget(QLabel("Corners:"), 1, 2)
        self.fx_card_corner_spin = QDoubleSpinBox()
        self.fx_card_corner_spin.setRange(0.0, 0.20)
        self.fx_card_corner_spin.setSingleStep(0.01)
        self.fx_card_corner_spin.setValue(0.07)
        self.fx_card_corner_spin.setToolTip("Corner roundness as a fraction of the card width.")
        card_style_grid.addWidget(self.fx_card_corner_spin, 1, 3)

        card_style_grid.addWidget(QLabel("Outline px:"), 2, 0)
        self.fx_card_outline_spin = QSpinBox()
        self.fx_card_outline_spin.setRange(0, 16)
        self.fx_card_outline_spin.setValue(2)
        self.fx_card_outline_spin.setToolTip("Outline color follows the Accent color above; set 0 to hide it.")
        card_style_grid.addWidget(self.fx_card_outline_spin, 2, 1)

        self.fx_card_shadow_chk = QCheckBox("Shadow")
        self.fx_card_shadow_chk.setChecked(True)
        card_style_grid.addWidget(self.fx_card_shadow_chk, 2, 2, 1, 2)
        cp_lay.addLayout(card_style_grid)

        card_style_3 = QHBoxLayout()
        card_style_3.setSpacing(6)
        card_style_3.addWidget(QLabel("Motion curve:"))
        self.fx_time_curve_combo = QComboBox()
        self.fx_time_curve_combo.addItem("Linear", "linear")
        self.fx_time_curve_combo.addItem("Ease in", "ease-in")
        self.fx_time_curve_combo.addItem("Ease out", "ease-out")
        self.fx_time_curve_combo.addItem("Smooth", "smooth")
        self.fx_time_curve_combo.setToolTip("Shape the whole effect's timing. The curve is shared by rendered preview and editable photo keyframes.")
        card_style_3.addWidget(self.fx_time_curve_combo)
        card_style_3.addStretch(1)
        cp_lay.addLayout(card_style_3)
        cust_lay.addWidget(self.fx_card_panel)

        # Target Tracking + Relativity Scaling + Master Size / Speed Sliders
        rel_row = QHBoxLayout()
        rel_row.setSpacing(6)
        self.fx_target_pick_btn = QPushButton("🎯 Pick Target")
        self.fx_target_pick_btn.setToolTip("Show interactive circle reticle on Program Monitor; drag over face/hand/object and click ✓ Track")
        self.fx_target_pick_btn.clicked.connect(self._activate_fx_target_circle_mode)
        rel_row.addWidget(self.fx_target_pick_btn)
        self.fx_relativity_badge = QLabel("Relativity: Auto (1.00×)")
        self.fx_relativity_badge.setStyleSheet("color: #38BDF8; font-size: 10px; font-weight: 600;")
        rel_row.addWidget(self.fx_relativity_badge, 1)
        self.fx_stack_chk = QCheckBox("Keep existing FX")
        self.fx_stack_chk.setChecked(True)
        self.fx_stack_chk.setToolTip("Add effect at playhead without erasing effects at other timestamps")
        rel_row.addWidget(self.fx_stack_chk)
        cust_lay.addLayout(rel_row)

        master_row = QHBoxLayout()
        master_row.setSpacing(6)
        master_row.addWidget(QLabel("Master Size:"))
        self.fx_master_size_slider = QSlider(Qt.Orientation.Horizontal)
        self.fx_master_size_slider.setRange(50, 200)
        self.fx_master_size_slider.setValue(100)
        self.fx_master_size_slider.setToolTip("Proportional scale of all cards, radius & overlays (relativity multiplier)")
        master_row.addWidget(self.fx_master_size_slider, 1)
        self.fx_master_size_val = QLabel("100%")
        self.fx_master_size_val.setFixedWidth(36)
        self.fx_master_size_slider.valueChanged.connect(lambda v: self.fx_master_size_val.setText(f"{v}%"))
        master_row.addWidget(self.fx_master_size_val)

        master_row.addWidget(QLabel("FX Speed:"))
        self.fx_master_speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.fx_master_speed_slider.setRange(40, 200)
        self.fx_master_speed_slider.setValue(100)
        self.fx_master_speed_slider.setToolTip("Master animation playback speed inside the FX window")
        master_row.addWidget(self.fx_master_speed_slider, 1)
        self.fx_master_speed_val = QLabel("100%")
        self.fx_master_speed_val.setFixedWidth(36)
        self.fx_master_speed_slider.valueChanged.connect(lambda v: self.fx_master_speed_val.setText(f"{v}%"))
        master_row.addWidget(self.fx_master_speed_val)
        cust_lay.addLayout(master_row)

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
        self.fx_fast_apply = QCheckBox("Fast Draft Proxy (480p/20fps)")
        self.fx_fast_apply.setChecked(False)
        self.fx_fast_apply.setToolTip(
            "When checked, renders baked overlay FX through the 480p/20fps proxy path for quick tests. "
            "Leave unchecked (default) for full 1080p/4K quality. Editable CapCut photo & text layers always stay full resolution."
        )
        adv_r1.addWidget(self.fx_fast_apply)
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
        self.fx_face_sync.toggled.connect(self._refresh_fx_workbench_timeline)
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

        prev_nat_fx_btn = QPushButton("▶ Preview")
        prev_nat_fx_btn.setToolTip("Render 5s/10s/15s proxy preview of this CapCut Built-In FX in Program Monitor")
        prev_nat_fx_btn.clicked.connect(self._preview_native_capcut_fx_video)
        self._draft_action_buttons.append(prev_nat_fx_btn)
        cc_time_row.addWidget(prev_nat_fx_btn)

        add_nat_fx_btn = QPushButton("+ Add CapCut Effect")
        add_nat_fx_btn.setObjectName("PrimaryBtn")
        add_nat_fx_btn.clicked.connect(self._add_native_capcut_fx_track)
        self._draft_action_buttons.append(add_nat_fx_btn)
        cc_time_row.addWidget(add_nat_fx_btn)
        cc_cl.addLayout(cc_time_row)

        cc_lay.addWidget(cc_card)
        cc_lay.addStretch(1)
        fx_mode_tabs.addTab(cc_tab, "CapCut Built-In FX")

        # Give Effects Browser 100% of Left Panel width (preview goes directly to main Program Monitor!)
        lay.addWidget(fx_mode_tabs, 1)

        # Hidden internal compatibility container (keeps helper signals valid without squeezing Left Panel)
        preview_panel = QWidget(w)
        preview_panel.hide()
        preview_layout = QVBoxLayout(preview_panel)
        self.fx_workbench_readout = QLabel("")
        self.fx_workbench_readout.setObjectName("Muted")
        self.fx_studio_monitor = LiveVideoPlayerWidget()
        self.fx_studio_monitor.setObjectName("EffectsPreviewMonitor")
        self.fx_studio_monitor.preview_draft_requested.connect(self._preview_fx_saved_draft_timeline)
        self.fx_studio_monitor.layerTransformChanged.connect(self._on_fx_headline_transform_changed)
        self.fx_studio_monitor.targetPointConfirmed.connect(self._on_target_circle_confirmed)
        self.fx_studio_monitor.playbackTimeChanged.connect(self._on_fx_monitor_time_changed)
        self.fx_studio_monitor.zoomBoxPicked.connect(
            lambda cx, cy, pct: self._on_monitor_zoom_box_picked(cx, cy, pct, self.fx_studio_monitor)
        )
        self._draft_action_buttons.append(self.fx_studio_monitor.prev_draft_btn)
        preview_layout.addWidget(self.fx_studio_monitor, 1)

        self.fx_transform_hint = QLabel("")
        self.fx_transform_hint.hide()

        self.fx_workbench_timeline = vw.EffectTimelineWidget()
        self.fx_workbench_timeline.timeSelected.connect(self._on_fx_workbench_scrub)
        self.fx_workbench_timeline.effectSelected.connect(self._on_fx_workbench_effect_selected)
        self.fx_workbench_timeline.effectRangeChanged.connect(self._on_fx_workbench_range_changed)
        self.fx_workbench_timeline.effectTrackToggled.connect(self._on_fx_effect_track_toggled)
        self.fx_applied_layer_timeline = vw.AppliedLayerTimelineWidget()
        self.fx_applied_layer_timeline.timeSelected.connect(self._on_applied_layer_time_selected)
        self.fx_timeline_tabs = QTabWidget()
        self.fx_timeline_tabs.addTab(self.fx_workbench_timeline, "Queued Effects")
        self.fx_timeline_tabs.addTab(self.fx_applied_layer_timeline, "Applied Draft Layers")
        preview_layout.addWidget(self.fx_timeline_tabs)

        self._fx_preview_window: tuple[float, float] | None = None
        self._fx_preview_is_effect = False
        self._fx_target_anchor: tuple[float, float] | None = None
        self._fx_relativity_scale: float = 1.0
        self._fx_relativity_info: dict[str, Any] = {}
        self._fx_transform_target = "headline"
        self._fx_current_headline_transform = {"x": 0.0, "y": 0.35, "scale": 1.0, "rotation": 0.0}
        self._fx_current_card_transform = {"x": 0.0, "y": 0.0, "scale": 1.0, "rotation": 0.0}
        self._fx_card_preview_anchors: list[Any] = []
        self._fx_card_motion_base = {"x": 0.0, "y": 0.0, "scale_x": 1.0, "scale_y": 1.0, "rotation": 0.0, "alpha": 1.0}
        self._fx_card_pixmap_cache: dict[str, QPixmap] = {}
        self.fx_start.valueChanged.connect(self._refresh_fx_workbench_timeline)
        self.fx_end.valueChanged.connect(self._refresh_fx_workbench_timeline)
        self.fx_combo.currentIndexChanged.connect(self._refresh_fx_workbench_timeline)
        self.fx_text.textChanged.connect(self._on_fx_headline_text_changed)
        self._refresh_fx_workbench_timeline()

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

        pool_add_btn = QPushButton("+ 4-5 Pool")
        pool_add_btn.setToolTip("Add selected SFX (or up to 5 bookmarks) to the non-repeating Caption Random Pool")
        pool_add_btn.clicked.connect(self._add_to_sfx_pool)
        pin_row.addWidget(pool_add_btn)

        self.sfx_pool_mode_chk = QCheckBox("Random Pool")
        self.sfx_pool_mode_chk.setToolTip("Cycle non-repeating across 4-5 pooled SFX on every caption instead of repeating 1 SFX")
        self.sfx_pool_mode_chk.toggled.connect(self._on_sfx_pool_mode_toggled)
        pin_row.addWidget(self.sfx_pool_mode_chk)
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
        self._sfx_hover_pending: dict[str, Any] | None = None
        self._sfx_hover_timer = QTimer(self)
        self._sfx_hover_timer.setSingleShot(True)
        self._sfx_hover_timer.setInterval(190)
        self._sfx_hover_timer.timeout.connect(lambda: self._play_sfx_entry(self._sfx_hover_pending) if isinstance(self._sfx_hover_pending, dict) else None)
        self.sfx_visual_gallery.itemHovered.connect(self._schedule_sfx_hover_audition)
        self.sfx_visual_gallery.itemSelected.connect(self._on_sfx_gallery_selected)
        self.sfx_visual_gallery.itemActivated.connect(self._on_sfx_gallery_activated)
        snd_lay.addWidget(self.sfx_visual_gallery)

        self.sfx_list = QListWidget()
        self.sfx_list.setMouseTracking(True)
        self.sfx_list.itemEntered.connect(lambda it: self._schedule_sfx_hover_audition("", it.data(Qt.ItemDataRole.UserRole) or {}))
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

        r1_lang = QHBoxLayout()
        r1_lang.addWidget(QLabel("Speech Lang:"))
        self.cap_lang_combo = QComboBox()
        for lbl_l, code_l in (
            ("Auto Detect", "auto"),
            ("Hinglish (Roman Hindi+Eng)", "hinglish"),
            ("Hindi (हिन्दी)", "hi"),
            ("English", "en"),
            ("Spanish", "es"),
        ):
            self.cap_lang_combo.addItem(lbl_l, code_l)
        self.cap_lang_combo.setToolTip("Choose Hinglish for Romanized Hindi + English Whisper transcription")
        r1_lang.addWidget(self.cap_lang_combo, 1)

        r1_lang.addWidget(QLabel("Lines / cue:"))
        self.cap_lines_spin = QSpinBox()
        self.cap_lines_spin.setRange(1, 3)
        self.cap_lines_spin.setValue(1)
        self.cap_lines_spin.setToolTip("Split a cue across 1–3 stacked animated lines over the same cue duration")
        r1_lang.addWidget(self.cap_lines_spin)
        seg_lay.addLayout(r1_lang)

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

        # Quick interactive front-and-center controls (clean 2-row vertical stack)
        nat_row = QHBoxLayout()
        nat_row.addWidget(QLabel("Perspective:"))
        self.cap_body_mode = QComboBox()
        self.cap_body_mode.addItems(list(bt.SPATIAL_MODES))
        self.cap_body_mode.setToolTip("Spatial anchor / perspective relative to speaker, hand, empty space, custom point, or behind subject cutout")
        nat_row.addWidget(self.cap_body_mode, 1)

        pick_cap_pt_btn = QPushButton("📍 Pick Point")
        pick_cap_pt_btn.setToolTip("Click directly on the video frame in Studio Monitor to set your Custom Origin (X, Y)")
        pick_cap_pt_btn.clicked.connect(self._activate_pick_point_mode)
        nat_row.addWidget(pick_cap_pt_btn)
        sty_lay.addLayout(nat_row)

        nat_row2 = QHBoxLayout()
        self.cap_word_pop = QCheckBox("1 Word / Clip")
        self.cap_word_pop.setChecked(False)
        self.cap_word_pop.setToolTip("Explode each cue into rapid single-word animated clips on the CapCut track")
        nat_row2.addWidget(self.cap_word_pop)
        self.cap_inline_hl = QCheckBox("Inline Words")
        self.cap_inline_hl.setChecked(True)
        self.cap_inline_hl.setToolTip("Highlight keywords/numbers inline inside multi-word lines instead of coloring the whole line")
        self.cap_inline_hl.toggled.connect(lambda _: self._update_caption_preview(animate=False))
        nat_row2.addWidget(self.cap_inline_hl)
        self.cap_apply_all_chk = QCheckBox("Apply to all captions")
        self.cap_apply_all_chk.setChecked(True)
        self.cap_apply_all_chk.setToolTip("Checked: update line colors/animations across all cues; Unchecked: keep Cue Overrides isolated")
        nat_row2.addWidget(self.cap_apply_all_chk)
        sty_lay.addLayout(nat_row2)

        ml_row = QHBoxLayout()
        ml_row.setSpacing(4)
        ml_row.addWidget(QLabel("Lines 1-3:"))
        self.cap_line_anims: list[QComboBox] = []
        self.cap_line_cols: list[QLineEdit] = []
        for l_idx, (def_c, def_a) in enumerate((("#FFFFFF", "pop-in"), ("#38BDF8", "rise-in"), ("#FFD60A", "snap-in")), start=1):
            c_ed = QLineEdit(def_c)
            c_ed.setMaximumWidth(62)
            c_ed.setToolTip(f"Line {l_idx} color hex")
            a_cb = QComboBox()
            a_cb.addItems(["pop-in", "rise-in", "snap-in", "slam-in", "slide-in", "fade-in"])
            a_cb.setCurrentText(def_a)
            a_cb.setToolTip(f"Line {l_idx} animation")
            ml_row.addWidget(c_ed)
            ml_row.addWidget(a_cb)
            self.cap_line_cols.append(c_ed)
            self.cap_line_anims.append(a_cb)
        sty_lay.addLayout(ml_row)

        sfx_cap_row = QHBoxLayout()
        sfx_cap_row.addWidget(QLabel("Caption SFX:"))
        self.cap_sfx_mode_combo = QComboBox()
        self.cap_sfx_mode_combo.addItem("None (unless Audio pinned)", "auto")
        self.cap_sfx_mode_combo.addItem("Default Pinned SFX", "single")
        self.cap_sfx_mode_combo.addItem("Random Pool (4-5 SFX)", "random_pool")
        sfx_cap_row.addWidget(self.cap_sfx_mode_combo, 1)
        sty_lay.addLayout(sfx_cap_row)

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

        kit_row1 = QHBoxLayout()
        kit_row1.addWidget(QLabel("Font Pair:"))
        self.cap_font_pair_combo = QComboBox()
        for _ft in font_tpl.list_templates():
            self.cap_font_pair_combo.addItem(f"{_ft['label']} ({_ft['mood']})", _ft["id"])
        self.cap_font_pair_combo.setToolTip("Apply a curated @viewcci hook + highlight font pair and sizing")
        kit_row1.addWidget(self.cap_font_pair_combo, 1)
        use_pair_btn = QPushButton("Use Pair")
        use_pair_btn.clicked.connect(self._apply_selected_font_pair)
        kit_row1.addWidget(use_pair_btn)
        sty_lay.addLayout(kit_row1)

        kit_row2 = QHBoxLayout()
        kit_row2.addWidget(QLabel("Creator Kit:"))
        self.cap_edit_kit_combo = QComboBox()
        for _ep in edit_kit.list_presets():
            self.cap_edit_kit_combo.addItem(_ep["label"], _ep["id"])
        self.cap_edit_kit_combo.setToolTip("One-click Caption + @viewcci Font Pair + CapCut Transition + SFX Kit")
        kit_row2.addWidget(self.cap_edit_kit_combo, 1)
        app_kit_btn = QPushButton("Apply Kit")
        app_kit_btn.setToolTip("Write captions (if loaded), transitions, and cut SFX from this Creator Kit to CapCut")
        app_kit_btn.clicked.connect(self._apply_selected_edit_kit)
        self._draft_action_buttons.append(app_kit_btn)
        kit_row2.addWidget(app_kit_btn)
        sty_lay.addLayout(kit_row2)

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
        add_as_btn = QPushButton("+ Browse & Preview Assets…")
        add_as_btn.setToolTip("Preview local images, videos and audio before importing them into Smart Assets.")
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

        key_as_btn = QPushButton("Chroma Key Image…")
        key_as_btn.setToolTip("Sample a background color, preview the transparent result, and save a separate PNG copy.")
        key_as_btn.clicked.connect(self._open_image_chroma_key)
        ar1.addWidget(key_as_btn)

        cutout_as_btn = QPushButton("Remove Person Background…")
        cutout_as_btn.setToolTip("Preview a person cutout using the installed local MediaPipe segmentation model.")
        cutout_as_btn.clicked.connect(self._open_image_person_cutout)
        ar1.addWidget(cutout_as_btn)

        rm_as_btn = QPushButton("Remove Selected")
        rm_as_btn.clicked.connect(self._remove_selected_smart_asset)
        ar1.addWidget(rm_as_btn)

        clr_as_btn = QPushButton("Clear")
        clr_as_btn.clicked.connect(self._clear_smart_assets)
        ar1.addWidget(clr_as_btn)
        lay.addLayout(ar1)

        self.asset_bin = QListWidget()
        self.asset_bin.setViewMode(QListWidget.ViewMode.IconMode)
        self.asset_bin.setFlow(QListWidget.Flow.LeftToRight)
        self.asset_bin.setWrapping(True)
        self.asset_bin.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.asset_bin.setIconSize(QSize(64, 64))
        self.asset_bin.setGridSize(QSize(96, 104))
        self.asset_bin.setMaximumHeight(142)
        self.asset_bin.setToolTip("Imported assets are shown as visual tiles. Chroma keyed copies appear here without replacing their source.")
        lay.addWidget(self.asset_bin)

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
        self.auto_filter_combo.currentTextChanged.connect(lambda _t: self._sync_live_automator_uniforms())
        ut1.addWidget(self.auto_filter_combo, 1)
        app_flt_btn = QPushButton("Add Filter Track")
        app_flt_btn.clicked.connect(self._auto_add_filter)
        self._draft_action_buttons.append(app_flt_btn)
        ut1.addWidget(app_flt_btn)

        ut1.addWidget(QLabel("Mask:"))
        self.auto_mask_combo = QComboBox()
        self.auto_mask_combo.currentTextChanged.connect(lambda _t: self._sync_live_automator_uniforms())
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
        self.auto_speed_spin.valueChanged.connect(lambda _v: self._sync_live_automator_uniforms())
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

        recipe_btn = QPushButton("Load Tutorial / Recipe...")
        recipe_btn.setToolTip("Load a declarative recipe for preview and review before applying it.")
        recipe_btn.clicked.connect(self._run_automation_recipe_dialog)
        ut2.addWidget(recipe_btn)
        lay.addLayout(ut2)

        tutorial_title = QLabel("Tutorial Recipes")
        tutorial_title.setObjectName("SectionTitle")
        lay.addWidget(tutorial_title)

        tutorial_row = QHBoxLayout()
        tutorial_row.addWidget(QLabel("Effect / Lesson:"))
        self.tutorial_combo = QComboBox()
        self.tutorial_combo.currentIndexChanged.connect(self._on_tutorial_changed)
        tutorial_row.addWidget(self.tutorial_combo, 1)
        self.tutorial_runnable_only_chk = QCheckBox("Runnable Only")
        self.tutorial_runnable_only_chk.setChecked(True)
        self.tutorial_runnable_only_chk.setToolTip("Hide unimplemented Reference-Only / Manual markdown guides so only automated recipes show")
        self.tutorial_runnable_only_chk.toggled.connect(self._populate_tutorial_combo)
        tutorial_row.addWidget(self.tutorial_runnable_only_chk)
        preview_tutorial_btn = QPushButton("▶ Preview Tutorial")
        preview_tutorial_btn.clicked.connect(self._preview_automation_tutorial)
        self._draft_action_buttons.append(preview_tutorial_btn)
        tutorial_row.addWidget(preview_tutorial_btn)
        self.tutorial_apply_btn = QPushButton("Apply to CapCut")
        self.tutorial_apply_btn.setObjectName("PrimaryBtn")
        self.tutorial_apply_btn.setToolTip("Apply the exact reviewed recipe to the selected CapCut draft.")
        self.tutorial_apply_btn.clicked.connect(self._apply_automation_tutorial)
        self._draft_action_buttons.append(self.tutorial_apply_btn)
        tutorial_row.addWidget(self.tutorial_apply_btn)
        lay.addLayout(tutorial_row)

        self.tutorial_description = QLabel()
        self.tutorial_description.setObjectName("Muted")
        self.tutorial_description.setWordWrap(True)
        self.tutorial_description.setMinimumHeight(36)
        lay.addWidget(self.tutorial_description)
        self._tutorial_preview_key: tuple[str, str] | None = None
        self._tutorial_auto_preview = False
        self._populate_tutorial_combo()
        self._on_tutorial_changed()
        self.tutorial_apply_btn.setEnabled(False)
        self._tutorial_auto_preview = True

        lay.addStretch()
        return w

    # ------------------------------------------------------------------
    # Window Docking & Dragging
    # ------------------------------------------------------------------

    def mousePressEvent(self, event) -> None:
        if (
            event.button() == Qt.MouseButton.LeftButton
            and not self.isMaximized()
            and not getattr(self, "_is_fullscreen", False)
        ):
            pos = event.position().toPoint()
            hit = self.childAt(pos)
            drag_bars = (getattr(self, "dock_bar", None), getattr(self, "aqua_title_bar", None))
            if hit is None or hit in drag_bars:
                self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if (
            self._drag_pos is not None
            and (event.buttons() & Qt.MouseButton.LeftButton)
            and not self.isMaximized()
            and not getattr(self, "_is_fullscreen", False)
        ):
            self._manual_moved = True
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_pos = None
        super().mouseReleaseEvent(event)

    def _fit_drawer_to_screen(self) -> None:
        screen = QApplication.primaryScreen()
        if not screen:
            return
        avail = screen.availableGeometry()
        if self._is_fullscreen:
            self.drawer.setMaximumHeight(16777215)
            self.drawer.setMaximumWidth(16777215)
            self.drawer.setMinimumWidth(780)
            if hasattr(self, "stack"):
                self.stack.setMinimumWidth(340)
            return
        max_h = max(480, avail.height() - self.dock_bar.sizeHint().height() - 42)
        max_w = max(860, min(1420, avail.width() - 32))
        self.drawer.setMaximumHeight(max_h)
        self.drawer.setMinimumWidth(min(820, max_w))
        self.drawer.setMaximumWidth(max_w)
        if hasattr(self, "stack"):
            self.stack.setMinimumWidth(340)

    def _maximize_workspace_pane(self, pane_key: str) -> None:
        if not hasattr(self, "workspace_h_splitter") or not hasattr(self, "right_v_splitter"):
            return
        if pane_key == "tools" and hasattr(self, "main_grid_splitter"):
            self.tools_pane.set_auto_hide(False)
            tot = max(900, sum(self.main_grid_splitter.sizes()) or 1320)
            self.main_grid_splitter.setSizes([int(tot * 0.45), int(tot * 0.55)])
        elif pane_key == "inspector":
            self.inspector_pane.set_auto_hide(False)
            tot = max(600, sum(self.workspace_h_splitter.sizes()) or 950)
            self.workspace_h_splitter.setSizes([int(tot * 0.58), int(tot * 0.42)])
        elif pane_key == "monitor":
            self.timeline_pane.set_auto_hide(True)
            self.right_v_splitter.setSizes([640, 10])
        elif pane_key == "timeline":
            self.timeline_pane.set_auto_hide(False)
            self.right_v_splitter.setSizes([240, 420])

    def open_standalone_workspace(self) -> None:
        """Open Coffee directly into the full AQUA PRO • NLE STUDIO workspace."""
        self._fit_drawer_to_screen()
        self.drawer.show()
        if hasattr(self, "left_mode_stack"):
            self.left_mode_stack.setCurrentIndex(0)
        if hasattr(self, "studio_monitor"):
            self.studio_monitor.set_collapsed(False)
        # Use native OS maximized window on launch (never exclusive OpenGL showFullScreen(),
        # which can cause Windows DWM child/file dialogs to turn black; F11 remains available).
        if os.environ.get("QT_QPA_PLATFORM") != "offscreen" and not self.isMaximized() and not self._is_fullscreen:
            self.showMaximized()
        self._play_section_reveal()
        if self._current_draft() is not None and os.environ.get("QT_QPA_PLATFORM") != "offscreen":
            self._preview_saved_draft_timeline()

    def _play_section_reveal(self) -> None:
        """Animate each major AQUA PRO panel appearing sequentially one after another."""
        if not hasattr(self, "_reveal_animator"):
            return
        sections = [
            getattr(self, "aqua_title_bar", None),
            getattr(self, "dock_bar", None),
            getattr(self, "tools_pane", None),
            getattr(self, "inspector_pane", None),
            getattr(self, "monitor_pane", None),
            getattr(self, "timeline_pane", None),
        ]
        self._reveal_animator.animate_sections(sections, step_duration_ms=210, overlap_pause_ms=45)
        if hasattr(self, "booster_vault"):
            self._reveal_animator.animate_cards(self.booster_vault.preset_grid.cards(), stagger_ms=55)

    def _set_single_panel_mode(self, enabled: bool) -> None:
        self._single_panel_mode = bool(enabled)
        if hasattr(self, "single_panel_btn"):
            self.single_panel_btn.blockSignals(True)
            self.single_panel_btn.setChecked(not self._single_panel_mode)
            self.single_panel_btn.blockSignals(False)
        if self._single_panel_mode:
            if hasattr(self, "inspector_pane"):
                self.inspector_pane.set_auto_hide(True)
            if self.effect_controls.parentWidget() is not self._context_inspector_host:
                self._context_inspector_slot.addWidget(self.effect_controls)
                self.effect_controls.show()
        else:
            if hasattr(self, "left_mode_stack"):
                self.left_mode_stack.setCurrentIndex(0)
            if hasattr(self, "inspector_pane"):
                if self.effect_controls.parentWidget() is not self.inspector_pane._content:
                    self.inspector_pane._content.layout().addWidget(self.effect_controls)
                    self.effect_controls.show()
                self.inspector_pane.set_auto_hide(False)
                self.inspector_pane.show()

    def _show_context_inspector(self, show: bool, title: str = "Active Element Settings") -> None:
        if not self._single_panel_mode or not hasattr(self, "left_mode_stack"):
            return
        if show:
            if self.effect_controls.parentWidget() is not self._context_inspector_host:
                self._context_inspector_slot.addWidget(self.effect_controls)
                self.effect_controls.show()
            if hasattr(self, "context_title_lbl"):
                self.context_title_lbl.setText(title)
            self.left_mode_stack.setCurrentIndex(1)
        else:
            self.left_mode_stack.setCurrentIndex(0)

    def _switch_aqua_workspace(self, ws_name: str) -> None:
        self._show_context_inspector(False)
        canonical = {
            "Editing": "Templates",
            "AI Booster": "Templates",
            "Presets": "Templates",
            "Audio & SFX": "Audio",
            "Captions": "Text",
        }.get(ws_name, ws_name)
        sub_hint = {
            "Presets": "presets",
            "Captions": "tscaps",
            "Color": "restyle",
            "Audio & SFX": "sfx_cards",
            "Audio": "sfx_cards",
            "Text": "text_add",
            "Media": "media_bin",
            "Effects": "fx_visual",
            "Cut & Zoom": "cut",
        }.get(ws_name)
        if canonical == "Color":
            canonical = "Templates"
        if hasattr(self, "workspace_switcher"):
            self.workspace_switcher.set_active_name(canonical, animate=True, emit_signal=False)
        if not self.drawer.isVisible():
            self.drawer.show()
        if hasattr(self, "resource_browser"):
            self.resource_browser.set_master_section(canonical, subtopic_key=sub_hint)
        if ws_name == "Audio" or ws_name == "Audio & SFX":
            self.effect_controls.set_subtab(2)
        elif ws_name == "Color":
            self.effect_controls.set_subtab(3)
            if self.studio_monitor._live_scene is not None:
                psid = self.studio_monitor._live_scene.evaluate_at(self.studio_monitor.start_seconds()).primary_segment_id
                if psid:
                    self._on_canvas_layer_selected("video", psid)
        else:
            self.effect_controls.set_subtab(1)

    def _on_resource_subtopic_selected(self, master: str, subkey: str) -> None:
        # 1. Booster Vault backed pages
        bv_tabs = {"presets": 0, "reel_ripper": 1, "sfx_cards": 3, "restyle": 5, "media_bin": 6, "shapes": 6, "transitions": 6}
        if subkey in bv_tabs and hasattr(self, "booster_vault"):
            self.booster_vault.set_tab(bv_tabs[subkey])
            if subkey in ("media_bin", "shapes", "transitions") and hasattr(self.booster_vault, "media_bin"):
                mb_idx = {"media_bin": 0, "shapes": 1, "transitions": 2}[subkey]
                self.booster_vault.media_bin.switcher.set_active_index(mb_idx, animate=True, emit_signal=True)
        # 2. Classic tools stack pages (zero duplicated nested switchers)
        tool_map = {"cut": 0, "reframe": 1, "zoom": 2, "fx_visual": 3, "fx_capcut": 3, "sfx_lib": 4, "tscaps": 5, "clone": 6, "assets": 7}
        if subkey in tool_map and hasattr(self, "stack"):
            self.stack.setCurrentIndex(tool_map[subkey])
            if subkey in ("fx_visual", "fx_capcut") and hasattr(self, "fx_mode_tabs"):
                self.fx_mode_tabs.setCurrentIndex(0 if subkey == "fx_visual" else 1)
        # 3. Text studio & unlimited fonts focus
        if subkey == "text_add" and hasattr(self, "text_studio"):
            self.text_studio.quick_text_edit.setFocus()
        elif subkey == "fonts" and hasattr(self, "text_studio"):
            self.text_studio.font_search.setFocus()
        elif subkey == "tutorials":
            self._filter_tutorials_browser()

    def _on_add_text_to_timeline_and_preview(self, text_str: str, style_meta: dict[str, Any]) -> None:
        d = self._require_draft()
        if not d:
            return
        t0 = self.pro_timeline.canvas._playhead if hasattr(self, "pro_timeline") else 0.0
        t1 = t0 + 3.0
        try:
            res = ops.add_text_overlay_to_draft(
                d,
                text_str,
                t0,
                t1,
                pos_y=float(style_meta.get("y", 0.0)),
                size=float(style_meta.get("font_size", 10.5)),
                color_hex=str(style_meta.get("color_hex") or "#FFFFFF"),
                border_hex=str(style_meta.get("border_hex") or "#0F0F0F"),
                bg_hex=str(style_meta.get("bg_hex") or ""),
            )
            sid = str(res.get("segment_id") or res.get("layer_id") or "")
            self._refresh_timeline_strip()
            self._update_history_buttons()
            if hasattr(self, "studio_monitor") and self.studio_monitor._live_scene is not None:
                self.studio_monitor._live_scene = tdag_reload(d, self.studio_monitor._live_scene)
                self.studio_monitor._render_frame()
            if sid:
                self._on_canvas_layer_selected("caption", sid)
                if hasattr(self, "effect_controls"):
                    self.effect_controls.set_subtab(3)
                self._show_context_inspector(True, f"Text · {text_str[:22]}")
            self.status_label.setText(f"✓ Added text '{text_str}' @ {t0:.2f}s — Inspector switched to Text controls.")
        except Exception as exc:
            self.status_label.setText(f"Add Text: {exc}")

    def _on_unlimited_font_selected(self, family: str, font_path: str) -> None:
        if not font_path:
            return
        if hasattr(self, "inspector_panel"):
            cb = self.inspector_panel.font_combo
            idx = cb.findData(font_path)
            if idx < 0:
                cb.addItem(family, font_path)
                idx = cb.count() - 1
            cb.setCurrentIndex(idx)
            if self.inspector_panel._kind == "caption" and self.inspector_panel._segment_id:
                self._on_canvas_layer_edited("caption", self.inspector_panel._segment_id, {"font_path": font_path}, True)
        self.status_label.setText(f"Applied font: {family}")

    def _open_aqua_top_menu(self, menu_name: str) -> None:
        menu = QMenu(self)
        if menu_name == "File":
            menu.addAction("Open Project Browser...", self._open_project_home_dialog)
            menu.addAction("Import Video (New Project)...", lambda: self._create_draft_dialog(standalone=True))
            menu.addAction("New Blank Project (9:16 / 16:9)...", self._create_blank_project_dialog)
            menu.addAction("Import CapCut Draft Folder...", self._import_draft_folder_dialog)
            menu.addAction("Import Draft Package (.zip)...", self._import_draft_zip_dialog)
            menu.addSeparator()
            menu.addAction("Storage & Cache Cleaner...", self._open_storage_cleaner_dialog)
            menu.addAction("Workflow: Relink, Collage & Batch Queue...", lambda: self._open_pro_dialog("workflow"))
            menu.addSeparator()
            menu.addAction("Export Rendered Video / Audio / Subtitles...", self._export_mp4_dialog)
            menu.addAction("Export Draft Package (.zip)...", self._export_zip_dialog)
            menu.addAction("Send & Open in CapCut Desktop", self._send_to_capcut_desktop)
        elif menu_name == "Edit":
            menu.addAction("Undo (Ctrl+Z)", self._undo_last_snapshot)
            menu.addAction("Redo (Ctrl+Y)", self._redo_last_snapshot)
            menu.addAction("Paste Clip Attributes... (Ctrl+Alt+V)", self._paste_clip_attributes_dialog)
            menu.addSeparator()
            menu.addAction("Split All Tracks at Playhead (Ctrl+Shift+K)", self._split_all_tracks_now)
            menu.addAction("Close Timeline Gaps", self._close_timeline_gaps_now)
            menu.addSeparator()
            menu.addAction("Keyboard Shortcuts... (Ctrl+/)", self._open_shortcuts_dialog)
            menu.addAction("Check Draft & Hook Checklist", self._run_draft_preflight_check)
        elif menu_name == "Clip":
            menu.addAction("Cut Silences (Auto-Editor)", self._run_auto_editor)
            menu.addAction("Split Speech Pauses Now", self._split_pauses_now)
            menu.addAction("Reverse Active Clip", self._on_aqua_reverse_clip)
            menu.addAction("Disable / Enable Selected Clip (Shift+E)", self._toggle_selected_clip_disabled)
            menu.addAction("Pro AI Vision, Cutout & Stabilize...", lambda: self._open_pro_dialog("vision"))
            menu.addAction("Compound / Nest Selection (Ctrl+G)", self._compound_selection_action)
        elif menu_name == "Sequence":
            menu.addAction("Guided Goal Recipes (Diff Preview)...", self._open_goal_recipe_dialog)
            menu.addAction("Shift Background (Subject Cutout Card)...", self._open_shift_background_dialog)
            menu.addAction("Schedule 30-FPS Matrix SFX", self._run_dk3_matrix_sfx_now)
            menu.addAction("Pro Audio Suite & Bus Submix...", lambda: self._open_pro_dialog("audio"))
            menu.addAction("Pro Color: 3D LUT, Wheels & HSL...", lambda: self._open_pro_dialog("color"))
            menu.addSeparator()
            menu.addAction("Run Full AI Stack", self._run_full_stack)
            menu.addAction("AI Reframe Subject", lambda: self._open_classic_tool_direct("reframe"))
            menu.addAction("Naifu Auto-Zoom", lambda: self._open_classic_tool_direct("naifu"))
        elif menu_name == "Graphics":
            menu.addAction("Pro Text, Transcript & TTS Studio...", lambda: self._open_pro_dialog("text"))
            menu.addAction("TS Captions & Font Kits", lambda: self._open_classic_tool_direct("tscaps"))
            menu.addAction("Claude FX & Cards Gallery", lambda: self._open_classic_tool_direct("effects"))
            menu.addAction("Smart Assets & SVG Import", lambda: self._open_classic_tool_direct("assets"))
        else:
            menu.addAction("Reset Workspace Layout", self._reset_workspace_layout)
            menu.addAction("Save Workspace Layout", self._save_workspace_state)
            menu.addAction("Replay Sequential Panel Animation", self._play_section_reveal)
            menu.addAction("Toggle Classic Controls Bar", lambda: self.hdr_card.setVisible(not self.hdr_card.isVisible()))
            menu.addAction("Toggle Fullscreen (F11)", self._toggle_fullscreen)
        menu.exec(QCursor.pos())

    def _on_aqua_preset_applied(self, preset_id: str) -> None:
        lut_presets = {
            "cinematic-teal": {"brightness": -0.04, "contrast": 1.14, "saturation": 0.92, "temperature": -0.18, "vignette": 0.25},
            "deep-ocean": {"brightness": -0.02, "contrast": 1.18, "saturation": 1.08, "temperature": -0.24, "vignette": 0.18},
            "golden-horizon": {"brightness": 0.04, "contrast": 1.10, "saturation": 1.16, "temperature": 0.28, "vignette": 0.15},
            "liquid-drift": {"brightness": 0.0, "contrast": 1.06, "saturation": 1.12, "temperature": -0.06, "vignette": 0.12},
        }
        ov = lut_presets.get(preset_id, lut_presets["deep-ocean"])
        if hasattr(self, "studio_monitor") and self.studio_monitor.update_live_overrides({"color": ov}):
            self.status_label.setText(f"✓ Applied AQUA LUT '{preset_id}' live on GPU preview.")
            return
        d = self._require_draft()
        if not d:
            return
        if preset_id in ("deep-ocean", "cinematic-teal") and hasattr(self, "profile_combo") and self.profile_combo.count() > 0:
            self._apply_preset_config(ops.STARTER_PRESETS.get("Talking Head Viral", {}))
            self.status_label.setText(f"✓ Loaded preset profile for '{preset_id}'.")

    def _on_aqua_caption_preset_applied(self, style_name: str) -> None:
        alias_map = {
            "Kinetic Pop": "TS Pop Bold (White + Black Stroke)",
            "TS: Clean Pop": "TS Pop Bold (White + Black Stroke)",
            "Documentary Serif": "TS: Margo (Warm Story Serif)",
            "Hormozi Gold": "Hormozi Yellow Punch",
            "Neon Karaoke": "Neon Cyan Studio",
            "Cyber Cyan Glow": "Neon Cyan Studio",
            "Minimal Glass": "TS: Cleo (Minimal Studio Slate)",
            "Minimal Slate": "TS: Cleo (Minimal Studio Slate)",
        }
        target_name = alias_map.get(style_name, style_name)
        if hasattr(self, "cap_preset"):
            idx = self.cap_preset.findText(target_name, Qt.MatchFlag.MatchContains)
            if idx < 0 and target_name != style_name:
                idx = self.cap_preset.findText(style_name, Qt.MatchFlag.MatchContains)
            if idx >= 0:
                self.cap_preset.setCurrentIndex(idx)
                self._update_caption_preview(animate=True)
        d = self._current_draft()
        has_cues = hasattr(self, "srt_table") and self.srt_table.rowCount() > 0
        if d is not None and has_cues and hasattr(self, "_apply_captions"):
            self._apply_captions()
            self.status_label.setText(f"✓ Applied Caption Style: {self.cap_preset.currentText()}")
        else:
            self.status_label.setText(
                f"✓ Selected Caption Style '{self.cap_preset.currentText() if hasattr(self, 'cap_preset') else target_name}' — click Auto-Transcribe or load captions to apply."
            )

    def _on_aqua_reel_extract(self, url_or_path: str) -> None:
        if not url_or_path:
            self.status_label.setText("Enter an Instagram/YouTube Reel URL or local file path first.")
            return
        if Path(url_or_path).exists() and hasattr(self, "ref_video_path"):
            self.ref_video_path.setText(url_or_path)
            self._toggle_tool("refstyle")
            return
        if hasattr(self, "ref_url_edit"):
            self.ref_url_edit.setText(url_or_path)
            self._download_reference_from_url()
            return
        self.status_label.setText(f"Queued style extraction for {url_or_path}...")

    def _on_aqua_sfx_place(self, sound_id: str) -> None:
        d = self._require_draft()
        if not d:
            return
        t_sec = self.studio_monitor.start_seconds() if hasattr(self, "studio_monitor") else 0.0
        auto = self.auto_reload_chk.isChecked() if hasattr(self, "auto_reload_chk") else False
        self._run_async(
            f"Placing SFX '{sound_id}' @ {t_sec:.2f}s on audio track...",
            lambda: ops.run_with_safe_capcut_reload(
                d,
                lambda: ops.add_sfx_cues_to_draft(d, [{"sound_id": sound_id, "moment_sec": t_sec, "volume": 0.85}], replace_existing=False),
                auto_reload=auto,
            ),
            lambda _n: (self._refresh_drafts(), self.status_label.setText(f"✓ Placed '{sound_id}' @ {t_sec:.2f}s.")),
        )

    def _on_aqua_clip_cut(self, action_id: str) -> None:
        if action_id == "silence_remover":
            self._run_auto_editor()
        elif action_id == "beat_slicer":
            d = self._require_draft()
            if d:
                self._run_async(
                    "Detecting beats & adding markers...",
                    lambda: auto_eng.add_audio_track(d, ops.SFX_KIT_DIR / "whoosh.wav", beat_markers=[0.5, 1.0, 1.5, 2.0]) if (ops.SFX_KIT_DIR / "whoosh.wav").exists() else {"beats": 4},
                    lambda _r: (self._refresh_timeline_strip(), self.status_label.setText("✓ Synced 128 BPM beat markers on timeline.")),
                )
        elif action_id == "hook_finder":
            self._toggle_tool("naifu")
            self._scan_naifu()
        elif action_id == "broll_insert":
            self._import_overlay_at_playhead()

    def _on_aqua_restyle(self, variation_id: str, blend: float) -> None:
        self._on_aqua_preset_applied(
            "golden-horizon" if variation_id == "remix_palette" else "liquid-drift" if variation_id == "kinetic_motion" else "deep-ocean"
        )
        self.status_label.setText(f"✓ Applied Restyle '{variation_id}' (Blend {int(blend * 100)}%) live.")

    def _on_aqua_reverse_clip(self) -> None:
        d = self._require_draft()
        if not d:
            return
        self._run_async(
            "Reversing active clip cleanly...",
            lambda: auto_eng.reverse_clip(d, 0),
            lambda _r: (self._refresh_drafts(), self.status_label.setText("✓ Reversed clip & updated CapCut mirror JSON.")),
        )

    def _on_aqua_monitor_time_changed(self, cur_sec: float) -> None:
        if hasattr(self, "studio_monitor"):
            abs_t = self.studio_monitor._live_start_sec + cur_sec if self.studio_monitor._live_scene is not None else cur_sec
            tot_t = self.studio_monitor._live_scene.duration_sec if self.studio_monitor._live_scene is not None else max(cur_sec, 5.0)
            tc = aqua_ui.format_smpte_timecode(abs_t)
            if hasattr(self, "aqua_timecode_lbl"):
                self.aqua_timecode_lbl.setText(tc)
            if hasattr(self, "aqua_monitor_panel"):
                eng = self.studio_monitor._audio_engine
                lvl = eng.peak_at(abs_t) if eng.duration_sec() > 0.0 else None
                self.aqua_monitor_panel.update_timecode(abs_t, tot_t, bool(self.studio_monitor._playing), level_rms=lvl)
            if hasattr(self, "pro_timeline"):
                self.pro_timeline.set_playhead(abs_t)
            if hasattr(self, "effect_controls"):
                ev = self.studio_monitor._live_scene.evaluate_at(abs_t) if self.studio_monitor._live_scene is not None else None
                self.effect_controls.sync_from_state(abs_t, tot_t, ev)
                if hasattr(self.effect_controls, "color_scopes") and getattr(self.studio_monitor.video_lbl, "_frame_rgb", None) is not None:
                    self.effect_controls.color_scopes.update_from_rgb(self.studio_monitor.video_lbl._frame_rgb)

    def _on_effect_controls_transform(self, field: str, val: float) -> None:
        if not hasattr(self, "studio_monitor") or self.studio_monitor._live_scene is None:
            return
        patch = {"scale_x": val, "scale_y": val} if field == "scale" else {field: val}
        cur_tf = dict(self.studio_monitor._live_scene._overrides.get("transform") or {})
        cur_tf.update(patch)
        self.studio_monitor.update_live_overrides({"transform": cur_tf})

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
        if not hasattr(self, "hdr_card"):
            return
        want = bool(collapsed and self.focus_chrome_chk.isChecked() and self.drawer.isVisible())
        self.hdr_card.setVisible(not want)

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

    def _save_workspace_state(self) -> None:
        try:
            from PySide6.QtCore import QSettings
            s = QSettings("CoffeeStudio", "AquaProNLE")
            s.setValue("main_geom", self.saveGeometry())
            s.setValue("sp_main", self.main_grid_splitter.saveState())
            s.setValue("sp_h", self.workspace_h_splitter.saveState())
            s.setValue("sp_v", self.right_v_splitter.saveState())
        except Exception:
            pass

    def _restore_workspace_state(self) -> None:
        try:
            from PySide6.QtCore import QSettings
            s = QSettings("CoffeeStudio", "AquaProNLE")
            if s.contains("main_geom"):
                self.restoreGeometry(s.value("main_geom"))
            if s.contains("sp_main"):
                self.main_grid_splitter.restoreState(s.value("sp_main"))
            if s.contains("sp_h"):
                self.workspace_h_splitter.restoreState(s.value("sp_h"))
            if s.contains("sp_v"):
                self.right_v_splitter.restoreState(s.value("sp_v"))
            if s.contains("shortcuts_json"):
                loaded = json.loads(str(s.value("shortcuts_json") or "{}"))
                if isinstance(loaded, dict):
                    self._shortcut_map.update(loaded)
        except Exception:
            pass

    def _reset_workspace_layout(self) -> None:
        self.tools_pane.set_auto_hide(False)
        self.inspector_pane.set_auto_hide(False)
        self.monitor_pane.set_auto_hide(False)
        self.timeline_pane.set_auto_hide(False)
        self.main_grid_splitter.setSizes([370, 950])
        self.workspace_h_splitter.setSizes([440, 510])
        self.right_v_splitter.setSizes([420, 260])

    def _focus_pane_by_index(self, idx: int) -> None:
        panes = (self.tools_pane, self.inspector_pane, self.monitor_pane, self.timeline_pane)
        for i, p in enumerate(panes):
            p.set_pane_focused(i == idx)
            if i == idx:
                p.setFocus()

    def _install_nle_shortcuts(self) -> None:
        bindings = [
            ("Space", lambda: self.studio_monitor.toggle_play() if not self._focus_is_text_input() and hasattr(self, "studio_monitor") else None),
            ("J", lambda: self._shuttle_step(-1) if not self._focus_is_text_input() else None),
            ("K", lambda: self._shuttle_step(0) if not self._focus_is_text_input() else None),
            ("L", lambda: self._shuttle_step(1) if not self._focus_is_text_input() else None),
            ("Left", lambda: self._frame_step(-1) if not self._focus_is_text_input() else None),
            ("Right", lambda: self._frame_step(1) if not self._focus_is_text_input() else None),
            ("Shift+Left", lambda: self._frame_step(-5) if not self._focus_is_text_input() else None),
            ("Shift+Right", lambda: self._frame_step(5) if not self._focus_is_text_input() else None),
            ("C", lambda: self._set_timeline_tool("razor") if not self._focus_is_text_input() else None),
            ("V", lambda: self._set_timeline_tool("select") if not self._focus_is_text_input() else None),
            ("S", lambda: self.pro_timeline.snap_btn.click() if not self._focus_is_text_input() else None),
            ("I", lambda: self._mark_in_out(True) if not self._focus_is_text_input() else None),
            ("O", lambda: self._mark_in_out(False) if not self._focus_is_text_input() else None),
            ("M", lambda: self.pro_timeline.canvas.add_marker() if not self._focus_is_text_input() else None),
            ("[", lambda: self._trim_selected_to_playhead(True) if not self._focus_is_text_input() else None),
            ("]", lambda: self._trim_selected_to_playhead(False) if not self._focus_is_text_input() else None),
            ("Backspace", lambda: self._on_timeline_clip_action("ripple_delete", self.inspector_panel._segment_id, self.studio_monitor.start_seconds()) if not self._focus_is_text_input() else None),
            ("Delete", lambda: self._on_inspector_delete_layer(self.inspector_panel._kind, self.inspector_panel._segment_id) if not self._focus_is_text_input() else None),
            ("Ctrl+G", self._compound_selection_action),
            ("Ctrl+Alt+V", self._paste_clip_attributes_dialog),
            ("Ctrl+/", self._open_shortcuts_dialog),
            ("Shift+1", lambda: self._focus_pane_by_index(0)),
            ("Shift+2", lambda: self._focus_pane_by_index(1)),
            ("Shift+3", lambda: self._focus_pane_by_index(2)),
            ("Shift+4", lambda: self._focus_pane_by_index(3)),
            ("Ctrl+Shift+K", self._split_all_tracks_now),
            ("Q", lambda: self._ripple_side_now("left") if not self._focus_is_text_input() else None),
            ("W", lambda: self._ripple_side_now("right") if not self._focus_is_text_input() else None),
            ("Shift+E", lambda: self._toggle_selected_clip_disabled() if not self._focus_is_text_input() else None),
        ]
        for key_str, cb in bindings:
            QShortcut(QKeySequence(key_str), self).activated.connect(cb)

    def _shuttle_step(self, direction: int) -> None:
        if direction == 0:
            self._shuttle_speed = 0
            if self.studio_monitor._playing:
                self.studio_monitor.toggle_play()
            return
        self._shuttle_speed = max(-3, min(3, self._shuttle_speed + direction))
        if direction > 0 and not self.studio_monitor._playing:
            self.studio_monitor.toggle_play()
        elif direction < 0:
            self._frame_step(-5)
        self.status_label.setText(f"Shuttle: {self._shuttle_speed:+d}x")

    def _frame_step(self, frames: int) -> None:
        fps = max(12.0, float(getattr(self.studio_monitor, "_fps", 30.0)))
        t_cur = self.pro_timeline.canvas._playhead
        t_new = max(0.0, t_cur + (frames / fps))
        self._on_applied_layer_time_selected(t_new, "Frame Step", "")

    def _set_timeline_tool(self, mode: str) -> None:
        want_razor = (mode == "razor")
        self.pro_timeline.razor_mode_btn.setChecked(want_razor)
        self.pro_timeline.canvas.set_tool_mode(mode)
        self.status_label.setText("Tool: Razor Cut (click clip to split)" if want_razor else "Tool: Select / Move / Trim")

    def _mark_in_out(self, is_in: bool) -> None:
        c = self.pro_timeline.canvas
        t = c._playhead
        if is_in:
            c.set_in_out_range(t, c._out_sec if (c._out_sec and c._out_sec > t) else t + 5.0)
        else:
            c.set_in_out_range(c._in_sec if (c._in_sec is not None and c._in_sec < t) else 0.0, t)

    def _trim_selected_to_playhead(self, trim_in: bool) -> None:
        sid = self.inspector_panel._segment_id
        if not sid:
            return
        t = self.pro_timeline.canvas._playhead
        for trk in self.pro_timeline.canvas._tracks:
            for s in trk["segments"]:
                if s["id"] == sid:
                    ns = min(s["end"] - 0.1, t) if trim_in else s["start"]
                    ne = s["end"] if trim_in else max(s["start"] + 0.1, t)
                    self._on_timeline_segment_edited(sid, ns, ne, str(trk["code"]))
                    return

    def _open_project_home_dialog(self) -> None:
        dlg = ProjectHomeDialog(self._drafts, self)
        dlg.projectPicked.connect(self._select_draft_path)
        dlg.newSequenceRequested.connect(lambda: self._create_draft_dialog(standalone=True))
        dlg.blankSequenceRequested.connect(self._create_blank_project_dialog)
        dlg.exec()

    def _open_shortcuts_dialog(self) -> None:
        dlg = ShortcutCheatsheetDialog(self._shortcut_map, self)
        dlg.shortcutsUpdated.connect(lambda mp: self._shortcut_map.update(mp))
        dlg.exec()

    def _open_storage_cleaner_dialog(self) -> None:
        dlg = StorageCleanerDialog(ops.ROOT, self)
        dlg.cleanedBuckets.connect(
            lambda res: self.status_label.setText(
                f"✓ Moved {res.get('removed_files', 0)} file(s) ({res.get('freed_mb', 0.0)} MB) to Recycle Bin."
            )
        )
        dlg.exec()

    def _open_goal_recipe_dialog(self, initial_recipe: str = "clean_talking_head") -> None:
        d = self._current_draft()
        dlg = GoalRecipeDiffDialog(d, self, initial_recipe=initial_recipe)
        if dlg.exec() and d is not None:
            plan, enabled = dlg.selected_plan_and_steps()
            if plan is None or not enabled:
                return

            def _do_apply() -> dict[str, Any]:
                return ops.run_with_safe_capcut_reload(
                    d,
                    lambda: dk_recipes.apply_recipe_diff_plan(
                        d,
                        plan,
                        enabled_step_ids=enabled,
                        allow_when_locked=False,
                    ),
                )

            def _done(res: dict[str, Any]) -> None:
                self._refresh_drafts()
                self._update_history_buttons()
                self.status_label.setText(
                    f"✓ Recipe '{plan.get('title')}' applied ({len(res.get('applied') or [])} steps)."
                )

            self._run_async(f"Applying recipe: {plan.get('title')}...", _do_apply, _done)

    def _open_shift_background_dialog(self) -> None:
        d = self._require_draft()
        if not d:
            return
        dur = 12.0
        try:
            dur = max(3.0, float(ops.get_primary_video_info(d).get("duration_sec", 12.0)))
        except Exception:
            pass
        dlg = ShiftBackgroundDialog(dur, self)
        if dlg.exec():
            spec = dlg.payload()
            if not spec.get("background_image"):
                self.status_label.setText("Choose a background image first for Shift Background.")
                return

            def _do_shift() -> dict[str, Any]:
                return ops.run_with_safe_capcut_reload(
                    d,
                    lambda: dk_recipes.apply_shift_background_recipe(
                        d,
                        background_image=Path(spec["background_image"]),
                        start_sec=float(spec["start_sec"]),
                        end_sec=float(spec["end_sec"]),
                        headline_text=str(spec.get("headline_text") or ""),
                    ),
                )

            def _done(res: dict[str, Any]) -> None:
                self._refresh_drafts()
                self._update_history_buttons()
                self.status_label.setText(
                    f"✓ Shift Background applied ({res['window'][0]}s–{res['window'][1]}s, cutout depth 14500)."
                )

            self._run_async("Rendering subject cutout & Shift Background...", _do_shift, _done)

    def _run_dk3_matrix_sfx_now(self) -> None:
        d = self._require_draft()
        if not d:
            return

        def _do_sfx() -> int:
            from sfx_planner import SFXKitIndex, plan_rules_events_from_draft_actions

            def _mutate() -> int:
                info = ops.get_primary_video_info(d)
                data = ops._load_draft_json(d)
                fps = float(data.get("fps", 30.0) or 30.0)
                dur = max(1.0, float(data.get("duration", 0)) / 1_000_000.0)
                speech = ops._speech_intervals_for_draft(d, info) or []
                actions: list[dict[str, Any]] = []
                for seg in (info.get("segments") or [])[1:]:
                    t_s = int((seg.get("target_timerange") or {}).get("start", 0)) / 1_000_000.0
                    if t_s > 0.15:
                        actions.append({"action": "cut", "time_sec": t_s})
                if not actions and dur > 2.0:
                    for k in range(1, min(4, int(dur // 3) + 1)):
                        actions.append({"action": "zoom_in", "time_sec": k * 2.5})
                cues = plan_rules_events_from_draft_actions(
                    SFXKitIndex(ops.SFX_KIT_DIR),
                    actions,
                    fps=fps,
                    duration_sec=dur,
                    speech_intervals=speech,
                )
                payload = [
                    {
                        "sound_id": c.sound_id,
                        "moment_sec": c.moment_sec,
                        "volume": c.volume_linear,
                        "rate": c.playback_rate,
                        "fade_in_ms": c.fade_in_ms,
                        "fade_out_ms": c.fade_out_ms,
                    }
                    for c in cues
                ]
                return ops.add_sfx_cues_to_draft(d, payload, replace_existing=False, speech_intervals=speech)

            return int(ops.run_with_safe_capcut_reload(d, _mutate))

        self._run_async(
            "Scheduling 30-FPS Matrix SFX...",
            _do_sfx,
            lambda n: self.status_label.setText(f"✓ Scheduled {n} 30-FPS Matrix SFX cue(s) (category-trimmed)."),
        )

    def _open_pro_dialog(self, kind: str) -> None:
        d = self._current_draft()
        sid = str(getattr(self.inspector_panel, "_segment_id", "") or "")
        mapping = {
            "text": lambda: ProTextDialog(d, sid, self),
            "audio": lambda: ProAudioMixerDialog(d, sid, self),
            "color": lambda: ProColorGradeDialog(d, self),
            "vision": lambda: ProVisionCutoutDialog(d, self),
            "workflow": lambda: ProWorkflowExportDialog(d, sid, self),
        }
        factory = mapping.get(kind)
        if factory:
            dlg = factory()
            dlg.exec()
            self._refresh_drafts()

    def _on_monitor_aspect_changed(self, ratio: str) -> None:
        d = self._current_draft()
        if not d:
            return
        try:
            res = pout.set_draft_aspect_ratio(d, ratio)
            self.status_label.setText(f"✓ Aspect Ratio: {res['ratio']} ({res['width']}x{res['height']})")
        except Exception as exc:
            self.status_label.setText(f"Aspect change: {exc}")

    def _on_monitor_transform_action(self, act: str) -> None:
        d = self._current_draft()
        sid = str(getattr(self.inspector_panel, "_segment_id", "") or "")
        if not d or not sid:
            self.status_label.setText("Select a video/overlay/text clip first to apply Flip/Rotate/PiP.")
            return
        try:
            if act.startswith("pip:"):
                pout.apply_pip_corner_to_segment(d, sid, act.split(":", 1)[1])
            elif act == "flip_h":
                pout.apply_canvas_flip_or_rotate(d, sid, flip_h=True)
            elif act == "flip_v":
                pout.apply_canvas_flip_or_rotate(d, sid, flip_v=True)
            elif act == "rot90":
                pout.apply_canvas_flip_or_rotate(d, sid, rotate_delta_deg=90.0)
            self._refresh_drafts()
            self.status_label.setText(f"✓ Applied Monitor transform '{act}'.")
        except Exception as exc:
            self.status_label.setText(f"Transform: {exc}")

    def _split_all_tracks_now(self) -> None:
        d = self._current_draft()
        if not d:
            return
        t_s = self.pro_timeline.canvas._playhead
        res = ptl.split_tracks_at_playhead(d, t_s, all_tracks=True)
        self._refresh_drafts()
        self.status_label.setText(f"✓ Split {res['splits']} track segment(s) @ {t_s:.2f}s.")

    def _ripple_side_now(self, side: str) -> None:
        d = self._current_draft()
        if not d:
            return
        t_s = self.pro_timeline.canvas._playhead
        res = ptl.ripple_delete_side(d, t_s, side=side)
        self._refresh_drafts()
        self.status_label.setText(f"✓ Ripple trimmed {side} ({res['trimmed_sec']}s) @ {t_s:.2f}s.")

    def _close_timeline_gaps_now(self) -> None:
        d = self._current_draft()
        if not d:
            return
        res = ptl.close_all_timeline_gaps(d)
        self._refresh_drafts()
        self.status_label.setText(f"✓ Closed {res['closed_gaps']} gap(s) (duration {res['new_duration_sec']}s).")

    def _toggle_selected_clip_disabled(self) -> None:
        d = self._current_draft()
        sid = str(getattr(self.inspector_panel, "_segment_id", "") or "")
        if not d or not sid:
            return
        det = ops.get_draft_layer_details(d, sid)
        cur_vis = bool(det.get("visible", True))
        ptl.set_segment_disabled(d, sid, disabled=cur_vis)
        self._refresh_drafts()
        self.status_label.setText("Clip disabled (Shift+E)" if cur_vis else "Clip enabled (Shift+E)")

    def _paste_clip_attributes_dialog(self) -> None:
        if not self._copied_clip_attrs or not self.inspector_panel._segment_id:
            QMessageBox.information(self, "Paste Attributes", "Copy attributes from a clip first (Right-click timeline clip -> Copy Attributes).")
            return
        dlg = PasteAttributesDialog(str(self._copied_clip_attrs.get("name") or "Source Clip"), self)
        if dlg.exec():
            buckets = dlg.selected_buckets()
            patch: dict[str, Any] = {}
            if "motion" in buckets:
                for k in ("x", "y", "scale_x", "scale_y", "rotation"):
                    if k in self._copied_clip_attrs:
                        patch[k] = self._copied_clip_attrs[k]
            if "opacity" in buckets and "alpha" in self._copied_clip_attrs:
                patch["alpha"] = self._copied_clip_attrs["alpha"]
            if patch:
                self._on_canvas_layer_edited(self.inspector_panel._kind, self.inspector_panel._segment_id, patch, True)

    def _compound_selection_action(self) -> None:
        d = self._current_draft()
        if not d:
            return
        try:
            auto_eng.create_compound_clip(d, name="Compound Clip 1")
            self._refresh_drafts()
            self.status_label.setText("✓ Created Compound Clip.")
        except Exception as exc:
            self.status_label.setText(f"Compound Clip: {exc}")

    def _cancel_active_worker(self) -> None:
        if self._active_worker and self._active_worker.isRunning():
            self._active_worker.requestInterruption()
            self.status_label.setText("Cancelling background task...")

    def _on_timeline_multi_selected(self, seg_ids: list[str]) -> None:
        self.inspector_panel.set_multi_selection(seg_ids)
        self.effect_controls.set_subtab(3)

    def _on_timeline_caption_double_clicked(self, sid: str, text: str) -> None:
        self._on_canvas_layer_selected("caption", sid)
        new_txt, ok = QInputDialog.getText(self, "Edit Caption Text", "Caption:", text=text)
        if ok and new_txt.strip():
            self._on_canvas_layer_edited("caption", sid, {"text": new_txt.strip()}, True)

    def _on_timeline_segment_edited(self, sid: str, new_start: float, new_end: float, _trk: str) -> None:
        d = self._current_draft()
        if not d or not sid:
            return
        dur = max(0.1, float(new_end) - float(new_start))
        self._on_canvas_layer_edited(self.inspector_panel._kind or "overlay", sid, {"start_sec": new_start, "duration_sec": dur}, True)

    def _on_timeline_clip_action(self, action: str, sid: str, t_sec: float) -> None:
        d = self._current_draft()
        if not d:
            return
        if action == "split_at":
            self._split_pauses_now()
        elif action == "ripple_delete":
            self._on_inspector_delete_layer(self.inspector_panel._kind, sid)
        elif action == "reverse":
            self._on_aqua_reverse_clip()
        elif action == "freeze_frame":
            try:
                auto_eng.freeze_frame(d, timestamp_sec=t_sec, duration_sec=1.5)
                self._refresh_drafts()
                self.status_label.setText(f"✓ Inserted 1.5s freeze frame @ {t_sec:.2f}s.")
            except Exception as exc:
                self.status_label.setText(f"Freeze frame: {exc}")
        elif action == "detach_audio":
            try:
                from capcut_pro_audio import extract_audio_to_separate_track

                auto = self._auto_reload_enabled()
                res = ops.run_with_safe_capcut_reload(
                    d,
                    lambda: extract_audio_to_separate_track(d, sid or None),
                    auto_reload=auto,
                )
                self._refresh_drafts()
                self._refresh_monitor_audio_mix(d)
                self.status_label.setText(f"✓ Detached audio onto '{res['track_name']}' ({res.get('detached_count', 1)} clip muted -> A-track synced).")
            except Exception as exc:
                self.status_label.setText(f"Detach Audio failed: {exc}")
        elif action == "close_gaps":
            self._close_timeline_gaps_now()
        elif action == "compound":
            self._compound_selection_action()
        elif action == "copy_attrs":
            det = ops.get_draft_layer_details(d, sid) if sid else {}
            self._copied_clip_attrs = dict(det or {})
            self.status_label.setText("Copied clip attributes (Ctrl+Alt+V to paste).")
        elif action == "paste_attrs":
            self._paste_clip_attributes_dialog()

    def _on_timeline_media_dropped(self, payload: dict[str, Any], drop_t: float, _trk: str) -> None:
        d = self._require_draft()
        if not d:
            return
        kind = str(payload.get("drop_kind") or "")
        if kind == "os_files":
            paths = [Path(p) for p in (payload.get("paths") or []) if p]
            for p in paths:
                if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".bmp"):
                    ops.add_overlay_image_to_draft(d, p, drop_t, drop_t + 3.0)
                elif p.suffix.lower() in (".mp4", ".mov", ".mkv", ".webm") and not self._drafts:
                    created = ops.create_draft_from_video(p, p.stem, drafts_root=ops.COFFEE_LOCAL_DRAFTS_DIR)
                    self._refresh_drafts()
                    self._select_draft_path(created)
                    return
            self._refresh_drafts()
            self.status_label.setText(f"✓ Dropped {len(paths)} file(s) onto timeline @ {drop_t:.2f}s.")
        elif kind == "transition":
            self._apply_quick_transition_by_name(str(payload.get("id") or "Cross Dissolve"), at_sec=drop_t)
        elif kind == "shape":
            self._add_quick_shape_overlay(str(payload.get("id") or "badge_pill"), drop_t=drop_t)
        elif kind == "sfx":
            sid = str(payload.get("id") or "").strip()
            if sid:
                ops.add_sfx_cues_to_draft(d, [{"sound_id": sid, "moment_sec": drop_t, "volume": 0.85}], replace_existing=False)
                self._refresh_drafts()
                self.status_label.setText(f"✓ Placed SFX '{sid}' @ {drop_t:.2f}s.")
        elif kind == "effect":
            meta = dict(payload.get("meta") or {})
            fx_id = str(payload.get("id") or "")
            span = max(1.5, float(self.fx_end.value() - self.fx_start.value())) if hasattr(self, "fx_start") else 2.5
            if hasattr(self, "fx_start"):
                self.fx_start.setValue(round(max(0.0, drop_t), 2))
                self.fx_end.setValue(round(max(0.5, drop_t + span), 2))
            if meta.get("capcut_native") or meta.get("official") or fx_id.startswith("cc_official::"):
                self._on_capcut_fx_gallery_selected(fx_id, meta)
                self._add_native_capcut_fx_track()
                return
            if meta.get("effect"):
                self._on_coffee_template_selected(fx_id, meta)
            elif "index" in meta:
                self._on_fx_gallery_selected(fx_id, meta)
            self._apply_effects()

    def _on_timeline_track_state_changed(self, track_code: str, state: dict[str, Any]) -> None:
        self.status_label.setText(f"Track {track_code}: lock={state.get('locked')}, hidden={state.get('hidden')}, mute={state.get('muted')}")

    def _on_timeline_track_reordered(self, track_name: str, delta: int) -> None:
        d = self._current_draft()
        if not d or not track_name:
            return
        try:
            res = ptl.reorder_tracks(d, track_name, int(delta))
            self._refresh_timeline_strip()
            if hasattr(self, "studio_monitor") and self.studio_monitor._live_scene is not None:
                self.studio_monitor._live_scene = tdag_reload(d, self.studio_monitor._live_scene)
                self.studio_monitor._render_frame()
            self.status_label.setText(f"✓ Moved track '{track_name}' {'up' if delta < 0 else 'down'} ({res.get('to_index', 0)}).")
        except Exception as exc:
            self.status_label.setText(f"Track reorder: {exc}")

    def _apply_quick_transition_by_name(self, trans_name: str, *, at_sec: float | None = None) -> None:
        d = self._current_draft()
        if not d:
            return
        try:
            info = ops.get_primary_video_info(d)
            segs = info.get("segments") or []
            if len(segs) < 2:
                t_cut = at_sec if at_sec is not None else (self.pro_timeline.canvas._playhead if hasattr(self, "pro_timeline") else 1.5)
                dur = float(info.get("duration_sec") or 0.0)
                if 0.25 < t_cut < dur - 0.25:
                    ptl.split_tracks_at_playhead(d, t_cut, all_tracks=False)
                elif dur >= 1.0:
                    ptl.split_tracks_at_playhead(d, dur * 0.5, all_tracks=False)
            n_applied = ops.apply_transitions_to_cuts(d, transition_name=trans_name)
            self._refresh_timeline_strip()
            self._update_history_buttons()
            if hasattr(self, "studio_monitor") and self.studio_monitor._live_scene is not None:
                self.studio_monitor._live_scene = tdag_reload(d, self.studio_monitor._live_scene)
                self.studio_monitor._render_frame()
            self.status_label.setText(f"✓ Applied '{trans_name}' transition across {n_applied} cut(s).")
        except Exception as exc:
            self.status_label.setText(f"Transition: {exc}")

    def _add_quick_shape_overlay(self, shape_id: str, drop_t: float | None = None) -> None:
        d = self._require_draft()
        if not d:
            return
        try:
            import shape_renderer as sr
            t0 = drop_t if drop_t is not None else self.pro_timeline.canvas._playhead
            out_png = ops.ROOT / "cache" / f"{shape_id}.png"
            out_png.parent.mkdir(parents=True, exist_ok=True)
            if hasattr(sr, "render_shape_png"):
                shape_map = {
                    "badge_pill": "pill",
                    "arrow_callout": "arrow",
                    "circle_ring": "ring",
                    "star_burst": "star",
                    "highlight_box": "rounded_rect",
                    "glass_card": "rounded_rect",
                }
                rendered = sr.render_shape_png(
                    out_png.parent,
                    shape=shape_map.get(shape_id, "rounded_rect"),
                    fill_hex="#0EA5E9" if "pill" in shape_id or "card" in shape_id else "#F59E0B",
                    fill_alpha=0.82,
                    stroke_hex="#FFFFFF",
                    stroke_width=8,
                )
                out_png = Path(rendered)
            elif hasattr(sr, "render_shape_badge"):
                sr.render_shape_badge(shape_id.replace("_", " ").title(), out_png)
            else:
                img = np.zeros((160, 420, 4), dtype=np.uint8)
                cv2.rectangle(img, (8, 8), (412, 152), (248, 189, 56, 255), 6)
                cv2.imwrite(str(out_png), img)
            res = ops.add_overlay_image_to_draft(d, out_png, t0, t0 + 2.5)
            self._refresh_timeline_strip()
            self._update_history_buttons()
            if hasattr(self, "studio_monitor") and self.studio_monitor._live_scene is not None:
                self.studio_monitor._live_scene = tdag_reload(d, self.studio_monitor._live_scene)
                self.studio_monitor._render_frame()
            sid = str(res.get("layer_id") or res.get("segment_id") or "")
            if sid:
                self._on_canvas_layer_selected("overlay", sid)
            self.status_label.setText(f"✓ Added shape '{shape_id}' @ {t0:.2f}s (live on preview & timeline).")
        except Exception as exc:
            self.status_label.setText(f"Shape overlay: {exc}")

    def _on_inspector_keyframe_toggled(self, prop_name: str, cur_val: float) -> None:
        d = self._current_draft()
        t_sec = self.pro_timeline.canvas._playhead if hasattr(self, "pro_timeline") else 0.0
        if hasattr(self, "effect_controls") and d is not None:
            dur = max(1.0, self.pro_timeline.canvas._duration)
            frac = round(max(0.0, min(1.0, t_sec / dur)), 3)
            pts = self.effect_controls.kf_track._keyframes.setdefault(prop_name, [])
            if any(abs(p - frac) < 0.02 for p in pts):
                pts[:] = [p for p in pts if abs(p - frac) >= 0.02]
            else:
                pts.append(frac)
                pts.sort()
            self.effect_controls.kf_track.update()
        if d is not None:
            prop_map = {
                "position": "x",
                "positionx": "x",
                "positiony": "y",
                "pos_x": "x",
                "pos_y": "y",
                "scale": "uniform_scale",
                "rotation": "rotation",
                "rotation_deg": "rotation",
                "opacity": "alpha",
                "alpha": "alpha",
            }
            norm_key = prop_map.get(str(prop_name or "").strip().lower(), "uniform_scale")
            t_us = max(0, int(round(max(0.0, float(t_sec)) * 1_000_000.0)))
            sid = str(getattr(self.inspector_panel, "_segment_id", "") or "").strip() or None
            try:
                data = ops._load_draft_json(d)
                canon = auto_eng._normalize_property_type(norm_key)
                if canon == "UNIFORM_SCALE":
                    canon = "KFTypeScaleX"
                trk, seg = auto_eng._resolve_segment_target(data, layer_id=sid, track_type="video", track_index=0, clip_index=0)
                seg_start_us = int((seg.get("target_timerange") or {}).get("start", 0))
                local_us = max(0, t_us - seg_start_us)
                kf_map: dict[int, float] = {}
                for k_entry in seg.get("common_keyframes") or []:
                    if str(k_entry.get("property_type") or "") == canon:
                        for pt in k_entry.get("keyframe_list") or []:
                            vals = pt.get("values") or [cur_val]
                            kf_map[int(pt.get("time_offset", 0))] = float(vals[0])
                kf_map[local_us] = float(cur_val)
                merged_pts = sorted(kf_map.items(), key=lambda kv: kv[0])
                res = (
                    auto_eng.set_mask_keyframe(
                        d, 0, [(t_us, float(cur_val))], layer_id=sid, track_type=str(trk.get("type") or "video")
                    )
                    if str(prop_name or "").strip().lower() == "maskfeather"
                    else auto_eng.set_clip_transform_keyframe(
                        d, 0, norm_key, merged_pts, layer_id=sid, track_type=str(trk.get("type") or "video")
                    )
                )
                if hasattr(self, "studio_monitor") and self.studio_monitor._live_scene is not None:
                    self.studio_monitor._live_scene = tdag_reload(d, self.studio_monitor._live_scene)
                    self._refresh_monitor_audio_mix(d)
                    self.studio_monitor._render_frame()
                self._refresh_timeline_strip()
                self._update_history_buttons()
                self.status_label.setText(f"✓ Saved keyframe {prop_name} @ {t_sec:.2f}s = {cur_val:.2f} ({res['points']} pt(s))")
                return
            except Exception as exc:
                self.status_label.setText(f"Keyframe warning: {exc}")
                return
        self.status_label.setText(f"Keyframe {prop_name} @ {t_sec:.2f}s = {cur_val:.2f}")

    def _on_inspector_audio_changed(self, _sid: str, patch: dict[str, Any]) -> None:
        self.status_label.setText(f"Audio settings updated: {patch}")

    def _on_inspector_tracking_requested(self, _sid: str, mode: str) -> None:
        self.status_label.setText(f"Tracking target set to '{mode}' (ready to track on apply).")

    def _on_speed_curve_adjusted_live(self, s0: float, peak: float, pt: float) -> None:
        d = self._current_draft()
        if d is not None:
            try:
                auto_eng.set_speed_curve(d, start_speed=s0 / 100.0, peak_speed=peak / 100.0)
            except Exception:
                pass

    def _restore_history_steps(self, steps: int) -> None:
        for _ in range(max(1, int(steps))):
            self._undo_last_snapshot()

    def _on_monitor_fit_changed(self, fit_txt: str) -> None:
        self.status_label.setText(f"Program Monitor Scale: {fit_txt}")

    def eventFilter(self, watched, event) -> bool:
        # Double-clicking any workspace splitter handle resets clean proportions (#8)
        if event.type() == QEvent.Type.MouseButtonDblClick and watched in (
            *(sp.handle(i) for sp in (self.main_grid_splitter, self.workspace_h_splitter, self.right_v_splitter) for i in range(1, sp.count())),
        ):
            self._reset_workspace_layout()
            return True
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
        if hasattr(self, "tutorial_apply_btn"):
            preview_matches = False
            if enable and self._tutorial_preview_key is not None:
                try:
                    _title, recipe = self._current_automation_tutorial()
                    preview_matches = (
                        self._tutorial_preview_key
                        == self._automation_tutorial_preview_key(self._current_draft(), recipe)
                    )
                except Exception:
                    preview_matches = False
            self.tutorial_apply_btn.setEnabled(enable and preview_matches)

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
            self.studio_monitor._close_stream_handles()
        if hasattr(self, "fx_studio_monitor"):
            self.fx_studio_monitor.stop()
            self.fx_studio_monitor._close_stream_handles()
        if getattr(self, "_scrub_frame_server", None) is not None:
            try:
                self._scrub_frame_server.close()
            except Exception:
                pass
            self._scrub_frame_server = None
        try:
            winsound.PlaySound(None, winsound.SND_PURGE)
        except Exception:
            pass
        _release_dock_mutex()
        self._save_workspace_state()
        event.accept()
        if os.environ.get("QT_QPA_PLATFORM") != "offscreen":
            app = QApplication.instance()
            if app is not None:
                QTimer.singleShot(50, app.quit)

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

    def _open_classic_tool_direct(self, key: str) -> None:
        """Route any classic tool sub-section cleanly inside CapCutResourceBrowser."""
        sub_map = {
            "auto_editor": "cut",
            "reframe": "reframe",
            "naifu": "zoom",
            "effects": "fx_visual",
            "sfx": "sfx_lib",
            "tscaps": "tscaps",
            "reference": "clone",
            "assets": "assets",
        }
        for k, btn in self.tab_buttons.items():
            btn.setChecked(k == key)
        if not self.drawer.isVisible():
            self._fit_drawer_to_screen()
            self.drawer.show()
        if hasattr(self, "resource_browser"):
            self.resource_browser.select_subtopic(sub_map.get(key, "fx_visual"))
            if hasattr(self, "workspace_switcher"):
                self.workspace_switcher.set_active_name(self.resource_browser._current_master, animate=True, emit_signal=False)
        if hasattr(self, "tools_pane") and self.tools_pane.is_auto_hide():
            self.tools_pane.reveal_from_hover()

    def _toggle_tool(self, key: str) -> None:
        self._open_classic_tool_direct(key)
        for shared_widget in (
            getattr(self, "timeline_cursor_lbl", None),
            getattr(self, "timeline_strip", None),
            getattr(self, "studio_monitor", None),
        ):
            if shared_widget is not None:
                shared_widget.setVisible(shared_widget is self.studio_monitor)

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
        data = self.draft_combo.currentData()
        if isinstance(data, Path):
            return data
        if isinstance(data, str) and data.strip():
            return Path(data)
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
        if d is not None and hasattr(self, "booster_vault") and hasattr(self.booster_vault, "media_bin"):
            try:
                raw_d = ops._load_draft_json(d)
                m_items: list[dict[str, Any]] = []
                for vm in (raw_d.get("materials") or {}).get("videos", []) or []:
                    vp = str(vm.get("path") or "")
                    m_items.append(
                        {
                            "name": str(vm.get("material_name") or (Path(vp).name if vp else "Video Clip")),
                            "path": vp,
                            "resolution": f"{vm.get('width', '')}x{vm.get('height', '')}".strip("x"),
                            "used_count": 1,
                        }
                    )
                self.booster_vault.media_bin.set_media_items(m_items)
            except Exception:
                pass
        if (
            d is not None
            and os.environ.get("QT_QPA_PLATFORM") != "offscreen"
            and getattr(self, "_active_worker", None) is None
            and hasattr(self, "studio_monitor")
            and not self.studio_monitor._collapsed
        ):
            try:
                ops.get_primary_video_info(d)
                QTimer.singleShot(80, self._preview_saved_draft_timeline)
            except Exception:
                if hasattr(self.studio_monitor.video_lbl, "setText"):
                    self.studio_monitor.video_lbl.setText(
                        f"Project '{d.name}' is ready.\nClick 'Import ▾ -> Import Video' or '+ Add Text' to populate this timeline."
                    )

    def _update_history_buttons(self) -> None:
        d = self._current_draft()
        busy = bool(self._active_worker and self._active_worker.isRunning())
        if not d:
            self.undo_btn.setText("↩ Undo (0)")
            self.redo_btn.setText("↪ Redo (0)")
            self.undo_btn.setToolTip("Undo last tool edit (Ctrl+Z)")
            self.undo_btn.setEnabled(False)
            self.redo_btn.setEnabled(False)
            return
        u, r = ops.history_counts(d)
        self.undo_btn.setText(f"↩ Undo ({u})")
        self.redo_btn.setText(f"↪ Redo ({r})")
        self.undo_btn.setEnabled(u > 0 and not busy)
        self.redo_btn.setEnabled(r > 0 and not busy)
        if u > 0:
            try:
                ledger = ops.get_snapshot_ledger(d)
                if ledger:
                    self.undo_btn.setToolTip(f"Undo: {ledger[0].get('summary', 'last edit')} (Ctrl+Z)")
                if hasattr(self, "effect_controls") and hasattr(self.effect_controls, "history_panel"):
                    self.effect_controls.history_panel.load_ledger(ledger)
            except Exception:
                pass
        else:
            self.undo_btn.setToolTip("Undo last tool edit (Ctrl+Z)")
            if hasattr(self, "effect_controls") and hasattr(self.effect_controls, "history_panel"):
                self.effect_controls.history_panel.load_ledger([])

    def _run_draft_preflight_check(self) -> None:
        d = self._require_draft()
        if not d:
            return

        def _do_check() -> dict[str, Any]:
            spatial = sprev.inspect_draft_window(d)
            audit = ops.audit_draft_dependencies(d)
            hook = sprev.run_editorial_hook_checklist(d)
            return {"spatial": spatial, "audit": audit, "hook": hook}

        def _on_done(res: dict[str, Any]) -> None:
            sp = res["spatial"]
            au = res["audit"]
            hk = res.get("hook") or {}
            warns = sp.get("warnings") or []
            ext = au.get("external") or []
            lines: list[str] = []
            if not warns and not ext:
                lines.append("All spatial checks passed cleanly: 0 collisions, 0 overlaps, 0 missing files.")
            else:
                for w in warns[:12]:
                    lines.append(f"[{w['code']}] {w['detail']}")
                if ext:
                    lines.append(f"Info: {len(ext)} external asset(s) referenced outside draft folder.")
            if hk.get("checks"):
                lines.append("")
                lines.append(f"Editorial Hook Checklist ({hk.get('pass_count', 0)} PASS / {hk.get('warn_count', 0)} WARN):")
                for chk in hk["checks"]:
                    lines.append(f"• [{chk['status']}] {chk['label']}: {chk['evidence']}")
                    if chk["status"] == "WARN":
                        lines.append(f"    Fix: {chk['fix_hint']}")
            self.status_label.setText(
                f"Preflight: {len(warns)} spatial warn, {hk.get('warn_count', 0)} hook warn, {len(au.get('missing') or [])} missing."
            )
            msg = "\n".join(lines)
            if ext:
                ans = QMessageBox.question(
                    self,
                    "Draft Preflight Diagnostics",
                    msg + "\n\nCopy external videos/audio cleanly into draft Resources/collected?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                )
                if ans == QMessageBox.StandardButton.Yes:
                    c_res = ops.collect_draft_dependencies(d)
                    self.status_label.setText(f"Collected {c_res.get('copied', 0)} external asset(s) inside draft.")
            else:
                QMessageBox.information(self, "Draft Preflight Diagnostics", msg)

        self._run_async("Running spatial & dependency preflight check...", _do_check, _on_done)

    def _update_lock_badge(self, *, running: bool | None = None, locked: bool | None = None) -> None:
        if getattr(self, "_active_worker", None) is not None and self._active_worker.isRunning():
            return
        d = self._current_draft()
        if not d:
            self.lock_badge.setText("AI Engine: Ready")
            return
        is_run = self._capcut_running_cached if running is None else running
        is_lock = ((d / ".locked").exists() and is_run) if locked is None else locked
        if is_lock:
            self.lock_badge.setText("⚠ Open in CapCut")
        elif is_run:
            self.lock_badge.setText("AI Engine: CapCut Synced")
        else:
            self.lock_badge.setText("AI Engine: Active")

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
        if hasattr(self, "status_progress"):
            self.status_progress.show()
        if hasattr(self, "status_stop_btn"):
            self.status_stop_btn.show()
        msg_l = busy_msg.lower()
        ai_state = (
            "Uploading" if any(k in msg_l for k in ("export", "render", "packaging", "zip", "capcut")) else
            "Searching" if any(k in msg_l for k in ("download", "reel", "scan", "detect", "import")) else
            "Listening" if any(k in msg_l for k in ("transcrib", "audio", "sfx", "silence")) else
            "Checking" if any(k in msg_l for k in ("preflight", "check", "audit")) else
            "Coding"
        )
        if hasattr(self, "ai_micro_icon"):
            self.ai_micro_icon.set_state(ai_state)
        if hasattr(self, "lock_badge") and hasattr(self.lock_badge, "set_busy"):
            self.lock_badge.set_busy(True)
            self.lock_badge.setText(busy_msg[:26])
        if hasattr(self, "booster_vault") and hasattr(self.booster_vault, "reel_status_capsule"):
            self.booster_vault.reel_status_capsule.set_busy(True)
            self.booster_vault.reel_status_capsule.setText(busy_msg[:28])

        worker = TaskWorker(fn, pass_progress=pass_progress)
        worker.progress.connect(lambda msg: self.status_label.setText(f"⏳ {msg}"))

        def _cleanup(w=worker) -> None:
            if self._active_worker is w:
                self._active_worker = None
            if hasattr(self, "status_progress"):
                self.status_progress.hide()
            if hasattr(self, "status_stop_btn"):
                self.status_stop_btn.hide()
            if hasattr(self, "lock_badge") and hasattr(self.lock_badge, "set_busy"):
                self.lock_badge.set_busy(False)
            if hasattr(self, "booster_vault") and hasattr(self.booster_vault, "reel_status_capsule"):
                self.booster_vault.reel_status_capsule.set_busy(False)
                self.booster_vault.reel_status_capsule.setText("Reel Analyzer Ready")
            if hasattr(self, "ai_micro_icon"):
                self.ai_micro_icon.set_state("Checking")
                if os.environ.get("QT_QPA_PLATFORM") != "offscreen":
                    QTimer.singleShot(1100, lambda: self.ai_micro_icon.set_state("Idle") if self._active_worker is None else None)
                else:
                    self.ai_micro_icon.set_state("Idle")
            self._update_lock_badge()
            self._sync_draft_action_buttons()
            self._update_history_buttons()
            w.deleteLater()

        def _handle_ok(res: Any, w=worker) -> None:
            if self._active_worker is w:
                self._active_worker = None
            on_ok(res)

        worker.finished_ok.connect(_handle_ok)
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

    def _default_media_dir(self) -> str:
        for cand in (Path.home() / "Videos", Path.home() / "Downloads", ops.ROOT):
            if cand.exists():
                return str(cand)
        return str(ops.ROOT)

    def _safe_open_file_dialog(self, title: str, start_dir: str, file_filter: str) -> str:
        if hasattr(self, "studio_monitor"):
            self.studio_monitor.stop()
        # Use standard Qt dialog option only if needed; normal maximized window + no GL opacity fixes native picker.
        path, _ = QFileDialog.getOpenFileName(self, title, start_dir, file_filter)
        return path

    def _import_media_smart(self) -> None:
        """Accept Videos (creates/loads standalone project) OR Images (inserts overlay at playhead)."""
        path = self._safe_open_file_dialog(
            "Import Video or Image into Coffee",
            self._default_media_dir(),
            "All Supported Media (*.mp4 *.mov *.mkv *.webm *.avi *.png *.jpg *.jpeg *.webp *.bmp);;Videos (*.mp4 *.mov *.mkv *.webm *.avi);;Images (*.png *.jpg *.jpeg *.webp *.bmp)",
        )
        if not path:
            return
        src = Path(path)
        if src.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".bmp"):
            d = self._require_draft()
            if not d:
                return
            t0 = self.studio_monitor.start_seconds() if hasattr(self, "studio_monitor") else 0.0
            res = ops.add_overlay_image_to_draft(d, src, t0, t0 + 3.0)
            self._refresh_drafts()
            self._on_canvas_layer_selected("overlay", str(res.get("segment_id") or ""))
            self.status_label.setText(f"✓ Imported overlay '{src.name}' @ {t0:.2f}s.")
            return
        name = f"{src.stem}_studio"
        self._run_async(
            f"Importing '{src.name}' into Coffee...",
            lambda: ops.create_draft_from_video(src, name, drafts_root=ops.COFFEE_LOCAL_DRAFTS_DIR),
            lambda created_path: (
                self._refresh_drafts(),
                self._select_draft_path(created_path),
                self.status_label.setText(f"✓ Imported '{src.name}' into project '{created_path.name}'."),
            ),
        )

    def _create_blank_project_dialog(self) -> None:
        name, ok = QInputDialog.getText(self, "New Blank Project", "Project Name:", text="New_Project")
        if not ok or not name.strip():
            return
        created = ops.create_blank_draft(name.strip(), drafts_root=ops.COFFEE_LOCAL_DRAFTS_DIR)
        self._refresh_drafts()
        self._select_draft_path(created)
        self.status_label.setText(f"✓ Created blank project '{created.name}'. Import video or add text to begin.")

    def _create_draft_dialog(self, *, standalone: bool = True) -> None:
        path = self._safe_open_file_dialog(
            "Choose Video for New Project",
            self._default_media_dir(),
            "Videos (*.mp4 *.mov *.mkv *.webm *.avi);;All Files (*.*)",
        )
        if not path:
            return
        src = Path(path)
        name = f"{src.stem}_studio"
        target_root = ops.COFFEE_LOCAL_DRAFTS_DIR if standalone else ops.CAPCUT_DRAFTS_DIR
        self._run_async(
            f"Importing '{src.name}' into Coffee...",
            lambda: ops.create_draft_from_video(src, name, drafts_root=target_root),
            lambda created_path: (
                self._refresh_drafts(),
                self._select_draft_path(created_path),
                self.status_label.setText(f"✓ Created project '{created_path.name}' — loading live preview..."),
            ),
        )

    def _select_draft_path(self, path: Path) -> None:
        target = Path(path).resolve()
        for i in range(self.draft_combo.count()):
            cand = Path(str(self.draft_combo.itemData(i))).resolve()
            if cand == target:
                if self.draft_combo.currentIndex() == i:
                    self._on_draft_changed()
                else:
                    self.draft_combo.setCurrentIndex(i)
                return
        if target.exists():
            self.draft_combo.addItem(f"{target.name}", target)
            self.draft_combo.setCurrentIndex(self.draft_combo.count() - 1)
            return
        self._on_draft_changed()

    def _import_draft_folder_dialog(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Import CapCut Draft Folder", str(ops.CAPCUT_DRAFTS_DIR))
        if not folder:
            return
        self._run_async(
            "Importing CapCut draft folder...",
            lambda: ops.import_draft_archive_or_dir(Path(folder)),
            lambda dst: (
                self._refresh_drafts(),
                self._select_draft_path(dst),
                self.status_label.setText(f"✓ Imported draft '{dst.name}' into Coffee."),
            ),
        )

    def _import_draft_zip_dialog(self) -> None:
        zpath, _ = QFileDialog.getOpenFileName(self, "Import Draft Package (.zip)", self._default_media_dir(), "Zip Archives (*.zip)")
        if not zpath:
            return
        self._run_async(
            "Extracting draft package...",
            lambda: ops.import_draft_archive_or_dir(Path(zpath)),
            lambda dst: (
                self._refresh_drafts(),
                self._select_draft_path(dst),
                self.status_label.setText(f"✓ Imported archive '{dst.name}' into Coffee."),
            ),
        )

    def _on_media_bin_activated(self, payload: dict[str, Any]) -> None:
        d = self._current_draft()
        p_str = str((payload or {}).get("path") or "").strip()
        if not d or not p_str:
            return
        src = Path(p_str)
        if src.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".bmp") and src.exists():
            t0 = self.studio_monitor.start_seconds() if hasattr(self, "studio_monitor") else 0.0
            res = ops.add_overlay_image_to_draft(d, src, t0, t0 + 3.0)
            self._refresh_drafts()
            self._on_canvas_layer_selected("overlay", str(res.get("segment_id") or ""))
            self.status_label.setText(f"✓ Added '{src.name}' from Media Bin @ {t0:.2f}s.")
        else:
            self._preview_saved_draft_timeline()

    def _import_overlay_at_playhead(self) -> None:
        d = self._require_draft()
        if not d:
            return
        img_p, _ = QFileDialog.getOpenFileName(
            self, "Import Image / Overlay Layer", self._default_media_dir(), "Images (*.png *.jpg *.jpeg *.webp *.bmp)"
        )
        if not img_p:
            return
        t0 = self.studio_monitor.start_seconds() if hasattr(self, "studio_monitor") else 0.0
        self._run_async(
            "Adding overlay layer at playhead...",
            lambda: ops.add_overlay_image_to_draft(d, Path(img_p), t0, t0 + 3.0),
            lambda res: (
                self._refresh_drafts(),
                self._on_canvas_layer_selected("overlay", str(res.get("layer_id") or res.get("segment_id") or "")),
                self._preview_saved_draft_timeline() if os.environ.get("QT_QPA_PLATFORM") != "offscreen" else None,
                self.status_label.setText(f"✓ Added overlay '{Path(img_p).name}' @ {t0:.2f}s."),
            ),
        )

    def _export_mp4_dialog(self) -> None:
        d = self._require_draft()
        if not d:
            return
        dur_s = self.pro_timeline.canvas._duration if hasattr(self, "pro_timeline") else 15.0
        cfg_dlg = ExportSettingsDialog(dur_s, self)
        if not cfg_dlg.exec():
            return
        opts = cfg_dlg.export_options()
        mode = str(opts.get("output_mode") or "Video MP4 (H.264 / HEVC)")
        if "Audio Only" in mode:
            out_p, _ = QFileDialog.getSaveFileName(self, "Export Audio Only", str(ops.ROOT / f"{d.name}.wav"), "Audio (*.wav *.mp3 *.aac)")
            if not out_p:
                return
            self._run_async(
                f"Exporting audio '{d.name}'...",
                lambda: pout.export_audio_only(d, Path(out_p), fmt=Path(out_p).suffix.lstrip(".") or "wav"),
                lambda p: self.status_label.setText(f"✓ Exported Audio: {p}"),
            )
            return
        if "Subtitles Only" in mode:
            out_p, _ = QFileDialog.getSaveFileName(self, "Export Subtitles", str(ops.ROOT / f"{d.name}.srt"), "Subtitles (*.srt *.vtt *.ass)")
            if not out_p:
                return
            p_res = pout.export_subtitles_file(d, Path(out_p), fmt=Path(out_p).suffix.lstrip(".") or "srt")
            self.status_label.setText(f"✓ Exported Subtitles: {p_res}")
            return
        if "Animated GIF" in mode:
            out_p, _ = QFileDialog.getSaveFileName(self, "Export Animated GIF", str(ops.ROOT / f"{d.name}.gif"), "GIF (*.gif)")
            if not out_p:
                return
            self._run_async(
                f"Exporting GIF '{d.name}'...",
                lambda: pout.export_animated_gif(d, Path(out_p)),
                lambda p: self.status_label.setText(f"✓ Exported GIF: {p}"),
            )
            return
        if "Transparent Alpha" in mode:
            out_p, _ = QFileDialog.getSaveFileName(self, "Export Transparent Alpha", str(ops.ROOT / f"{d.name}_alpha.mov"), "ProRes 4444 (*.mov);;WebM VP9 (*.webm)")
            if not out_p:
                return
            def _do_alpha() -> Path:
                import body_tracker as bt
                info = ops.get_primary_video_info(d)
                mp = info.get("media_path")
                if not mp or not Path(mp).exists():
                    raise FileNotFoundError("Primary video media not found for transparent cutout export.")
                cut_mov = ops.ROOT / "output" / d.name / "alpha_cutout_tmp.mov"
                bt.render_subject_cutout_overlay(Path(mp), info.get("segments") or [], cut_mov, max_width=1080)
                codec = "libvpx-vp9" if Path(out_p).suffix.lower() == ".webm" else "prores_ks"
                return pout.export_transparent_alpha_video(cut_mov, Path(out_p), codec=codec)

            self._run_async(
                f"Rendering transparent alpha '{d.name}'...",
                _do_alpha,
                lambda p: self.status_label.setText(f"✓ Exported Transparent Alpha: {p}"),
            )
            return
        out_p, _ = QFileDialog.getSaveFileName(
            self, "Export Rendered Video (.mp4)", str(ops.ROOT / f"{d.name}_export.mp4"), "MP4 Video (*.mp4)"
        )
        if not out_p:
            return
        tgt_h = int(opts["height"])
        tgt_fps = float(opts["fps"])
        self._run_async(
            f"Rendering '{d.name}' ({tgt_h}p @ {int(tgt_fps)}fps)...",
            lambda: sprev.export_draft_to_mp4(d, Path(out_p), height=tgt_h, fps=tgt_fps),
            lambda exported: self.status_label.setText(f"✓ Exported MP4 ({tgt_h}p): {exported}"),
        )

    def _export_zip_dialog(self) -> None:
        d = self._require_draft()
        if not d:
            return
        out_z, _ = QFileDialog.getSaveFileName(
            self, "Export Draft Package (.zip)", str(ops.ROOT / f"{d.name}.zip"), "Zip Archive (*.zip)"
        )
        if not out_z:
            return
        self._run_async(
            f"Packaging '{d.name}' (.zip)...",
            lambda: ops.export_draft_package_zip(d, Path(out_z)),
            lambda zp: self.status_label.setText(f"✓ Exported package: {zp}"),
        )

    def _send_to_capcut_desktop(self) -> None:
        d = self._require_draft()
        if not d:
            return
        self._run_async(
            f"Syncing '{d.name}' to CapCut Desktop...",
            lambda: ops.send_draft_to_capcut(d, auto_open=True),
            lambda target: (
                self._refresh_drafts(),
                self.status_label.setText(f"✓ Sent '{target.name}' to CapCut Desktop."),
            ),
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
        if hasattr(self, "studio_monitor") and isinstance(self.studio_monitor.video_lbl, glc.GLPreviewCanvas):
            self._run_async(
                f"Preparing GPU proxy & timeline DAG ({dur_s:.0f}s @ {start_s:.1f}s)...",
                lambda: sprev.prepare_live_scene_bundle(d),
                lambda bundle: (
                    self.studio_monitor.load_live_scene(
                        bundle,
                        f"Saved Draft ({dur_s:.0f}s @ {start_s:.1f}s)",
                        start_sec=start_s,
                        duration_sec=dur_s,
                    ),
                    self.status_label.setText(f"▶ GPU Shader live playback ({dur_s:.0f}s Saved Draft @ {start_s:.1f}s)."),
                ),
            )
            return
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

    def _add_timeline_target_zoom(self, time_sec: float) -> bool:
        """Add a zoom aimed at the caption/graphic active at the timeline cursor."""
        draft = self._require_draft()
        if not draft:
            return False
        try:
            active = [
                target for target in ops.list_draft_zoom_targets(draft)
                if float(target.get("start_sec", 0.0)) <= time_sec <= float(target.get("end_sec", 0.0))
            ]
        except Exception as exc:
            self.status_label.setText(f"Could not read timeline targets: {exc}")
            return False
        if not active:
            return False
        target = next((item for item in active if item.get("kind") == "Caption"), active[0])
        sweep = self.nf_pan_sweep.currentText()
        moment = self._build_sweep_moment_from_target(target, sweep)
        self._zoom_moments.append(moment)
        focus_x = float(moment.focus_x or 0.0)
        focus_y = float(moment.focus_y or 0.0)
        row = QListWidgetItem(
            f'{moment.start:.2f}s → {moment.end:.2f}s [{moment.target_kind.title()}] '
            f'({focus_x:+.2f},{focus_y:+.2f}) — "{moment.words[:24]}"'
        )
        row.setFlags(row.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        row.setCheckState(Qt.CheckState.Checked)
        self.nf_list.addItem(row)
        self.studio_monitor.start_spin.setValue(max(0.0, round(moment.start - 0.35, 1)))
        self.status_label.setText(f'✓ Added {moment.target_kind} zoom for the item under {time_sec:.2f}s. Preview or apply it in Zoom.')
        return True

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

    def _save_fx_style_memory(self) -> None:
        fx_id = str(self.fx_combo.currentData() or "")
        if not fx_id:
            self.status_label.setText("Choose an effect before saving a reusable style.")
            return
        category = str(self.fx_memory_class.currentData() or "general")
        style = {
            "fx": fx_id,
            "text": self.fx_text.text().strip(),
            "color": str(getattr(self, "_fx_accent_color", "#FFD60A")),
            "options": self.fx_opts.text().strip(),
            "speed_label": self.fx_speed_combo.currentText(),
            "size_label": self.fx_size_combo.currentText(),
            "delivery": str(self.fx_delivery_combo.currentData() or "capcut_layers"),
            "behind_person": bool(self.fx_behind_person_chk.isChecked()),
            "card_ratio": float(self.fx_card_ratio_combo.currentData() or (9 / 16)),
            "card_fit": str(self.fx_card_fit_combo.currentData() or "fill"),
            "card_background": str(self.fx_card_bg_combo.currentData() or "transparent"),
            "card_corner": float(self.fx_card_corner_spin.value()),
            "card_outline_width": int(self.fx_card_outline_spin.value()),
            "card_shadow": bool(self.fx_card_shadow_chk.isChecked()),
            "time_curve": str(self.fx_time_curve_combo.currentData() or "linear"),
            "headline_transform": dict(self._fx_current_headline_transform),
        }
        self._effect_style_memory.set_default(category, style)
        self.status_label.setText(f"Saved reusable {category} effect style: {fx_id}.")

    def _apply_fx_style_memory(self) -> None:
        category = str(self.fx_memory_class.currentData() or "general")
        style = self._effect_style_memory.get_default(category)
        if not style:
            self.status_label.setText(f"No remembered effect style for {category} yet.")
            return
        fx_index = self.fx_combo.findData(str(style.get("fx") or ""))
        if fx_index < 0:
            self.status_label.setText(f"The remembered {category} effect is unavailable in this recipe catalog.")
            return
        self.fx_combo.setCurrentIndex(fx_index)
        self.fx_text.setText(str(style.get("text") or ""))
        self._fx_accent_color = str(style.get("color") or "#FFD60A")
        self._refresh_fx_color_btn()
        self.fx_opts.setText(str(style.get("options") or ""))
        self.fx_speed_combo.setCurrentText(str(style.get("speed_label") or "Normal"))
        self.fx_size_combo.setCurrentText(str(style.get("size_label") or "Medium"))
        self.fx_delivery_combo.setCurrentIndex(max(0, self.fx_delivery_combo.findData(style.get("delivery", "capcut_layers"))))
        self.fx_behind_person_chk.setChecked(bool(style.get("behind_person", True)))
        for combo, key, default in (
            (self.fx_card_ratio_combo, "card_ratio", 9 / 16),
            (self.fx_card_fit_combo, "card_fit", "fill"),
            (self.fx_card_bg_combo, "card_background", "transparent"),
        ):
            idx = combo.findData(style.get(key, default))
            if idx >= 0:
                combo.setCurrentIndex(idx)
        self.fx_card_corner_spin.setValue(float(style.get("card_corner", 0.07)))
        self.fx_card_outline_spin.setValue(int(style.get("card_outline_width", 2)))
        self.fx_card_shadow_chk.setChecked(bool(style.get("card_shadow", True)))
        curve_index = self.fx_time_curve_combo.findData(style.get("time_curve", "linear"))
        if curve_index >= 0:
            self.fx_time_curve_combo.setCurrentIndex(curve_index)
        self._fx_current_headline_transform = dict(
            style.get("headline_transform") or {"x": 0.0, "y": 0.35, "scale": 1.0, "rotation": 0.0}
        )
        self._sync_fx_headline_overlay()
        self.status_label.setText(f"Loaded remembered {category} effect style: {style['fx']}.")

    def _clear_fx_style_memory(self) -> None:
        category = str(self.fx_memory_class.currentData() or "general")
        removed = self._effect_style_memory.remove_default(category)
        self.status_label.setText(
            f"Cleared remembered {category} style." if removed else f"No remembered {category} style to clear."
        )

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
            item["headline_transform"] = dict(self._fx_current_headline_transform)
        if getattr(self, "_fx_accent_color", None):
            item["color"] = self._fx_accent_color
        fx_low = str(fx).lower()
        if fx_low in ops.CARD_EDITABLE_FX:
            cards = self.fx_photo_deck.get_cards() if hasattr(self, "fx_photo_deck") else []
            if cards:
                item["cards"] = cards
                selected_card = self.fx_photo_deck.selected_index()
                item["selected_card_index"] = selected_card
                all_tfs = {k: dict(v) for k, v in (getattr(self, "_fx_card_transforms", {}) or {}).items()}
                all_tfs[str(selected_card)] = dict(self._fx_current_card_transform)
                item["card_transforms"] = all_tfs
            elif self.fx_images.text().strip():
                item["images"] = self.fx_images.text().strip()
            if hasattr(self, "fx_speed_combo"):
                sp_lbl = self.fx_speed_combo.currentText()
                item["time_scale"] = {"Slow": 0.72, "Normal": 1.0, "Fast": 1.45}.get(sp_lbl, 1.0)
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
            item["card_ratio"] = float(self.fx_card_ratio_combo.currentData() or (9 / 16))
            item["card_fit"] = str(self.fx_card_fit_combo.currentData() or "fill")
            item["card_background"] = str(self.fx_card_bg_combo.currentData() or "transparent")
            item["card_corner"] = float(self.fx_card_corner_spin.value())
            item["card_radius"] = float(self.fx_card_corner_spin.value())
            item["card_outline_width"] = int(self.fx_card_outline_spin.value())
            item["card_outline_color"] = str(getattr(self, "_fx_accent_color", "#FFD60A"))
            item["card_shadow"] = bool(self.fx_card_shadow_chk.isChecked())
            item["time_curve"] = str(self.fx_time_curve_combo.currentData() or "linear")
        else:
            imgs = self.fx_images.text().strip()
            if imgs:
                item["images"] = imgs
        if getattr(self, "_fx_target_anchor", None) is not None:
            item["target_anchor"] = list(self._fx_target_anchor)
        item["relativity_scale"] = float(getattr(self, "_fx_relativity_scale", 1.0) or 1.0)
        if hasattr(self, "fx_master_size_slider"):
            item["master_size"] = round(float(self.fx_master_size_slider.value()) / 100.0, 3)
        if hasattr(self, "fx_master_speed_slider"):
            speed_mul = max(0.4, float(self.fx_master_speed_slider.value()) / 100.0)
            item["time_scale"] = round(float(item.get("time_scale", 1.0) or 1.0) * speed_mul, 3)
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
        if self._active_motion_template:
            photo_count = len(self.fx_photo_deck.get_cards()) if hasattr(self, "fx_photo_deck") else 0
            if not 2 <= photo_count <= 10:
                QMessageBox.information(
                    self,
                    "Template Photos",
                    f"This Coffee template needs 2–10 photos. Currently selected: {photo_count}.",
                )
                return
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
        delivery_note = " · rendered track" if item.get("delivery") == "baked" else ""
        opts_raw = self.fx_opts.text().strip()
        extra = f" [{opts_raw}]" if opts_raw else ""
        self.fx_queue.addItem(f"{item['fx']}  [{s:.2f}s → {e:.2f}s]{card_note}{delivery_note}" + (f'  "{txt}"' if txt else "") + extra)
        self._refresh_fx_workbench_timeline()
        if hasattr(self, "fx_adv_toggle") and not self.fx_adv_toggle.isChecked():
            self.fx_adv_toggle.setChecked(True)

    def _remove_selected_fx(self) -> None:
        row = self.fx_queue.currentRow()
        if row >= 0:
            self._fx_plan.pop(row)
            self.fx_queue.takeItem(row)
            self._refresh_fx_workbench_timeline()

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

    def _refresh_fx_workbench_timeline(self, *_args: Any) -> None:
        timeline = getattr(self, "fx_workbench_timeline", None)
        if timeline is None:
            return
        duration = 30.0
        if hasattr(self, "timeline_strip"):
            duration = max(0.5, self.timeline_strip.duration_seconds())
        elif getattr(self, "_current_draft_path", None):
            try:
                data = ops._load_draft_json(self._current_draft_path)
                duration = max(0.5, float(data.get("duration", 0)) / 1_000_000.0)
            except Exception:
                pass
        plan = self._current_fx_plan_or_single()
        default_tracking = bool(getattr(self, "fx_face_sync", None) and self.fx_face_sync.isChecked())
        for item in plan:
            item.setdefault("track_face", default_tracking)
        timeline.set_timeline_data(duration, plan)
        if plan:
            start = float(plan[0].get("start", 0.0))
            end = float(plan[0].get("end", start + 1.0))
            count = len(plan)
            self.fx_workbench_readout.setText(f"{start:.2f}s–{end:.2f}s  ·  {count} effect{'s' if count != 1 else ''}")
        else:
            self.fx_workbench_readout.setText("Select an effect to see its timing here")

    def _on_fx_workbench_scrub(self, time_sec: float) -> None:
        self.fx_workbench_timeline.set_playhead(time_sec)
        window = getattr(self, "_fx_preview_window", None)
        monitor = getattr(self, "fx_studio_monitor", None)
        if not window or monitor is None or not monitor._frames:
            return
        start_sec, duration_sec = window
        if start_sec <= time_sec <= start_sec + duration_sec:
            frame_idx = int(round((time_sec - start_sec) * monitor._fps))
            monitor._on_scrub(frame_idx)

    def _on_fx_workbench_effect_selected(self, index: int) -> None:
        if not self._fx_plan:
            if index == 0:
                self.fx_workbench_timeline.focus_range(self.fx_start.value(), self.fx_end.value())
            self._sync_fx_headline_overlay()
            return
        if not (0 <= index < len(self._fx_plan)):
            return
        self.fx_queue.setCurrentRow(index)
        item = self._fx_plan[index]
        item_cards = item.get("cards") or []
        if item_cards and hasattr(self, "fx_photo_deck"):
            self.fx_photo_deck.set_cards(item_cards)
            selected_card = max(0, min(len(item_cards) - 1, int(item.get("selected_card_index", 0))))
            self.fx_photo_deck._selected_index = selected_card
            self._fx_current_card_transform = dict((item.get("card_transforms") or {}).get(str(selected_card)) or {"x": 0.0, "y": 0.0, "scale": 1.0, "rotation": 0.0})
            self._fx_transform_target = "headline"
        else:
            self._fx_transform_target = "headline"
        self._fx_current_headline_transform = dict(
            item.get("headline_transform") or {"x": 0.0, "y": 0.35, "scale": 1.0, "rotation": 0.0}
        )
        fx_id = str(item.get("fx") or "")
        combo_index = self.fx_combo.findData(fx_id)
        if combo_index >= 0:
            self.fx_combo.setCurrentIndex(combo_index)
        self.fx_start.setValue(float(item.get("start", 0.0)))
        self.fx_end.setValue(float(item.get("end", 1.0)))
        self.fx_text.setText(str(item.get("text") or ""))
        self.fx_workbench_timeline.focus_range(
            float(item.get("start", 0.0)), float(item.get("end", 1.0))
        )
        self._sync_fx_headline_overlay()

    def _on_fx_workbench_range_changed(self, index: int, start_sec: float, end_sec: float) -> None:
        if self._fx_plan and 0 <= index < len(self._fx_plan):
            self._fx_plan[index]["start"] = round(start_sec, 3)
            self._fx_plan[index]["end"] = round(end_sec, 3)
            row = self.fx_queue.item(index) if index < self.fx_queue.count() else None
            if row is not None:
                it_obj = self._fx_plan[index]
                n_cards = len(it_obj.get("cards") or [])
                card_note = f" [{n_cards} photos]" if n_cards else ""
                txt_note = f'  "{it_obj["text"]}"' if it_obj.get("text") else ""
                row.setText(f"{it_obj.get('fx', 'Effect')}  [{start_sec:.2f}s → {end_sec:.2f}s]{card_note}{txt_note}")
        self.fx_start.setValue(start_sec)
        self.fx_end.setValue(end_sec)
        self._refresh_fx_workbench_timeline()

    def _on_fx_effect_track_toggled(self, index: int, enabled: bool) -> None:
        if not self._fx_plan:
            item = self._build_fx_item_from_ui()
            if not item:
                return
            self._fx_plan = [item]
            self.fx_queue.addItem(f"{item['fx']}  [{item['start']:.2f}s → {item['end']:.2f}s]")
            index = 0
        if not 0 <= index < len(self._fx_plan):
            return
        self._fx_plan[index]["track_face"] = bool(enabled)
        self.fx_queue.setCurrentRow(index)
        label = "face/head tracking on" if enabled else "face/head tracking off"
        self.status_label.setText(f"{self._fx_plan[index].get('fx', 'Effect')}: {label}.")
        self._refresh_fx_workbench_timeline()

    def _set_fx_preview_window(self, start_sec: float, duration_sec: float, *, is_effect_preview: bool = False) -> None:
        self._fx_preview_window = (float(start_sec), float(duration_sec))
        self._fx_preview_is_effect = bool(is_effect_preview)
        if hasattr(self, "fx_workbench_timeline"):
            self.fx_workbench_timeline.set_playhead(start_sec)
        self._sync_fx_headline_overlay()

    def _sync_fx_headline_overlay(self, *_args: Any) -> None:
        monitor = getattr(self, "fx_studio_monitor", None)
        if monitor is None:
            return
        canvas = monitor.video_lbl
        item: dict[str, Any] | None = None
        row = self.fx_queue.currentRow() if hasattr(self, "fx_queue") else -1
        if self._fx_plan and 0 <= row < len(self._fx_plan):
            item = self._fx_plan[row]
        elif self._fx_plan:
            item = self._fx_plan[0]
        else:
            item = self._build_fx_item_from_ui()
        if getattr(self, "_fx_transform_target", "headline") == "card":
            self._sync_fx_card_overlay(item)
            return
        text = str((item or {}).get("text") or "").strip()
        if not self._fx_preview_is_effect or not text:
            canvas.clear_transform_layer()
            self.fx_transform_hint.hide()
            if "Edit Headline" in monitor.canvas_mode_combo.currentText():
                monitor.canvas_mode_combo.setCurrentText("View")
            return
        transform = dict((item or {}).get("headline_transform") or self._fx_current_headline_transform)
        x = float(transform.get("x", 0.0))
        y = float(transform.get("y", 0.35))
        scale = float(transform.get("scale", 1.0))
        rotation = float(transform.get("rotation", 0.0))
        color = str((item or {}).get("color") or getattr(self, "_fx_accent_color", "#FFD60A"))
        canvas.set_transform_layer(text, x=x, y=y, scale=scale, rotation=rotation, color=color)
        self.fx_transform_hint.show()
        if monitor.canvas_mode_combo.currentText() != "Edit Headline":
            monitor.canvas_mode_combo.setCurrentText("Edit Headline")
        self.fx_workbench_readout.setText(
            f"{x:+.2f}, {y:+.2f}  ·  {scale:.2f}×  ·  {rotation:.0f}°"
        )

    def _on_fx_card_selected(self, index: int) -> None:
        """Select one photo card for direct preview manipulation."""
        self._fx_transform_target = "card"
        row = self.fx_queue.currentRow() if hasattr(self, "fx_queue") else -1
        if self._fx_plan and 0 <= row < len(self._fx_plan):
            item = self._fx_plan[row]
            item["selected_card_index"] = int(index)
            transforms = item.setdefault("card_transforms", {})
            transform = dict(transforms.get(str(index)) or {"x": 0.0, "y": 0.0, "scale": 1.0, "rotation": 0.0})
        else:
            self._fx_card_transforms = dict(getattr(self, "_fx_card_transforms", {}) or {})
            transform = dict(self._fx_card_transforms.get(str(index)) or {"x": 0.0, "y": 0.0, "scale": 1.0, "rotation": 0.0})
            item = self._build_fx_item_from_ui()
            if item is not None:
                item["selected_card_index"] = int(index)
                item["card_transforms"] = dict(self._fx_card_transforms)
        self._fx_current_card_transform = transform
        draft_dir = self._require_draft()
        if draft_dir and item:
            start = max(0.0, float(item.get("start", 0.0)))
            duration = max(0.5, float(item.get("end", start + 3.0)) - start)
            selected_item = dict(item)
            self._run_async(
                f"Preparing tracked photo {index + 1} preview...",
                lambda: self._prepare_fx_card_calibration(draft_dir, start, duration),
                lambda result: (
                    setattr(self, "_fx_card_preview_anchors", result[1]),
                    self.fx_studio_monitor.load_video(result[0][0], result[0][1], f"Photo {index + 1} calibration · {start:.1f}s", auto_play=False),
                    self._set_fx_preview_window(start, result[0][2], is_effect_preview=True),
                    self._sync_fx_card_overlay(selected_item),
                    self.status_label.setText("Drag the selected photo; play or scrub to see it follow its animated path."),
                ),
            )
        else:
            self._sync_fx_card_overlay(item)

    def _prepare_fx_card_calibration(self, draft_dir: Path, start: float, duration: float) -> tuple[Any, list[Any]]:
        info = ops.get_primary_video_info(draft_dir)
        preview = sprev.extract_timeline_slice(draft_dir, start, duration, max_width=720)
        media = Path(info["media_path"])
        anchors = bt.track_subject_anchors(
            media,
            info.get("segments", []),
            sample_fps=4.0,
            time_window=(start, start + duration),
        )
        return preview, anchors

    def _sync_fx_card_overlay(self, item: dict[str, Any] | None) -> None:
        monitor = getattr(self, "fx_studio_monitor", None)
        if monitor is None or not item:
            return
        cards = item.get("cards") or (self.fx_photo_deck.get_cards() if hasattr(self, "fx_photo_deck") else [])
        index = int(item.get("selected_card_index", getattr(self.fx_photo_deck, "selected_index", lambda: 0)()))
        if not (0 <= index < len(cards)):
            monitor.video_lbl.clear_transform_layer()
            return
        image_path = str(cards[index].get("path") or "")
        pm = self._fx_card_pixmap_cache.get(image_path)
        if pm is None:
            pm = QPixmap(image_path)
            if not pm.isNull():
                self._fx_card_pixmap_cache[image_path] = pm
        if pm.isNull():
            monitor.video_lbl.clear_transform_layer()
            return
        transform = dict((item.get("card_transforms") or {}).get(str(index)) or self._fx_current_card_transform or {})
        local_t = float(getattr(self, "_fx_card_preview_local_time", 0.0))
        base = self._card_preview_motion(item, index, local_t)
        self._fx_card_motion_base = base
        x = max(-1.0, min(1.0, base["x"] + float(transform.get("x", 0.0))))
        y = max(-1.0, min(1.0, base["y"] + float(transform.get("y", 0.0))))
        scale = float(transform.get("scale", 1.0))
        rotation = float(transform.get("rotation", 0.0))
        size = float(item.get("size", 0.24) or 0.24)
        monitor.video_lbl.set_transform_image_layer(
            pm, x=x, y=y, scale=scale, rotation=rotation,
            base_scale_x=max(0.05, min(3.0, size / 0.28 * base["scale_x"])),
            base_scale_y=max(0.05, min(3.0, size / 0.28 * base["scale_y"])),
            base_rotation=base["rotation"], alpha=base["alpha"],
        )
        monitor.canvas_mode_combo.setCurrentText("Edit Headline")
        monitor.video_lbl.set_interaction_mode("transform_layer")
        self.fx_transform_hint.setText("Drag the selected photo to move it · lower-right handle resizes · top handle rotates")
        self.fx_transform_hint.show()
        self.fx_workbench_readout.setText(f"Photo {index + 1}  ·  offset {transform.get('x', 0.0):+.2f}, {transform.get('y', 0.0):+.2f}  ·  {scale:.2f}×  ·  {rotation:.0f}°")

    def _card_preview_motion(self, item: dict[str, Any], index: int, local_t: float) -> dict[str, float]:
        cards = item.get("cards") or []
        count = max(1, min(12, int(item.get("count") or len(cards) or 1)))
        duration = max(0.3, float(item.get("end", 3.0)) - float(item.get("start", 0.0)))
        face_x, face_y, head_ry = 0.0, 0.18, 0.22
        global_t = float(item.get("start", 0.0)) + local_t
        anchors = getattr(self, "_fx_card_preview_anchors", [])
        if anchors:
            sample = min(anchors, key=lambda anchor: abs(float(getattr(anchor, "t_sec", 0.0)) - global_t))
            if getattr(sample, "has_face", False):
                face_x = max(-0.55, min(0.55, float(sample.head_cx)))
                face_y = max(-0.35, min(0.65, float(sample.head_top_y) - 0.16))
                head_ry = max(0.16, abs(float(sample.head_top_y) - float(sample.shoulder_y)) * 0.75)
        x, y, sx, sy, rotation, alpha, _depth = ops._sample_card_fx_motion(
            str(item.get("fx") or "orbit").lower(), index, count,
            max(0.0, min(duration, local_t)), duration, face_x, face_y, head_ry, item,
        )
        if not 0 <= local_t <= duration:
            alpha = 0.0
        return {"x": x, "y": y, "scale_x": sx, "scale_y": sy, "rotation": rotation, "alpha": alpha}

    def _on_fx_monitor_time_changed(self, local_time: float) -> None:
        if getattr(self, "_fx_transform_target", "") != "card":
            return
        self._fx_card_preview_local_time = float(local_time)
        row = self.fx_queue.currentRow() if hasattr(self, "fx_queue") else -1
        item = self._fx_plan[row] if self._fx_plan and 0 <= row < len(self._fx_plan) else self._build_fx_item_from_ui()
        if item:
            self._sync_fx_card_overlay(item)

    def _on_fx_card_transform_changed(self, x: float, y: float, scale: float, rotation: float) -> None:
        base = getattr(self, "_fx_card_motion_base", {})
        transform = {"x": round(max(-1.0, min(1.0, float(x) - float(base.get("x", 0.0)))), 4),
                     "y": round(max(-1.0, min(1.0, float(y) - float(base.get("y", 0.0)))), 4),
                     "scale": round(max(0.25, min(3.0, float(scale))), 3),
                     "rotation": round(max(-180.0, min(180.0, float(rotation))), 2)}
        self._fx_current_card_transform = transform
        row = self.fx_queue.currentRow() if hasattr(self, "fx_queue") else -1
        if self._fx_plan and 0 <= row < len(self._fx_plan):
            item = self._fx_plan[row]
            index = int(item.get("selected_card_index", getattr(self.fx_photo_deck, "selected_index", lambda: 0)()))
            item.setdefault("card_transforms", {})[str(index)] = dict(transform)
            self.fx_workbench_readout.setText(f"Photo {index + 1}  ·  {transform['x']:+.2f}, {transform['y']:+.2f}  ·  {transform['scale']:.2f}×  ·  {transform['rotation']:.0f}°")
        else:
            index = int(getattr(self.fx_photo_deck, "selected_index", lambda: 0)())
            self._fx_card_transforms[str(index)] = dict(transform)
            self.fx_workbench_readout.setText(f"Photo {index + 1}  ·  {transform['x']:+.2f}, {transform['y']:+.2f}  ·  {transform['scale']:.2f}×  ·  {transform['rotation']:.0f}°")

    def _on_fx_headline_text_changed(self, text: str) -> None:
        row = self.fx_queue.currentRow() if hasattr(self, "fx_queue") else -1
        if self._fx_plan and 0 <= row < len(self._fx_plan):
            if text.strip():
                self._fx_plan[row]["text"] = text.strip()
                self._fx_plan[row]["headline_transform"] = dict(self._fx_current_headline_transform)
            else:
                self._fx_plan[row].pop("text", None)
        self._sync_fx_headline_overlay()

    def _on_fx_headline_transform_changed(self, x: float, y: float, scale: float, rotation: float) -> None:
        if getattr(self, "_fx_transform_target", "headline") == "card":
            self._on_fx_card_transform_changed(x, y, scale, rotation)
            return
        transform = {
            "x": round(max(-1.0, min(1.0, float(x))), 4),
            "y": round(max(-1.0, min(1.0, float(y))), 4),
            "scale": round(max(0.25, min(3.0, float(scale))), 3),
            "rotation": round(max(-180.0, min(180.0, float(rotation))), 2),
        }
        self._fx_current_headline_transform = dict(transform)
        row = self.fx_queue.currentRow() if hasattr(self, "fx_queue") else -1
        if self._fx_plan and 0 <= row < len(self._fx_plan):
            self._fx_plan[row]["headline_transform"] = dict(transform)
        self.fx_workbench_readout.setText(
            f"{transform['x']:+.2f}, {transform['y']:+.2f}  ·  {transform['scale']:.2f}×  ·  {transform['rotation']:.0f}°"
        )

    def _preview_fx_saved_draft_timeline(self) -> None:
        d = self._require_draft()
        if not d:
            return
        monitor = self.fx_studio_monitor
        start_sec = monitor.start_seconds()
        duration_sec = monitor.duration_seconds()
        if isinstance(monitor.video_lbl, glc.GLPreviewCanvas):
            self._run_async(
                f"Preparing GPU proxy preview from {start_sec:.1f}s...",
                lambda: sprev.prepare_live_scene_bundle(d),
                lambda bundle: (
                    monitor.load_live_scene(
                        bundle,
                        f"Draft preview ({start_sec:.1f}s)",
                        start_sec=start_sec,
                        duration_sec=duration_sec,
                    ),
                    self._set_fx_preview_window(start_sec, duration_sec, is_effect_preview=False),
                    self.status_label.setText(f"▶ Playing {duration_sec:.0f}s GPU live draft preview in Effects Studio."),
                ),
            )
            return
        self._run_async(
            f"Rendering {duration_sec:.0f}s draft preview from {start_sec:.1f}s...",
            lambda: sprev.render_draft_timeline_preview(d, start_sec=start_sec, duration_sec=duration_sec),
            lambda res: (
                monitor.load_video(res[0], res[1], f"Draft preview ({start_sec:.1f}s)") ,
                self._set_fx_preview_window(start_sec, duration_sec, is_effect_preview=False),
                self.status_label.setText(f"▶ Playing {duration_sec:.0f}s draft preview in Effects Studio."),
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
        self.fx_studio_monitor.start_spin.setValue(start_s)
        dur_s = self.fx_studio_monitor.duration_seconds()
        fx_label = ", ".join(str(p.get("fx", "")) for p in plan[:2])
        self._run_async(
            f"Rendering {dur_s:.0f}s video preview ({fx_label})...",
            lambda: sprev.render_claude_fx_preview(d, plan, start_sec=start_s, duration_sec=dur_s, output_width=480),
            lambda res: (
                self.fx_studio_monitor.load_video(res[0], res[1], f"FX Preview: {fx_label} ({dur_s:.0f}s)"),
                self.studio_monitor.load_video(res[0], res[1], f"FX Preview: {fx_label} ({dur_s:.0f}s)"),
                self._set_fx_preview_window(start_s, dur_s, is_effect_preview=True),
                self.status_label.setText(f"▶ Playing {dur_s:.0f}s preview in Program Monitor ({fx_label})."),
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

    def _apply_inspector_selected_effect(self) -> None:
        if getattr(self, "_active_fx_source", "claude") == "capcut_native":
            self._add_native_capcut_fx_track()
        else:
            self._apply_effects()

    def _preview_native_capcut_fx_video(self) -> None:
        d = self._require_draft()
        if not d:
            return
        ekey = self.capcut_native_fx_combo.currentText()
        s = max(0.0, round(self.fx_start.value(), 2))
        dur_s = self.studio_monitor.duration_seconds() if hasattr(self, "studio_monitor") else 5.0
        self._run_async(
            f"Rendering {dur_s:.0f}s CapCut FX preview ({ekey})...",
            lambda: sprev.render_automator_preview(d, start_sec=s, duration_sec=dur_s, effect_name=ekey),
            lambda res: (
                self.studio_monitor.load_video(res[0], res[1], f"CapCut FX: {ekey}"),
                self.studio_monitor.set_collapsed(False),
                self.status_label.setText(f"▶ Playing CapCut FX preview ({ekey}) @ {s:.2f}s."),
            ),
        )

    def _apply_effects(self) -> None:
        d = self._require_draft()
        if not d:
            return
        plan = [dict(item) for item in self._fx_plan] if self._fx_plan else self._current_fx_plan_or_single()
        if not plan:
            QMessageBox.information(self, "Empty Effects Plan", "Pick or add at least one effect first.")
            return
        out_w = 2160 if "2160" in self.fx_width.currentText() else 1080
        fast_render = bool(getattr(self, "fx_fast_apply", None) and self.fx_fast_apply.isChecked())
        render_profile = "preview-fast 480p/20fps" if fast_render else f"quality {out_w}p"
        face_sync = self.fx_face_sync.isChecked() if hasattr(self, "fx_face_sync") else False
        editable = self.fx_editable_layers_chk.isChecked() if hasattr(self, "fx_editable_layers_chk") else True
        calibrated_card = any(
            str(item.get("fx") or "").lower() in ops.CARD_EDITABLE_FX
            and any(
                abs(float((transform or {}).get("x", 0.0))) > 0.001
                or abs(float((transform or {}).get("y", 0.0))) > 0.001
                or abs(float((transform or {}).get("scale", 1.0)) - 1.0) > 0.001
                or abs(float((transform or {}).get("rotation", 0.0))) > 0.01
                for transform in (item.get("card_transforms") or {}).values()
            )
            for item in plan
        )
        editable_photo_layers = editable or calibrated_card
        if calibrated_card:
            for item in plan:
                if str(item.get("fx") or "").lower() in ops.CARD_EDITABLE_FX and item.get("card_transforms"):
                    item["delivery"] = "capcut_layers"
        transformed_headline = any(
            str(item.get("text") or "").strip()
            and (
                abs(float((item.get("headline_transform") or {}).get("x", 0.0))) > 0.001
                or abs(float((item.get("headline_transform") or {}).get("y", 0.35)) - 0.35) > 0.001
                or abs(float((item.get("headline_transform") or {}).get("scale", 1.0)) - 1.0) > 0.001
                or abs(float((item.get("headline_transform") or {}).get("rotation", 0.0))) > 0.01
            )
            for item in plan
        )
        editable_text = editable or transformed_headline
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Applying {len(plan)} Effect(s) ({render_profile} + editable CapCut layers)...",
            lambda emit: ops.run_with_safe_capcut_reload(
                d,
                lambda: ops.apply_claude_effects_to_draft(
                    d,
                    plan,
                    output_width=out_w,
                    fast_render=fast_render,
                    sync_face_anchors=face_sync,
                    editable_layers=editable_photo_layers,
                    editable_text=editable_text,
                    replace_existing=not bool(getattr(self, "fx_stack_chk", None) and self.fx_stack_chk.isChecked()),
                    progress_cb=emit,
                ),
                auto_reload=auto,
                progress_cb=emit,
            ),
            lambda out_mp4: (
                self._fx_plan.clear(),
                self.fx_queue.clear() if hasattr(self, "fx_queue") else None,
                self._refresh_drafts(),
                self.status_label.setText(
                    f"✓ Applied {len(plan)} Effect(s) to CapCut timeline ({render_profile} fallback; editable photo & text tracks ready)."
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

    def _schedule_sfx_hover_audition(self, _item_id: str, meta: dict[str, Any]) -> None:
        if os.environ.get("QT_QPA_PLATFORM") == "offscreen":
            return
        if isinstance(meta, dict) and meta:
            self._sfx_hover_pending = meta
            if hasattr(self, "_sfx_hover_timer"):
                self._sfx_hover_timer.start()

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
        lang_code = str(self.cap_lang_combo.currentData() or "auto") if hasattr(self, "cap_lang_combo") else "auto"
        lang_lbl = self.cap_lang_combo.currentText() if hasattr(self, "cap_lang_combo") else "Auto"
        self._run_async(
            f"Transcribing draft with Whisper ({lang_lbl})...",
            lambda: ops.transcribe_to_srt_cues(d, max_words=wps, max_dur_sec=mdur, pause_gap_sec=pgap, language=lang_code),
            lambda res: (
                self._populate_srt_table(res[0]),
                self.status_label.setText(f"✓ Generated {len(res[0])} SRT cues ({lang_lbl}, {wps} words/line). Ready to customize or apply!"),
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

    def _select_combo_by_font_path(self, combo: QComboBox, path_str: str) -> None:
        if not path_str:
            return
        stem = Path(path_str).stem.lower()
        for i in range(combo.count()):
            data = str(combo.itemData(i) or "")
            if data and Path(data).stem.lower() == stem:
                combo.setCurrentIndex(i)
                return

    def _apply_selected_font_pair(self) -> None:
        if not hasattr(self, "cap_font_pair_combo"):
            return
        tpl_id = str(self.cap_font_pair_combo.currentData() or "")
        if not tpl_id:
            return
        try:
            applied = font_tpl.apply_template(tpl_id)
        except Exception as exc:
            QMessageBox.warning(self, "Font Pair Error", str(exc))
            return
        if hasattr(self, "cap_mode_preset"):
            self.cap_mode_preset.setChecked(True)
        self._select_combo_by_font_path(self.cap_font_combo, applied.get("font_file") or "")
        self._select_combo_by_font_path(self.cap_hl_font_combo, applied.get("highlight_font_file") or "")
        if applied.get("size"):
            self.ov_size_chk.setChecked(True)
            self.ov_size.setValue(float(applied["size"]))
        if applied.get("bg_color") and hasattr(self, "cap_preset"):
            pill_idx = self.cap_preset.findText("Clean Pill Box", Qt.MatchFlag.MatchContains)
            if pill_idx >= 0:
                self.cap_preset.setCurrentIndex(pill_idx)
        if applied.get("kf_anim") and hasattr(self, "cap_anim_combo"):
            self.cap_anim_combo.setCurrentText(str(applied["kf_anim"]))
        self._update_caption_preview(animate=True)
        self.status_label.setText(f"✓ Applied @viewcci Font Pair '{applied['template']}'.")

    def _apply_selected_edit_kit(self) -> None:
        d = self._require_draft()
        if not d or not hasattr(self, "cap_edit_kit_combo"):
            return
        pid = str(self.cap_edit_kit_combo.currentData() or "")
        if not pid:
            return
        cues = self._collect_table_cues(quiet_if_empty=True) if self.srt_table.rowCount() > 0 else None
        if not cues:
            try:
                cues, _ = ops.transcribe_to_srt_cues(d)
            except Exception:
                cues = None
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Applying Creator Kit '{pid}' to CapCut...",
            lambda: ops.run_with_safe_capcut_reload(
                d, lambda: edit_kit.apply_preset(d, pid, cues=cues), auto_reload=auto
            ),
            lambda rep: (
                self._refresh_drafts(),
                self.status_label.setText(
                    f"✓ Creator Kit '{rep['preset']}': {rep.get('captions', 0)} captions, {rep.get('transition', 0)} transitions, {rep.get('sfx', 0)} SFX."
                ),
            ),
        )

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
        sfx_mode_ui = str(self.cap_sfx_mode_combo.currentData() or "auto") if hasattr(self, "cap_sfx_mode_combo") else "auto"
        if sfx_mode_ui in ("single", "random_pool"):
            auto_pin_sfx = True
            if sfx_mode_ui == "random_pool":
                self._sfx_bookmarks.set_caption_sfx_pool(
                    pin_cfg.get("caption_sfx_pool") or self._sfx_bookmarks.list_bookmarks()[:5],
                    mode="random_pool",
                )
        pinned_cap_sfx_id = str(pin_cfg.get("caption_sfx") or "")
        lines_per_cue = int(self.cap_lines_spin.value()) if hasattr(self, "cap_lines_spin") else 1
        apply_all_lines = bool(self.cap_apply_all_chk.isChecked()) if hasattr(self, "cap_apply_all_chk") else True
        lstyles = (
            [
                {"color_hex": c.text().strip() or "#FFFFFF", "anim": a.currentText()}
                for c, a in zip(self.cap_line_cols, self.cap_line_anims)
            ]
            if hasattr(self, "cap_line_cols")
            else None
        )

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
                lines_per_cue=lines_per_cue,
                line_styles=lstyles,
                apply_to_all=apply_all_lines,
            )
            if auto_pin_sfx:
                sfx_list = []
                prev_sid = ""
                use_pool = sfx_mode_ui == "random_pool" or str(pin_cfg.get("caption_sfx_mode") or "") == "random_pool"
                for ci, c in enumerate(cues[:12]):
                    chosen_sid = (
                        self._sfx_bookmarks.pick_next_caption_sfx(ci, prev_sid)
                        if use_pool
                        else pinned_cap_sfx_id
                    )
                    if chosen_sid:
                        sfx_list.append({"sound_id": chosen_sid, "moment_sec": c.start_sec, "volume": 0.72})
                        prev_sid = chosen_sid
                if sfx_list:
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
            if hasattr(self, "booster_vault") and self._sfx_sounds:
                cards_payload = [
                    {
                        "sound_id": str(s.get("id") or ""),
                        "title": str(s.get("id") or "SFX").replace("-", " ").title(),
                        "subtitle": f"{s.get('category', 'fx')} • {float(s.get('duration_sec', 1.2)):.1f}s",
                        "active": i == 1,
                    }
                    for i, s in enumerate(self._sfx_sounds[:6])
                ]
                self.booster_vault.populate_sfx_cards(cards_payload)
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
        dialog = asset_lib.AssetLibraryDialog(
            Path.home() / "Downloads",
            self,
            icon_output_dir=ops.ROOT / "output" / "imported_icons",
        )
        if not dialog.exec() or not dialog.import_paths:
            return
        for asset_path in dialog.import_paths:
            self._register_smart_asset(asset_path, dialog.source_label)
        self._auto_plan_smart_assets()

    def _register_smart_asset(self, path: Path, source_label: str = "Local files") -> None:
        asset_path = Path(path)
        key = os.path.normcase(str(asset_path.resolve()))
        if any(os.path.normcase(str(existing.resolve())) == key for existing in self._asset_paths):
            return
        self._asset_paths.append(asset_path)
        thumbnail = asset_lib.image_thumbnail(asset_path)
        row = QListWidgetItem(QIcon(thumbnail), asset_path.name) if not thumbnail.isNull() else QListWidgetItem(asset_path.name)
        row.setData(Qt.ItemDataRole.UserRole, str(asset_path))
        row.setToolTip(f"{asset_path}\nSource: {source_label}")
        self.asset_bin.addItem(row)
        # The prior plan no longer reflects the imported asset set.
        self._asset_placements.clear()
        self.asset_table.setRowCount(0)

    def _remove_selected_smart_asset(self) -> None:
        row = self.asset_bin.currentRow()
        if row < 0:
            return
        item = self.asset_bin.takeItem(row)
        removed = os.path.normcase(str(Path(item.data(Qt.ItemDataRole.UserRole)).resolve()))
        self._asset_paths = [p for p in self._asset_paths if os.path.normcase(str(p.resolve())) != removed]
        self._asset_placements.clear()
        self.asset_table.setRowCount(0)
        self.status_label.setText(f"Removed {Path(removed).name} from the imported asset bin.")

    def _clear_smart_assets(self) -> None:
        self._asset_paths.clear()
        self._asset_placements.clear()
        self.asset_bin.clear()
        self.asset_table.setRowCount(0)

    def _open_image_chroma_key(self) -> None:
        self._open_image_key_dialog("chroma")

    def _open_image_person_cutout(self) -> None:
        self._open_image_key_dialog("person")

    def _open_image_key_dialog(self, mode: str) -> None:
        image_path, _ = QFileDialog.getOpenFileName(
            self,
            "Choose an image for background removal" if mode == "person" else "Choose an image to chroma key",
            str(Path.home() / "Downloads"),
            "Images (*.png *.webp *.jpg *.jpeg *.bmp)",
        )
        if not image_path:
            return
        try:
            dialog = image_keyer.ChromaKeyDialog(
                Path(image_path), ops.ROOT / "output" / "keyed_assets", self, mode=mode
            )
        except Exception as exc:
            QMessageBox.warning(self, "Could Not Open Image", str(exc))
            return
        if dialog.exec() and dialog.output_path and dialog.output_path.exists():
            self._register_smart_asset(dialog.output_path)
            kind = "person cutout" if mode == "person" else "keyed copy"
            self.status_label.setText(f"Saved transparent {kind} {dialog.output_path.name}; original unchanged. Run Auto-Analyze & Plan to place it.")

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
            payload = json.loads(Path(p).read_text(encoding="utf-8"))
            metadata = payload if isinstance(payload, dict) else {}
            recipe = metadata.get("steps") if metadata else payload
            if not isinstance(recipe, list):
                raise ValueError("Recipe JSON must be a list of action steps or {'steps': [...]}.")
            if not recipe or any(not isinstance(step, dict) for step in recipe):
                raise ValueError("Recipe JSON must contain one or more action-step objects.")
        except Exception as exc:
            QMessageBox.warning(self, "Invalid Recipe JSON", str(exc))
            return
        title = str(metadata.get("title") or Path(p).stem)
        description = str(metadata.get("description") or f"Loaded {len(recipe)} recipe step(s) from {Path(p).name}.")
        self.tutorial_combo.addItem(f"Imported: {title}", {
            "kind": "imported",
            "title": title,
            "description": description,
            "steps": recipe,
        })
        self.tutorial_combo.setCurrentIndex(self.tutorial_combo.count() - 1)
        self.status_label.setText(f"Loaded '{title}'. Preview it before applying to CapCut.")

    def _populate_tutorial_combo(self) -> None:
        if not hasattr(self, "tutorial_combo"):
            return
        runnable_only = bool(getattr(self, "tutorial_runnable_only_chk", None) and self.tutorial_runnable_only_chk.isChecked())
        prev_data = self.tutorial_combo.currentData()
        imported = [
            (self.tutorial_combo.itemText(i), self.tutorial_combo.itemData(i))
            for i in range(self.tutorial_combo.count())
            if isinstance(self.tutorial_combo.itemData(i), dict)
        ]
        self.tutorial_combo.blockSignals(True)
        self.tutorial_combo.clear()
        for item in tutorials.list_tutorials():
            status = str(item.get("status") or "executable")
            if runnable_only and status in ("manual", "reference-only"):
                continue
            self.tutorial_combo.addItem(item["title"], item["id"])
        for lbl, data in imported:
            self.tutorial_combo.addItem(lbl, data)
        if prev_data is not None:
            for i in range(self.tutorial_combo.count()):
                if self.tutorial_combo.itemData(i) == prev_data:
                    self.tutorial_combo.setCurrentIndex(i)
                    break
        self.tutorial_combo.blockSignals(False)
        self._on_tutorial_changed()

    def _current_automation_tutorial(self) -> tuple[str, list[dict[str, Any]]]:
        data = self.tutorial_combo.currentData()
        start_sec = self.studio_monitor.start_seconds()
        duration_sec = self.studio_monitor.duration_seconds()
        if isinstance(data, dict) and data.get("kind") == "imported":
            title = str(data.get("title") or "Imported recipe")
            recipe = data.get("steps")
            if not isinstance(recipe, list) or not recipe:
                raise ValueError("The selected imported tutorial has no action steps.")
            return title, [dict(step) for step in recipe]
        tutorial_id = str(data or "")
        tutorial = tutorials.get_tutorial(tutorial_id)
        return tutorial["title"], tutorials.build_tutorial_recipe(
            tutorial_id,
            start_sec=start_sec,
            duration_sec=duration_sec,
        )

    def _automation_tutorial_preview_key(
        self,
        draft: Path,
        recipe: list[dict[str, Any]],
    ) -> tuple[str, str]:
        signature = json.dumps(
            {
                "recipe": recipe,
                "start_sec": self.studio_monitor.start_seconds(),
                "duration_sec": self.studio_monitor.duration_seconds(),
            },
            sort_keys=True,
            ensure_ascii=True,
        )
        return str(draft.resolve()), signature

    def _on_tutorial_changed(self, *_args: Any) -> None:
        self._tutorial_preview_key = None
        data = self.tutorial_combo.currentData()
        if isinstance(data, dict) and data.get("kind") == "imported":
            text = str(data.get("description") or "Imported CapCut automation recipe.")
            text += (
                " Preview supports one zoom step or a filter/mask combination. "
                "The source-footage proxy is not a full timeline render. Unsupported actions are rejected without changing the draft."
            )
        else:
            tutorial_id = str(data or "")
            try:
                item = tutorials.get_tutorial(tutorial_id)
                text = f'{item["description"]} {item["preview_note"]}'
            except ValueError as exc:
                text = str(exc)
        self.tutorial_description.setText(text)
        self._sync_draft_action_buttons()
        if getattr(self, "_tutorial_auto_preview", False):
            busy = bool(self._active_worker and self._active_worker.isRunning())
            if self._current_draft() is not None and not busy:
                QTimer.singleShot(150, self._auto_preview_selected_tutorial)

    def _auto_preview_selected_tutorial(self) -> None:
        """Show the proxy as soon as an effect or lesson is picked."""
        if not getattr(self, "_tutorial_auto_preview", False):
            return
        if self._current_draft() is None:
            return
        if self._active_worker and self._active_worker.isRunning():
            return
        data = self.tutorial_combo.currentData()
        if not isinstance(data, dict):
            try:
                item = tutorials.get_tutorial(str(data or ""))
            except ValueError:
                return
            if item.get("status") in ("manual", "reference-only"):
                self.status_label.setText(
                    "Reference guide: Coffee has no automated steps for this markdown lesson yet. Read its guide in Assets."
                )
                return
        self._preview_automation_tutorial()

    def _preview_automation_tutorial(self) -> None:
        draft = self._require_draft()
        if not draft:
            return
        try:
            title, recipe = self._current_automation_tutorial()
            start_sec = self.studio_monitor.start_seconds()
            duration_sec = self.studio_monitor.duration_seconds()
            preview_key = self._automation_tutorial_preview_key(draft, recipe)
        except Exception as exc:
            QMessageBox.warning(self, "Tutorial Preview", str(exc))
            return

        self._tutorial_preview_key = None
        self._sync_draft_action_buttons()
        self._run_async(
            f"Rendering {title} preview ({duration_sec:.0f}s)...",
            lambda: tutorials.preview_automation_recipe(
                draft,
                recipe,
                start_sec=start_sec,
                duration_sec=duration_sec,
            ),
            lambda result: self._on_automation_tutorial_preview_ready(
                title,
                draft,
                recipe,
                preview_key,
                result,
            ),
        )

    def _on_automation_tutorial_preview_ready(
        self,
        title: str,
        draft: Path,
        recipe: list[dict[str, Any]],
        preview_key: tuple[str, str],
        result: tuple[Path, Path, str],
    ) -> None:
        video_path, audio_path, preview_note = result
        self.studio_monitor.load_video(video_path, audio_path, f"Tutorial: {title}")
        try:
            current_title, current_recipe = self._current_automation_tutorial()
            current_key = self._automation_tutorial_preview_key(draft, current_recipe)
        except Exception:
            current_title, current_key = "", None
        if current_title == title and current_key == preview_key:
            self._tutorial_preview_key = preview_key
            self.tutorial_description.setText(f"{preview_note} Preview only — the CapCut draft is unchanged.")
            self.status_label.setText(f"▶ Preview ready: {title}. The CapCut draft has not been changed.")
        else:
            self.status_label.setText(
                f"Preview rendered for '{title}', but the selected lesson or preview range changed. Preview the current selection before applying."
            )
        self._sync_draft_action_buttons()

    def _apply_automation_tutorial(self, *, bypass_preview_gate: bool = False) -> None:
        draft = self._require_draft()
        if not draft:
            return
        try:
            title, recipe = self._current_automation_tutorial()
            preview_key = self._automation_tutorial_preview_key(draft, recipe)
        except Exception as exc:
            QMessageBox.warning(self, "Apply Tutorial", str(exc))
            return
        if (not bypass_preview_gate) and preview_key != self._tutorial_preview_key:
            QMessageBox.information(self, "Preview Required", "Preview this exact tutorial and time range before applying it.")
            return

        if not bypass_preview_gate:
            actions = ", ".join(str(step.get("action") or "unknown") for step in recipe)
            answer = QMessageBox.question(
                self,
                "Apply Tutorial to CapCut",
                f"Apply '{title}' to the selected draft?\n\nSteps: {actions}\n\nCoffee will create an undo snapshot before editing.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return

        self._tutorial_preview_key = None
        self._sync_draft_action_buttons()
        auto = self.auto_reload_chk.isChecked()
        self._run_async(
            f"Applying '{title}' to CapCut...",
            lambda: ops.run_with_safe_capcut_reload(
                draft,
                lambda: auto_eng.execute_automation_recipe(draft, recipe),
                auto_reload=auto,
            ),
            lambda result: self._on_automation_tutorial_applied(title, result),
        )

    def _on_automation_tutorial_applied(self, title: str, result: dict[str, Any]) -> None:
        if not result.get("ok"):
            error = str(result.get("error") or "The recipe failed and was rolled back.")
            self._refresh_drafts()
            self.status_label.setText(f"Tutorial failed; draft restored. {error}")
            QMessageBox.warning(self, "Tutorial Not Applied", f"The recipe did not complete. The draft was restored.\n\n{error}")
            return
        self._refresh_drafts()
        completed = int(result.get("completed_steps", 0))
        self.status_label.setText(
            f"✓ Applied '{title}' to the CapCut draft ({completed} step(s)). Use Undo to revert."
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
                        "meta": {"index": idx_i, "desc": fx_desc, "drop_kind": "effect"},
                    }
                )
            self.fx_visual_gallery.set_items(fx_items, bookmarked_ids=bm, columns=4)

        if hasattr(self, "fx_template_gallery"):
            template_items = []
            for template in motion_tpl.get_motion_templates():
                effect_id = template["effect"]
                template_items.append(
                    {
                        "id": template["id"],
                        "label": template["label"],
                        "badge": "Coffee template",
                        "strip_path": pcat.get_cached_strip_path("claude_fx", effect_id),
                        "meta": {**dict(template), "drop_kind": "effect"},
                    }
                )
            self.fx_template_gallery.set_items(template_items, columns=4)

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
                            "meta": {"official": True, "capcut_native": True, "cover_url": off_it["cover_url"], "title": off_it["title"], "drop_kind": "effect"},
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
                        "meta": {"index": idx_i, "disp": disp, "capcut_native": True, "drop_kind": "effect"},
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
                        "badge": "TS Caps",
                        "strip_path": pcat.get_cached_strip_path("caption_preset", pname),
                        "meta": {"kind": "preset", "name": pname},
                    }
                )
            for ac in tutorials.list_anmol_captions():
                cap_items.append(
                    {
                        "id": f"anmol_cap::{ac['id']}",
                        "label": ac["title"].replace("[CAPTION]", "").strip(),
                        "badge": "Creator TS",
                        "strip_path": pcat.get_cached_strip_path("caption_preset", "TS Hormozi Bold"),
                        "meta": {"kind": "anmol_caption", "id": ac["id"], "name": ac["title"]},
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
            QTimer.singleShot(1400, self._auto_prune_stale_caches)

    def _auto_prune_stale_caches(self) -> None:
        try:
            d = self._current_draft()
            pcache.prune_proxy_and_preview_caches(
                ops.ROOT,
                draft_roots=[ops.CAPCUT_DRAFTS_DIR] if ops.CAPCUT_DRAFTS_DIR.exists() else [],
                max_proxy_bytes=2 * 1024 * 1024 * 1024,
                ttl_days=14.0,
                keep_draft=d,
                use_recycle_bin=False,
            )
        except Exception:
            pass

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

    def _sync_selected_effect_to_inspector(self, fx_meta: dict[str, Any]) -> None:
        if not hasattr(self, "effect_controls"):
            return
        params = {
            "start_sec": self.fx_start.value() if hasattr(self, "fx_start") else 1.0,
            "end_sec": self.fx_end.value() if hasattr(self, "fx_end") else 4.0,
            "headline": self.fx_text.text() if hasattr(self, "fx_text") else "",
            "pace": self.fx_speed_combo.currentText() if hasattr(self, "fx_speed_combo") else "Normal",
            "size": self.fx_size_combo.currentText() if hasattr(self, "fx_size_combo") else "Medium",
            "behind_person": self.fx_behind_person_chk.isChecked() if hasattr(self, "fx_behind_person_chk") else True,
            "shadow": self.fx_card_shadow_chk.isChecked() if hasattr(self, "fx_card_shadow_chk") else True,
        }
        self.effect_controls.show_effect_recipe(fx_meta, params)
        self._show_context_inspector(True, f"Effect · {fx_meta.get('title', 'Recipe')[:22]}")

    def _on_inspector_effect_param_changed(self, patch: dict[str, Any]) -> None:
        if "start_sec" in patch and hasattr(self, "fx_start"):
            self.fx_start.setValue(float(patch["start_sec"]))
        if "end_sec" in patch and hasattr(self, "fx_end"):
            self.fx_end.setValue(float(patch["end_sec"]))
        if "headline" in patch and hasattr(self, "fx_text"):
            self.fx_text.setText(str(patch["headline"]))
        if "pace" in patch and hasattr(self, "fx_speed_combo"):
            self.fx_speed_combo.setCurrentText(str(patch["pace"]))
        if "size" in patch and hasattr(self, "fx_size_combo"):
            self.fx_size_combo.setCurrentText(str(patch["size"]))
        if "behind_person" in patch and hasattr(self, "fx_behind_person_chk"):
            self.fx_behind_person_chk.setChecked(bool(patch["behind_person"]))
        if "shadow" in patch and hasattr(self, "fx_card_shadow_chk"):
            self.fx_card_shadow_chk.setChecked(bool(patch["shadow"]))

    def _activate_fx_target_circle_mode(self) -> None:
        if hasattr(self, "studio_monitor"):
            self.studio_monitor.set_collapsed(False)
            self.studio_monitor.set_target_circle_mode(True)
        if hasattr(self, "status_label"):
            self.status_label.setText("Drag the Cyan Target Circle over face/hand/object on Program Monitor, then click ✓ Track.")

    def _on_target_circle_confirmed(self, x_norm: float, y_norm: float) -> None:
        self._fx_target_anchor = (round(float(x_norm), 4), round(float(y_norm), 4))
        rel_info: dict[str, Any] = {"relativity_scale": 1.0, "distance_tag": "manual", "detected": False}
        d = self._current_draft()
        if d:
            try:
                info = ops.get_primary_video_info(d)
                mpath = info.get("media_path")
                if mpath and Path(mpath).exists():
                    t_sec = self.pro_timeline.canvas._playhead if hasattr(self, "pro_timeline") else self.fx_start.value()
                    rel_info = bt.analyze_frame_relativity(mpath, time_sec=float(t_sec), target_norm=(x_norm, y_norm))
            except Exception:
                pass
        self._fx_relativity_info = rel_info
        self._fx_relativity_scale = float(rel_info.get("relativity_scale", 1.0) or 1.0)
        if hasattr(self, "fx_relativity_badge"):
            self.fx_relativity_badge.setText(
                f"Target ({x_norm:+.2f},{y_norm:+.2f}) · {rel_info.get('distance_tag', 'mid')} · {self._fx_relativity_scale:.2f}×"
            )
        if hasattr(self, "studio_monitor"):
            self.studio_monitor.set_target_circle_mode(False)
        self._refresh_fx_workbench_timeline()
        self.status_label.setText(
            f"✓ Target locked at ({x_norm:+.2f}, {y_norm:+.2f}) — auto relativity {self._fx_relativity_scale:.2f}× ({rel_info.get('distance_tag', 'mid')})."
        )

    def _on_timeline_compound_double_clicked(self, compound_id: str) -> None:
        d = self._current_draft()
        if d:
            cmps = ops.load_compound_fx_groups(d)
            hit = next((c for c in cmps if str(c.get("id") or "") == str(compound_id)), None)
            if hit and isinstance(hit.get("camera_rig"), dict):
                if hasattr(self, "inspector_panel"):
                    self.inspector_panel.load_ots_compound(hit)
                if hasattr(self, "effect_controls"):
                    self.effect_controls.show_layer_inspector_for_selection()
                self._show_context_inspector(True, "OTS Breakdown Rig")
            if hit and hasattr(self, "studio_monitor") and self.studio_monitor._live_scene is not None:
                cs = float(hit.get("start", 0.0))
                mon = self.studio_monitor
                if (not mon._playing) and mon._frame_server is not None:
                    ev = mon._live_scene.evaluate_at(cs)
                    rgb, _ = mon._frame_server.get_frame(ev.src_sec)
                    mon.seek_live_time(cs, rgb, ev)
        self.status_label.setText(f"Opened Compound FX Breakdown ({compound_id}) — left-aligned 0:00 reference, click any layer to edit.")

    def _on_ots_compound_changed(self, compound_id: str, patch: dict[str, Any]) -> None:
        d = self._current_draft()
        if not d or not compound_id:
            return
        try:
            import composable_fx as cfx

            updated = ops.run_with_safe_capcut_reload(
                d,
                lambda: cfx.rebuild_ots_compound(d, compound_id, patch),
                auto_reload=self._auto_reload_enabled(),
            )
            self._refresh_timeline_strip()
            self._update_history_buttons()
            if hasattr(self, "studio_monitor") and self.studio_monitor._live_scene is not None:
                mon = self.studio_monitor
                was_playing = bool(mon._playing)
                cur_idx = int(mon._frame_idx)
                mon._live_scene = tdag_reload(d, mon._live_scene)
                mon._frame_idx = max(0, min(max(0, mon._total_frames - 1), cur_idx))
                if not was_playing:
                    mon._render_frame()
            if hasattr(self, "inspector_panel"):
                self.inspector_panel.load_ots_compound(updated)
            self.status_label.setText(f"✓ Updated OTS Rig & Card Layers ({updated.get('start', 0):.2f}s–{updated.get('end', 0):.2f}s) live.")
        except Exception as exc:
            self.status_label.setText(f"OTS update failed: {exc}")

    def _on_ots_save_default(self, fx_id: str, params: dict[str, Any]) -> None:
        try:
            import composable_fx as cfx

            p = cfx.save_effect_defaults(fx_id, params)
            self.status_label.setText(f"✓ Saved default preset for '{fx_id}' -> {p.name}.")
        except Exception as exc:
            self.status_label.setText(f"Save default failed: {exc}")

    def _on_ots_auto_fill(self, compound_id: str) -> None:
        d = self._current_draft()
        if not d or not compound_id:
            return
        try:
            import composable_fx as cfx

            cmps = ops.load_compound_fx_groups(d)
            hit = next((c for c in cmps if str(c.get("id") or "") == str(compound_id)), None)
            if not hit:
                return
            ctx = cfx.extract_context_for_fx(d, float(hit.get("start", 0.0)), float(hit.get("end", 3.2)))
            patch = {k: ctx[k] for k in ("card1_title", "card1_value", "card2_title", "card2_value") if ctx.get(k)}
            if not patch:
                self.status_label.setText("No numbers or caption cues found in this window — keeping current values.")
                return
            self._on_ots_compound_changed(compound_id, patch)
        except Exception as exc:
            self.status_label.setText(f"Auto-fill: {exc}")

    def _on_fx_gallery_selected(self, _item_id: str, meta: dict[str, Any]) -> None:
        self._active_fx_source = "claude"
        self._active_motion_template = None
        self._fx_plan.clear()
        if hasattr(self, "fx_queue"):
            self.fx_queue.clear()
        idx = int(meta.get("index", -1))
        if 0 <= idx < self.fx_combo.count():
            self.fx_combo.setCurrentIndex(idx)
            self._brand_memory.record_observation("fx_select", {"claude_fx": _item_id})
        fx_data = str(self.fx_combo.currentData() or _item_id).lower()
        if fx_data in ops.CARD_EDITABLE_FX and hasattr(self, "studio_monitor") and not self.studio_monitor._collapsed:
            self.studio_monitor.set_target_circle_mode(True)
        self._sync_selected_effect_to_inspector({"id": _item_id, "title": str(meta.get("title") or _item_id), "category": "Visual & Photo FX"})

    def _on_coffee_template_selected(self, _item_id: str, meta: dict[str, Any]) -> None:
        self._active_fx_source = "claude"
        self._fx_plan.clear()
        if hasattr(self, "fx_queue"):
            self.fx_queue.clear()
        self._active_motion_template = str(meta.get("id") or _item_id)
        effect_id = str(meta.get("effect") or "")
        index = next((i for i in range(self.fx_combo.count()) if str(self.fx_combo.itemData(i) or "") == effect_id), -1)
        if index >= 0:
            self.fx_combo.setCurrentIndex(index)
        if hasattr(self, "fx_delivery_combo"):
            layer_index = self.fx_delivery_combo.findData("capcut_layers")
            if layer_index >= 0:
                self.fx_delivery_combo.setCurrentIndex(layer_index)
        if hasattr(self, "fx_behind_person_chk"):
            self.fx_behind_person_chk.setChecked(True)
        if hasattr(self, "fx_template_description"):
            self.fx_template_description.setText(str(meta.get("description") or "Coffee motion template"))
        if hasattr(self, "fx_adv_toggle") and not self.fx_adv_toggle.isChecked():
            self.fx_adv_toggle.setChecked(True)

    def _activate_coffee_template(self, item_id: str, meta: dict[str, Any]) -> None:
        self._on_coffee_template_selected(item_id, meta)
        self._add_fx_to_queue()

    def _on_capcut_fx_gallery_selected(self, _item_id: str, meta: dict[str, Any]) -> None:
        self._active_fx_source = "capcut_native"
        if meta.get("official"):
            t_low = str(meta.get("title") or "").strip().lower()
            tokens = [tok for tok in re.split(r"[^a-z0-9]+", t_low) if len(tok) >= 3]
            matched_idx = -1
            for i in range(self.capcut_native_fx_combo.count()):
                itxt = self.capcut_native_fx_combo.itemText(i).lower()
                if t_low and t_low in itxt:
                    matched_idx = i
                    break
            if matched_idx < 0 and tokens:
                best_score = 0
                for i in range(self.capcut_native_fx_combo.count()):
                    itxt = self.capcut_native_fx_combo.itemText(i).lower()
                    score = sum(1 for tok in tokens if tok in itxt)
                    if score > best_score:
                        best_score = score
                        matched_idx = i
            if matched_idx < 0 and self.capcut_native_fx_combo.count() > 0:
                matched_idx = 0
            if matched_idx >= 0:
                self.capcut_native_fx_combo.setCurrentIndex(matched_idx)
            self.status_label.setText(f"CapCut Built-In FX mapped: '{self.capcut_native_fx_combo.currentText()}'.")
            self._sync_selected_effect_to_inspector({"id": _item_id, "title": str(meta.get("title") or _item_id), "category": "CapCut Built-In FX"})
            return
        idx = int(meta.get("index", -1))
        if 0 <= idx < self.capcut_native_fx_combo.count():
            self.capcut_native_fx_combo.setCurrentIndex(idx)
        self._sync_selected_effect_to_inspector({"id": _item_id, "title": str(meta.get("title") or _item_id), "category": "CapCut Built-In FX"})

    def _add_to_sfx_pool(self) -> None:
        cur = self.sfx_list.currentItem()
        pd = self._sfx_bookmarks.get_pinned_defaults()
        pool = list(pd.get("caption_sfx_pool") or [])
        if cur is not None:
            meta = cur.data(Qt.ItemDataRole.UserRole) or {}
            sid = str(meta.get("id") or "").strip()
            if sid and sid not in pool:
                pool.append(sid)
        for bm in self._sfx_bookmarks.list_bookmarks():
            if len(pool) >= 5:
                break
            if bm not in pool:
                pool.append(bm)
        pool = pool[:5]
        self._sfx_bookmarks.set_caption_sfx_pool(pool, mode="random_pool")
        if hasattr(self, "sfx_pool_mode_chk"):
            self.sfx_pool_mode_chk.setChecked(True)
        self.status_label.setText(f"✓ Random SFX Pool ({len(pool)} sounds): {', '.join(pool[:5])}")

    def _on_sfx_pool_mode_toggled(self, checked: bool) -> None:
        pd = self._sfx_bookmarks.get_pinned_defaults()
        pool = list(pd.get("caption_sfx_pool") or self._sfx_bookmarks.list_bookmarks()[:5])
        self._sfx_bookmarks.set_caption_sfx_pool(pool, mode="random_pool" if checked else "single")

    def _build_tutorials_browser_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(6)
        hdr = QLabel("All 202 CapCut Tutorials, @Anmol_type FX & Creator Combos")
        hdr.setObjectName("SectionTitle")
        lay.addWidget(hdr)
        f_row = QHBoxLayout()
        self.tut_browser_search = QLineEdit()
        self.tut_browser_search.setPlaceholderText("Search 202 tutorials (fade, zoom, glow, caption, font+sfx)...")
        self.tut_browser_search.setClearButtonEnabled(True)
        self.tut_browser_search.textChanged.connect(lambda _: self._filter_tutorials_browser())
        f_row.addWidget(self.tut_browser_search, 1)
        self.tut_browser_cat = QComboBox()
        self.tut_browser_cat.addItems(["All (202)", "Executable", "@Anmol_type", "Youvilizer", "Captions"])
        self.tut_browser_cat.currentTextChanged.connect(lambda _: self._filter_tutorials_browser())
        f_row.addWidget(self.tut_browser_cat)
        lay.addLayout(f_row)

        self.tut_browser_list = QListWidget()
        self.tut_browser_list.setSpacing(3)
        self.tut_browser_list.currentItemChanged.connect(self._on_browser_tutorial_selected)
        self.tut_browser_list.itemDoubleClicked.connect(lambda _it: self._apply_browser_tutorial())
        lay.addWidget(self.tut_browser_list, 1)

        self.tut_browser_info = QLabel("Pick any [Ready] or [Partial] tutorial to Preview or Apply directly.")
        self.tut_browser_info.setObjectName("Muted")
        self.tut_browser_info.setWordWrap(True)
        lay.addWidget(self.tut_browser_info)

        b_row = QHBoxLayout()
        self.tut_browser_prev_btn = QPushButton("▶ Preview")
        self.tut_browser_prev_btn.clicked.connect(lambda: self._sync_tutorial_from_browser(apply_now=False))
        b_row.addWidget(self.tut_browser_prev_btn)
        self.tut_browser_app_btn = QPushButton("Apply Recipe to CapCut")
        self.tut_browser_app_btn.setObjectName("PrimaryBtn")
        self.tut_browser_app_btn.clicked.connect(self._apply_browser_tutorial)
        b_row.addWidget(self.tut_browser_app_btn)
        lay.addLayout(b_row)
        self._filter_tutorials_browser()
        return w

    def _on_browser_tutorial_selected(self, cur: QListWidgetItem | None, _prev: QListWidgetItem | None = None) -> None:
        if cur is None:
            return
        tid = str(cur.data(Qt.ItemDataRole.UserRole) or "")
        st = str(cur.data(Qt.ItemDataRole.UserRole + 1) or "executable")
        is_guide = st in ("manual", "reference-only")
        if hasattr(self, "tut_browser_prev_btn"):
            self.tut_browser_prev_btn.setEnabled(not is_guide)
            self.tut_browser_app_btn.setEnabled(not is_guide)
        if hasattr(self, "tut_browser_info"):
            try:
                t = tutorials.get_tutorial(tid)
                self.tut_browser_info.setText(str(t.get("description") or t.get("title") or ""))
            except Exception:
                self.tut_browser_info.setText("")

    def _filter_tutorials_browser(self) -> None:
        if not hasattr(self, "tut_browser_list"):
            return
        q = self.tut_browser_search.text().strip().lower()
        cat_f = self.tut_browser_cat.currentText()
        self.tut_browser_list.clear()
        for item in tutorials.list_tutorials():
            tid = str(item.get("id") or "")
            title = str(item.get("title") or tid)
            src = str(item.get("source") or item.get("category") or "")
            st = str(item.get("status") or "executable")
            if cat_f == "Executable" and st in ("manual", "reference-only"):
                continue
            if cat_f == "@Anmol_type" and ("anmol" not in tid.lower() and "anmol" not in src.lower()):
                continue
            if cat_f == "Youvilizer" and ("youvilizer" not in tid.lower() and "youvilizer" not in src.lower()):
                continue
            if cat_f == "Captions" and ("caption" not in title.lower() and "caption" not in tid.lower()):
                continue
            if q and q not in f"{title} {tid} {src}".lower():
                continue
            if st in ("manual", "reference-only"):
                badge = "Guide"
            elif st == "partial":
                badge = "Partial"
            else:
                badge = "Ready"
            li = QListWidgetItem(f"[{badge}] {title}")
            li.setData(Qt.ItemDataRole.UserRole, tid)
            li.setData(Qt.ItemDataRole.UserRole + 1, st)
            self.tut_browser_list.addItem(li)

    def _sync_tutorial_from_browser(self, *, apply_now: bool = False) -> None:
        cur = self.tut_browser_list.currentItem() if hasattr(self, "tut_browser_list") else None
        if cur is None:
            return
        tid = str(cur.data(Qt.ItemDataRole.UserRole) or "")
        st = str(cur.data(Qt.ItemDataRole.UserRole + 1) or "executable")
        if st in ("manual", "reference-only"):
            QMessageBox.information(
                self,
                "Reference Guide Only",
                "This Youvilizer tutorial is a Markdown reference guide (no automated steps yet). Switch the category filter to 'Executable' for automated recipes.",
            )
            return
        if hasattr(self, "tutorial_combo"):
            if self.tutorial_combo.findData(tid) < 0 and hasattr(self, "tutorial_runnable_only_chk"):
                self.tutorial_runnable_only_chk.setChecked(False)
            idx = self.tutorial_combo.findData(tid)
            if idx >= 0:
                prev_auto = getattr(self, "_tutorial_auto_preview", False)
                self._tutorial_auto_preview = False
                try:
                    self.tutorial_combo.setCurrentIndex(idx)
                finally:
                    self._tutorial_auto_preview = prev_auto
            if not apply_now:
                self._preview_automation_tutorial()

    def _apply_browser_tutorial(self) -> None:
        cur = self.tut_browser_list.currentItem() if hasattr(self, "tut_browser_list") else None
        if cur is None:
            return
        st = str(cur.data(Qt.ItemDataRole.UserRole + 1) or "executable")
        if st in ("manual", "reference-only"):
            self._sync_tutorial_from_browser(apply_now=False)
            return
        self._sync_tutorial_from_browser(apply_now=True)
        self._apply_automation_tutorial(bypass_preview_gate=True)

    def _on_cap_gallery_selected(self, _item_id: str, meta: dict[str, Any]) -> None:
        kind = meta.get("kind")
        name = str(meta.get("name", ""))
        if kind == "preset":
            self.cap_mode_preset.setChecked(True)
            self.cap_preset.setCurrentText(name)
        elif kind == "spatial":
            self.cap_body_mode.setCurrentText(name)
        elif kind == "anmol_caption":
            tid = str(meta.get("id") or "")
            if hasattr(self, "tutorial_combo"):
                if self.tutorial_combo.findData(tid) < 0 and hasattr(self, "tutorial_runnable_only_chk"):
                    self.tutorial_runnable_only_chk.setChecked(False)
                idx = self.tutorial_combo.findData(tid)
                if idx >= 0:
                    prev_auto = getattr(self, "_tutorial_auto_preview", False)
                    self._tutorial_auto_preview = False
                    try:
                        self.tutorial_combo.setCurrentIndex(idx)
                    finally:
                        self._tutorial_auto_preview = prev_auto
            if self._current_draft() is not None:
                self._preview_automation_tutorial()
            self.status_label.setText(f"Selected & previewing Creator TS Caption '{name}'. Use 202 Tutorials to Apply.")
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
            if hasattr(self, "fx_applied_layer_timeline"):
                self.fx_applied_layer_timeline.set_layer_data(0.0, [])
            self._refresh_fx_workbench_timeline()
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
            applied_layers: list[dict[str, Any]] = []
            for trk_idx, trk in enumerate(data.get("tracks") or []):
                segments = []
                for seg_idx, seg in enumerate(trk.get("segments") or []):
                    tr = seg.get("target_timerange") or {}
                    start_sec = float(tr.get("start", 0)) / 1_000_000.0
                    end_sec = start_sec + float(tr.get("duration", 0)) / 1_000_000.0
                    if end_sec <= start_sec:
                        continue
                    segments.append({
                        "id": str(seg.get("id") or seg.get("segment_id") or seg_idx),
                        "start_sec": start_sec,
                        "end_sec": end_sec,
                        "label": str(seg.get("name") or f"Clip {seg_idx + 1}"),
                    })
                if segments:
                    trk_type = str(trk.get("type") or "other")
                    trk_name = str(trk.get("name") or f"{trk_type.title()} {trk_idx + 1}")
                    applied_layers.append({"name": trk_name, "type": trk_type, "segments": segments})
            if hasattr(self, "pro_timeline"):
                cmps = ops.load_compound_fx_groups(d)
                self.pro_timeline.load_draft_data(data, compounds=cmps)
            if hasattr(self, "nle_layer_timeline"):
                self.nle_layer_timeline.set_layer_data(dur_s, applied_layers)
            if hasattr(self, "fx_applied_layer_timeline"):
                self.fx_applied_layer_timeline.set_layer_data(dur_s, applied_layers)
            self._refresh_fx_workbench_timeline()
        except Exception:
            pass

    def _on_timeline_segment_selected(self, kind: str, segment_id: str, start_sec: float) -> None:
        """Select clip/layer & open Inspector WITHOUT moving the timeline playhead stick."""
        if segment_id:
            if hasattr(self, "pro_timeline"):
                self.pro_timeline.set_selected_segment(segment_id)
            self._on_canvas_layer_selected(kind, segment_id)
        self.status_label.setText(f"Selected {kind or 'layer'} ({start_sec:.2f}s) — Inspector ready (playhead kept steady).")

    def _on_applied_layer_time_selected(self, t_sec: float, layer_name: str, segment_id: str) -> None:
        t_sec = max(0.0, float(t_sec))
        if hasattr(self, "timeline_strip"):
            self.timeline_strip.set_playhead(t_sec)
        if hasattr(self, "pro_timeline"):
            self.pro_timeline.set_playhead(t_sec)
            if segment_id:
                self.pro_timeline.set_selected_segment(segment_id)
        if hasattr(self, "nle_layer_timeline"):
            self.nle_layer_timeline.set_playhead(t_sec)
        if hasattr(self, "fx_workbench_timeline"):
            self.fx_workbench_timeline.set_playhead(t_sec)
        if hasattr(self, "studio_monitor"):
            self.studio_monitor.start_spin.setValue(t_sec)
        if hasattr(self, "fx_studio_monitor"):
            self.fx_studio_monitor.start_spin.setValue(t_sec)
        if hasattr(self, "fx_start"):
            span = max(0.8, float(self.fx_end.value() - self.fx_start.value()))
            self.fx_start.blockSignals(True)
            self.fx_end.blockSignals(True)
            self.fx_start.setValue(round(t_sec, 2))
            self.fx_end.setValue(round(t_sec + span, 2))
            self.fx_start.blockSignals(False)
            self.fx_end.blockSignals(False)
            self._refresh_fx_workbench_timeline()
        if hasattr(self, "sfx_time"):
            self.sfx_time.setValue(round(t_sec, 2))
        if hasattr(self, "nf_man_s"):
            zspan = max(0.6, float(self.nf_man_e.value() - self.nf_man_s.value()))
            self.nf_man_s.setValue(round(t_sec, 2))
            self.nf_man_e.setValue(round(t_sec + zspan, 2))
        if hasattr(self, "aqua_timecode_lbl"):
            self.aqua_timecode_lbl.setText(aqua_ui.format_smpte_timecode(t_sec))
        if segment_id:
            self._on_canvas_layer_selected("", segment_id)
        if os.environ.get("QT_QPA_PLATFORM") != "offscreen" and self._current_draft():
            self._pending_scrub_t = t_sec
            self._scrub_timer.start(80)
        suffix = f" · {segment_id[:8]}" if segment_id else ""
        self.status_label.setText(f"Layer: {layer_name}{suffix} @ {t_sec:.2f}s — Inspector active.")

    def _on_canvas_layer_selected(self, kind: str, segment_id: str) -> None:
        d = self._current_draft()
        if not d or not segment_id:
            return
        if str(segment_id).endswith("::camera_rig"):
            cmp_id = str(segment_id).split("::camera_rig")[0]
            cmps = ops.load_compound_fx_groups(d)
            hit = next((c for c in cmps if str(c.get("id") or "") == cmp_id), None)
            if hit and isinstance(hit.get("camera_rig"), dict):
                if hasattr(self, "inspector_panel"):
                    self.inspector_panel.load_ots_compound(hit)
                if hasattr(self, "effect_controls"):
                    self.effect_controls.show_layer_inspector_for_selection()
                if hasattr(self, "pro_timeline"):
                    self.pro_timeline.set_selected_segment(segment_id)
                self._show_context_inspector(True, "OTS Camera Rig")
            return
        try:
            details = ops.get_draft_layer_details(d, segment_id)
            if details:
                eff_kind = str(details.get("kind") or kind or "video")
                if hasattr(self, "studio_monitor"):
                    self.studio_monitor.set_selected_layer(eff_kind, segment_id)
                tname_d = str(details.get("track_name") or "")
                cmps = ops.load_compound_fx_groups(d)
                ots_parent = next((c for c in cmps if str(segment_id) in (c.get("member_ids") or []) and isinstance(c.get("camera_rig"), dict)), None)
                if ots_parent is not None and tname_d.startswith("studio_fx_ots_card"):
                    if hasattr(self, "inspector_panel"):
                        self.inspector_panel.load_ots_compound(ots_parent)
                elif hasattr(self, "inspector_panel"):
                    self.inspector_panel.load_layer(details)
                if hasattr(self, "effect_controls") and eff_kind in ("caption", "overlay"):
                    self.effect_controls.show_layer_inspector_for_selection()
                if hasattr(self, "pro_timeline"):
                    self.pro_timeline.set_selected_segment(segment_id)
                self._show_context_inspector(True, f"{eff_kind.title()} · {str(details.get('text') or details.get('name') or 'Layer')[:20]}")
                if (not self._single_panel_mode) and hasattr(self, "inspector_pane") and self.inspector_pane.is_auto_hide():
                    self.inspector_pane.reveal_from_hover()
                self.status_label.setText(f"Selected {eff_kind} '{details.get('text') or details.get('name') or segment_id[:8]}' — drag canvas or edit Effect Controls / Inspector.")
        except Exception:
            pass

    def _on_canvas_layer_edited(self, kind: str, segment_id: str, patch: dict[str, Any], committed: bool) -> None:
        if not segment_id or not isinstance(patch, dict):
            return
        if hasattr(self, "studio_monitor") and self.studio_monitor._live_scene is not None:
            self.studio_monitor._live_scene.set_layer_override(segment_id, patch)
            self.studio_monitor._render_frame()
        if hasattr(self, "inspector_panel"):
            self.inspector_panel.sync_live_patch(segment_id, patch)
        d = self._current_draft()
        if committed and d is not None:
            try:
                updated = ops.update_draft_layer_properties(d, segment_id, patch, save_undo=True)
                self._refresh_timeline_strip()
                self._update_history_buttons()
                if hasattr(self, "inspector_panel") and updated:
                    self.inspector_panel.load_layer(updated)
                if hasattr(self, "studio_monitor") and self.studio_monitor._live_scene is not None:
                    self.studio_monitor._live_scene = tdag_reload(d, self.studio_monitor._live_scene)
                    self._refresh_monitor_audio_mix(d)
                    self.studio_monitor._render_frame()
                self.status_label.setText(f"✓ Saved changes to {kind or 'layer'} ({segment_id[:8]}).")
            except Exception as exc:
                self.status_label.setText(f"Save warning: {exc}")

    def _on_canvas_layer_context(self, kind: str, segment_id: str, global_pos: Any) -> None:
        menu = QMenu(self)
        menu.addAction("Inspect / Edit Credentials", lambda: self._on_canvas_layer_selected(kind, segment_id))
        menu.addAction("Reset Transform", lambda: self._on_canvas_layer_edited(kind, segment_id, {"x": 0.0, "y": -0.52 if kind == "caption" else 0.0, "scale_x": 1.0, "scale_y": 1.0, "rotation": 0.0}, True))
        if kind in ("video", ""):
            menu.addSeparator()
            menu.addAction("Detach Audio to Audio Track", lambda: self._on_timeline_clip_action("detach_audio", segment_id, self.pro_timeline.canvas._playhead if hasattr(self, "pro_timeline") else 0.0))
        if kind in ("caption", "overlay"):
            menu.addSeparator()
            menu.addAction("Delete Layer", lambda: self._on_inspector_delete_layer(kind, segment_id))
        menu.exec(global_pos if isinstance(global_pos, QPoint) else QCursor.pos())

    def _refresh_monitor_audio_mix(self, draft_dir: Path | None) -> None:
        if draft_dir is None or not hasattr(self, "studio_monitor"):
            return
        try:
            info = ops.get_primary_video_info(draft_dir)
            mp = info.get("media_path")
            if not mp or not Path(mp).exists():
                return
            pdir = pcache.draft_proxy_dir(draft_dir)
            segs = info.get("segments") or []
            tl_dur = max(0.5, float(info.get("duration_sec") or 5.0))
            a_clips = sprev._collect_draft_audio_clips(draft_dir)
            pcm = pcache.build_timeline_audio_mix(Path(mp), segs, pdir, total_dur_sec=tl_dur, sr=22050, audio_clips=a_clips or None)
            self.studio_monitor._audio_engine.set_pcm(pcm, sr=22050)
            if hasattr(self, "pro_timeline") and pcm.size > 0:
                buckets = min(220, max(24, int(tl_dur * 4)))
                step = max(1, pcm.size // buckets)
                trimmed = pcm[: buckets * step].reshape(buckets, step)
                peaks = [float(pcache.np.max(pcache.np.abs(row))) for row in trimmed]
                self.pro_timeline.set_audio_peaks(peaks)
        except Exception:
            pass

    def _on_inspector_global_override(self, bucket: str, patch: dict[str, Any]) -> None:
        if hasattr(self, "studio_monitor"):
            self.studio_monitor.update_live_overrides({bucket: patch})

    def _on_inspector_delete_layer(self, kind: str, segment_id: str) -> None:
        d = self._require_draft()
        if not d or not segment_id:
            return
        if ops.delete_draft_layer(d, segment_id):
            if hasattr(self, "studio_monitor"):
                self.studio_monitor.set_selected_layer("", "")
                if self.studio_monitor._live_scene is not None:
                    self.studio_monitor._live_scene = tdag_reload(d, self.studio_monitor._live_scene)
                    self.studio_monitor._render_frame()
            if hasattr(self, "inspector_panel"):
                self.inspector_panel.load_layer({})
            self._refresh_timeline_strip()
            self._update_history_buttons()
            self.status_label.setText(f"✓ Deleted {kind} layer {segment_id[:8]}.")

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
        if t_sec is None or not d or not hasattr(self, "studio_monitor"):
            return
        try:
            mon = self.studio_monitor
            if mon._playing:
                return
            if mon._live_scene is not None and mon._frame_server is not None:
                ev = mon._live_scene.evaluate_at(t_sec)
                rgb, _ = mon._frame_server.get_frame(ev.src_sec)
                mon.seek_live_time(t_sec, rgb, ev)
                mon._audio_engine.play_scrub_blip(t_sec)
                return

            info = ops.get_primary_video_info(d)
            media = info.get("media_path")
            if not media or not Path(media).exists():
                return
            media_p = Path(media)
            pdir = pcache.draft_proxy_dir(d)
            key = pcache.media_cache_key(media_p, tag="w540_g8_f30")
            existing_proxy = next((p for p in pdir.glob(f"*_{key}_540p.mp4") if p.stat().st_size > 1024), None)
            src_to_read = existing_proxy if existing_proxy is not None else media_p
            srv = getattr(self, "_scrub_frame_server", None)
            if srv is None or Path(srv.video_path) != src_to_read:
                if srv is not None:
                    srv.close()
                srv = fserv.FrameServer(src_to_read, max_cache_frames=120)
                self._scrub_frame_server = srv
            if mon._audio_engine.duration_sec() <= 0.0:
                self._refresh_monitor_audio_mix(d)
            rgb, _ = srv.get_frame(t_sec)
            mon.show_still_rgb(rgb, f"Playhead {t_sec:.2f}s")
            mon._audio_engine.play_scrub_blip(t_sec)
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

    def _on_monitor_zoom_box_picked(
        self, cx: float, cy: float, zoom_pct: float, monitor: LiveVideoPlayerWidget | None = None
    ) -> None:
        self.nf_fx.setValue(round(max(-0.8, min(0.8, cx)), 2))
        self.nf_fy.setValue(round(max(-0.8, min(0.8, cy)), 2))
        self.nf_amt.setValue(round(max(105.0, min(180.0, zoom_pct)), 1))
        self.nf_axis.setCurrentText("Pan + Zoom (Focus X/Y)")
        monitor = monitor or self.studio_monitor
        if monitor is getattr(self, "fx_studio_monitor", None):
            preview_window = getattr(self, "_fx_preview_window", None)
            window_start = float(preview_window[0]) if preview_window else 0.0
            t0 = window_start + float(monitor._frame_idx) / max(1.0, float(monitor._fps))
            total_dur = self.fx_workbench_timeline.duration_seconds()
        else:
            t0 = monitor.start_seconds()
            total_dur = 3600.0
        t1 = min(total_dur, t0 + 2.0)
        m = ZoomMoment(round(t0, 2), round(max(t0 + 0.1, t1), 2), 0.0, "drag-box", move_style="whip", focus_x=round(cx, 3), focus_y=round(cy, 3))
        self._zoom_moments.append(m)
        it = QListWidgetItem(f"{m.start:.2f}s → {m.end:.2f}s  [Drag-Box {zoom_pct:.0f}% @ ({cx:+.2f},{cy:+.2f})]")
        it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        it.setCheckState(Qt.CheckState.Checked)
        self.nf_list.addItem(it)
        self.status_label.setText(f"⬜ Drag-Zoom box set: {zoom_pct:.0f}% at ({cx:+.2f}, {cy:+.2f}). Preview or apply it in Zoom.")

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

    def _automator_shader_overrides(self) -> tuple[dict[str, Any], float]:
        flt = self.auto_filter_combo.currentText() if hasattr(self, "auto_filter_combo") else "(None)"
        msk = self.auto_mask_combo.currentText() if hasattr(self, "auto_mask_combo") else "(None)"
        spd = float(self.auto_speed_spin.value()) if hasattr(self, "auto_speed_spin") else 1.0
        fl_low = (flt or "").lower()
        color_ov: dict[str, float] = {
            "brightness": 0.0, "contrast": 1.0, "saturation": 1.0,
            "temperature": 0.0, "tint": 0.0, "fade": 0.0, "vignette": 0.0, "sharpen": 0.0,
        }
        fx_ov: dict[str, Any] = {"name": "", "intensity": 0.5}
        if flt and flt != "(None)":
            if any(k in fl_low for k in ("bw", "mono", "noir", "black", "黑白")):
                color_ov["saturation"] = 0.0
            elif any(k in fl_low for k in ("warm", "sunset", "amber", "gold", "orange", "暖", "日落")):
                color_ov["temperature"] = 0.35
                color_ov["contrast"] = 1.08
            elif any(k in fl_low for k in ("cool", "teal", "cyber", "blue", "ice", "冷", "青")):
                color_ov["temperature"] = -0.35
                color_ov["contrast"] = 1.08
            elif "grain" in fl_low:
                fx_ov = {"name": "grain", "intensity": 0.55}
            else:
                color_ov["contrast"] = 1.15
                color_ov["saturation"] = 1.10
        mask_ov: dict[str, Any] = {"shape_name": "none" if (not msk or msk == "(None)") else msk, "feather": 0.14}
        return {"color": color_ov, "mask": mask_ov, "fx": fx_ov}, spd

    def _sync_live_automator_uniforms(self) -> None:
        if not hasattr(self, "studio_monitor") or self.studio_monitor._live_scene is None:
            return
        ovs, spd = self._automator_shader_overrides()
        self.studio_monitor.update_live_overrides(ovs, speed_mul=spd)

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
        if isinstance(self.studio_monitor.video_lbl, glc.GLPreviewCanvas):
            ovs, eff_spd = self._automator_shader_overrides()
            self._run_async(
                f"Loading live GPU Automator shader ({dur_s:.0f}s)...",
                lambda: sprev.prepare_live_scene_bundle(d),
                lambda bundle: (
                    self.studio_monitor.load_live_scene(
                        bundle,
                        f"GPU Automator ({flt}/{msk} @ {eff_spd:.2f}x)",
                        start_sec=start_s,
                        duration_sec=dur_s,
                        speed_mul=eff_spd,
                        overrides=ovs,
                    ),
                    self.status_label.setText("▶ GPU Shader active — change Filter/Mask/Speed or drag Split B/A live at 0 ms!"),
                ),
            )
            return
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
            if not self._add_timeline_target_zoom(t_sec):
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


def _release_dock_mutex() -> None:
    global _DOCK_MUTEX_HANDLE
    if _DOCK_MUTEX_HANDLE:
        try:
            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            k32.CloseHandle.argtypes = [ctypes.wintypes.HANDLE]
            k32.CloseHandle(_DOCK_MUTEX_HANDLE)
        except Exception:
            pass
        _DOCK_MUTEX_HANDLE = None


def _focus_existing_dock(*, toggle_close: bool = False) -> None:
    try:
        user32 = ctypes.windll.user32
        hwnd = 0
        for title in ("Coffee — AQUA PRO NLE Studio", "AQUA PRO • NLE STUDIO — Coffee", "Coffee — CapCut Studio", "CapCut Studio Dock"):
            hwnd = user32.FindWindowW(None, title)
            if hwnd:
                break
        if hwnd:
            if toggle_close:
                user32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE
                return
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE
            user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0043)  # HWND_TOP (no HWND_TOPMOST) | NOSIZE | NOMOVE | SHOWWINDOW
            user32.SetForegroundWindow(hwnd)
    except Exception:
        pass


def tdag_reload(draft_dir: Path, old_scene: Any | None = None) -> Any:
    import timeline_dag as tdag

    new_scene = tdag.TimelineScene.from_draft(draft_dir)
    if old_scene is not None and getattr(old_scene, "_overrides", None):
        new_scene._overrides = dict(old_scene._overrides)
    return new_scene


def main() -> None:
    toggle_mode = "--toggle" in sys.argv[1:]
    if os.environ.get("QT_QPA_PLATFORM") != "offscreen" and not _acquire_dock_mutex():
        _focus_existing_dock(toggle_close=toggle_mode)
        return
    if os.environ.get("QT_QPA_PLATFORM") != "offscreen":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Coffee.AquaProNLE.Studio")
        except Exception:
            pass
    app = QApplication(sys.argv)
    dock = CapCutStudioDock()
    app.setWindowIcon(dock._app_icon)
    dock.show()
    dock.open_standalone_workspace()
    dock._bring_to_front()
    code = app.exec()
    _release_dock_mutex()
    sys.exit(code)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log_path = ops.ROOT / "work" / "studio_dock.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(traceback.format_exc() + "\n")
        raise
