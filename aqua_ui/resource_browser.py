"""CapCut-Style Master -> Draggable Subtopic Rail -> Content View Resource Browser."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QScrollArea,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)


class CapCutResourceBrowser(QFrame):
    """Left Resource Panel matching CapCut's clean Master -> Resizable Subtopic -> Content hierarchy.

    Features an internal horizontal `QSplitter` between the Subtopic Rail and the Content Stack
    so the user can freely drag either section wider or shorter at any time.
    """

    subtopicSelected = Signal(str, str)  # master_name, subtopic_key

    # Zero-clone curated Master -> Subtopics mapping
    MASTER_MAP: dict[str, list[tuple[str, str]]] = {
        "Media": [
            ("media_bin", "Media Bin"),
            ("shapes", "Shapes & Badges"),
            ("assets", "Smart Assets"),
        ],
        "Audio": [
            ("sfx_cards", "Quick SFX"),
            ("sfx_lib", "Sound Library"),
        ],
        "Text": [
            ("text_add", "+ Add Text"),
            ("tscaps", "TS Captions"),
            ("fonts", "Unlimited Fonts"),
        ],
        "Effects": [
            ("fx_visual", "Visual & Photo FX"),
            ("fx_capcut", "CapCut Built-In FX"),
            ("tutorials", "202 Tutorials"),
            ("transitions", "Transitions"),
        ],
        "Cut & Zoom": [
            ("cut", "Silence Cut"),
            ("reframe", "Auto Reframe"),
            ("zoom", "Zoom & Pan"),
        ],
        "Templates": [
            ("presets", "Quick Presets"),
            ("reel_ripper", "Reel Ripper"),
            ("clone", "Clone Template"),
            ("restyle", "Color & Restyle"),
        ],
    }

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("AquaGlassPanel")
        self._current_master: str = "Templates"
        self._pages: dict[str, QWidget] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Internal horizontal splitter — draggable between Subtopics rail and Content pane!
        self.sub_splitter = QSplitter(Qt.Orientation.Horizontal, self)
        self.sub_splitter.setHandleWidth(6)
        self.sub_splitter.setChildrenCollapsible(False)

        # Left Subtopics Rail
        rail_wrap = QFrame(self.sub_splitter)
        rail_wrap.setMinimumWidth(88)
        rail_wrap.setMaximumWidth(220)
        rail_wrap.setStyleSheet("background: rgba(11, 15, 23, 0.72); border-right: 1px solid rgba(255,255,255,0.08);")
        rlay = QVBoxLayout(rail_wrap)
        rlay.setContentsMargins(4, 6, 4, 6)
        rlay.setSpacing(4)

        self.master_lbl = QLabel("TEMPLATES")
        self.master_lbl.setStyleSheet("color: #38BDF8; font-size: 10px; font-weight: 700; letter-spacing: 0.08em; padding: 2px 4px;")
        rlay.addWidget(self.master_lbl)

        self.subtopic_list = QListWidget(rail_wrap)
        self.subtopic_list.setFrameShape(QFrame.Shape.NoFrame)
        self.subtopic_list.setStyleSheet(
            "QListWidget { background: transparent; border: none; outline: none; }"
            "QListWidget::item { color: #94A3B8; padding: 7px 8px; border-radius: 6px; margin: 1px 0px; font-size: 11px; }"
            "QListWidget::item:hover { background: rgba(255,255,255,0.06); color: #E2E8F0; }"
            "QListWidget::item:selected { background: rgba(56,189,248,0.18); color: #F8FAFC; border-left: 2.5px solid #38BDF8; font-weight: 600; }"
        )
        self.subtopic_list.currentRowChanged.connect(self._on_subtopic_row)
        rlay.addWidget(self.subtopic_list, 1)

        # Right Scrollable Content Stack
        self.content_scroll = QScrollArea(self.sub_splitter)
        self.content_scroll.setWidgetResizable(True)
        self.content_scroll.setMinimumWidth(175)
        self.content_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.content_stack = QStackedWidget(self.content_scroll)
        self.content_scroll.setWidget(self.content_stack)

        self.sub_splitter.addWidget(rail_wrap)
        self.sub_splitter.addWidget(self.content_scroll)
        self.sub_splitter.setStretchFactor(0, 1)
        self.sub_splitter.setStretchFactor(1, 3)
        self.sub_splitter.setSizes([116, 250])
        root.addWidget(self.sub_splitter, 1)

    def register_page(self, subtopic_key: str, widget: QWidget) -> None:
        if subtopic_key not in self._pages:
            self._pages[subtopic_key] = widget
            self.content_stack.addWidget(widget)

    def set_master_section(self, master_name: str, subtopic_key: str | None = None) -> None:
        m = master_name if master_name in self.MASTER_MAP else "Templates"
        self._current_master = m
        self.master_lbl.setText(m.upper())
        items = self.MASTER_MAP[m]

        self.subtopic_list.blockSignals(True)
        self.subtopic_list.clear()
        sel_row = 0
        for idx, (k, label) in enumerate(items):
            it = QListWidgetItem(label)
            it.setData(Qt.ItemDataRole.UserRole, k)
            self.subtopic_list.addItem(it)
            if subtopic_key and k == subtopic_key:
                sel_row = idx
        self.subtopic_list.setCurrentRow(sel_row)
        self.subtopic_list.blockSignals(False)
        self._on_subtopic_row(sel_row)

    def select_subtopic(self, subtopic_key: str) -> None:
        for m, subs in self.MASTER_MAP.items():
            if any(k == subtopic_key for k, _lbl in subs):
                self.set_master_section(m, subtopic_key=subtopic_key)
                return

    def _on_subtopic_row(self, row: int) -> None:
        it = self.subtopic_list.item(row)
        if it is None:
            return
        key = str(it.data(Qt.ItemDataRole.UserRole) or "")
        w = self._pages.get(key)
        if w is not None:
            self.content_stack.setCurrentWidget(w)
        self.subtopicSelected.emit(self._current_master, key)
