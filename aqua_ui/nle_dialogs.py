"""Professional NLE dialogs & specialized workspace panels for AQUA PRO • Coffee Studio.

Implements Benchmark Items #72, #89-#91, #96-#100 cleanly in one cohesive module:
  - ColorScopesWidget (RGB Parade / Luma Waveform / Vectorscope)
  - HistoryPanelWidget (Clickable snapshot undo/redo ledger)
  - ProjectMediaBinWidget (Media Bin + Shapes/Stickers + Draggable Transitions)
  - ExportSettingsDialog (Live estimated file size, H.264/HEVC, FPS, QSV/NVENC detection)
  - ProjectHomeDialog (Card grid of recent drafts & New Sequence button)
  - PasteAttributesDialog (Selective property copy/paste across clips)
  - ShortcutCheatsheetDialog (Searchable keyboard shortcut table & QSettings remapper)
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PySide6.QtCore import QMimeData, QPointF, QRectF, QSettings, QSize, QTimer, Qt, Signal
from PySide6.QtGui import QColor, QDrag, QFont, QIcon, QImage, QKeySequence, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QKeySequenceEdit,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from aqua_ui.animations import SmoothPanelTransitionStack, SmoothSectionSwitcher


DEFAULT_SHORTCUTS: list[tuple[str, str, str]] = [
    ("play_pause", "Play / Pause Transport", "Space"),
    ("shuttle_rev", "Shuttle Reverse (J)", "J"),
    ("shuttle_stop", "Shuttle Pause (K)", "K"),
    ("shuttle_fwd", "Shuttle Forward (L)", "L"),
    ("step_back", "Step 1 Frame Back", "Left"),
    ("step_fwd", "Step 1 Frame Forward", "Right"),
    ("tool_select", "Select / Pointer Tool", "V"),
    ("tool_razor", "Razor / Split Tool", "C"),
    ("toggle_snap", "Toggle Magnet Snapping", "S"),
    ("mark_in", "Mark In Point", "I"),
    ("mark_out", "Mark Out Point", "O"),
    ("add_marker", "Add Timeline Marker", "M"),
    ("trim_in", "Trim Clip In to Playhead", "["),
    ("trim_out", "Trim Clip Out to Playhead", "]"),
    ("ripple_delete", "Ripple Delete Selection", "Backspace"),
    ("delete_sel", "Delete Selected Layer", "Delete"),
    ("compound_clip", "Compound / Nest Selection", "Ctrl+G"),
    ("link_toggle", "Link / Unlink Audio & Video", "Ctrl+L"),
    ("paste_attrs", "Paste Clip Attributes...", "Ctrl+Alt+V"),
    ("undo", "Undo", "Ctrl+Z"),
    ("redo", "Redo", "Ctrl+Y"),
    ("shortcut_sheet", "Open Keyboard Shortcuts...", "Ctrl+/"),
    ("fullscreen", "Toggle Fullscreen", "F11"),
]


class ColorScopesWidget(QFrame):
    """Live RGB Parade / Luma Waveform / Histogram analyzer for Color workspace (#98)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self.setMinimumHeight(140)
        self._mode = "parade"  # 'parade' | 'luma'
        self._hist_r = np.zeros(64, dtype=np.float32)
        self._hist_g = np.zeros(64, dtype=np.float32)
        self._hist_b = np.zeros(64, dtype=np.float32)
        self._luma_cols: np.ndarray | None = None

        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 4)
        lay.setSpacing(4)
        hdr = QHBoxLayout()
        lbl = QLabel("Color Scopes")
        lbl.setStyleSheet("color: #E2E8F0; font-size: 11px; font-weight: 600;")
        hdr.addWidget(lbl, 1)
        self.mode_btn = QPushButton("RGB Parade")
        self.mode_btn.setObjectName("AquaToolBtn")
        self.mode_btn.setFixedHeight(20)
        self.mode_btn.clicked.connect(self._cycle_mode)
        hdr.addWidget(self.mode_btn)
        lay.addLayout(hdr)

        self._canvas = _ScopeCanvas(self)
        lay.addWidget(self._canvas, 1)

    def _cycle_mode(self) -> None:
        order = ("parade", "luma", "vectorscope")
        nxt = order[(order.index(self._mode) + 1) % len(order)] if self._mode in order else "parade"
        self._mode = nxt
        labels = {"parade": "RGB Parade", "luma": "Luma Waveform", "vectorscope": "Vectorscope (123° Skin)"}
        self.mode_btn.setText(labels[nxt])
        self._canvas.update()

    def update_from_rgb(self, rgb: np.ndarray | None) -> None:
        if rgb is None or rgb.ndim != 3 or rgb.size == 0:
            return
        small = cv2.resize(rgb, (96, 54), interpolation=cv2.INTER_AREA)
        self._hist_r = cv2.calcHist([small], [0], None, [64], [0, 256]).flatten()
        self._hist_g = cv2.calcHist([small], [1], None, [64], [0, 256]).flatten()
        self._hist_b = cv2.calcHist([small], [2], None, [64], [0, 256]).flatten()
        luma = (0.299 * small[:, :, 0] + 0.587 * small[:, :, 1] + 0.114 * small[:, :, 2]) / 255.0
        self._luma_cols = luma
        # Cb/Cr chroma coordinates for Vectorscope (#159)
        ycc = cv2.cvtColor(small, cv2.COLOR_RGB2YCrCb).astype(np.float32)
        self._vec_cb = (ycc[:, :, 2].ravel() - 128.0) / 128.0
        self._vec_cr = (ycc[:, :, 1].ravel() - 128.0) / 128.0
        self._canvas.update()


