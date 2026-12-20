"""AQUA PRO • NLE STUDIO design tokens, theme QSS, SVG icons, and staggered reveal animations."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Iterable

from PySide6.QtCore import (
    QEasingCurve,
    QObject,
    QParallelAnimationGroup,
    QPropertyAnimation,
    QSequentialAnimationGroup,
    Qt,
    QTimer,
)
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QGraphicsOpacityEffect, QWidget

ROOT = Path(__file__).resolve().parents[1]
ASSETS_ROOT = ROOT / "assets" / "aqua_pro" / "AQUA_PRO_NLE_Design_System"
TOKENS_PATH = ASSETS_ROOT / "tokens" / "design-tokens.json"
SVG_DIR = ASSETS_ROOT / "svg_icons"


def load_design_tokens() -> dict[str, Any]:
    if TOKENS_PATH.exists():
        return dict(json.loads(TOKENS_PATH.read_text(encoding="utf-8")))
    return {}


TOKENS = load_design_tokens()

# Exact Design Tokens from AQUA_PRO_NLE_Design_System/tokens/design-tokens.json
OBSIDIAN_BASE = "#0D1117"
PANEL_GLASS = "rgba(18, 24, 34, 0.90)"
PANEL_SOLID = "#121822"
PANEL_ELEVATED = "#18202E"
BORDER_HAIRLINE = "rgba(255, 255, 255, 0.10)"
PORCELAIN_REST = "#EEF2F6"
PORCELAIN_HOVER = "#FFFFFF"
AQUA_CYAN = "#38BDF8"
PRIMARY_COBALT = "#2563EB"
WAVEFORM_CYAN = "#22D3EE"
AMBER_LIGHT = "#D99B72"
AMBER_DARK = "#9E6340"
TEXT_DARK_PRIMARY = "#F8FAFC"
TEXT_DARK_SECONDARY = "#94A3B8"
TEXT_PORCELAIN_PRIMARY = "#0F172A"
TEXT_PORCELAIN_SECONDARY = "#475569"

FONT_DISPLAY = "Plus Jakarta Sans, Segoe UI Semibold, sans-serif"
FONT_UI = "Inter, Segoe UI, sans-serif"
FONT_MONO = "JetBrains Mono, Consolas, monospace"


def format_smpte_timecode(seconds: float, fps: float = 30.0) -> str:
    """Format seconds into tabular SMPTE HH:MM:SS:FF matching 00:14:23:12."""
    total = max(0.0, float(seconds))
    hrs = int(total // 3600)
    rem = total % 3600
    mins = int(rem // 60)
    secs = int(rem % 60)
    frames = int(round((total - math.floor(total)) * max(1.0, fps))) % max(1, int(round(fps)))
    return f"{hrs:02d}:{mins:02d}:{secs:02d}:{frames:02d}"


_ICON_CACHE: dict[tuple[str, int, str], QIcon] = {}


def load_aqua_svg_icon(name: str, size: int = 18, tint_hex: str | None = None) -> QIcon:
    """Render an AQUA PRO SVG icon cleanly into a sharp DPI-safe QIcon."""
    from PySide6.QtGui import QGuiApplication

    if QGuiApplication.instance() is None:
        return QIcon()
    key = (str(name), int(size), str(tint_hex or ""))
    if key in _ICON_CACHE:
        return _ICON_CACHE[key]
    svg_name = name if name.endswith(".svg") else f"{name}.svg"
    path = SVG_DIR / svg_name
    if not path.exists():
        return QIcon()
    raw = path.read_text(encoding="utf-8")
    if tint_hex:
        raw = raw.replace("#38BDF8", tint_hex).replace("#22D3EE", tint_hex).replace("#F8FAFC", tint_hex)
    renderer = QSvgRenderer(raw.encode("utf-8"))
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    renderer.render(painter)
    painter.end()
    icon = QIcon(pm)
    _ICON_CACHE[key] = icon
    return icon


def build_aqua_pro_qss() -> str:
    """Master PySide6 stylesheet faithfully matching the AQUA PRO • NLE STUDIO mockups."""
    return f"""
    QWidget#AquaProRoot {{
        background: qradialgradient(
            cx: 0.42, cy: 0.04, radius: 0.95,
            fx: 0.42, fy: 0.02,
            stop: 0 #5C3D2E,
            stop: 0.30 #1B1D26,
            stop: 0.72 #0F141E,
            stop: 1.0 {OBSIDIAN_BASE}
        );
        color: {TEXT_DARK_PRIMARY};
        font-family: "Inter", "Segoe UI";
        font-size: 12px;
    }}
    QFrame#AquaTitleBar {{
        background: rgba(13, 17, 23, 0.94);
        border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    }}
    QFrame#AquaUtilityBar {{
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(22, 29, 41, 0.94), stop:1 rgba(15, 20, 29, 0.94));
        border-bottom: 1px solid rgba(255, 255, 255, 0.10);
    }}
    QFrame#AquaGlassPanel, QFrame#NLEPane {{
        background: rgba(16, 22, 33, 0.88);
        border: 1px solid rgba(255, 255, 255, 0.11);
        border-radius: 10px;
    }}
    QFrame#AquaPanelHeader {{
        background: rgba(13, 18, 28, 0.82);
        border-bottom: 1px solid rgba(255, 255, 255, 0.09);
        border-top-left-radius: 9px;
        border-top-right-radius: 9px;
    }}
    QLabel#AquaPanelTitle {{
        color: {TEXT_DARK_PRIMARY};
        font-family: "Plus Jakarta Sans", "Segoe UI Semibold";
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 0.08em;
    }}
    QLabel#AquaSpecTag {{
        color: #64748B;
        font-family: "JetBrains Mono", "Consolas";
        font-size: 10px;
    }}
    QLabel#Muted {{
        color: {TEXT_DARK_SECONDARY};
        font-size: 11px;
    }}
    QLabel#TimecodeDisplay {{
        color: {TEXT_DARK_PRIMARY};
        font-family: "JetBrains Mono", "Consolas";
        font-size: 16px;
        font-weight: 600;
    }}
    QLabel#TimecodeCyan {{
        color: {AQUA_CYAN};
        font-family: "JetBrains Mono", "Consolas";
        font-size: 13px;
        font-weight: 600;
    }}
    QPushButton#AquaToolBtn, QToolButton#AquaToolBtn {{
        background: rgba(255, 255, 255, 0.04);
        color: #CBD5E1;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 6px;
        padding: 4px 8px;
        font-size: 11px;
        font-weight: 500;
    }}
    QPushButton#AquaToolBtn:hover, QToolButton#AquaToolBtn:hover {{
        background: rgba(56, 189, 248, 0.14);
        border-color: rgba(56, 189, 248, 0.45);
        color: #F8FAFC;
    }}
    QPushButton#AquaToolBtn:checked {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(56, 189, 248, 0.30), stop:1 rgba(37, 99, 235, 0.35));
        border: 1px solid {AQUA_CYAN};
        color: #F8FAFC;
    }}
    QPushButton#AquaNavPill {{
        background: transparent;
        color: #94A3B8;
        border: none;
        border-bottom: 2px solid transparent;
        padding: 5px 8px;
        font-size: 11px;
        font-weight: 500;
    }}
    QPushButton#AquaNavPill:hover {{
        color: #E2E8F0;
    }}
    QPushButton#AquaNavPill:checked {{
        color: {AQUA_CYAN};
        border-bottom: 2px solid {AQUA_CYAN};
        font-weight: 600;
    }}
    QPushButton#AquaExportCTA, QToolButton#AquaExportCTA {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #D99B72, stop:1 #9E6340);
        color: #FFFDFB;
        border: 1px solid rgba(255, 224, 194, 0.45);
        border-radius: 7px;
        padding: 5px 14px;
        font-weight: 600;
        font-size: 12px;
    }}
    QPushButton#AquaExportCTA:hover, QToolButton#AquaExportCTA:hover {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #E5AC84, stop:1 #B1714B);
    }}
    QPushButton#AquaMenuLink {{
        background: transparent;
        color: #94A3B8;
        border: none;
        padding: 2px 5px;
        font-size: 11px;
    }}
    QPushButton#AquaMenuLink:hover {{
        color: #F8FAFC;
        background: rgba(255, 255, 255, 0.06);
        border-radius: 4px;
    }}
    QSplitter::handle {{
        background: rgba(255, 255, 255, 0.08);
        min-width: 6px;
        min-height: 6px;
    }}
    QSplitter::handle:horizontal {{
        border-left: 1px solid rgba(255, 255, 255, 0.06);
        border-right: 1px solid rgba(255, 255, 255, 0.06);
    }}
    QSplitter::handle:vertical {{
        border-top: 1px solid rgba(255, 255, 255, 0.06);
        border-bottom: 1px solid rgba(255, 255, 255, 0.06);
    }}
    QSplitter::handle:hover {{
        background: rgba(56, 189, 248, 0.65);
    }}
    QSpinBox, QDoubleSpinBox {{
        background: #131823;
        color: {TEXT_DARK_PRIMARY};
        border: 1px solid rgba(255, 255, 255, 0.14);
        border-radius: 5px;
        padding: 3px 22px 3px 7px;
        font-family: "JetBrains Mono", "Consolas";
        font-size: 11px;
        min-height: 22px;
    }}
    QSpinBox:focus, QDoubleSpinBox:focus {{
        border-color: {AQUA_CYAN};
    }}
    QSpinBox::up-button, QDoubleSpinBox::up-button {{
        subcontrol-origin: border;
        subcontrol-position: top right;
        width: 18px;
        background: rgba(255, 255, 255, 0.06);
        border-left: 1px solid rgba(255, 255, 255, 0.10);
        border-bottom: 1px solid rgba(255, 255, 255, 0.08);
        border-top-right-radius: 5px;
    }}
    QSpinBox::down-button, QDoubleSpinBox::down-button {{
        subcontrol-origin: border;
        subcontrol-position: bottom right;
        width: 18px;
        background: rgba(255, 255, 255, 0.06);
        border-left: 1px solid rgba(255, 255, 255, 0.10);
        border-bottom-right-radius: 5px;
    }}
    QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover,
    QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {{
        background: rgba(56, 189, 248, 0.25);
    }}
    QDialog, QMessageBox, QFileDialog {{
        background-color: #121822;
        color: {TEXT_DARK_PRIMARY};
    }}
    QDialog QListWidget, QDialog QTableWidget, QDialog QTreeView, QFileDialog QListView, QFileDialog QTreeView {{
        background-color: #18202E;
        color: {TEXT_DARK_PRIMARY};
        border: 1px solid rgba(255, 255, 255, 0.14);
    }}
    """


class StaggeredRevealOrchestrator(QObject):
    """Animates workspace sections & child cards sequentially one after another."""

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._active_group: QSequentialAnimationGroup | None = None

    def animate_sections(
        self,
        sections: Iterable[QWidget],
        *,
        step_duration_ms: int = 230,
        overlap_pause_ms: int = 55,
    ) -> None:
        widgets = [w for w in sections if w is not None]
        if not widgets:
            return
        # Under offscreen CI tests skip visual opacity effects cleanly
        import os
        if os.environ.get("QT_QPA_PLATFORM") == "offscreen":
            for w in widgets:
                w.show()
            return

        if self._active_group is not None:
            self._active_group.stop()
            self._active_group.deleteLater()

        from PySide6.QtOpenGLWidgets import QOpenGLWidget

        seq = QSequentialAnimationGroup(self)
        anim_widgets: list[QWidget] = []
        for idx, w in enumerate(widgets):
            # Never apply QGraphicsOpacityEffect to a QOpenGLWidget ancestor on Windows
            # (causes broken DWM/FBO backing store and solid black monitor/dialogs).
            if isinstance(w, QOpenGLWidget) or w.findChildren(QOpenGLWidget):
                w.show()
                continue
            anim_widgets.append(w)
            eff = w.graphicsEffect()
            if not isinstance(eff, QGraphicsOpacityEffect):
                eff = QGraphicsOpacityEffect(w)
                w.setGraphicsEffect(eff)
            eff.setOpacity(0.0)
            anim = QPropertyAnimation(eff, b"opacity", seq)
            anim.setDuration(max(80, int(step_duration_ms)))
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            seq.addAnimation(anim)
            if idx < len(widgets) - 1 and overlap_pause_ms > 0:
                seq.addPause(int(overlap_pause_ms))

        def _cleanup() -> None:
            for w in anim_widgets:
                try:
                    w.setGraphicsEffect(None)
                except RuntimeError:
                    pass

        if not anim_widgets:
            return
        seq.finished.connect(_cleanup)
        self._active_group = seq
        seq.start()

    def animate_cards(self, cards: Iterable[QWidget], *, stagger_ms: int = 48) -> None:
        """Sequential micro-fade entrance across grid cards when switching tabs."""
        import os
        items = [c for c in cards if c is not None]
        if not items or os.environ.get("QT_QPA_PLATFORM") == "offscreen":
            return
        for idx, card in enumerate(items):
            eff = card.graphicsEffect()
            if not isinstance(eff, QGraphicsOpacityEffect):
                eff = QGraphicsOpacityEffect(card)
                card.setGraphicsEffect(eff)
            eff.setOpacity(0.0)

            def _fire(c: QWidget = card, e: QGraphicsOpacityEffect = eff) -> None:
                a = QPropertyAnimation(e, b"opacity", c)
                a.setDuration(220)
                a.setStartValue(0.0)
                a.setEndValue(1.0)
                a.setEasingCurve(QEasingCurve.Type.OutBack)
                a.finished.connect(lambda: c.setGraphicsEffect(None))
                a.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)

            QTimer.singleShot(idx * max(15, int(stagger_ms)), _fire)
