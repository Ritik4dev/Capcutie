"""Standalone NLE workspace widgets for Coffee — CapCut Studio.

Provides:
  - AutoHideEdgePane: Resizable splitter panel that can right-click auto-hide to a
    thin 7px edge rail and smoothly reveal on cursor hover / collapse on leave.
  - ContextualInspectorPanel: Live layer credentials editor triggered by clicking
    any caption, overlay, or video clip in the preview monitor or timeline.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import QEvent, QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QCursor
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QSplitter,
    QVBoxLayout,
    QWidget,
)


_FONT_CANDIDATES: list[tuple[str, str]] = [
    ("Default (Draft Font)", ""),
    ("Impact (Bold Viral)", r"C:\Windows\Fonts\impact.ttf"),
    ("Arial Bold", r"C:\Windows\Fonts\arialbd.ttf"),
    ("Segoe UI Semibold", r"C:\Windows\Fonts\seguisb.ttf"),
    ("Montserrat ExtraBold", r"C:\Windows\Fonts\Montserrat-ExtraBold.ttf"),
    ("Georgia Bold", r"C:\Windows\Fonts\georgiab.ttf"),
    ("Consolas Bold", r"C:\Windows\Fonts\consolab.ttf"),
]


class AutoHideEdgePane(QFrame):
    """Splitter-hosted pane supporting right-click auto-hide, pop-out undocking (#10), and focus outline (#14)."""

    autoHideChanged = Signal(bool)
    maximizeRequested = Signal()
    undockRequested = Signal(object)  # self

    RAIL_THICKNESS = 7

    def __init__(
        self,
        title: str,
        edge: str = "left",
        content: QWidget | None = None,
        *,
        default_size: int = 280,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("NLEPane")
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self._title = str(title)
        self._edge = str(edge).lower() if edge in ("left", "right", "bottom", "top") else "left"
        self._horizontal = self._edge in ("left", "right")
        self._auto_hide = False
        self._hover_open = False
        self._saved_size = max(120, int(default_size))
        self._splitter: QSplitter | None = None
        self._splitter_index: int = -1
        self._float_dlg: QDialog | None = None
        self._docked_content: QWidget | None = content

        self.setMouseTracking(True)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_pane_context_menu)

        self._leave_timer = QTimer(self)
        self._leave_timer.setSingleShot(True)
        self._leave_timer.timeout.connect(self._check_collapse_on_leave)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Compact 7px hover strip visible when collapsed
        self._rail = QFrame(self)
        self._rail.setObjectName("EdgeHoverRail")
        self._rail.setMouseTracking(True)
        self._rail.setToolTip(f"{self._title} (hover to reveal · right-click to pin)")
        self._rail.setStyleSheet(
            "#EdgeHoverRail { background-color: #1A202E; border: 1px solid #2A354D; border-radius: 3px; }"
            "#EdgeHoverRail:hover { background-color: #38BDF8; border-color: #7DD3FC; }"
        )
        self._rail.installEventFilter(self)
        self._rail.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._rail.customContextMenuRequested.connect(self._show_pane_context_menu)
        self._rail.hide()
        outer.addWidget(self._rail)

        # Expanded container
        self._wrap = QFrame(self)
        self._wrap.setObjectName("PaneBody")
        wlay = QVBoxLayout(self._wrap)
        wlay.setContentsMargins(0, 0, 0, 0)
        wlay.setSpacing(2)

        self._hdr = QFrame(self._wrap)
        self._hdr.setFixedHeight(24)
        self._hdr.setStyleSheet(
            "background-color: #141824; border-bottom: 1px solid #262D3D;"
        )
        hlay = QHBoxLayout(self._hdr)
        hlay.setContentsMargins(8, 2, 6, 2)
        hlay.setSpacing(4)

        self._title_lbl = QLabel(self._title)
        self._title_lbl.setStyleSheet("color: #CBD5E1; font-size: 11px; font-weight: 600;")
        hlay.addWidget(self._title_lbl, 1)

        self._pin_btn = QPushButton("Auto-Hide")
        self._pin_btn.setFixedHeight(18)
        self._pin_btn.setCheckable(True)
        self._pin_btn.setToolTip("Right-click pane or click to auto-hide into a hover edge line")
        self._pin_btn.setStyleSheet(
            "QPushButton { background: #1E2433; color: #94A3B8; border: 1px solid #2E374D; "
            "border-radius: 3px; padding: 0px 6px; font-size: 10px; }"
            "QPushButton:checked { background: #0C4A6E; color: #E0F2FE; border-color: #38BDF8; }"
        )
        self._pin_btn.toggled.connect(self.set_auto_hide)
        hlay.addWidget(self._pin_btn)
        wlay.addWidget(self._hdr)

        self._body_layout = QVBoxLayout()
        self._body_layout.setContentsMargins(4, 4, 4, 4)
        self._body_layout.setSpacing(4)
        if content is not None:
            self._body_layout.addWidget(content, 1)
        wlay.addLayout(self._body_layout, 1)
        outer.addWidget(self._wrap, 1)

    def set_content(self, widget: QWidget) -> None:
        while self._body_layout.count():
            item = self._body_layout.takeAt(0)
            if item.widget() is not None:
                item.widget().setParent(None)
        self._body_layout.addWidget(widget, 1)

    def bind_splitter(self, splitter: QSplitter, index: int) -> None:
        self._splitter = splitter
        self._splitter_index = int(index)

    def is_auto_hide(self) -> bool:
        return self._auto_hide

    def set_auto_hide(self, enabled: bool) -> None:
        want = bool(enabled)
        if want == self._auto_hide:
            return
        self._auto_hide = want
        self._pin_btn.blockSignals(True)
        self._pin_btn.setChecked(want)
        self._pin_btn.setText("Pinned" if not want else "Hidden Rail")
        self._pin_btn.blockSignals(False)
        if want:
            cur_dim = self.width() if self._horizontal else self.height()
            if cur_dim >= 90:
                self._saved_size = cur_dim
            self._hover_open = False
            self._apply_collapsed_visual(True)
        else:
            self._hover_open = False
            self._apply_collapsed_visual(False)
        self.autoHideChanged.emit(want)

    def _apply_collapsed_visual(self, collapsed: bool) -> None:
        if collapsed:
            self._wrap.hide()
            self._rail.show()
            if self._horizontal:
                self.setMinimumWidth(self.RAIL_THICKNESS)
                self.setMaximumWidth(self.RAIL_THICKNESS)
                self._rail.setFixedSize(self.RAIL_THICKNESS, 16777215)
            else:
                self.setMinimumHeight(self.RAIL_THICKNESS)
                self.setMaximumHeight(self.RAIL_THICKNESS)
                self._rail.setFixedSize(16777215, self.RAIL_THICKNESS)
        else:
            self._rail.hide()
            self._wrap.show()
            if self._horizontal:
                self.setMinimumWidth(140)
                self.setMaximumWidth(16777215)
            else:
                self.setMinimumHeight(96)
                self.setMaximumHeight(16777215)
        self._sync_splitter_size(collapsed)

    def _sync_splitter_size(self, collapsed: bool) -> None:
        sp = self._splitter
        idx = self._splitter_index
        if sp is None or idx < 0 or idx >= sp.count():
            return
        sizes = sp.sizes()
        if not sizes or len(sizes) <= idx:
            return
        total = max(100, sum(sizes))
        other_idxs = [i for i in range(len(sizes)) if i != idx]
        if collapsed:
            cur = sizes[idx]
            if cur >= 80:
                self._saved_size = cur
            delta = cur - self.RAIL_THICKNESS
            sizes[idx] = self.RAIL_THICKNESS
            if other_idxs and delta > 0:
                share_idx = other_idxs[0] if idx > 0 else other_idxs[-1]
                sizes[share_idx] = max(120, sizes[share_idx] + delta)
        else:
            target = max(160, min(total - 160 * len(other_idxs), self._saved_size))
            delta = target - sizes[idx]
            sizes[idx] = target
            if other_idxs and delta > 0:
                share_idx = other_idxs[0] if idx > 0 else other_idxs[-1]
                sizes[share_idx] = max(140, sizes[share_idx] - delta)
        sp.setSizes(sizes)

    def reveal_from_hover(self) -> None:
        if not self._auto_hide or self._hover_open:
            return
        self._hover_open = True
        self._leave_timer.stop()
        self._apply_collapsed_visual(False)

    def _check_collapse_on_leave(self) -> None:
        if not self._auto_hide or not self._hover_open:
            return
        if QApplication.activePopupWidget() is not None or QApplication.activeModalWidget() is not None:
            self._leave_timer.start(260)
            return
        local_pos = self.mapFromGlobal(QCursor.pos())
        if self.rect().adjusted(-6, -6, 6, 6).contains(local_pos):
            return
        self._hover_open = False
        self._apply_collapsed_visual(True)

    def eventFilter(self, obj: Any, event: QEvent) -> bool:
        if obj is self._rail:
            if event.type() in (QEvent.Type.Enter, QEvent.Type.MouseMove):
                self.reveal_from_hover()
                return False
        return super().eventFilter(obj, event)

    def enterEvent(self, event: Any) -> None:
        self._leave_timer.stop()
        if self._auto_hide and not self._hover_open:
            self.reveal_from_hover()
        super().enterEvent(event)

    def leaveEvent(self, event: Any) -> None:
        if self._auto_hide and self._hover_open:
            self._leave_timer.start(240)
        super().leaveEvent(event)

    def _show_pane_context_menu(self, pos: QPoint) -> None:
        menu = QMenu(self)
        if self._auto_hide:
            act_pin = menu.addAction(f"Pin '{self._title}' Open")
            act_pin.triggered.connect(lambda: self.set_auto_hide(False))
        else:
            act_hide = menu.addAction(f"Auto-Hide '{self._title}' (Reveal on Hover)")
            act_hide.triggered.connect(lambda: self.set_auto_hide(True))
        act_max = menu.addAction(f"Maximize '{self._title}'")
        act_max.triggered.connect(self.maximizeRequested.emit)
        if self._float_dlg is None:
            act_float = menu.addAction(f"Pop Out '{self._title}' Floating Window")
            act_float.triggered.connect(self.pop_out_floating)
        else:
            act_dock = menu.addAction(f"Dock '{self._title}' Back")
            act_dock.triggered.connect(self.dock_back_floating)
        src_w = self._rail if self._rail.isVisible() else self
        menu.exec(src_w.mapToGlobal(pos))

    def pop_out_floating(self) -> None:
        if self._float_dlg is not None or self._docked_content is None:
            return
        self._wrap.hide()
        dlg = QDialog(self.window())
        dlg.setWindowTitle(self._title)
        dlg.resize(max(420, self.width()), max(340, self.height()))
        dlay = QVBoxLayout(dlg)
        dlay.setContentsMargins(6, 6, 6, 6)
        dock_btn = QPushButton(f"Dock '{self._title}' Back into Workspace")
        dock_btn.clicked.connect(self.dock_back_floating)
        dlay.addWidget(dock_btn)
        dlay.addWidget(self._docked_content, 1)
        dlg.finished.connect(lambda _r=0: self.dock_back_floating())
        self._float_dlg = dlg
        dlg.show()

    def dock_back_floating(self) -> None:
        if self._float_dlg is None:
            return
        dlg = self._float_dlg
        self._float_dlg = None
        if self._docked_content is not None:
            self._body_layout.addWidget(self._docked_content, 1)
        self._wrap.show()
        dlg.hide()
        dlg.deleteLater()

    def set_pane_focused(self, focused: bool) -> None:
        if focused:
            self.setStyleSheet("#NLEPane { border: 1.5px solid #38BDF8; border-radius: 10px; }")
        else:
            self.setStyleSheet("")


class ScrubSpinBox(QDoubleSpinBox):
    """Premiere/CapCut hot-text spinbox supporting horizontal drag scrubbing (#44)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.SizeHorCursor)
        self._scrub_active = False
        self._scrub_start_x = 0.0
        self._scrub_start_val = 0.0

    def mousePressEvent(self, event: Any) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._scrub_active = True
            self._scrub_start_x = float(event.globalPosition().x())
            self._scrub_start_val = float(self.value())
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: Any) -> None:
        if self._scrub_active and (event.buttons() & Qt.MouseButton.LeftButton):
            dx = float(event.globalPosition().x()) - self._scrub_start_x
            if abs(dx) >= 3.0:
                step = max(0.01, float(self.singleStep()))
                self.setValue(self._scrub_start_val + (dx / 4.0) * step)
                event.accept()
                return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: Any) -> None:
        self._scrub_active = False
        super().mouseReleaseEvent(event)


class ContextualInspectorPanel(QFrame):
    """Dynamic multi-tab NLE Inspector adapting to Video, Caption, Overlay, Audio, Effect, or Multi-Select (#31-#48)."""

    propertyChanged = Signal(str, str, object, bool)  # kind, segment_id, updates, committed
    globalOverrideChanged = Signal(str, object)       # bucket ('color'|'mask'), patch
    deleteLayerRequested = Signal(str, str)           # kind, segment_id
    effectParamChanged = Signal(object)               # dict patch for selected effect customizer
    effectApplyRequested = Signal()                   # triggers applying active effect to draft
    keyframeToggleRequested = Signal(str, float)      # prop_name, current_value
    animationChanged = Signal(str, str, float)        # slot ('in'|'out'|'combo'), anim_name, duration_sec
    audioParamChanged = Signal(str, object)           # segment_id, patch dict
    trackingRequested = Signal(str, str)              # segment_id, mode ('head'|'hand'|'roi')
    fxStackUpdated = Signal(str, object)              # segment_id, reordered/filtered fx list
    openFontBrowserRequested = Signal()               # opens Left Browser Text -> Unlimited Fonts tab

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self._kind: str = ""
        self._segment_id: str = ""
        self._selected_ids: list[str] = []
        self._syncing: bool = False
        self._color_hex: str = "#FFFFFF"
        self._bg_hex: str = ""
        self._border_hex: str = "#0F0F0F"
        self._glow_hex: str = ""
        self._fx_stack_items: list[dict[str, Any]] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(6, 6, 6, 6)
        root.setSpacing(6)

        self.header_lbl = QLabel("Inspector — No item selected")
        self.header_lbl.setWordWrap(True)
        self.header_lbl.setStyleSheet("color: #38BDF8; font-size: 12px; font-weight: 600;")
        root.addWidget(self.header_lbl)

        self.sub_lbl = QLabel("Click any clip, caption, overlay, or effect to inspect & edit its properties.")
        self.sub_lbl.setObjectName("Muted")
        self.sub_lbl.setWordWrap(True)
        root.addWidget(self.sub_lbl)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setMinimumHeight(140)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        body = QWidget()
        blay = QVBoxLayout(body)
        blay.setContentsMargins(0, 0, 4, 4)
        blay.setSpacing(8)

        # 1. Text / Caption Properties
        self.text_group = QFrame()
        self.text_group.setObjectName("Card")
        t_lay = QGridLayout(self.text_group)
        t_lay.setContentsMargins(8, 8, 8, 8)
        t_lay.setSpacing(6)
        t_lay.addWidget(QLabel("Text Copy:"), 0, 0)
        self.txt_edit = QLineEdit()
        self.txt_edit.textEdited.connect(lambda v: self._emit_prop({"text": v}, commit=False))
        self.txt_edit.editingFinished.connect(lambda: self._emit_prop({"text": self.txt_edit.text()}, commit=True))
        t_lay.addWidget(self.txt_edit, 0, 1, 1, 2)

        t_lay.addWidget(QLabel("Font:"), 1, 0)
        self.font_combo = QComboBox()
        seen_fp: set[str] = set()
        for nm, fp in _FONT_CANDIDATES:
            self.font_combo.addItem(nm, fp)
            if fp:
                seen_fp.add(fp.lower())
        try:
            import font_catalog as fcat
            for fe in fcat.list_system_fonts()[:50]:
                if fe["path"].lower() not in seen_fp:
                    self.font_combo.addItem(fe["family"], fe["path"])
                    seen_fp.add(fe["path"].lower())
        except Exception:
            pass
        self.font_combo.currentIndexChanged.connect(self._on_font_picked)
        t_lay.addWidget(self.font_combo, 1, 1)
        f_btn_row = QHBoxLayout()
        f_btn_row.setSpacing(3)
        browse_font = QPushButton("TTF")
        browse_font.setFixedWidth(36)
        browse_font.clicked.connect(self._browse_font)
        self.all_fonts_btn = QPushButton("Cloud Fonts")
        self.all_fonts_btn.setToolTip("Open Unlimited Google Fonts & System Fonts Library")
        self.all_fonts_btn.clicked.connect(self.openFontBrowserRequested.emit)
        f_btn_row.addWidget(browse_font)
        f_btn_row.addWidget(self.all_fonts_btn)
        t_lay.addLayout(f_btn_row, 1, 2)

        t_lay.addWidget(QLabel("Font Size:"), 2, 0)
        fs_row = QHBoxLayout()
        self.font_size_spin = ScrubSpinBox()
        self.font_size_spin.setRange(2.0, 64.0)
        self.font_size_spin.setSingleStep(0.5)
        self.font_size_spin.valueChanged.connect(lambda v: self._emit_prop({"font_size": float(v)}, commit=False))
        fs_row.addWidget(self.font_size_spin, 1)
        self.kf_fsize_btn = QPushButton("◆")
        self.kf_fsize_btn.setFixedSize(22, 20)
        self.kf_fsize_btn.setToolTip("Toggle keyframe for Font Size")
        self.kf_fsize_btn.clicked.connect(lambda: self.keyframeToggleRequested.emit("Scale", float(self.font_size_spin.value())))
        fs_row.addWidget(self.kf_fsize_btn)
        t_lay.addLayout(fs_row, 2, 1, 1, 2)

        t_lay.addWidget(QLabel("Colors:"), 3, 0)
        c_row = QHBoxLayout()
        self.col_btn = QPushButton("Text")
        self.col_btn.clicked.connect(lambda: self._pick_color("color_hex"))
        self.bg_btn = QPushButton("Box")
        self.bg_btn.clicked.connect(lambda: self._pick_color("bg_hex"))
        self.bg_clear_btn = QPushButton("✕")
        self.bg_clear_btn.setFixedWidth(26)
        self.bg_clear_btn.setToolTip("Clear caption background box")
        self.bg_clear_btn.clicked.connect(lambda: self._clear_color("bg_hex"))
        self.stk_btn = QPushButton("Stroke")
        self.stk_btn.clicked.connect(lambda: self._pick_color("border_hex"))
        c_row.addWidget(self.col_btn)
        c_row.addWidget(self.bg_btn)
        c_row.addWidget(self.bg_clear_btn)
        c_row.addWidget(self.stk_btn)
        t_lay.addLayout(c_row, 3, 1, 1, 2)

        t_lay.addWidget(QLabel("Stroke & Glow:"), 4, 0)
        sg_row = QHBoxLayout()
        self.border_width_spin = ScrubSpinBox()
        self.border_width_spin.setRange(0.0, 0.50)
        self.border_width_spin.setSingleStep(0.02)
        self.border_width_spin.setValue(0.08)
        self.border_width_spin.setToolTip("Text outline stroke width (0 = no stroke)")
        self.border_width_spin.valueChanged.connect(lambda v: self._emit_prop({"border_width": float(v)}, commit=False))
        sg_row.addWidget(self.border_width_spin, 1)
        self.glow_btn = QPushButton("Glow")
        self.glow_btn.setToolTip("Pick neon outer glow color")
        self.glow_btn.clicked.connect(lambda: self._pick_color("glow_hex"))
        self.glow_clear_btn = QPushButton("✕")
        self.glow_clear_btn.setFixedWidth(26)
        self.glow_clear_btn.setToolTip("Disable outer glow")
        self.glow_clear_btn.clicked.connect(lambda: self._clear_color("glow_hex"))
        self.kf_text_btn = QPushButton("◆")
        self.kf_text_btn.setFixedSize(22, 20)
        self.kf_text_btn.setToolTip("Keyframe text Position at playhead")
        self.kf_text_btn.clicked.connect(lambda: self.keyframeToggleRequested.emit("Position", float(self.x_spin.value())))
        sg_row.addWidget(self.glow_btn)
        sg_row.addWidget(self.glow_clear_btn)
        sg_row.addWidget(self.kf_text_btn)
        t_lay.addLayout(sg_row, 4, 1, 1, 2)
        blay.addWidget(self.text_group)
        self.text_group.hide()

        # 2. Spatial Transform & Timing Group (Shared across captions, overlays, and video)
        self.tf_group = QFrame()
        self.tf_group.setObjectName("Card")
        tf_lay = QGridLayout(self.tf_group)
        tf_lay.setContentsMargins(8, 8, 8, 8)
        tf_lay.setSpacing(6)

        self.x_spin = ScrubSpinBox()
        self.x_spin.setRange(-1.5, 1.5)
        self.x_spin.setSingleStep(0.02)
        self.x_spin.valueChanged.connect(lambda v: self._emit_prop({"x": float(v)}, commit=False))
        self.y_spin = ScrubSpinBox()
        self.y_spin.setRange(-1.5, 1.5)
        self.y_spin.setSingleStep(0.02)
        self.y_spin.valueChanged.connect(lambda v: self._emit_prop({"y": float(v)}, commit=False))
        tf_lay.addWidget(QLabel("Pos X:"), 0, 0)
        tf_lay.addWidget(self.x_spin, 0, 1)
        tf_lay.addWidget(QLabel("Pos Y:"), 0, 2)
        tf_lay.addWidget(self.y_spin, 0, 3)

        self.sx_spin = ScrubSpinBox()
        self.sx_spin.setRange(0.05, 4.0)
        self.sx_spin.setSingleStep(0.05)
        self.sx_spin.valueChanged.connect(self._on_scale_x_changed)
        self.sy_spin = ScrubSpinBox()
        self.sy_spin.setRange(0.05, 4.0)
        self.sy_spin.setSingleStep(0.05)
        self.sy_spin.valueChanged.connect(self._on_scale_y_changed)
        tf_lay.addWidget(QLabel("Scale X:"), 1, 0)
        tf_lay.addWidget(self.sx_spin, 1, 1)
        tf_lay.addWidget(QLabel("Scale Y:"), 1, 2)
        tf_lay.addWidget(self.sy_spin, 1, 3)

        row2_box = QHBoxLayout()
        self.lock_scale_chk = QCheckBox("Uniform Scale")
        self.lock_scale_chk.setChecked(True)
        row2_box.addWidget(self.lock_scale_chk)
        self.kf_pos_btn = QPushButton("◆ Pos")
        self.kf_pos_btn.setFixedHeight(20)
        self.kf_pos_btn.setToolTip("Toggle keyframe diamond for Position at playhead")
        self.kf_pos_btn.clicked.connect(lambda: self.keyframeToggleRequested.emit("Position", float(self.x_spin.value())))
        self.kf_scale_btn = QPushButton("◆ Scale")
        self.kf_scale_btn.setFixedHeight(20)
        self.kf_scale_btn.clicked.connect(lambda: self.keyframeToggleRequested.emit("Scale", float(self.sx_spin.value())))
        self.rst_pos_btn = QPushButton("↺")
        self.rst_pos_btn.setFixedSize(22, 20)
        self.rst_pos_btn.setToolTip("Reset position only")
        self.rst_pos_btn.clicked.connect(self._reset_pos_only)
        row2_box.addWidget(self.kf_pos_btn)
        row2_box.addWidget(self.kf_scale_btn)
        row2_box.addWidget(self.rst_pos_btn)
        tf_lay.addLayout(row2_box, 2, 0, 1, 4)

        self.rot_spin = ScrubSpinBox()
        self.rot_spin.setRange(-180.0, 180.0)
        self.rot_spin.setSingleStep(2.0)
        self.rot_spin.valueChanged.connect(lambda v: self._emit_prop({"rotation": float(v)}, commit=False))
        self.alpha_spin = ScrubSpinBox()
        self.alpha_spin.setRange(0.0, 1.0)
        self.alpha_spin.setSingleStep(0.05)
        self.alpha_spin.valueChanged.connect(lambda v: self._emit_prop({"alpha": float(v)}, commit=False))
        tf_lay.addWidget(QLabel("Rotate (°):"), 3, 0)
        tf_lay.addWidget(self.rot_spin, 3, 1)
        tf_lay.addWidget(QLabel("Opacity:"), 3, 2)
        tf_lay.addWidget(self.alpha_spin, 3, 3)

        self.start_spin = QDoubleSpinBox()
        self.start_spin.setRange(0.0, 3600.0)
        self.start_spin.setSingleStep(0.1)
        self.start_spin.valueChanged.connect(lambda v: self._emit_prop({"start_sec": float(v)}, commit=False))
        self.dur_spin = QDoubleSpinBox()
        self.dur_spin.setRange(0.05, 3600.0)
        self.dur_spin.setSingleStep(0.1)
        self.dur_spin.valueChanged.connect(lambda v: self._emit_prop({"duration_sec": float(v)}, commit=False))
        self.timing_row_lbl1 = QLabel("Start (s):")
        self.timing_row_lbl2 = QLabel("Dur (s):")
        tf_lay.addWidget(self.timing_row_lbl1, 4, 0)
        tf_lay.addWidget(self.start_spin, 4, 1)
        tf_lay.addWidget(self.timing_row_lbl2, 4, 2)
        tf_lay.addWidget(self.dur_spin, 4, 3)
        blay.addWidget(self.tf_group)
        self.tf_group.hide()

        # 3. Overlay Blend Group
        self.overlay_group = QFrame()
        self.overlay_group.setObjectName("Card")
        ol_lay = QHBoxLayout(self.overlay_group)
        ol_lay.setContentsMargins(8, 8, 8, 8)
        ol_lay.addWidget(QLabel("Blend Mode:"))
        self.blend_combo = QComboBox()
        self.blend_combo.addItems(["normal", "screen", "overlay", "multiply", "add", "darken", "lighten"])
        self.blend_combo.currentTextChanged.connect(lambda b: self._emit_prop({"blend_mode": b}, commit=False))
        ol_lay.addWidget(self.blend_combo, 1)
        blay.addWidget(self.overlay_group)
        self.overlay_group.hide()

        # 4. Video Color Wheels & Mask Group (#38, #39)
        self.video_group = QFrame()
        self.video_group.setObjectName("Card")
        v_lay = QGridLayout(self.video_group)
        v_lay.setContentsMargins(8, 8, 8, 10)
        v_lay.setHorizontalSpacing(8)
        v_lay.setVerticalSpacing(6)
        self.exp_slider = self._make_slider(-50, 50, 0, lambda v: self._emit_global("color", {"exposure": v / 100.0}))
        self.bright_slider = self._make_slider(-50, 50, 0, lambda v: self._emit_global("color", {"brightness": v / 100.0}))
        self.cont_slider = self._make_slider(50, 180, 100, lambda v: self._emit_global("color", {"contrast": v / 100.0}))
        self.sat_slider = self._make_slider(0, 200, 100, lambda v: self._emit_global("color", {"saturation": v / 100.0}))
        self.temp_slider = self._make_slider(-50, 50, 0, lambda v: self._emit_global("color", {"temperature": v / 100.0}))
        self.sharp_slider = self._make_slider(0, 100, 0, lambda v: self._emit_global("color", {"sharpness": v / 100.0}))
        self.vig_slider = self._make_slider(0, 100, 0, lambda v: self._emit_global("color", {"vignette": v / 100.0}))
        for row_i, (lbl_t, sl) in enumerate((
            ("Exposure:", self.exp_slider),
            ("Brightness:", self.bright_slider),
            ("Contrast:", self.cont_slider),
            ("Saturation:", self.sat_slider),
            ("Temp / Warm:", self.temp_slider),
            ("Sharpness:", self.sharp_slider),
            ("Vignette:", self.vig_slider),
        )):
            v_lay.addWidget(QLabel(lbl_t), row_i, 0)
            v_lay.addWidget(sl, row_i, 1)
            v_lay.setRowMinimumHeight(row_i, 24)
        blay.addWidget(self.video_group)
        self.video_group.hide()

        # 4A-2. Deep Masking Card (Video & Overlay)
        self.mask_group = QFrame()
        self.mask_group.setObjectName("Card")
        m_lay = QGridLayout(self.mask_group)
        m_lay.setContentsMargins(8, 8, 8, 8)
        m_lay.setHorizontalSpacing(8)
        m_lay.setVerticalSpacing(6)
        m_lay.addWidget(QLabel("Mask Shape:"), 0, 0)
        self.mask_combo = QComboBox()
        self.mask_combo.addItems(["none", "linear", "mirror", "circle", "rectangle", "split", "heart", "star"])
        self.mask_combo.currentTextChanged.connect(lambda m: self._emit_global("mask", {"shape_name": m}))
        m_lay.addWidget(self.mask_combo, 0, 1, 1, 3)

        self.mask_feather_slider = self._make_slider(0, 50, 5, lambda v: self._emit_global("mask", {"feather": v / 100.0}))
        m_lay.addWidget(QLabel("Feather:"), 1, 0)
        m_lay.addWidget(self.mask_feather_slider, 1, 1, 1, 3)

        self.mask_round_slider = self._make_slider(0, 50, 6, lambda v: self._emit_global("mask", {"round_corner": v / 100.0}))
        m_lay.addWidget(QLabel("Roundness:"), 2, 0)
        m_lay.addWidget(self.mask_round_slider, 2, 1, 1, 3)

        self.mask_cx_spin = ScrubSpinBox(); self.mask_cx_spin.setRange(-1.0, 1.0); self.mask_cx_spin.setSingleStep(0.05)
        self.mask_cx_spin.valueChanged.connect(lambda v: self._emit_global("mask", {"center_x": float(v)}))
        self.mask_cy_spin = ScrubSpinBox(); self.mask_cy_spin.setRange(-1.0, 1.0); self.mask_cy_spin.setSingleStep(0.05)
        self.mask_cy_spin.valueChanged.connect(lambda v: self._emit_global("mask", {"center_y": float(v)}))
        m_lay.addWidget(QLabel("Center X:"), 3, 0); m_lay.addWidget(self.mask_cx_spin, 3, 1)
        m_lay.addWidget(QLabel("Y:"), 3, 2); m_lay.addWidget(self.mask_cy_spin, 3, 3)

        m_bot = QHBoxLayout()
        self.mask_invert_chk = QCheckBox("Invert Mask")
        self.mask_invert_chk.toggled.connect(lambda c: self._emit_global("mask", {"invert": bool(c)}))
        m_bot.addWidget(self.mask_invert_chk, 1)
        self.kf_mask_btn = QPushButton("◆ Mask KF")
        self.kf_mask_btn.setFixedHeight(20)
        self.kf_mask_btn.setToolTip("Set Mask Feather keyframe at playhead")
        self.kf_mask_btn.clicked.connect(lambda: self.keyframeToggleRequested.emit("MaskFeather", self.mask_feather_slider.value() / 100.0))
        m_bot.addWidget(self.kf_mask_btn)
        m_lay.addLayout(m_bot, 4, 0, 1, 4)
        blay.addWidget(self.mask_group)
        self.mask_group.hide()

        # 4B. Audio Clip Inspector (#40)
        self.audio_group = QFrame()
        self.audio_group.setObjectName("Card")
        a_lay = QGridLayout(self.audio_group)
        a_lay.setContentsMargins(8, 8, 8, 8)
        a_lay.setVerticalSpacing(6)
        self.aud_vol_slider = self._make_slider(-40, 12, 0, lambda v: self.audioParamChanged.emit(self._segment_id, {"volume_db": float(v)}))
        self.aud_fade_in = ScrubSpinBox(); self.aud_fade_in.setRange(0.0, 10.0); self.aud_fade_in.setSuffix(" s")
        self.aud_fade_in.valueChanged.connect(lambda v: self.audioParamChanged.emit(self._segment_id, {"fade_in_sec": float(v)}))
        self.aud_fade_out = ScrubSpinBox(); self.aud_fade_out.setRange(0.0, 10.0); self.aud_fade_out.setSuffix(" s")
        self.aud_fade_out.valueChanged.connect(lambda v: self.audioParamChanged.emit(self._segment_id, {"fade_out_sec": float(v)}))
        self.aud_denoise_chk = QCheckBox("Noise Reduction")
        self.aud_norm_chk = QCheckBox("Normalize -14 LUFS")
        a_lay.addWidget(QLabel("Volume (dB):"), 0, 0); a_lay.addWidget(self.aud_vol_slider, 0, 1, 1, 3)
        a_lay.addWidget(QLabel("Fade In:"), 1, 0); a_lay.addWidget(self.aud_fade_in, 1, 1)
        a_lay.addWidget(QLabel("Fade Out:"), 1, 2); a_lay.addWidget(self.aud_fade_out, 1, 3)
        a_lay.addWidget(self.aud_denoise_chk, 2, 0, 1, 2); a_lay.addWidget(self.aud_norm_chk, 2, 2, 1, 2)
        blay.addWidget(self.audio_group)
        self.audio_group.hide()

        # 4C. Animation In / Out / Combo Group (#41)
        self.anim_group = QFrame()
        self.anim_group.setObjectName("Card")
        an_lay = QGridLayout(self.anim_group)
        an_lay.setContentsMargins(8, 8, 8, 8)
        an_lay.setVerticalSpacing(6)
        self.anim_in_combo = QComboBox(); self.anim_in_combo.addItems(["None", "Fade In", "Pop", "Slide Up", "Zoom In"])
        self.anim_out_combo = QComboBox(); self.anim_out_combo.addItems(["None", "Fade Out", "Zoom Out", "Slide Down"])
        self.anim_dur_slider = self._make_slider(1, 30, 5, lambda v: self.animationChanged.emit("in", self.anim_in_combo.currentText(), v / 10.0))
        an_lay.addWidget(QLabel("In Anim:"), 0, 0); an_lay.addWidget(self.anim_in_combo, 0, 1)
        an_lay.addWidget(QLabel("Out Anim:"), 1, 0); an_lay.addWidget(self.anim_out_combo, 1, 1)
        an_lay.addWidget(QLabel("Duration:"), 2, 0); an_lay.addWidget(self.anim_dur_slider, 2, 1)
        blay.addWidget(self.anim_group)
        self.anim_group.hide()

        # 4D. Tracking Panel (#42)
        self.track_group = QFrame()
        self.track_group.setObjectName("Card")
        tr_lay = QHBoxLayout(self.track_group)
        tr_lay.setContentsMargins(8, 6, 8, 6)
        for lbl_tr, mode_tr in (("Track Head", "head"), ("Track Hand", "hand"), ("Track ROI", "roi")):
            tb_tr = QPushButton(lbl_tr)
            tb_tr.setObjectName("AquaToolBtn")
            tb_tr.clicked.connect(lambda _c=False, m=mode_tr: self.trackingRequested.emit(self._segment_id, m))
            tr_lay.addWidget(tb_tr)
        blay.addWidget(self.track_group)
        self.track_group.hide()

        # 4E. Active Applied FX Stack (#45, #46)
        self.fx_stack_group = QFrame()
        self.fx_stack_group.setObjectName("Card")
        fxs_lay = QVBoxLayout(self.fx_stack_group)
        fxs_lay.setContentsMargins(8, 6, 8, 6)
        fxs_hdr = QHBoxLayout()
        fxs_hdr.addWidget(QLabel("Applied Effects Stack"))
        up_b = QPushButton("▲"); up_b.setFixedSize(22, 20); up_b.clicked.connect(lambda: self._move_fx_stack(-1))
        dn_b = QPushButton("▼"); dn_b.setFixedSize(22, 20); dn_b.clicked.connect(lambda: self._move_fx_stack(1))
        rm_b = QPushButton("×"); rm_b.setFixedSize(22, 20); rm_b.clicked.connect(self._remove_fx_stack_item)
        fxs_hdr.addStretch(1); fxs_hdr.addWidget(up_b); fxs_hdr.addWidget(dn_b); fxs_hdr.addWidget(rm_b)
        fxs_lay.addLayout(fxs_hdr)
        self.fx_stack_list = QListWidget()
        self.fx_stack_list.setMaximumHeight(90)
        fxs_lay.addWidget(self.fx_stack_list)
        blay.addWidget(self.fx_stack_group)
        self.fx_stack_group.hide()

        # 5. Selected Effect Parameters Group (driven by clicking any effect in Effects Studio)
        self.effect_group = QFrame()
        self.effect_group.setObjectName("Card")
        ef_lay = QGridLayout(self.effect_group)
        ef_lay.setContentsMargins(8, 8, 8, 8)
        ef_lay.setHorizontalSpacing(8)
        ef_lay.setVerticalSpacing(8)
        self.ef_start_spin = QDoubleSpinBox()
        self.ef_start_spin.setRange(0.0, 3600.0)
        self.ef_start_spin.setSingleStep(0.1)
        self.ef_start_spin.setSuffix(" s")
        self.ef_start_spin.valueChanged.connect(lambda v: self._emit_effect_patch({"start_sec": float(v)}))
        self.ef_end_spin = QDoubleSpinBox()
        self.ef_end_spin.setRange(0.1, 3600.0)
        self.ef_end_spin.setSingleStep(0.1)
        self.ef_end_spin.setSuffix(" s")
        self.ef_end_spin.valueChanged.connect(lambda v: self._emit_effect_patch({"end_sec": float(v)}))
        ef_lay.addWidget(QLabel("Start:"), 0, 0)
        ef_lay.addWidget(self.ef_start_spin, 0, 1)
        ef_lay.addWidget(QLabel("End:"), 0, 2)
        ef_lay.addWidget(self.ef_end_spin, 0, 3)

        self.ef_headline_edit = QLineEdit()
        self.ef_headline_edit.setPlaceholderText("Optional headline / label")
        self.ef_headline_edit.textEdited.connect(lambda txt: self._emit_effect_patch({"headline": txt}))
        ef_lay.addWidget(QLabel("Headline:"), 1, 0)
        ef_lay.addWidget(self.ef_headline_edit, 1, 1, 1, 3)

        self.ef_pace_combo = QComboBox()
        self.ef_pace_combo.addItems(["Slow", "Normal", "Fast"])
        self.ef_pace_combo.currentTextChanged.connect(lambda txt: self._emit_effect_patch({"pace": txt}))
        self.ef_size_combo = QComboBox()
        self.ef_size_combo.addItems(["Small", "Medium", "Large"])
        self.ef_size_combo.currentTextChanged.connect(lambda txt: self._emit_effect_patch({"size": txt}))
        ef_lay.addWidget(QLabel("Pace:"), 2, 0)
        ef_lay.addWidget(self.ef_pace_combo, 2, 1)
        ef_lay.addWidget(QLabel("Size:"), 2, 2)
        ef_lay.addWidget(self.ef_size_combo, 2, 3)

        self.ef_behind_chk = QCheckBox("3D Behind Subject")
        self.ef_behind_chk.toggled.connect(lambda chk: self._emit_effect_patch({"behind_person": bool(chk)}))
        self.ef_shadow_chk = QCheckBox("Drop Shadow")
        self.ef_shadow_chk.toggled.connect(lambda chk: self._emit_effect_patch({"shadow": bool(chk)}))
        ef_lay.addWidget(self.ef_behind_chk, 3, 0, 1, 2)
        ef_lay.addWidget(self.ef_shadow_chk, 3, 2, 1, 2)
        for _r in range(4):
            ef_lay.setRowMinimumHeight(_r, 26)
        blay.addWidget(self.effect_group)
        self.effect_group.hide()

        blay.addStretch(1)
        scroll.setWidget(body)
        root.addWidget(scroll, 1)

        # Padded footer bar so buttons never collide with scroll sliders
        footer = QFrame(self)
        footer.setStyleSheet("border-top: 1px solid rgba(255,255,255,0.08); background: rgba(13,18,28,0.65); border-radius: 6px;")
        footer.setFixedHeight(40)
        act_row = QHBoxLayout(footer)
        act_row.setContentsMargins(6, 4, 6, 4)
        act_row.setSpacing(6)
        self.save_btn = QPushButton("Save Changes")
        self.save_btn.setObjectName("PrimaryBtn")
        self.save_btn.clicked.connect(self._commit_current)
        self.reset_btn = QPushButton("Reset")
        self.reset_btn.clicked.connect(self._reset_transform)
        self.apply_fx_btn = QPushButton("Apply Effect")
        self.apply_fx_btn.setObjectName("PrimaryBtn")
        self.apply_fx_btn.clicked.connect(self.effectApplyRequested.emit)
        self.del_btn = QPushButton("Delete Layer")
        self.del_btn.setObjectName("DangerBtn")
        self.del_btn.clicked.connect(lambda: self.deleteLayerRequested.emit(self._kind, self._segment_id))
        act_row.addWidget(self.save_btn)
        act_row.addWidget(self.reset_btn)
        act_row.addWidget(self.apply_fx_btn)
        act_row.addWidget(self.del_btn)
        self.save_btn.hide()
        self.reset_btn.hide()
        self.apply_fx_btn.hide()
        self.del_btn.hide()
        self._footer = footer
        self._footer.hide()
        root.addWidget(footer)

    def _make_slider(self, lo: int, hi: int, val: int, cb) -> QSlider:
        s = QSlider(Qt.Orientation.Horizontal)
        s.setRange(lo, hi)
        s.setValue(val)
        s.valueChanged.connect(lambda v: (not self._syncing) and cb(v))
        return s

    def _emit_effect_patch(self, patch: dict[str, Any]) -> None:
        if self._syncing:
            return
        self.effectParamChanged.emit(dict(patch))

    def set_multi_selection(self, segment_ids: list[str]) -> None:
        """Switch Inspector cleanly into batch-edit mode when multiple clips are selected (#43)."""
        self._selected_ids = list(segment_ids)
        if len(self._selected_ids) <= 1:
            return
        self._kind = "multi"
        self._segment_id = self._selected_ids[0]
        self.header_lbl.setText(f"Batch Edit · {len(self._selected_ids)} selected clips")
        self.sub_lbl.setText("Changes here apply across all selected timeline items.")
        self.tf_group.show()
        self.effect_group.hide()
        self.audio_group.hide()
        self._footer.show()
        self.save_btn.show()
        self.reset_btn.show()

    def set_fx_stack(self, stack: list[dict[str, Any]]) -> None:
        self._fx_stack_items = list(stack)
        self.fx_stack_list.clear()
        for item in self._fx_stack_items:
            it = QListWidgetItem(str(item.get("name") or item.get("id") or "Effect"))
            it.setCheckState(Qt.CheckState.Unchecked if item.get("bypassed") else Qt.CheckState.Checked)
            self.fx_stack_list.addItem(it)
        self.fx_stack_group.setVisible(bool(self._fx_stack_items))

    def _move_fx_stack(self, delta: int) -> None:
        row = self.fx_stack_list.currentRow()
        target = row + delta
        if row < 0 or target < 0 or target >= len(self._fx_stack_items):
            return
        self._fx_stack_items[row], self._fx_stack_items[target] = self._fx_stack_items[target], self._fx_stack_items[row]
        self.set_fx_stack(self._fx_stack_items)
        self.fx_stack_list.setCurrentRow(target)
        self.fxStackUpdated.emit(self._segment_id, list(self._fx_stack_items))

    def _remove_fx_stack_item(self) -> None:
        row = self.fx_stack_list.currentRow()
        if 0 <= row < len(self._fx_stack_items):
            self._fx_stack_items.pop(row)
            self.set_fx_stack(self._fx_stack_items)
            self.fxStackUpdated.emit(self._segment_id, list(self._fx_stack_items))

    def _reset_pos_only(self) -> None:
        self._syncing = True
        self.x_spin.setValue(0.0)
        self.y_spin.setValue(-0.52 if self._kind == "caption" else 0.0)
        self._syncing = False
        self._emit_prop({"x": float(self.x_spin.value()), "y": float(self.y_spin.value())}, commit=True)

    def load_effect_recipe(self, fx_meta: dict[str, Any], params: dict[str, Any] | None = None) -> None:
        """Display editable parameters for a single clicked effect in the center inspector."""
        self._syncing = True
        try:
            self._kind = "effect_recipe"
            self._segment_id = str(fx_meta.get("id") or fx_meta.get("title") or "effect")
            title = str(fx_meta.get("title") or fx_meta.get("name") or self._segment_id)
            cat = str(fx_meta.get("category") or fx_meta.get("source") or "Effect")
            self.header_lbl.setText(f"{title}")
            self.sub_lbl.setText(f"{cat} • Edit timing, label, pace & depth before or after applying.")

            self.text_group.hide()
            self.tf_group.hide()
            self.overlay_group.hide()
            self.video_group.hide()
            self.mask_group.hide()
            self.effect_group.show()

            p = dict(params or {})
            self.ef_start_spin.setValue(float(p.get("start_sec", 1.0)))
            self.ef_end_spin.setValue(float(p.get("end_sec", 4.0)))
            self.ef_headline_edit.setText(str(p.get("headline") or ""))
            self.ef_pace_combo.setCurrentText(str(p.get("pace") or "Normal"))
            self.ef_size_combo.setCurrentText(str(p.get("size") or "Medium"))
            self.ef_behind_chk.setChecked(bool(p.get("behind_person", True)))
            self.ef_shadow_chk.setChecked(bool(p.get("shadow", True)))

            self.save_btn.hide()
            self.reset_btn.hide()
            self.del_btn.hide()
            self.apply_fx_btn.show()
            self._footer.show()
        finally:
            self._syncing = False

    def load_layer(self, details: dict[str, Any]) -> None:
        """Populate Inspector widgets cleanly without re-emitting edit signals."""
        self._syncing = True
        try:
            kind = str(details.get("kind") or "")
            sid = str(details.get("segment_id") or "")
            self._kind = kind
            self._segment_id = sid
            self.effect_group.hide()
            self.apply_fx_btn.hide()
            if not sid:
                self.header_lbl.setText("Inspector — No item selected")
                self.sub_lbl.setText("Click any clip, caption, overlay, or effect to inspect & edit its properties.")
                self.text_group.hide()
                self.tf_group.hide()
                self.overlay_group.hide()
                self.video_group.hide()
                self.mask_group.hide()
                self.audio_group.hide()
                self.anim_group.hide()
                self.track_group.hide()
                self.fx_stack_group.hide()
                self.save_btn.hide()
                self.reset_btn.hide()
                self.del_btn.hide()
                self._footer.hide()
                return

            title = str(details.get("text") or details.get("name") or details.get("track_name") or kind).strip()[:32]
            self.header_lbl.setText(f"{kind.title()} · {title}")
            self.sub_lbl.setText(
                f"Track: {details.get('track_name', '')} | {float(details.get('start_sec', 0.0)):.2f}s · {float(details.get('duration_sec', 1.0)):.2f}s"
            )

            self.tf_group.setVisible(kind != "audio")
            self.anim_group.setVisible(kind in ("caption", "overlay", "video"))
            self.track_group.setVisible(kind in ("caption", "overlay", "video"))
            self.audio_group.setVisible(kind == "audio")
            self.save_btn.show()
            self.reset_btn.show()
            self.del_btn.setVisible(kind in ("caption", "overlay", "audio"))
            self._footer.show()

            self.x_spin.setValue(float(details.get("x", 0.0)))
            self.y_spin.setValue(float(details.get("y", 0.0)))
            self.sx_spin.setValue(float(details.get("scale_x", 1.0)))
            self.sy_spin.setValue(float(details.get("scale_y", 1.0)))
            self.rot_spin.setValue(float(details.get("rotation", 0.0)))
            self.alpha_spin.setValue(float(details.get("alpha", 1.0)))
            self.start_spin.setValue(float(details.get("start_sec", 0.0)))
            self.dur_spin.setValue(float(details.get("duration_sec", 1.0)))
            is_layer = kind in ("caption", "overlay")
            self.timing_row_lbl1.setVisible(is_layer)
            self.timing_row_lbl2.setVisible(is_layer)
            self.start_spin.setVisible(is_layer)
            self.dur_spin.setVisible(is_layer)

            if kind == "caption":
                self.text_group.show()
                self.overlay_group.hide()
                self.video_group.hide()
                self.mask_group.hide()
                self.txt_edit.setText(str(details.get("text") or ""))
                self.font_size_spin.setValue(float(details.get("font_size", 8.5)))
                self.border_width_spin.setValue(float(details.get("border_width", 0.08)))
                fp = str(details.get("font_path") or "")
                idx = self.font_combo.findData(fp)
                if idx < 0 and fp:
                    self.font_combo.addItem(Path(fp).stem, fp)
                    idx = self.font_combo.count() - 1
                self.font_combo.setCurrentIndex(max(0, idx))
                self._color_hex = str(details.get("color_hex") or "#FFFFFF")
                self._bg_hex = str(details.get("bg_hex") or "")
                self._border_hex = str(details.get("border_hex") or "#0F0F0F")
                self._glow_hex = str(details.get("glow_hex") or "")
                self._refresh_color_buttons()
            elif kind == "audio":
                self.text_group.hide()
                self.overlay_group.hide()
                self.video_group.hide()
                self.mask_group.hide()
            elif kind == "overlay":
                self.text_group.hide()
                self.overlay_group.show()
                self.video_group.hide()
                self.mask_group.show()
                bm = str(details.get("blend_mode") or "normal")
                self.blend_combo.setCurrentText(bm)
            else:
                self.text_group.hide()
                self.overlay_group.hide()
                self.video_group.show()
                self.mask_group.show()
        finally:
            self._syncing = False

    def sync_live_patch(self, segment_id: str, patch: dict[str, Any]) -> None:
        """Mirror canvas mouse-drag changes into Inspector spins without recursion."""
        if segment_id != self._segment_id or self._syncing:
            return
        self._syncing = True
        try:
            if "x" in patch:
                self.x_spin.setValue(float(patch["x"]))
            if "y" in patch:
                self.y_spin.setValue(float(patch["y"]))
            if "font_size" in patch:
                self.font_size_spin.setValue(float(patch["font_size"]))
            if "scale_x" in patch:
                self.sx_spin.setValue(float(patch["scale_x"]))
            if "scale_y" in patch:
                self.sy_spin.setValue(float(patch["scale_y"]))
            if "rotation" in patch:
                self.rot_spin.setValue(float(patch["rotation"]))
        finally:
            self._syncing = False

    def _emit_prop(self, patch: dict[str, Any], *, commit: bool) -> None:
        if self._syncing or not self._segment_id:
            return
        self.propertyChanged.emit(self._kind, self._segment_id, patch, commit)

    def _emit_global(self, bucket: str, patch: dict[str, Any]) -> None:
        if self._syncing:
            return
        self.globalOverrideChanged.emit(bucket, patch)

    def _on_scale_x_changed(self, v: float) -> None:
        if self._syncing:
            return
        if self.lock_scale_chk.isChecked():
            self._syncing = True
            self.sy_spin.setValue(float(v))
            self._syncing = False
            self._emit_prop({"scale_x": float(v), "scale_y": float(v)}, commit=False)
        else:
            self._emit_prop({"scale_x": float(v)}, commit=False)

    def _on_scale_y_changed(self, v: float) -> None:
        if self._syncing:
            return
        if self.lock_scale_chk.isChecked():
            self._syncing = True
            self.sx_spin.setValue(float(v))
            self._syncing = False
            self._emit_prop({"scale_x": float(v), "scale_y": float(v)}, commit=False)
        else:
            self._emit_prop({"scale_y": float(v)}, commit=False)

    def _on_font_picked(self) -> None:
        if self._syncing:
            return
        fp = str(self.font_combo.currentData() or "")
        self._emit_prop({"font_path": fp}, commit=True)

    def _browse_font(self) -> None:
        p, _ = QFileDialog.getOpenFileName(self, "Choose Font File", r"C:\Windows\Fonts", "Fonts (*.ttf *.otf)")
        if not p:
            return
        idx = self.font_combo.findData(p)
        if idx < 0:
            self.font_combo.addItem(Path(p).stem, p)
            idx = self.font_combo.count() - 1
        self.font_combo.setCurrentIndex(idx)

    def _pick_color(self, field: str) -> None:
        cur = {
            "color_hex": self._color_hex,
            "bg_hex": self._bg_hex or "#141824",
            "border_hex": self._border_hex,
            "glow_hex": self._glow_hex or "#38BDF8",
        }.get(field, "#FFFFFF")
        chosen = QColorDialog.getColor(QColor(cur), self, "Pick Color")
        if not chosen.isValid():
            return
        hx = chosen.name().upper()
        if field == "color_hex":
            self._color_hex = hx
        elif field == "bg_hex":
            self._bg_hex = hx
        elif field == "glow_hex":
            self._glow_hex = hx
        else:
            self._border_hex = hx
        self._refresh_color_buttons()
        self._emit_prop({field: hx}, commit=True)

    def _clear_color(self, field: str) -> None:
        if field == "bg_hex":
            self._bg_hex = ""
        elif field == "glow_hex":
            self._glow_hex = ""
        self._refresh_color_buttons()
        self._emit_prop({field: ""}, commit=True)

    def _refresh_color_buttons(self) -> None:
        self.col_btn.setStyleSheet(f"border-left: 6px solid {self._color_hex or '#FFFFFF'};")
        self.bg_btn.setStyleSheet(f"border-left: 6px solid {self._bg_hex or '#334155'};")
        self.stk_btn.setStyleSheet(f"border-left: 6px solid {self._border_hex or '#0F0F0F'};")
        if hasattr(self, "glow_btn"):
            self.glow_btn.setStyleSheet(f"border-left: 6px solid {self._glow_hex or '#334155'};")

    def _reset_transform(self) -> None:
        if not self._segment_id:
            return
        patch = {"x": 0.0, "y": -0.52 if self._kind == "caption" else 0.0, "scale_x": 1.0, "scale_y": 1.0, "rotation": 0.0, "alpha": 1.0}
        self._syncing = True
        self.x_spin.setValue(patch["x"])
        self.y_spin.setValue(patch["y"])
        self.sx_spin.setValue(1.0)
        self.sy_spin.setValue(1.0)
        self.rot_spin.setValue(0.0)
        self.alpha_spin.setValue(1.0)
        self._syncing = False
        self._emit_prop(patch, commit=True)

    def _commit_current(self) -> None:
        if not self._segment_id:
            return
        patch: dict[str, Any] = {
            "x": float(self.x_spin.value()),
            "y": float(self.y_spin.value()),
            "scale_x": float(self.sx_spin.value()),
            "scale_y": float(self.sy_spin.value()),
            "rotation": float(self.rot_spin.value()),
            "alpha": float(self.alpha_spin.value()),
        }
        if self._kind in ("caption", "overlay"):
            patch["start_sec"] = float(self.start_spin.value())
            patch["duration_sec"] = float(self.dur_spin.value())
        if self._kind == "caption":
            patch.update({
                "text": self.txt_edit.text(),
                "font_size": float(self.font_size_spin.value()),
                "font_path": str(self.font_combo.currentData() or ""),
                "color_hex": self._color_hex,
                "bg_hex": self._bg_hex,
                "border_hex": self._border_hex,
                "border_width": float(self.border_width_spin.value()) if hasattr(self, "border_width_spin") else 0.08,
                "glow_hex": self._glow_hex,
            })
        elif self._kind == "overlay":
            patch["blend_mode"] = self.blend_combo.currentText()
        self.propertyChanged.emit(self._kind, self._segment_id, patch, True)