class _ScopeCanvas(QWidget):
    def __init__(self, host: ColorScopesWidget) -> None:
        super().__init__(host)
        self._host = host
        self.setMinimumHeight(96)

    def paintEvent(self, _ev: Any) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = QRectF(0, 0, float(self.width()), float(self.height()))
        p.fillRect(r, QColor("#0B0F17"))
        p.setPen(QPen(QColor(255, 255, 255, 18), 1.0))
        for ire in (0.25, 0.5, 0.75):
            y = r.top() + ire * r.height()
            p.drawLine(QPointF(0, y), QPointF(r.width(), y))

        h = self._host
        if h._mode == "vectorscope":
            cx, cy = r.center().x(), r.center().y()
            rad = min(r.width(), r.height()) * 0.44
            p.setPen(QPen(QColor(255, 255, 255, 36), 1.0))
            p.drawEllipse(QPointF(cx, cy), rad, rad)
            # #159 SMPTE Skin-Tone I-Line guide at 123 deg
            from capcut_pro_color import skin_tone_iline_vector
            ix, iy = skin_tone_iline_vector()
            p.setPen(QPen(QColor("#F59E0B"), 1.5, Qt.PenStyle.DashLine))
            p.drawLine(QPointF(cx, cy), QPointF(cx + ix * rad, cy + iy * rad))
            cb_arr = getattr(h, "_vec_cb", None)
            cr_arr = getattr(h, "_vec_cr", None)
            if cb_arr is not None and cr_arr is not None:
                p.setPen(QPen(QColor(56, 189, 248, 95), 1.5))
                step = max(1, len(cb_arr) // 600)
                for cb, cr in zip(cb_arr[::step], cr_arr[::step]):
                    p.drawPoint(QPointF(cx + float(cb) * rad, cy - float(cr) * rad))
        elif h._mode == "luma" and h._luma_cols is not None:
            cols = h._luma_cols
            ncols = cols.shape[1]
            p.setPen(QPen(QColor(56, 189, 248, 85), 1.0))
            for x_i in range(ncols):
                px = r.left() + (x_i / max(1, ncols - 1)) * r.width()
                col_vals = cols[::2, x_i]
                for v in col_vals:
                    py = r.bottom() - float(v) * (r.height() - 6.0) - 3.0
                    p.drawPoint(QPointF(px, py))
        else:
            bands = (
                (h._hist_r, QColor("#EF4444"), 0),
                (h._hist_g, QColor("#22C55E"), 1),
                (h._hist_b, QColor("#38BDF8"), 2),
            )
            band_w = r.width() / 3.0
            for hist, col, b_idx in bands:
                mx = max(1.0, float(hist.max()))
                p.setPen(QPen(col, 1.3))
                bx0 = b_idx * band_w + 4.0
                bw = max(10.0, band_w - 8.0)
                for i, val in enumerate(hist):
                    x = bx0 + (i / max(1, len(hist) - 1)) * bw
                    bh = (float(val) / mx) * (r.height() - 10.0)
                    p.drawLine(QPointF(x, r.bottom() - 3.0), QPointF(x, r.bottom() - 3.0 - bh))
        p.end()


class HistoryPanelWidget(QFrame):
    """Clickable Undo/Redo Snapshot Ledger panel (#72)."""

    restoreStepRequested = Signal(int)  # steps delta from present (>0 undo steps, <0 redo steps)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(6)
        hdr = QLabel("Edit History")
        hdr.setStyleSheet("color: #E2E8F0; font-size: 11px; font-weight: 600;")
        lay.addWidget(hdr)

        self.list_widget = QListWidget()
        self.list_widget.setMinimumHeight(120)
        self.list_widget.itemDoubleClicked.connect(self._on_activated)
        lay.addWidget(self.list_widget, 1)

        hint = QLabel("Double-click any state to undo back to it.")
        hint.setObjectName("Muted")
        lay.addWidget(hint)

    def load_ledger(self, entries: list[dict[str, Any]]) -> None:
        self.list_widget.clear()
        if not entries:
            self.list_widget.addItem("Initial Project State")
            return
        for idx, e in enumerate(entries):
            lbl = str(e.get("label") or e.get("summary") or f"Edit #{idx + 1}")
            ts = str(e.get("timestamp") or "")[:19].replace("T", " ")
            it = QListWidgetItem(f"{lbl}  ({ts})" if ts else lbl)
            it.setData(Qt.ItemDataRole.UserRole, len(entries) - 1 - idx)
            self.list_widget.addItem(it)

    def _on_activated(self, item: QListWidgetItem) -> None:
        steps = int(item.data(Qt.ItemDataRole.UserRole) or 0)
        if steps > 0:
            self.restoreStepRequested.emit(steps)


class _DraggableAssetList(QListWidget):
    """QListWidget carrying MIME payload for dragging Media / Shapes / Transitions directly onto Timeline (#71, #89-#91)."""

    def __init__(self, mime_kind: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._mime_kind = mime_kind
        self.setDragEnabled(True)

    def startDrag(self, _supportedActions: Any) -> None:
        it = self.currentItem()
        if it is None:
            return
        payload = dict(it.data(Qt.ItemDataRole.UserRole) or {})
        payload.setdefault("drop_kind", self._mime_kind)
        mime = QMimeData()
        mime.setData("application/x-coffee-item", json.dumps(payload).encode("utf-8"))
        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.exec(Qt.DropAction.CopyAction)


class ProjectMediaBinWidget(QFrame):
    """Unified Left Browser: Media Bin (#89) + Shapes/Stickers (#90) + Draggable Transitions (#91)."""

    importMediaRequested = Signal()
    mediaActivated = Signal(object)       # dict payload
    transitionChosen = Signal(str)        # transition id
    shapeChosen = Signal(str)             # shape id

    TRANSITIONS: tuple[tuple[str, str, float], ...] = (
        ("Cross Dissolve", "Smooth opacity blend between adjacent cuts", 0.45),
        ("Whip Pan", "Fast directional blur cut across shots", 0.30),
        ("Glitch Flash", "Chromatic flash transition pulse", 0.35),
        ("Zoom In Cut", "Punch-in momentum cut between clips", 0.40),
        ("Slide Left", "Horizontal wipe push frame transition", 0.45),
    )
    SHAPES: tuple[tuple[str, str], ...] = (
        ("badge_pill", "Highlight Pill Badge"),
        ("callout_arrow", "Focus Pointer Arrow"),
        ("star_burst", "Accent Star Burst"),
        ("frame_glow", "Neon Rim Frame"),
        ("ribbon_banner", "Lower-Third Ribbon"),
    )

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(6)

        self.switcher = SmoothSectionSwitcher(("Media Bin", "Shapes", "Transitions"), compact=True)
        self.switcher.sectionChanged.connect(lambda idx, _n: self.stack.setCurrentIndex(idx))
        lay.addWidget(self.switcher)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Filter media, shapes, or transitions...")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self._apply_filter)
        lay.addWidget(self.search_edit)

        self.stack = SmoothPanelTransitionStack(self)

        # Page 0: Media Bin
        m_page = QWidget()
        ml = QVBoxLayout(m_page)
        ml.setContentsMargins(0, 0, 0, 0)
        ml.setSpacing(6)
        top_m = QHBoxLayout()
        imp_b = QPushButton("+ Import Media...")
        imp_b.setObjectName("PrimaryBtn")
        imp_b.clicked.connect(self.importMediaRequested.emit)
        top_m.addWidget(imp_b, 1)
        self.view_mode_btn = QPushButton("List")
        self.view_mode_btn.setObjectName("AquaToolBtn")
        self.view_mode_btn.setCheckable(True)
        self.view_mode_btn.setChecked(True)
        self.view_mode_btn.toggled.connect(self._toggle_view_mode)
        top_m.addWidget(self.view_mode_btn)
        self.trash_btn = QPushButton("Trash (0)")
        self.trash_btn.setObjectName("AquaToolBtn")
        self.trash_btn.setToolTip("Move selected to Smart Trash or Restore (#198)")
        self.trash_btn.clicked.connect(self._handle_trash_action)
        top_m.addWidget(self.trash_btn)
        ml.addLayout(top_m)

        self._trash_items: list[dict[str, Any]] = []
        self._thumb_frames_cache: dict[str, list[QIcon]] = {}
        self._hover_media_row: int = -1
        self._hover_media_frame: int = 0
        self._hover_play_timer = QTimer(self)
        self._hover_play_timer.setInterval(240)
        self._hover_play_timer.timeout.connect(self._advance_hover_thumbnail)

        self.media_list = _DraggableAssetList("media")
        self.media_list.setViewMode(QListWidget.ViewMode.IconMode)
        self.media_list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.media_list.setSpacing(8)
        self.media_list.setIconSize(QSize(112, 68))
        self.media_list.setGridSize(QSize(126, 98))
        self.media_list.setWordWrap(True)
        self.media_list.setMouseTracking(True)
        self.media_list.itemEntered.connect(self._on_media_item_hovered)
        self.media_list.itemDoubleClicked.connect(lambda it: self.mediaActivated.emit(dict(it.data(Qt.ItemDataRole.UserRole) or {})))
        ml.addWidget(self.media_list, 1)
        self.stack.addWidget(m_page)

        # Page 1: Shapes & Stickers (shape_renderer.py bridge)
        s_page = QWidget()
        sl = QVBoxLayout(s_page)
        sl.setContentsMargins(0, 0, 0, 0)
        self.shape_list = _DraggableAssetList("shape")
        for sid, label in self.SHAPES:
            it = QListWidgetItem(label)
            it.setData(Qt.ItemDataRole.UserRole, {"id": sid, "title": label, "drop_kind": "shape"})
            self.shape_list.addItem(it)
        self.shape_list.itemDoubleClicked.connect(lambda it: self.shapeChosen.emit(str((it.data(Qt.ItemDataRole.UserRole) or {}).get("id") or "")))
        sl.addWidget(self.shape_list, 1)
        self.stack.addWidget(s_page)

        # Page 2: Transitions (draggable onto cuts)
        t_page = QWidget()
        tl = QVBoxLayout(t_page)
        tl.setContentsMargins(0, 0, 0, 0)
        self.trans_list = _DraggableAssetList("transition")
        for tname, desc, dur in self.TRANSITIONS:
            it = QListWidgetItem(f"{tname} ({dur:.2f}s) — {desc}")
            it.setData(Qt.ItemDataRole.UserRole, {"id": tname, "title": tname, "duration": dur, "drop_kind": "transition"})
            self.trans_list.addItem(it)
        self.trans_list.itemDoubleClicked.connect(lambda it: self.transitionChosen.emit(str((it.data(Qt.ItemDataRole.UserRole) or {}).get("id") or "")))
        tl.addWidget(self.trans_list, 1)
        self.stack.addWidget(t_page)

        lay.addWidget(self.stack, 1)

    def _toggle_view_mode(self, grid: bool) -> None:
        self.view_mode_btn.setText("List" if grid else "Grid")
        self.media_list.setViewMode(QListWidget.ViewMode.IconMode if grid else QListWidget.ViewMode.ListMode)
        self.media_list.setIconSize(QSize(112, 68) if grid else QSize(56, 36))
        self.media_list.setGridSize(QSize(126, 98) if grid else QSize())

    def _sample_video_icons(self, vid_path: str) -> list[QIcon]:
        if vid_path in self._thumb_frames_cache:
            return self._thumb_frames_cache[vid_path]
        icons: list[QIcon] = []
        p = Path(vid_path)
        if p.exists() and p.suffix.lower() in (".mp4", ".mov", ".mkv", ".webm", ".avi"):
            cap = cv2.VideoCapture(str(p))
            try:
                if cap.isOpened():
                    n_f = max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 1))
                    for frac in (0.08, 0.25, 0.45, 0.65, 0.85):
                        cap.set(cv2.CAP_PROP_POS_FRAMES, min(n_f - 1, int(round(frac * n_f))))
                        ok, frm = cap.read()
                        if ok and frm is not None:
                            rgb = cv2.cvtColor(frm, cv2.COLOR_BGR2RGB)
                            h, w = rgb.shape[:2]
                            qi = QImage(rgb.data, w, h, w * 3, QImage.Format.Format_RGB888).copy()
                            pm = QPixmap.fromImage(qi).scaled(112, 68, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
                            icons.append(QIcon(pm))
            finally:
                cap.release()
        elif p.exists() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".bmp"):
            pm = QPixmap(str(p))
            if not pm.isNull():
                icons.append(QIcon(pm.scaled(112, 68, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)))
        self._thumb_frames_cache[vid_path] = icons
        return icons

    def _on_media_item_hovered(self, item: QListWidgetItem) -> None:
        self._hover_media_row = self.media_list.row(item)
        self._hover_media_frame = 0
        payload = dict(item.data(Qt.ItemDataRole.UserRole) or {})
        vp = str(payload.get("path") or "")
        icons = self._sample_video_icons(vp)
        if len(icons) > 1:
            self._hover_play_timer.start()
        else:
            self._hover_play_timer.stop()

    def _advance_hover_thumbnail(self) -> None:
        if not self.media_list.underMouse() or self._hover_media_row < 0 or self._hover_media_row >= self.media_list.count():
            self._hover_play_timer.stop()
            return
        it = self.media_list.item(self._hover_media_row)
        if it is None:
            return
        vp = str((it.data(Qt.ItemDataRole.UserRole) or {}).get("path") or "")
        icons = self._thumb_frames_cache.get(vp) or []
        if icons:
            self._hover_media_frame = (self._hover_media_frame + 1) % len(icons)
            it.setIcon(icons[self._hover_media_frame])

    def _apply_filter(self, txt: str) -> None:
        q = txt.strip().lower()
        for lw in (self.media_list, self.shape_list, self.trans_list):
            for i in range(lw.count()):
                it = lw.item(i)
                it.setHidden(bool(q) and q not in it.text().lower())

    def _handle_trash_action(self) -> None:
        cur = self.media_list.currentItem()
        if cur is not None:
            payload = dict(cur.data(Qt.ItemDataRole.UserRole) or {})
            row = self.media_list.row(cur)
            self.media_list.takeItem(row)
            self._trash_items.append(payload)
            self.trash_btn.setText(f"Restore ({len(self._trash_items)})")
            return
        if self._trash_items:
            restored = self._trash_items.pop()
            self.set_media_items([dict(self.media_list.item(i).data(Qt.ItemDataRole.UserRole) or {}) for i in range(self.media_list.count())] + [restored])
            self.trash_btn.setText(f"Trash ({len(self._trash_items)})" if not self._trash_items else f"Restore ({len(self._trash_items)})")

    def set_media_items(self, items: list[dict[str, Any]]) -> None:
        self._hover_play_timer.stop()
        self.media_list.clear()
        for m in items:
            name = str(m.get("name") or Path(str(m.get("path") or "Clip")).name)
            it = QListWidgetItem(name[:22])
            it.setToolTip(f"{name}\n{m.get('resolution', '')} · Hover to preview, double-click to open")
            it.setData(Qt.ItemDataRole.UserRole, dict(m))
            thumb_p = str(m.get("path") or "")
            if thumb_p:
                icons = self._sample_video_icons(thumb_p)
                if icons:
                    it.setIcon(icons[0])
            self.media_list.addItem(it)


