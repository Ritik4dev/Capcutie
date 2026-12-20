"""AQUA PRO Source & Effect Controls panel with Keyframe Diamond tracks and Bezier Speed Graph."""

from __future__ import annotations

import math
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QMouseEvent, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

import nle_workspace as nlew
from aqua_ui import AQUA_CYAN, TEXT_DARK_PRIMARY, TEXT_DARK_SECONDARY, format_smpte_timecode, load_aqua_svg_icon
from aqua_ui.animations import AcousticTickRulerSlider, SmoothPanelTransitionStack, SmoothSectionSwitcher
from aqua_ui.nle_dialogs import ColorScopesWidget, HistoryPanelWidget


class KeyframeDiamondTrackWidget(QWidget):
    """Synchronized multi-row keyframe timeline with clickable diamond rhomboids and spline curves."""

    playheadMoved = Signal(float)
    diamondAdded = Signal(str, float)

    ROW_Y: tuple[tuple[str, float], ...] = (
        ("Position", 44.0),
        ("Scale", 70.0),
        ("Rotation", 96.0),
        ("Anchor Point", 122.0),
        ("Opacity", 168.0),
        ("Speed", 216.0),
    )

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(210, 250)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)
        self._duration = 15.0
        self._playhead = 0.0
        self._keyframes: dict[str, list[float]] = {
            "Position": [0.18, 0.55, 0.82],
            "Scale": [0.22, 0.55],
            "Rotation": [0.55],
            "Anchor Point": [0.55],
            "Opacity": [0.15, 0.62, 0.88],
            "Speed": [0.20, 0.58, 0.85],
        }
        self._scrubbing = False
        self._drag_kf: tuple[str, int] | None = None
        self._copied_kf_fracs: list[float] = []

    def set_duration_and_playhead(self, duration_sec: float, playhead_sec: float) -> None:
        self._duration = max(0.5, float(duration_sec or 5.0))
        self._playhead = max(0.0, min(self._duration, float(playhead_sec)))
        self.update()

    def set_keyframes_from_segment(self, keyframe_times_norm: dict[str, list[float]] | None) -> None:
        if keyframe_times_norm:
            for k, vals in keyframe_times_norm.items():
                if k in self._keyframes and vals:
                    self._keyframes[k] = sorted(max(0.0, min(1.0, float(v))) for v in vals)
        self.update()

    def _time_to_x(self, frac: float) -> float:
        return 12.0 + max(0.0, min(1.0, float(frac))) * max(20.0, float(self.width() - 24))

    def _x_to_time(self, x: float) -> float:
        w = max(20.0, float(self.width() - 24))
        frac = max(0.0, min(1.0, (x - 12.0) / w))
        return frac * self._duration

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position()
            if pos.y() <= 28.0:
                self._scrubbing = True
                t = self._x_to_time(pos.x())
                self._playhead = t
                self.update()
                self.playheadMoved.emit(t)
                event.accept()
                return
            # Check row hit -> toggle/seek diamond keyframe
            frac = max(0.0, min(1.0, (pos.x() - 12.0) / max(20.0, float(self.width() - 24))))
            for prop_name, ry in self.ROW_Y:
                if abs(pos.y() - ry) <= 12.0:
                    pts = self._keyframes.setdefault(prop_name, [])
                    hit_i = next((i for i, f in enumerate(pts) if abs(self._time_to_x(f) - pos.x()) <= 7.0), -1)
                    if hit_i >= 0:
                        t = pts[hit_i] * self._duration
                        self._playhead = t
                        self._drag_kf = (prop_name, hit_i)
                        self.playheadMoved.emit(t)
                    else:
                        pts.append(round(frac, 3))
                        pts.sort()
                        self.diamondAdded.emit(prop_name, frac * self._duration)
                    self.update()
                    event.accept()
                    return
        elif event.button() == Qt.MouseButton.RightButton:
            pos = event.position()
            for prop_name, ry in self.ROW_Y:
                if abs(pos.y() - ry) <= 12.0:
                    pts = self._keyframes.setdefault(prop_name, [])
                    hit_i = next((i for i, f in enumerate(pts) if abs(self._time_to_x(f) - pos.x()) <= 8.0), -1)
                    menu = QMenu(self)
                    if hit_i >= 0:
                        act_del = menu.addAction(f"Delete '{prop_name}' Keyframe")
                        act_del.triggered.connect(lambda: (pts.pop(hit_i), self.update()))
                    act_cpy = menu.addAction(f"Copy '{prop_name}' Keyframes")
                    act_cpy.triggered.connect(lambda: setattr(self, "_copied_kf_fracs", list(pts)))
                    if self._copied_kf_fracs:
                        act_pst = menu.addAction(f"Paste Keyframes to '{prop_name}'")
                        act_pst.triggered.connect(lambda: (self._keyframes.__setitem__(prop_name, list(self._copied_kf_fracs)), self.update()))
                    menu.exec(self.mapToGlobal(pos.toPoint()))
                    event.accept()
                    return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_kf is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            prop_name, hit_i = self._drag_kf
            pts = self._keyframes.get(prop_name, [])
            if 0 <= hit_i < len(pts):
                frac = max(0.0, min(1.0, (event.position().x() - 12.0) / max(20.0, float(self.width() - 24))))
                pts[hit_i] = round(frac, 3)
                pts.sort()
                new_i = pts.index(round(frac, 3))
                self._drag_kf = (prop_name, new_i)
                self.update()
                event.accept()
                return
        if self._scrubbing and (event.buttons() & Qt.MouseButton.LeftButton):
            t = self._x_to_time(event.position().x())
            self._playhead = t
            self.update()
            self.playheadMoved.emit(t)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._scrubbing = False
        self._drag_kf = None
        super().mouseReleaseEvent(event)

    def paintEvent(self, event: Any) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        p.fillRect(self.rect(), QColor(12, 17, 26, 210))
        p.setPen(QPen(QColor(255, 255, 255, 18), 1.0))
        p.drawRect(self.rect().adjusted(0, 0, -1, -1))

        # Top Ruler
        p.fillRect(QRectF(0, 0, w, 24.0), QColor(18, 24, 36, 220))
        p.setFont(QFont("JetBrains Mono", 7))
        p.setPen(QColor("#64748B"))
        for i in range(5):
            frac = i / 4.0
            x = self._time_to_x(frac)
            p.drawLine(QPointF(x, 18), QPointF(x, h))
            sec = frac * self._duration
            p.drawText(QRectF(x - 24, 2, 48, 16), Qt.AlignmentFlag.AlignCenter, f"{int(sec // 60):02d}:{sec % 60:04.1f}")

        # Row guides, Bezier connection curves & keyframe diamonds
        for prop_name, ry in self.ROW_Y:
            p.setPen(QPen(QColor(255, 255, 255, 16), 1.0))
            p.drawLine(QPointF(8.0, ry), QPointF(w - 8.0, ry))
            pts = sorted(self._keyframes.get(prop_name) or [])
            if len(pts) >= 2:
                spline = QPainterPath(QPointF(self._time_to_x(pts[0]), ry + 2.0))
                for idx_k, (f0, f1) in enumerate(zip(pts, pts[1:])):
                    x0, x1 = self._time_to_x(f0), self._time_to_x(f1)
                    y0 = ry + (3.0 if idx_k % 2 == 0 else -4.0)
                    y1 = ry + (-4.0 if idx_k % 2 == 0 else 2.0)
                    spline.cubicTo(QPointF((x0 + x1) * 0.5, y0), QPointF((x0 + x1) * 0.5, y1), QPointF(x1, y1))
                p.setPen(QPen(QColor(186, 230, 253, 180), 1.4))
                p.drawPath(spline)
            for f in pts:
                kx = self._time_to_x(f)
                ky = ry
                near = abs(f * self._duration - self._playhead) <= (self._duration * 0.04)
                diamond = QPainterPath()
                r = 4.6
                diamond.moveTo(kx, ky - r)
                diamond.lineTo(kx + r, ky)
                diamond.lineTo(kx, ky + r)
                diamond.lineTo(kx - r, ky)
                diamond.closeSubpath()
                p.setBrush(QColor("#38BDF8") if near else QColor("#94A3B8"))
                p.setPen(QPen(QColor("#F8FAFC"), 1.0))
                p.drawPath(diamond)

        # Playhead line + cap
        px = self._time_to_x(self._playhead / max(0.1, self._duration))
        p.setPen(QPen(QColor(AQUA_CYAN), 1.6))
        p.drawLine(QPointF(px, 6.0), QPointF(px, h))
        p.setBrush(QColor(AQUA_CYAN))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRect(QRectF(px - 4.0, 2.0, 8.0, 6.0))
        p.end()


