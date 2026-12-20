"""AQUA PRO Program Monitor panel with SMPTE timecode, safe zones, transport & Stereo VU Meter."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from aqua_ui import AQUA_CYAN, format_smpte_timecode


class StereoVUMeterWidget(QWidget):
    """Calibrated vertical stereo audio dB VU meter (0 down to -60 dB) matching Screenshot 1 & 4."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedWidth(44)
        self.setMinimumHeight(180)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        self._left_db = -42.0
        self._right_db = -44.0
        self._peak_clip = False  # #129 Audio peak clipping hold LED

    def reset_peak_clip(self) -> None:
        self._peak_clip = False
        self.update()

    def set_levels_db(self, left_db: float, right_db: float) -> None:
        self._left_db = max(-60.0, min(0.0, float(left_db)))
        self._right_db = max(-60.0, min(0.0, float(right_db)))
        if max(self._left_db, self._right_db) >= -0.8:
            self._peak_clip = True
        self.update()

    def set_level_rms(self, rms: float) -> None:
        r = max(1e-4, min(1.0, float(rms)))
        import math
        db = 20.0 * math.log10(r)
        self.set_levels_db(db, max(-60.0, db - 1.5))

    def paintEvent(self, event: Any) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        p.fillRect(self.rect(), QColor(12, 16, 25, 220))

        top_y, bot_y = 10.0, h - 22.0
        bar_h = max(30.0, bot_y - top_y)
        p.setFont(QFont("JetBrains Mono", 7))
        for db in (0, -5, -10, -15, -20, -30, -40, -50, -60):
            frac = (-db) / 60.0
            y = top_y + frac * bar_h
            p.setPen(QColor("#64748B"))
            p.drawText(QRectF(1.0, y - 6.0, 18.0, 12.0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, str(db))
            p.setPen(QPen(QColor(255, 255, 255, 28), 1.0))
            p.drawLine(QPointF(21.0, y), QPointF(w - 4.0, y))

        # Dual stereo bars (L / R)
        grad = QLinearGradient(QPointF(0, top_y), QPointF(0, bot_y))
        grad.setColorAt(0.0, QColor("#EF4444"))
        grad.setColorAt(0.22, QColor("#F59E0B"))
        grad.setColorAt(0.50, QColor("#38BDF8"))
        grad.setColorAt(1.0, QColor("#0284C7"))

        for ch_idx, db_val in enumerate((self._left_db, self._right_db)):
            bx = 23.0 + ch_idx * 9.0
            track = QRectF(bx, top_y, 6.0, bar_h)
            p.fillRect(track, QColor(255, 255, 255, 14))
            fill_frac = max(0.02, min(1.0, (db_val + 60.0) / 60.0))
            fh = fill_frac * bar_h
            p.fillRect(QRectF(bx, bot_y - fh, 6.0, fh), grad)

        p.setPen(QColor("#94A3B8"))
        p.drawText(QRectF(2, h - 18, w - 4, 16), Qt.AlignmentFlag.AlignCenter, "AU dB")
        # #129 Red Peak Clipping LED indicator at top of meter
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#EF4444") if self._peak_clip else QColor(255, 255, 255, 24))
        p.drawEllipse(QPointF(w - 9.0, 6.0), 3.2, 3.2)
        p.end()


class AquaProgramMonitorPanel(QFrame):
    """Right-hand AQUA PRO Program Monitor wrapping LiveVideoPlayerWidget + VU meter + transport."""

    resolutionChanged = Signal(str)
    fitModeChanged = Signal(str)
    aspectChanged = Signal(str)            # #181 Aspect ratio selector
    transformActionRequested = Signal(str) # #179/#180 PiP corners / flip_h / flip_v / rot90

    def __init__(self, monitor_widget: QWidget, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("AquaGlassPanel")
        self.monitor_widget = monitor_widget

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Single Compact Monitor Control Strip (no duplicate header label under AutoHideEdgePane)
        hdr = QFrame(self)
        hdr.setObjectName("AquaPanelHeader")
        hdr.setFixedHeight(28)
        hlay = QHBoxLayout(hdr)
        hlay.setContentsMargins(10, 0, 8, 0)
        hlay.setSpacing(6)

        self.seq_lbl = QLabel("Sequence 01")
        self.seq_lbl.setObjectName("AquaSpecTag")
        hlay.addWidget(self.seq_lbl, 1)

        self.res_combo = QComboBox()
        self.res_combo.addItems(["Full", "1/2", "1/4"])
        self.res_combo.setCurrentText("1/2")
        self.res_combo.setFixedHeight(22)
        self.res_combo.currentTextChanged.connect(self._on_res_changed)
        hlay.addWidget(self.res_combo)

        self.aspect_combo = QComboBox()
        self.aspect_combo.addItems(["9:16", "16:9", "1:1", "4:5", "2.35:1"])
        self.aspect_combo.setFixedHeight(22)
        self.aspect_combo.setToolTip("Canvas Aspect Ratio Preset (#181)")
        self.aspect_combo.currentTextChanged.connect(self.aspectChanged.emit)
        hlay.addWidget(self.aspect_combo)

        self.proxy_badge = QLabel("1/2 Proxy")
        self.proxy_badge.setObjectName("AquaSpecTag")
        self.proxy_badge.setToolTip("Live playback proxy decode resolution (#79)")
        hlay.addWidget(self.proxy_badge)

        for lbl_b, act_k, tip_s in (
            ("↔", "flip_h", "Flip Horizontal (#180)"),
            ("↕", "flip_v", "Flip Vertical (#180)"),
            ("↻90", "rot90", "Rotate 90 deg CW (#180)"),
        ):
            tb = QPushButton(lbl_b)
            tb.setObjectName("AquaToolBtn")
            tb.setFixedHeight(22)
            tb.setToolTip(tip_s)
            tb.clicked.connect(lambda _c=False, a=act_k: self.transformActionRequested.emit(a))
            hlay.addWidget(tb)

        self.pip_combo = QComboBox()
        self.pip_combo.addItems(["PiP", "TL", "TR", "BL", "BR"])
        self.pip_combo.setFixedHeight(22)
        self.pip_combo.setToolTip("Snap active overlay to PiP corner (#179)")
        self.pip_combo.currentTextChanged.connect(self._on_pip_corner)
        hlay.addWidget(self.pip_combo)

        self.fit_combo = QComboBox()
        self.fit_combo.addItems(["Fit", "25%", "50%", "100%", "200%"])
        self.fit_combo.setFixedHeight(22)
        self.fit_combo.currentTextChanged.connect(self.fitModeChanged.emit)
        hlay.addWidget(self.fit_combo)

        self.safe_btn = QPushButton("Safe")
        self.safe_btn.setObjectName("AquaToolBtn")
        self.safe_btn.setCheckable(True)
        self.safe_btn.setFixedHeight(22)
        hlay.addWidget(self.safe_btn)

        self.split_btn = QPushButton("Split")
        self.split_btn.setObjectName("AquaToolBtn")
        self.split_btn.setCheckable(True)
        self.split_btn.setFixedHeight(22)
        hlay.addWidget(self.split_btn)
        root.addWidget(hdr)

        # Stage Body: Left Live Video Canvas + Right Stereo VU Meter
        body = QWidget(self)
        blay = QHBoxLayout(body)
        blay.setContentsMargins(8, 8, 8, 6)
        blay.setSpacing(8)

        stage_col = QVBoxLayout()
        stage_col.setSpacing(4)
        # Ensure live monitor expands fully inside the stage
        if hasattr(self.monitor_widget, "set_collapsed"):
            self.monitor_widget.set_collapsed(False)
        stage_col.addWidget(self.monitor_widget, 1)

        # SMPTE HUD footer synced with monitor playback
        hud_row = QHBoxLayout()
        self.tc_cur_lbl = QLabel("00:00:00:00")
        self.tc_cur_lbl.setObjectName("TimecodeCyan")
        hud_row.addWidget(self.tc_cur_lbl)
        hud_row.addStretch(1)
        self.tc_dur_lbl = QLabel("/ 00:00:15:00")
        self.tc_dur_lbl.setObjectName("AquaSpecTag")
        hud_row.addWidget(self.tc_dur_lbl)
        stage_col.addLayout(hud_row)

        blay.addLayout(stage_col, 1)

        self.vu_meter = StereoVUMeterWidget(self)
        blay.addWidget(self.vu_meter)
        root.addWidget(body, 1)

        # Wire safe & split toggles straight to LiveVideoPlayerWidget checkboxes
        if hasattr(self.monitor_widget, "safe_zone_chk"):
            self.safe_btn.toggled.connect(self.monitor_widget.safe_zone_chk.setChecked)
            self.monitor_widget.safe_zone_chk.toggled.connect(self.safe_btn.setChecked)
        if hasattr(self.monitor_widget, "split_cmp_chk"):
            self.split_btn.toggled.connect(self.monitor_widget.split_cmp_chk.setChecked)
            self.monitor_widget.split_cmp_chk.toggled.connect(self.split_btn.setChecked)

    def _on_res_changed(self, txt: str) -> None:
        if hasattr(self, "proxy_badge"):
            self.proxy_badge.setText("Full Source" if txt == "Full" else f"{txt} Proxy")
        self.resolutionChanged.emit(txt)

    def _on_pip_corner(self, val: str) -> None:
        mapping = {"TL": "pip:top_left", "TR": "pip:top_right", "BL": "pip:bottom_left", "BR": "pip:bottom_right"}
        if val in mapping:
            self.transformActionRequested.emit(mapping[val])
            self.pip_combo.blockSignals(True)
            self.pip_combo.setCurrentIndex(0)
            self.pip_combo.blockSignals(False)

    def update_timecode(self, cur_sec: float, dur_sec: float, is_playing: bool = False, level_rms: float | None = None) -> None:
        self.tc_cur_lbl.setText(format_smpte_timecode(cur_sec))
        self.tc_dur_lbl.setText(f"/ {format_smpte_timecode(dur_sec)}")
        if is_playing:
            if level_rms is not None:
                self.vu_meter.set_level_rms(max(0.02, float(level_rms)))
            else:
                import math
                lvl = 0.25 + 0.45 * abs(math.sin(cur_sec * 7.3) * math.cos(cur_sec * 3.1))
                self.vu_meter.set_level_rms(lvl)
        else:
            self.vu_meter.set_levels_db(-52.0, -54.0)