class ExportSettingsDialog(QDialog):
    """Export dialog with codec, FPS, resolution presets, HW encoder status & live size estimator (#96)."""

    def __init__(self, duration_sec: float, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Export Video — Coffee NLE")
        self.setMinimumWidth(420)
        self._dur = max(1.0, float(duration_sec or 15.0))

        lay = QVBoxLayout(self)
        grid = QGridLayout()
        grid.setSpacing(8)

        grid.addWidget(QLabel("Resolution:"), 0, 0)
        self.res_combo = QComboBox()
        self.res_combo.addItem("1080p Full HD (1920x1080)", 1080)
        self.res_combo.addItem("4K UHD (3840x2160)", 2160)
        self.res_combo.addItem("720p Fast Web (1280x720)", 720)
        self.res_combo.currentIndexChanged.connect(self._update_estimate)
        grid.addWidget(self.res_combo, 0, 1)

        grid.addWidget(QLabel("Frame Rate:"), 1, 0)
        self.fps_combo = QComboBox()
        for fps in (30, 60, 24):
            self.fps_combo.addItem(f"{fps} fps", fps)
        self.fps_combo.currentIndexChanged.connect(self._update_estimate)
        grid.addWidget(self.fps_combo, 1, 1)

        grid.addWidget(QLabel("Codec:"), 2, 0)
        self.codec_combo = QComboBox()
        self.codec_combo.addItems(["H.264 (MP4 Universal)", "HEVC / H.265 (High Efficiency)"])
        self.codec_combo.currentIndexChanged.connect(self._update_estimate)
        grid.addWidget(self.codec_combo, 2, 1)

        grid.addWidget(QLabel("Output Mode (#189-#193):"), 3, 0)
        self.format_combo = QComboBox()
        self.format_combo.addItems([
            "Video MP4 (H.264 / HEVC)",
            "Audio Only (WAV / MP3 / AAC)",
            "Transparent Alpha (ProRes 4444 / WebM VP9)",
            "Animated GIF Loop",
            "Subtitles Only (SRT / VTT / ASS)",
        ])
        grid.addWidget(self.format_combo, 3, 1)

        grid.addWidget(QLabel("Bitrate (Mbps):"), 4, 0)
        self.bitrate_spin = QSpinBox()
        self.bitrate_spin.setRange(4, 80)
        self.bitrate_spin.setValue(18)
        self.bitrate_spin.valueChanged.connect(self._update_estimate)
        grid.addWidget(self.bitrate_spin, 4, 1)

        hw_row = QHBoxLayout()
        self.hw_lbl = QLabel("Hardware Acceleration: Auto-detect (QSV / NVENC / libx264)")
        self.hw_lbl.setObjectName("Muted")
        hw_row.addWidget(self.hw_lbl, 1)
        self.bench_btn = QPushButton("Benchmark Encoders")
        self.bench_btn.clicked.connect(self._run_encoder_benchmark)
        hw_row.addWidget(self.bench_btn)
        grid.addLayout(hw_row, 5, 0, 1, 2)

        self.est_lbl = QLabel("")
        self.est_lbl.setStyleSheet("color: #38BDF8; font-weight: 600;")
        grid.addWidget(self.est_lbl, 6, 0, 1, 2)
        lay.addLayout(grid)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.button(QDialogButtonBox.StandardButton.Ok).setText("Render MP4...")
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)
        self._update_estimate()

    def _update_estimate(self) -> None:
        mbps = float(self.bitrate_spin.value())
        res_h = int(self.res_combo.currentData() or 1080)
        scale = 1.8 if res_h >= 2160 else (0.65 if res_h <= 720 else 1.0)
        est_mb = (mbps * scale * self._dur) / 8.0
        self.est_lbl.setText(f"Estimated size: ~{est_mb:.1f} MB ({self._dur:.1f}s @ {self.fps_combo.currentData()} fps)")

    def _run_encoder_benchmark(self) -> None:
        from capcut_pro_output import benchmark_video_encoders

        rows = benchmark_video_encoders()
        parts = [f"{r['codec']}: {r['fps']} fps" if r["available"] else f"{r['codec']}: N/A" for r in rows]
        self.hw_lbl.setText("Benchmark: " + " | ".join(parts))

    def export_options(self) -> dict[str, Any]:
        return {
            "height": int(self.res_combo.currentData() or 1080),
            "fps": int(self.fps_combo.currentData() or 30),
            "codec": self.codec_combo.currentText(),
            "output_mode": self.format_combo.currentText() if hasattr(self, "format_combo") else "Video MP4 (H.264 / HEVC)",
            "bitrate_mbps": int(self.bitrate_spin.value()),
        }