class BezierSpeedGraphCanvas(QWidget):
    """Interactive Bezier speed ramp graph matching Effect Controls Speed Graph."""

    curveChanged = Signal(float, float, float)  # start_pct, peak_pct, peak_t

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(88)
        self.setMaximumHeight(118)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self._nodes = [0.22, 0.72, 0.25, 0.82]  # normalized Y values [0..1]
        self._drag_node = -1

    def _node_points(self, box: QRectF) -> list[QPointF]:
        xs = [0.06, 0.34, 0.62, 0.92]
        return [
            QPointF(box.left() + xs[i] * box.width(), box.bottom() - self._nodes[i] * box.height())
            for i in range(4)
        ]

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            box = QRectF(8, 8, max(20, self.width() - 16), max(20, self.height() - 16))
            pts = self._node_points(box)
            pos = event.position()
            for idx, pt in enumerate(pts):
                if math.hypot(pt.x() - pos.x(), pt.y() - pos.y()) <= 11.0:
                    self._drag_node = idx
                    event.accept()
                    return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_node >= 0 and (event.buttons() & Qt.MouseButton.LeftButton):
            box = QRectF(8, 8, max(20, self.width() - 16), max(20, self.height() - 16))
            nv = max(0.05, min(0.95, (box.bottom() - event.position().y()) / max(1.0, box.height())))
            self._nodes[self._drag_node] = round(nv, 3)
            self.update()
            self.curveChanged.emit(round(50 + self._nodes[0] * 150, 1), round(50 + self._nodes[1] * 150, 1), 0.34)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_node = -1
        super().mouseReleaseEvent(event)

    def paintEvent(self, event: Any) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        outer = QRectF(1, 1, max(10, self.width() - 2), max(10, self.height() - 2))
        p.setBrush(QColor(11, 16, 25, 220))
        p.setPen(QPen(QColor(255, 255, 255, 24), 1.0))
        p.drawRoundedRect(outer, 7.0, 7.0)

        box = outer.adjusted(10, 10, -10, -10)
        p.setPen(QPen(QColor(255, 255, 255, 20), 1.0, Qt.PenStyle.DashLine))
        for r in (0.25, 0.5, 0.75):
            y = box.top() + r * box.height()
            p.drawLine(QPointF(box.left(), y), QPointF(box.right(), y))
            x = box.left() + r * box.width()
            p.drawLine(QPointF(x, box.top()), QPointF(x, box.bottom()))

        pts = self._node_points(box)
        path = QPainterPath(pts[0])
        path.cubicTo(
            QPointF((pts[0].x() + pts[1].x()) * 0.5, pts[0].y()),
            QPointF((pts[0].x() + pts[1].x()) * 0.5, pts[1].y()),
            pts[1],
        )
        path.cubicTo(
            QPointF((pts[1].x() + pts[2].x()) * 0.5, pts[1].y()),
            QPointF((pts[1].x() + pts[2].x()) * 0.5, pts[2].y()),
            pts[2],
        )
        path.cubicTo(
            QPointF((pts[2].x() + pts[3].x()) * 0.5, pts[2].y()),
            QPointF((pts[2].x() + pts[3].x()) * 0.5, pts[3].y()),
            pts[3],
        )
        # Soft glow under curve
        p.setPen(QPen(QColor(56, 189, 248, 80), 4.0))
        p.drawPath(path)
        p.setPen(QPen(QColor("#E2E8F0"), 1.8))
        p.drawPath(path)

        for i, pt in enumerate(pts):
            p.setBrush(QColor("#38BDF8") if i == self._drag_node else QColor("#E2E8F0"))
            p.setPen(QPen(QColor("#0F172A"), 1.2))
            p.drawEllipse(pt, 4.2, 4.2)
        p.end()


class SourceEffectControlsPanel(QFrame):
    """AQUA PRO Center-Left Source & Effect Controls + Layer Inspector unified panel."""

    transformParamChanged = Signal(str, float)       # field ('pos_x'|'pos_y'|'scale'|'rotation_deg'|'alpha'), value
    blendModeChanged = Signal(str)
    speedCurveAdjusted = Signal(float, float, float)
    playheadScrubRequested = Signal(float)
    keyframeToggleRequested = Signal(str, float)     # prop_name, current_value

    def __init__(self, inspector_panel: nlew.ContextualInspectorPanel, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("AquaGlassPanel")
        self.inspector_panel = inspector_panel
        self._syncing = False

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Compact Sub-Tab Strip (avoids double-stacking panel headers under AutoHideEdgePane)
        tabs = QFrame(self)
        tabs.setStyleSheet("border-bottom: 1px solid rgba(255,255,255,0.08); background: rgba(13,18,28,0.65); padding: 2px 6px;")
        tlay = QHBoxLayout(tabs)
        tlay.setContentsMargins(8, 3, 8, 3)
        tlay.setSpacing(6)
        self.sub_switcher = SmoothSectionSwitcher(("Source", "Effect Controls", "Audio Mixer", "Inspector", "Scopes & History"), compact=True)
        self.sub_switcher.set_active_index(1, animate=False, emit_signal=False)
        self.sub_switcher.sectionChanged.connect(lambda idx, _nm: self.set_subtab(idx))
        tlay.addWidget(self.sub_switcher, 1)
        self.clip_badge = QLabel("No clip")
        self.clip_badge.setObjectName("AquaSpecTag")
        tlay.addWidget(self.clip_badge)
        root.addWidget(tabs)

        # Stacked Modes with Smooth 220ms Transition
        self.stack = SmoothPanelTransitionStack(self)
        self.stack.addWidget(self._build_source_info_page())
        self.stack.addWidget(self._build_effect_controls_page())
        self.stack.addWidget(self._build_audio_mixer_page())
        self.stack.addWidget(self.inspector_panel)
        self.stack.addWidget(self._build_scopes_history_page())
        self.stack.setCurrentIndex(1)
        root.addWidget(self.stack, 1)

    def set_subtab(self, idx: int) -> None:
        i = max(0, min(self.stack.count() - 1, int(idx)))
        self.stack.setCurrentIndex(i)
        if hasattr(self, "sub_switcher"):
            self.sub_switcher.set_active_index(i, animate=True, emit_signal=False)

    def show_layer_inspector_for_selection(self) -> None:
        """Auto-switch smoothly when user clicks a caption, overlay, or effect."""
        self.set_subtab(3)

    def show_effect_recipe(self, fx_meta: dict[str, Any], params: dict[str, Any] | None = None) -> None:
        """Populate Inspector with parameters for a clicked effect tile and switch cleanly."""
        self.clip_badge.setText(str(fx_meta.get("title") or fx_meta.get("id") or "Effect")[:18])
        self.inspector_panel.load_effect_recipe(fx_meta, params)
        self.set_subtab(3)

    def _build_scopes_history_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(8)
        self.color_scopes = ColorScopesWidget(w)
        self.history_panel = HistoryPanelWidget(w)
        lay.addWidget(self.color_scopes)
        lay.addWidget(self.history_panel, 1)
        return w

    def _build_source_info_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(14, 14, 14, 14)
        self.source_summary = QLabel("Select a sequence clip to view resolution, codec & frame rate.")
        self.source_summary.setWordWrap(True)
        self.source_summary.setObjectName("Muted")
        lay.addWidget(self.source_summary)
        lay.addStretch(1)
        return w

    def _build_audio_mixer_page(self) -> QWidget:
        w = QWidget()
        lay = QGridLayout(w)
        lay.setContentsMargins(14, 14, 14, 14)
        for col, ch in enumerate(("A1 Dialog", "A2 Music", "A3 SFX")):
            lbl = QLabel(ch)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            s = QSlider(Qt.Orientation.Vertical)
            s.setRange(0, 120)
            s.setValue(100 if col != 1 else 68)
            lay.addWidget(lbl, 0, col)
            lay.addWidget(s, 1, col, alignment=Qt.AlignmentFlag.AlignHCenter)
        return w

    def _make_cyan_spin(self, lo: float, hi: float, val: float, step: float, suffix: str = "") -> QDoubleSpinBox:
        sp = QDoubleSpinBox()
        sp.setRange(lo, hi)
        sp.setValue(val)
        sp.setSingleStep(step)
        if suffix:
            sp.setSuffix(suffix)
        sp.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
        sp.setStyleSheet(
            "background: rgba(13,18,28,0.65); color: #38BDF8; font-family: 'JetBrains Mono', Consolas; "
            "font-size: 11px; border: 1px solid rgba(56,189,248,0.28); border-radius: 4px; padding: 1px 4px;"
        )
        sp.setFixedWidth(68)
        return sp

    def _build_effect_controls_page(self) -> QWidget:
        w = QWidget()
        outer = QHBoxLayout(w)
        outer.setContentsMargins(8, 8, 8, 8)
        outer.setSpacing(8)

        # Left Parameter Tree + Speed Graph
        left = QFrame()
        left.setMinimumWidth(285)
        l_lay = QVBoxLayout(left)
        l_lay.setContentsMargins(0, 0, 0, 0)
        l_lay.setSpacing(6)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        tree_w = QWidget()
        grid = QGridLayout(tree_w)
        grid.setContentsMargins(2, 2, 4, 2)
        grid.setSpacing(5)

        kf_icon = load_aqua_svg_icon("keyframe-diamond", 12)

        def _sec_header(row: int, title: str) -> None:
            hl = QLabel(f"▾  {title}")
            hl.setStyleSheet("color: #E2E8F0; font-weight: 600; font-size: 11px; padding-top: 3px;")
            grid.addWidget(hl, row, 0, 1, 3)

        _sec_header(0, "Motion")
        grid.addWidget(QLabel("Position X/Y"), 1, 0)
        pos_row = QHBoxLayout()
        pos_row.setSpacing(4)
        self.ec_pos_x = self._make_cyan_spin(-1.5, 1.5, 0.0, 0.02)
        self.ec_pos_y = self._make_cyan_spin(-1.5, 1.5, 0.0, 0.02)
        self.ec_pos_x.valueChanged.connect(lambda v: (not self._syncing) and self.transformParamChanged.emit("pos_x", float(v)))
        self.ec_pos_y.valueChanged.connect(lambda v: (not self._syncing) and self.transformParamChanged.emit("pos_y", float(v)))
        pos_row.addWidget(self.ec_pos_x)
        pos_row.addWidget(self.ec_pos_y)
        grid.addLayout(pos_row, 1, 1)
        b_kf1 = QPushButton()
        b_kf1.setIcon(kf_icon)
        b_kf1.setFixedSize(20, 20)
        b_kf1.setFlat(True)
        b_kf1.setToolTip("Toggle Position keyframe at playhead")
        b_kf1.clicked.connect(lambda: (self.keyframeToggleRequested.emit("PositionX", float(self.ec_pos_x.value())), self.keyframeToggleRequested.emit("PositionY", float(self.ec_pos_y.value()))))
        grid.addWidget(b_kf1, 1, 2)

        grid.addWidget(QLabel("Scale"), 2, 0)
        self.ec_scale = self._make_cyan_spin(10.0, 400.0, 100.0, 2.0, "%")
        self.ec_scale.valueChanged.connect(lambda v: (not self._syncing) and self.transformParamChanged.emit("scale", float(v) / 100.0))
        grid.addWidget(self.ec_scale, 2, 1)
        b_kf2 = QPushButton()
        b_kf2.setIcon(kf_icon)
        b_kf2.setFixedSize(20, 20)
        b_kf2.setFlat(True)
        b_kf2.setToolTip("Toggle Scale keyframe at playhead")
        b_kf2.clicked.connect(lambda: self.keyframeToggleRequested.emit("Scale", float(self.ec_scale.value()) / 100.0))
        grid.addWidget(b_kf2, 2, 2)

        grid.addWidget(QLabel("Rotation"), 3, 0)
        self.ec_rot = self._make_cyan_spin(-180.0, 180.0, 0.0, 1.0, "°")
        self.ec_rot.valueChanged.connect(lambda v: (not self._syncing) and self.transformParamChanged.emit("rotation_deg", float(v)))
        grid.addWidget(self.ec_rot, 3, 1)
        b_kf3 = QPushButton()
        b_kf3.setIcon(kf_icon)
        b_kf3.setFixedSize(20, 20)
        b_kf3.setFlat(True)
        b_kf3.setToolTip("Toggle Rotation keyframe at playhead")
        b_kf3.clicked.connect(lambda: self.keyframeToggleRequested.emit("Rotation", float(self.ec_rot.value())))
        grid.addWidget(b_kf3, 3, 2)

        _sec_header(4, "Opacity")
        grid.addWidget(QLabel("Opacity"), 5, 0)
        self.ec_alpha = self._make_cyan_spin(0.0, 100.0, 100.0, 2.0, "%")
        self.ec_alpha.valueChanged.connect(lambda v: (not self._syncing) and self.transformParamChanged.emit("alpha", float(v) / 100.0))
        grid.addWidget(self.ec_alpha, 5, 1)
        b_kf4 = QPushButton()
        b_kf4.setIcon(kf_icon)
        b_kf4.setFixedSize(20, 20)
        b_kf4.setFlat(True)
        b_kf4.setToolTip("Toggle Opacity keyframe at playhead")
        b_kf4.clicked.connect(lambda: self.keyframeToggleRequested.emit("Opacity", float(self.ec_alpha.value()) / 100.0))
        grid.addWidget(b_kf4, 5, 2)

        grid.addWidget(QLabel("Blend Mode"), 6, 0)
        self.ec_blend = QComboBox()
        self.ec_blend.addItems(["Normal", "Screen", "Overlay", "Multiply", "Add", "Lighten"])
        self.ec_blend.currentTextChanged.connect(lambda s: self.blendModeChanged.emit(s.lower()))
        grid.addWidget(self.ec_blend, 6, 1)

        _sec_header(7, "Speed Graph")
        self.speed_pct_lbl = QLabel("128% Retime")
        self.speed_pct_lbl.setStyleSheet("color: #38BDF8; font-family: 'JetBrains Mono', Consolas; font-size: 11px;")
        grid.addWidget(self.speed_pct_lbl, 7, 1)

        scroll.setWidget(tree_w)
        l_lay.addWidget(scroll, 1)

        self.rot_ruler = AcousticTickRulerSlider("Rotation Tick Ruler", minimum=-90, maximum=90, value=0, suffix="°")
        self.rot_ruler.valueChanged.connect(lambda v: self.ec_rot.setValue(float(v)))
        l_lay.addWidget(self.rot_ruler)

        self.speed_graph = BezierSpeedGraphCanvas()
        self.speed_graph.curveChanged.connect(self._on_speed_curve_changed)
        l_lay.addWidget(self.speed_graph)
        outer.addWidget(left, 5)

        # Right Keyframe Diamond Timeline
        self.kf_track = KeyframeDiamondTrackWidget()
        self.kf_track.playheadMoved.connect(self.playheadScrubRequested.emit)
        self.kf_track.diamondAdded.connect(self._on_track_diamond_added)
        outer.addWidget(self.kf_track, 4)
        return w

    def _on_track_diamond_added(self, prop_name: str, _t_sec: float) -> None:
        val_map = {
            "Position": float(self.ec_pos_x.value()),
            "Scale": float(self.ec_scale.value()) / 100.0,
            "Rotation": float(self.ec_rot.value()),
            "Opacity": float(self.ec_alpha.value()) / 100.0,
        }
        if prop_name in val_map:
            self.keyframeToggleRequested.emit(prop_name, val_map[prop_name])

    def _on_speed_curve_changed(self, s0: float, peak: float, pt: float) -> None:
        self.speed_pct_lbl.setText(f"{peak:.0f}% Retime")
        self.speedCurveAdjusted.emit(s0, peak, pt)

    def sync_from_state(self, tl_sec: float, duration_sec: float, eval_state: Any | None = None) -> None:
        self.kf_track.set_duration_and_playhead(duration_sec, tl_sec)
        if eval_state is not None and not self._syncing:
            self._syncing = True
            try:
                tf = eval_state.transform
                self.ec_pos_x.setValue(float(tf.pos_x))
                self.ec_pos_y.setValue(float(tf.pos_y))
                self.ec_scale.setValue(float(tf.scale_x) * 100.0)
                self.ec_rot.setValue(float(tf.rotation_deg))
                self.ec_alpha.setValue(float(tf.alpha) * 100.0)
            finally:
                self._syncing = False