class ProjectHomeDialog(QDialog):
    """Recent Drafts Project Browser with card view, Video Import & Blank Sequence button (#97)."""

    projectPicked = Signal(object)  # Path
    newSequenceRequested = Signal()
    blankSequenceRequested = Signal()

    def __init__(self, drafts: list[Any], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Projects — Coffee NLE Studio")
        self.resize(640, 420)
        lay = QVBoxLayout(self)

        top = QHBoxLayout()
        top.addWidget(QLabel("Select a Draft Project or Start Clean"))
        top.addStretch(1)
        blank_b = QPushButton("+ Blank Project")
        blank_b.clicked.connect(lambda: (self.blankSequenceRequested.emit(), self.accept()))
        top.addWidget(blank_b)
        new_b = QPushButton("+ Import Video Project...")
        new_b.setObjectName("PrimaryBtn")
        new_b.clicked.connect(lambda: (self.newSequenceRequested.emit(), self.accept()))
        top.addWidget(new_b)
        lay.addLayout(top)

        self.list_w = QListWidget()
        self.list_w.setIconSize(QSize(96, 54))
        for d in drafts:
            dur = getattr(d, "duration_sec", 0.0)
            name = getattr(d, "name", "Draft")
            it = QListWidgetItem(f"{name}\n{dur:.1f}s • {getattr(d, 'path', '')}")
            it.setData(Qt.ItemDataRole.UserRole, getattr(d, "path", None))
            self.list_w.addItem(it)
        self.list_w.itemDoubleClicked.connect(self._choose_item)
        lay.addWidget(self.list_w, 1)

        open_b = QPushButton("Open Selected Project")
        open_b.clicked.connect(lambda: self._choose_item(self.list_w.currentItem()))
        lay.addWidget(open_b)

    def _choose_item(self, item: QListWidgetItem | None) -> None:
        if item is None:
            return
        p = item.data(Qt.ItemDataRole.UserRole)
        if p is not None:
            self.projectPicked.emit(p)
            self.accept()


class PasteAttributesDialog(QDialog):
    """Selective Attribute Paste modal (Ctrl+Alt+V) copying Motion, Color, Opacity, FX, Speed (#99)."""

    def __init__(self, source_name: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Paste Attributes")
        self.setMinimumWidth(300)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(f"Copy attributes from '{source_name}' to selection:"))
        self.chk_motion = QCheckBox("Motion (Position, Scale, Rotation)")
        self.chk_motion.setChecked(True)
        self.chk_opacity = QCheckBox("Opacity & Blend Mode")
        self.chk_opacity.setChecked(True)
        self.chk_color = QCheckBox("Color Adjustments")
        self.chk_fx = QCheckBox("Effect Stack")
        self.chk_speed = QCheckBox("Speed Ramp")
        for c in (self.chk_motion, self.chk_opacity, self.chk_color, self.chk_fx, self.chk_speed):
            lay.addWidget(c)
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    def selected_buckets(self) -> list[str]:
        out: list[str] = []
        if self.chk_motion.isChecked():
            out.append("motion")
        if self.chk_opacity.isChecked():
            out.append("opacity")
        if self.chk_color.isChecked():
            out.append("color")
        if self.chk_fx.isChecked():
            out.append("effects")
        if self.chk_speed.isChecked():
            out.append("speed")
        return out


class ShortcutCheatsheetDialog(QDialog):
    """Searchable Keyboard Shortcuts cheat-sheet & persistent QSettings remapper (Ctrl+/) (#100)."""

    shortcutsUpdated = Signal(object)

    def __init__(self, current_map: dict[str, str], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Keyboard Shortcuts — Coffee NLE")
        self.resize(540, 480)
        self._map = dict(current_map)

        lay = QVBoxLayout(self)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search shortcut action or key...")
        self.search.textChanged.connect(self._filter_rows)
        lay.addWidget(self.search)

        self.table = QTableWidget(len(DEFAULT_SHORTCUTS), 3)
        self.table.setHorizontalHeaderLabels(["Action", "Key", "Action ID"])
        self.table.setColumnHidden(2, True)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        for row, (aid, desc, default_k) in enumerate(DEFAULT_SHORTCUTS):
            self.table.setItem(row, 0, QTableWidgetItem(desc))
            ed = QKeySequenceEdit(QKeySequence(self._map.get(aid, default_k)))
            ed.keySequenceChanged.connect(lambda seq, key_id=aid: self._on_seq_changed(key_id, seq))
            self.table.setCellWidget(row, 1, ed)
            self.table.setItem(row, 2, QTableWidgetItem(aid))
        lay.addWidget(self.table, 1)

        btn_row = QHBoxLayout()
        rst = QPushButton("Reset Defaults")
        rst.clicked.connect(self._reset_defaults)
        btn_row.addWidget(rst)
        btn_row.addStretch(1)
        ok_b = QPushButton("Save & Close")
        ok_b.setObjectName("PrimaryBtn")
        ok_b.clicked.connect(self._save_and_close)
        btn_row.addWidget(ok_b)
        lay.addLayout(btn_row)

    def _on_seq_changed(self, aid: str, seq: QKeySequence) -> None:
        self._map[aid] = seq.toString()

    def _filter_rows(self, q: str) -> None:
        needle = q.strip().lower()
        for r in range(self.table.rowCount()):
            txt = self.table.item(r, 0).text().lower()
            aid = self.table.item(r, 2).text()
            k_txt = self._map.get(aid, "").lower()
            self.table.setRowHidden(r, bool(needle) and needle not in txt and needle not in k_txt)

    def _reset_defaults(self) -> None:
        self._map = {aid: dk for aid, _d, dk in DEFAULT_SHORTCUTS}
        for r, (aid, _d, dk) in enumerate(DEFAULT_SHORTCUTS):
            ed = self.table.cellWidget(r, 1)
            if isinstance(ed, QKeySequenceEdit):
                ed.setKeySequence(QKeySequence(dk))

    def _save_and_close(self) -> None:
        settings = QSettings("CoffeeStudio", "AquaProNLE")
        settings.setValue("shortcuts_json", json.dumps(self._map))
        self.shortcutsUpdated.emit(dict(self._map))
        self.accept()


class StorageCleanerDialog(QDialog):
    """DK-1 Safe Workspace & Proxy Cache Cleaner showing real disk footprint per bucket."""

    cleanedBuckets = Signal(dict)

    def __init__(self, workspace_root: Path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.workspace_root = Path(workspace_root)
        self.setWindowTitle("Storage & Cache Cleaner")
        self.resize(640, 440)
        self._checks: dict[str, QCheckBox] = {}
        self._buckets: list[dict[str, Any]] = []

        lay = QVBoxLayout(self)
        hdr = QLabel("Reclaim disk space safely (uses Windows Recycle Bin; never touches .venv, code, or source input/)")
        hdr.setWordWrap(True)
        hdr.setStyleSheet("color: #9FB3C8; font-size: 12px;")
        lay.addWidget(hdr)

        self.summary_lbl = QLabel("Scanning storage buckets...")
        self.summary_lbl.setStyleSheet("font-weight: 600; font-size: 13px;")
        lay.addWidget(self.summary_lbl)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self._list_host = QWidget()
        self._list_lay = QVBoxLayout(self._list_host)
        self._list_lay.setSpacing(8)
        scroll.setWidget(self._list_host)
        lay.addWidget(scroll, 1)

        row = QHBoxLayout()
        ref_btn = QPushButton("Rescan Disk")
        ref_btn.clicked.connect(self.refresh_buckets)
        row.addWidget(ref_btn)
        row.addStretch(1)
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.reject)
        row.addWidget(close_btn)
        self.clean_btn = QPushButton("Clean Selected to Recycle Bin")
        self.clean_btn.setObjectName("PrimaryBtn")
        self.clean_btn.clicked.connect(self._run_clean)
        row.addWidget(self.clean_btn)
        lay.addLayout(row)

        self.refresh_buckets()

    def refresh_buckets(self) -> None:
        from proxy_cache import scan_storage_buckets

        while self._list_lay.count():
            item = self._list_lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._checks.clear()
        self._buckets = scan_storage_buckets(self.workspace_root)

        total_mb = sum(float(b["mb"]) for b in self._buckets)
        total_files = sum(int(b["file_count"]) for b in self._buckets)
        self.summary_lbl.setText(f"Cleanable total across workspace: {total_mb:.1f} MB ({total_files} file(s))")

        for b in self._buckets:
            box = QFrame()
            box.setFrameShape(QFrame.StyledPanel)
            blay = QVBoxLayout(box)
            blay.setContentsMargins(10, 8, 10, 8)
            chk = QCheckBox(f"{b['label']}  —  {b['mb']:.1f} MB ({b['file_count']} files)")
            chk.setChecked(bool(b["default_checked"]) and int(b["file_count"]) > 0)
            chk.setEnabled(int(b["file_count"]) > 0)
            self._checks[b["id"]] = chk
            blay.addWidget(chk)

            samples = ", ".join(b.get("sample_files") or []) or "Empty"
            desc = QLabel(f"{b['description']}\nTop files: {samples}")
            desc.setWordWrap(True)
            desc.setStyleSheet("color: #829AB1; font-size: 11px;")
            blay.addWidget(desc)
            self._list_lay.addWidget(box)

        self._list_lay.addStretch(1)

    def _run_clean(self) -> None:
        from proxy_cache import clean_storage_bucket

        freed_mb = 0.0
        removed = 0
        details: list[dict[str, Any]] = []
        for bid, chk in self._checks.items():
            if chk.isChecked():
                res = clean_storage_bucket(bid, self.workspace_root, use_recycle_bin=True)
                freed_mb += float(res.get("freed_mb", 0.0))
                removed += int(res.get("removed_files", 0))
                details.append(res)
        self.refresh_buckets()
        self.summary_lbl.setText(f"Moved {removed} file(s) ({freed_mb:.1f} MB) to Recycle Bin.")
        self.cleanedBuckets.emit({"removed_files": removed, "freed_mb": round(freed_mb, 2), "details": details})


class GoalRecipeDiffDialog(QDialog):
    """DK-2 Preview-First Guided Goal Recipe Selector showing exact non-mutating step diff."""

    def __init__(
        self,
        draft_dir: Path | None,
        parent: QWidget | None = None,
        *,
        initial_recipe: str = "clean_talking_head",
    ) -> None:
        super().__init__(parent)
        self.draft_dir = Path(draft_dir) if draft_dir else None
        self.setWindowTitle("Guided Outcome Recipes (Preview Diff Before Apply)")
        self.resize(620, 480)
        self._step_checks: dict[str, QCheckBox] = {}
        self._current_plan: dict[str, Any] | None = None

        lay = QVBoxLayout(self)
        top = QHBoxLayout()
        top.addWidget(QLabel("Outcome Goal:"))
        self.recipe_combo = QComboBox()
        from dk_recipes import GOAL_RECIPES

        for rid, meta in GOAL_RECIPES.items():
            self.recipe_combo.addItem(meta["title"], rid)
        idx = self.recipe_combo.findData(initial_recipe)
        if idx >= 0:
            self.recipe_combo.setCurrentIndex(idx)
        self.recipe_combo.currentIndexChanged.connect(self.refresh_plan)
        top.addWidget(self.recipe_combo, 1)
        lay.addLayout(top)

        self.tagline_lbl = QLabel("")
        self.tagline_lbl.setWordWrap(True)
        self.tagline_lbl.setStyleSheet("color: #9FB3C8; font-size: 12px;")
        lay.addWidget(self.tagline_lbl)

        self.before_lbl = QLabel("")
        self.before_lbl.setWordWrap(True)
        self.before_lbl.setStyleSheet("font-weight: 600; font-size: 12px;")
        lay.addWidget(self.before_lbl)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self._steps_host = QWidget()
        self._steps_lay = QVBoxLayout(self._steps_host)
        scroll.setWidget(self._steps_host)
        lay.addWidget(scroll, 1)

        self.warn_lbl = QLabel("")
        self.warn_lbl.setWordWrap(True)
        self.warn_lbl.setStyleSheet("color: #FBBF24; font-size: 11px;")
        lay.addWidget(self.warn_lbl)

        btn_row = QHBoxLayout()
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)
        btn_row.addStretch(1)
        self.apply_btn = QPushButton("Apply Checked Steps")
        self.apply_btn.setObjectName("PrimaryBtn")
        self.apply_btn.clicked.connect(self.accept)
        btn_row.addWidget(self.apply_btn)
        lay.addLayout(btn_row)

        self.refresh_plan()

    def refresh_plan(self) -> None:
        while self._steps_lay.count():
            item = self._steps_lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._step_checks.clear()

        if self.draft_dir is None or not self.draft_dir.exists():
            self.tagline_lbl.setText("Load or select an active CapCut draft first to preview a non-mutating diff plan.")
            self.before_lbl.setText("")
            self.warn_lbl.setText("")
            self.apply_btn.setEnabled(False)
            self._current_plan = None
            return

        from dk_recipes import build_recipe_diff_plan

        rid = str(self.recipe_combo.currentData() or "clean_talking_head")
        plan = build_recipe_diff_plan(self.draft_dir, rid)
        self._current_plan = plan
        self.tagline_lbl.setText(str(plan.get("tagline") or ""))
        b = plan.get("before") or {}
        self.before_lbl.setText(
            f"Current Draft ({plan.get('draft_name')}): {b.get('duration_sec')}s • "
            f"{b.get('video_clips')} clips • {b.get('captions')} captions • "
            f"{b.get('sfx_cues')} SFX • {b.get('canvas')}"
        )

        for st in plan.get("steps", []):
            box = QFrame()
            box.setFrameShape(QFrame.StyledPanel)
            slay = QVBoxLayout(box)
            slay.setContentsMargins(10, 8, 10, 8)
            chk = QCheckBox(f"{st['action']}  [{st['estimated_delta']}]")
            chk.setChecked(bool(st.get("enabled", True)))
            self._step_checks[str(st["step_id"])] = chk
            slay.addWidget(chk)
            det = QLabel(f"Capability: {st['capability']} ({st['capability_support']}) — {st['detail']}")
            det.setWordWrap(True)
            det.setStyleSheet("color: #829AB1; font-size: 11px;")
            slay.addWidget(det)
            self._steps_lay.addWidget(box)

        self._steps_lay.addStretch(1)
        warns = plan.get("warnings") or []
        self.warn_lbl.setText("Warnings: " + " | ".join(warns) if warns else "Ready — saves a single Undo snapshot before modifying the draft.")
        self.apply_btn.setEnabled(True)

    def selected_plan_and_steps(self) -> tuple[dict[str, Any] | None, list[str]]:
        enabled = [sid for sid, chk in self._step_checks.items() if chk.isChecked()]
        return self._current_plan, enabled


class ShiftBackgroundDialog(QDialog):
    """DK-4 Guided 1-Card Shift Background (Background 14200 + Text 14250 + Subject Cutout 14500)."""

    def __init__(self, duration_sec: float, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Shift Background (Subject Cutout Card)")
        self.resize(480, 290)
        lay = QVBoxLayout(self)
        hint = QLabel("Places a replacement background & behind-person headline cleanly beneath a transparent speaker cutout.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #9FB3C8; font-size: 12px;")
        lay.addWidget(hint)

        bg_row = QHBoxLayout()
        bg_row.addWidget(QLabel("Background Image:"))
        self.bg_edit = QLineEdit()
        self.bg_edit.setPlaceholderText("Choose PNG/JPG backdrop image...")
        bg_row.addWidget(self.bg_edit, 1)
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self._browse_bg)
        bg_row.addWidget(browse_btn)
        lay.addLayout(bg_row)

        txt_row = QHBoxLayout()
        txt_row.addWidget(QLabel("Behind-Person Text:"))
        self.headline_edit = QLineEdit()
        self.headline_edit.setPlaceholderText("Optional bold headline placed behind speaker...")
        txt_row.addWidget(self.headline_edit, 1)
        lay.addLayout(txt_row)

        t_row = QHBoxLayout()
        t_row.addWidget(QLabel("Start (s):"))
        self.start_spin = QSpinBox()
        self.start_spin.setRange(0, max(10, int(duration_sec)))
        self.start_spin.setValue(0)
        t_row.addWidget(self.start_spin)
        t_row.addWidget(QLabel("End (s):"))
        self.end_spin = QSpinBox()
        self.end_spin.setRange(1, max(10, int(duration_sec)))
        self.end_spin.setValue(min(max(2, int(duration_sec)), 5))
        t_row.addWidget(self.end_spin)
        t_row.addStretch(1)
        lay.addLayout(t_row)

        btns = QHBoxLayout()
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btns.addWidget(cancel_btn)
        btns.addStretch(1)
        apply_btn = QPushButton("Apply Shift Background")
        apply_btn.setObjectName("PrimaryBtn")
        apply_btn.clicked.connect(self.accept)
        btns.addWidget(apply_btn)
        lay.addLayout(btns)

    def _browse_bg(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Background Image",
            "",
            "Images (*.png *.jpg *.jpeg *.webp)",
        )
        if path:
            self.bg_edit.setText(path)

    def payload(self) -> dict[str, Any]:
        s0 = float(self.start_spin.value())
        e0 = max(s0 + 0.5, float(self.end_spin.value()))
        return {
            "background_image": self.bg_edit.text().strip(),
            "headline_text": self.headline_edit.text().strip(),
            "start_sec": s0,
            "end_sec": e0,
        }
