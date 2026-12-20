"""Pro-NLE dark visual widgets for CapCut Studio Dock.

Provides:
- VisualPreviewCard & VisualEffectGalleryWidget (12-frame sprite-strip hover/focus playback)
- InteractiveFrameCanvas (drop-in QLabel replacement with point pick, drag-zoom box, safe zones, split wipe)
- InteractiveTimelineStripWidget (multi-track timeline with scrubbing & quick actions)
- EffectTimelineWidget (effect ranges with scrubbing, edge dragging, and zoom)
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetrics,
    QIcon,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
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
ACCENT_AMBER = "#F59E0B"
LANE_VIDEO = "#10B981"
LANE_CAPS = "#F59E0B"
LANE_FX = "#8B5CF6"
LANE_SFX = "#0EA5E9"
PLAYHEAD_COLOR = "#F43F5E"

FRAME_COUNT = 12
STRIP_FRAME_W = 128
STRIP_FRAME_H = 72
CARD_W = 124
CARD_H = 112
THUMB_W = 114
THUMB_H = 64

_GALLERY_STYLESHEET = f"""
QWidget#VisualGalleryRoot {{
    background-color: {BG_BASE};
    color: {TEXT_PRIMARY};
    font-family: "Segoe UI";
}}
QLineEdit#GallerySearch {{
    background-color: {BG_CARD};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: 8px;
    padding: 5px 10px;
    font-size: 12px;
    selection-background-color: {ACCENT_CYAN};
}}
QLineEdit#GallerySearch:focus {{
    border: 1.5px solid {ACCENT_CYAN};
}}
QPushButton#GalleryPinFilter {{
    background-color: {BG_CARD};
    color: {TEXT_MUTED};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: 8px;
    padding: 5px 10px;
    font-size: 11px;
    font-weight: 600;
}}
QPushButton#GalleryPinFilter:hover {{
    background-color: {BG_ELEVATED};
    border-color: {BORDER_HOVER};
    color: {TEXT_PRIMARY};
}}
QPushButton#GalleryPinFilter:checked {{
    background-color: #2A2212;
    border: 1.5px solid {ACCENT_AMBER};
    color: #FDE68A;
}}
QPushButton#GalleryPinFilter:focus {{
    border: 1.5px solid {ACCENT_CYAN};
}}
QScrollArea#GalleryScroll {{
    background-color: {BG_BASE};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: 8px;
}}
QWidget#GalleryGridContainer {{
    background-color: {BG_BASE};
}}
QScrollBar:vertical {{
    background: {BG_BASE};
    width: 8px;
    margin: 2px 1px 2px 1px;
    border-radius: 4px;
}}
QScrollBar::handle:vertical {{
    background: {BORDER_DEFAULT};
    min-height: 24px;
    border-radius: 4px;
}}
QScrollBar::handle:vertical:hover {{
    background: {BORDER_HOVER};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    height: 0px;
    background: transparent;
}}
QScrollBar:horizontal {{
    background: {BG_BASE};
    height: 8px;
    margin: 1px 2px 1px 2px;
    border-radius: 4px;
}}
QScrollBar::handle:horizontal {{
    background: {BORDER_DEFAULT};
    min-width: 24px;
    border-radius: 4px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {BORDER_HOVER};
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
    width: 0px;
    background: transparent;
}}
"""

_MENU_STYLESHEET = f"""
QMenu {{
    background-color: {BG_CARD};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER_DEFAULT};
    border-radius: 8px;
    padding: 4px;
    font-family: "Segoe UI";
    font-size: 12px;
}}
QMenu::item {{
    padding: 6px 14px;
    border-radius: 5px;
}}
QMenu::item:selected {{
    background-color: {ACCENT_CYAN_SOFT};
    color: {TEXT_PRIMARY};
    border: 1px solid {ACCENT_CYAN};
}}
QMenu::separator {{
    height: 1px;
    background-color: {BORDER_DEFAULT};
    margin: 4px 8px;
}}
"""


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def _rounded_pixmap(src: QPixmap, target_w: int, target_h: int, radius: float = 6.0) -> QPixmap:
    """Scale a frame cleanly to target_w x target_h with subtle rounded corners."""
    if src.isNull():
        return QPixmap()
    scaled = src.scaled(
        target_w,
        target_h,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    if scaled.width() > target_w or scaled.height() > target_h:
        x_off = max(0, (scaled.width() - target_w) // 2)
        y_off = max(0, (scaled.height() - target_h) // 2)
        scaled = scaled.copy(x_off, y_off, target_w, target_h)

    out = QPixmap(target_w, target_h)
    out.fill(Qt.GlobalColor.transparent)
    painter = QPainter(out)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0.0, 0.0, float(target_w), float(target_h)), radius, radius)
    painter.setClipPath(path)
    painter.drawPixmap(0, 0, scaled)
    painter.end()
    return out


# ---------------------------------------------------------------------------
# 1) VisualPreviewCard & VisualEffectGalleryWidget
# ---------------------------------------------------------------------------


class VisualPreviewCard(QFrame):
    """Compact 124x112 preview card with 12-frame sprite-strip playback and bookmark toggle."""

    hovered = Signal(str)
    unhovered = Signal(str)
    focused = Signal(str)
    clicked = Signal(str)
    doubleClicked = Signal(str)
    bookmarkToggled = Signal(str, bool)

    def __init__(
        self,
        item: dict[str, Any],
        *,
        bookmarked: bool = False,
        show_bookmark: bool = True,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._item: dict[str, Any] = dict(item)
        self._item_id: str = str(item.get("id", ""))
        self._selected: bool = False
        self._is_hovered: bool = False
        self._bookmarked: bool = bool(bookmarked)
        self._show_bookmark: bool = bool(show_bookmark)

        self._strip_pm: QPixmap = QPixmap()
        self._frame_w: int = STRIP_FRAME_W
        self._frame_h: int = STRIP_FRAME_H
        self._frame_count: int = 1
        self._frame_idx: int = 0
        self._frame_cache: dict[int, QPixmap] = {}

        self.setObjectName("VisualPreviewCard")
        self.setFixedSize(CARD_W, CARD_H)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 4, 4, 4)
        lay.setSpacing(4)

        # Thumbnail container (fixed 114x64)
        self.thumb_lbl = QLabel(self)
        self.thumb_lbl.setFixedSize(THUMB_W, THUMB_H)
        self.thumb_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumb_lbl.setStyleSheet(
            f"background-color: {BG_BASE}; border-radius: 6px; color: {TEXT_MUTED}; font-size: 10px;"
        )
        lay.addWidget(self.thumb_lbl, 0, Qt.AlignmentFlag.AlignHCenter)

        # Title (1-2 concise lines) + badge row
        self.title_lbl = QLabel(str(item.get("label") or self._item_id), self)
        self.title_lbl.setWordWrap(True)
        self.title_lbl.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.title_lbl.setMaximumHeight(24)
        self.title_lbl.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 10px; font-weight: 600; background: transparent; border: none;"
        )
        lay.addWidget(self.title_lbl)

        bottom_row = QHBoxLayout()
        bottom_row.setContentsMargins(0, 0, 0, 0)
        bottom_row.setSpacing(4)
        badge_txt = str(item.get("badge") or "").strip()
        self.badge_lbl = QLabel(badge_txt, self)
        self.badge_lbl.setVisible(bool(badge_txt))
        self.badge_lbl.setMaximumHeight(14)
        self.badge_lbl.setStyleSheet(
            f"color: {TEXT_MUTED}; background-color: {BG_BASE}; "
            f"border: 1px solid {BORDER_DEFAULT}; border-radius: 4px; "
            f"padding: 0px 4px; font-size: 9px;"
        )
        bottom_row.addWidget(self.badge_lbl, 0, Qt.AlignmentFlag.AlignLeft)
        bottom_row.addStretch(1)
        lay.addLayout(bottom_row)

        # Top-right bookmark button overlaid on thumbnail corner
        self.bookmark_btn = QToolButton(self)
        self.bookmark_btn.setFixedSize(20, 20)
        self.bookmark_btn.move(CARD_W - 25, 6)
        self.bookmark_btn.setCheckable(True)
        self.bookmark_btn.setChecked(self._bookmarked)
        self.bookmark_btn.setVisible(self._show_bookmark)
        self.bookmark_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.bookmark_btn.setToolTip("Pin / Unpin item")
        self.bookmark_btn.clicked.connect(self._on_bookmark_clicked)
        self.bookmark_btn.raise_()

        self._update_bookmark_style()
        self._apply_card_style()
        self._drag_start_pos: Any = None
        self.set_strip_path(item.get("strip_path"))

    # -- Public API --

    def item_id(self) -> str:
        return self._item_id

    def item_data(self) -> dict[str, Any]:
        return dict(self._item)

    def is_bookmarked(self) -> bool:
        return self._bookmarked

    def set_bookmarked(self, bookmarked: bool) -> None:
        self._bookmarked = bool(bookmarked)
        self.bookmark_btn.blockSignals(True)
        self.bookmark_btn.setChecked(self._bookmarked)
        self.bookmark_btn.blockSignals(False)
        self._update_bookmark_style()

    def set_show_bookmark(self, show: bool) -> None:
        self._show_bookmark = bool(show)
        self.bookmark_btn.setVisible(self._show_bookmark)

    def set_selected(self, selected: bool) -> None:
        self._selected = bool(selected)
        self._apply_card_style()

    def is_selected(self) -> bool:
        return self._selected

    def frame_count(self) -> int:
        return self._frame_count

    def current_frame_index(self) -> int:
        return self._frame_idx

    def set_strip_path(self, strip_path: str | Path | None) -> None:
        self._item["strip_path"] = str(strip_path) if strip_path else None
        self._frame_cache.clear()
        self._strip_pm = QPixmap()
        self._frame_count = 1
        self._frame_idx = 0

        if strip_path:
            p = Path(strip_path)
            if p.exists() and p.is_file():
                pm = QPixmap(str(p))
                if not pm.isNull() and pm.width() > 0 and pm.height() > 0:
                    self._strip_pm = pm
                    if pm.width() >= STRIP_FRAME_W * 2 and pm.width() % FRAME_COUNT == 0:
                        self._frame_w = pm.width() // FRAME_COUNT
                        self._frame_h = pm.height()
                        self._frame_count = FRAME_COUNT
                    elif pm.width() >= STRIP_FRAME_W * 2:
                        self._frame_w = STRIP_FRAME_W
                        self._frame_h = pm.height()
                        self._frame_count = max(1, pm.width() // STRIP_FRAME_W)
                    else:
                        self._frame_w = pm.width()
                        self._frame_h = pm.height()
                        self._frame_count = 1

        self.set_frame_index(0)

    def set_frame_index(self, idx: int) -> None:
        if self._strip_pm.isNull():
            self.thumb_lbl.setPixmap(QPixmap())
            badge = str(self._item.get("badge") or "FX")
            self.thumb_lbl.setText(badge[:10])
            return

        safe_idx = idx % max(1, self._frame_count)
        self._frame_idx = safe_idx
        cached = self._frame_cache.get(safe_idx)
        if cached is None:
            raw_frame = self._strip_pm.copy(safe_idx * self._frame_w, 0, self._frame_w, self._frame_h)
            cached = _rounded_pixmap(raw_frame, THUMB_W, THUMB_H, radius=6.0)
            self._frame_cache[safe_idx] = cached
        self.thumb_lbl.setText("")
        self.thumb_lbl.setPixmap(cached)

    def advance_frame(self) -> None:
        if self._frame_count <= 1:
            return
        self.set_frame_index((self._frame_idx + 1) % self._frame_count)

    def reset_frame(self) -> None:
        if self._frame_idx != 0:
            self.set_frame_index(0)

    # -- Internal Styling & Events --

    def _on_bookmark_clicked(self, checked: bool) -> None:
        self._bookmarked = bool(checked)
        self._update_bookmark_style()
        self.bookmarkToggled.emit(self._item_id, self._bookmarked)

    def _update_bookmark_style(self) -> None:
        if self._bookmarked:
            self.bookmark_btn.setText("★")
            self.bookmark_btn.setStyleSheet(
                f"QToolButton {{ background-color: rgba(17, 19, 24, 215); "
                f"color: {ACCENT_AMBER}; border: 1px solid {ACCENT_AMBER}; "
                f"border-radius: 10px; font-size: 11px; padding: 0px; }}"
            )
        else:
            self.bookmark_btn.setText("☆")
            self.bookmark_btn.setStyleSheet(
                f"QToolButton {{ background-color: rgba(17, 19, 24, 185); "
                f"color: {TEXT_MUTED}; border: 1px solid {BORDER_DEFAULT}; "
                f"border-radius: 10px; font-size: 11px; padding: 0px; }}"
                f"QToolButton:hover {{ color: {TEXT_PRIMARY}; border-color: {ACCENT_AMBER}; }}"
            )

    def _apply_card_style(self) -> None:
        if self._selected:
            bg = ACCENT_CYAN_SOFT
            brd = ACCENT_CYAN
            bw = "1.5px"
        elif self._is_hovered:
            bg = BG_ELEVATED
            brd = BORDER_HOVER
            bw = "1px"
        else:
            bg = BG_CARD
            brd = BORDER_DEFAULT
            bw = "1px"

        self.setStyleSheet(
            f"QFrame#VisualPreviewCard {{ "
            f"background-color: {bg}; border: {bw} solid {brd}; border-radius: 8px; "
            f"}} "
            f"QFrame#VisualPreviewCard:focus {{ "
            f"border: 2px solid {ACCENT_CYAN}; background-color: {BG_ELEVATED if not self._selected else ACCENT_CYAN_SOFT}; "
            f"}}"
        )

    def enterEvent(self, event: QEvent) -> None:
        self._is_hovered = True
        self._apply_card_style()
        self.hovered.emit(self._item_id)
        super().enterEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if (
            getattr(self, "_drag_start_pos", None) is not None
            and (event.buttons() & Qt.MouseButton.LeftButton)
            and (event.position() - self._drag_start_pos).manhattanLength() >= 12.0
        ):
            from PySide6.QtCore import QMimeData
            from PySide6.QtGui import QDrag
            import json
            meta = dict(self._item.get("meta") or {})
            payload = {
                "drop_kind": str(meta.get("drop_kind") or "gallery_item"),
                "id": self._item_id,
                "label": str(self._item.get("label") or self._item_id),
                "meta": meta,
            }
            drag = QDrag(self)
            mime = QMimeData()
            mime.setData("application/x-coffee-item", json.dumps(payload).encode("utf-8"))
            drag.setMimeData(mime)
            self._drag_start_pos = None
            drag.exec(Qt.DropAction.CopyAction)
            return
        # Hover scrub across card thumbnail frames (#78)
        if self._is_hovered and len(self._frames) > 1 and self.width() > 8:
            frac = max(0.0, min(0.999, float(event.position().x()) / float(self.width())))
            self.set_frame_index(int(frac * len(self._frames)))
        super().mouseMoveEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        self._is_hovered = False
        self._apply_card_style()
        self.unhovered.emit(self._item_id)
        super().leaveEvent(event)

    def focusInEvent(self, event: Any) -> None:
        self._apply_card_style()
        self.focused.emit(self._item_id)
        super().focusInEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start_pos = event.position()
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            self.clicked.emit(self._item_id)
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.doubleClicked.emit(self._item_id)
        super().mouseDoubleClickEvent(event)


class VisualEffectGalleryWidget(QWidget):
    """Searchable, pinnable, keyboard-navigable visual sprite gallery with zero-wait playback."""

    itemHovered = Signal(str, dict)
    itemSelected = Signal(str, dict)
    itemActivated = Signal(str, dict)
    bookmarkToggled = Signal(str, bool)

    def __init__(
        self,
        *,
        show_bookmark: bool = True,
        show_pinned_filter: bool = True,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("VisualGalleryRoot")
        self.setStyleSheet(_GALLERY_STYLESHEET)

        self._show_bookmark = bool(show_bookmark)
        self._show_pinned_filter = bool(show_pinned_filter)
        self._items: list[dict[str, Any]] = []
        self._items_by_id: dict[str, dict[str, Any]] = {}
        self._cards_by_id: dict[str, VisualPreviewCard] = {}
        self._visible_ids: list[str] = []
        self._bookmarked_ids: set[str] = set()
        self._selected_id: str | None = None
        self._hovered_id: str | None = None
        self._focused_id: str | None = None
        self._active_anim_id: str | None = None
        self._requested_columns: int = 3
        self._effective_columns: int = 3

        self._anim_timer = QTimer(self)
        self._anim_timer.setInterval(85)
        self._anim_timer.timeout.connect(self._on_anim_tick)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)

        # Toolbar: Search + optional Pinned filter
        bar = QHBoxLayout()
        bar.setContentsMargins(0, 0, 0, 0)
        bar.setSpacing(8)

        self.search_edit = QLineEdit(self)
        self.search_edit.setObjectName("GallerySearch")
        self.search_edit.setPlaceholderText("Search effects, filters, presets...")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self._refilter)
        bar.addWidget(self.search_edit, 1)

        self.pinned_btn = QPushButton("★ Pinned", self)
        self.pinned_btn.setObjectName("GalleryPinFilter")
        self.pinned_btn.setCheckable(True)
        self.pinned_btn.setVisible(self._show_pinned_filter)
        self.pinned_btn.toggled.connect(self._refilter)
        bar.addWidget(self.pinned_btn)
        root.addLayout(bar)

        # Scrollable grid
        self._scroll = QScrollArea(self)
        self._scroll.setObjectName("GalleryScroll")
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        self._grid_host = QWidget(self._scroll)
        self._grid_host.setObjectName("GalleryGridContainer")
        self._grid = QGridLayout(self._grid_host)
        self._grid.setContentsMargins(8, 8, 8, 8)
        self._grid.setSpacing(8)
        self._grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self._scroll.setWidget(self._grid_host)

        self._empty_lbl = QLabel("No matching visual presets.", self._grid_host)
        self._empty_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_lbl.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px; padding: 16px;")
        self._empty_lbl.hide()

        root.addWidget(self._scroll, 1)

    # -- Public API --

    def set_show_bookmark(self, show: bool) -> None:
        self._show_bookmark = bool(show)
        for card in self._cards_by_id.values():
            card.set_show_bookmark(self._show_bookmark)

    def set_show_pinned_filter(self, show: bool) -> None:
        self._show_pinned_filter = bool(show)
        self.pinned_btn.setVisible(self._show_pinned_filter)
        if not self._show_pinned_filter and self.pinned_btn.isChecked():
            self.pinned_btn.setChecked(False)

    def bookmarked_ids(self) -> set[str]:
        return set(self._bookmarked_ids)

    def set_items(
        self,
        items: list[dict[str, Any]],
        *,
        bookmarked_ids: set[str] | None = None,
        columns: int = 3,
    ) -> None:
        self._stop_animation()
        self._clear_cards()

        self._requested_columns = max(1, int(columns))
        self._effective_columns = self._compute_columns()
        if bookmarked_ids is not None:
            self._bookmarked_ids = {str(x) for x in bookmarked_ids}

        self._items = []
        self._items_by_id.clear()
        for raw in items:
            iid = str(raw.get("id", "")).strip()
            if not iid:
                continue
            item = {
                "id": iid,
                "label": str(raw.get("label") or iid),
                "badge": str(raw.get("badge") or ""),
                "strip_path": raw.get("strip_path"),
                "meta": dict(raw.get("meta") or {}),
            }
            self._items.append(item)
            self._items_by_id[iid] = item

            card = VisualPreviewCard(
                item,
                bookmarked=(iid in self._bookmarked_ids),
                show_bookmark=self._show_bookmark,
                parent=self._grid_host,
            )
            card.installEventFilter(self)
            card.hovered.connect(self._on_card_hovered)
            card.unhovered.connect(self._on_card_unhovered)
            card.focused.connect(self._on_card_focused)
            card.clicked.connect(self._on_card_clicked)
            card.doubleClicked.connect(self._on_card_double_clicked)
            card.bookmarkToggled.connect(self._on_card_bookmark_toggled)
            self._cards_by_id[iid] = card

        if self._selected_id not in self._items_by_id:
            self._selected_id = None

        self._refilter()

    def update_item_strip(self, item_id: str, strip_path: Path | str) -> bool:
        """Hot-swap a card's thumbnail strip live without rebuilding the grid."""
        iid = str(item_id)
        item = self._items_by_id.get(iid)
        card = self._cards_by_id.get(iid)
        if item is None or card is None:
            return False
        item["strip_path"] = str(strip_path)
        card.set_strip_path(strip_path)
        return True

    def current_item(self) -> dict[str, Any] | None:
        if not self._selected_id:
            return None
        item = self._items_by_id.get(self._selected_id)
        return dict(item) if item is not None else None

    def select_item(self, item_id: str) -> bool:
        iid = str(item_id)
        if iid not in self._cards_by_id:
            return False
        prev_id = self._selected_id
        self._selected_id = iid
        if prev_id and prev_id in self._cards_by_id:
            self._cards_by_id[prev_id].set_selected(False)
        card = self._cards_by_id[iid]
        card.set_selected(True)
        if card.isVisible():
            self._scroll.ensureWidgetVisible(card, 12, 12)
        return True

    # -- Grid Layout & Filtering --

    def _compute_columns(self) -> int:
        vp_w = self._scroll.viewport().width()
        if vp_w >= CARD_W * 2:
            fit = max(1, (vp_w - 16 + 8) // (CARD_W + 8))
            return fit
        return self._requested_columns

    def resizeEvent(self, event: Any) -> None:
        super().resizeEvent(event)
        new_cols = self._compute_columns()
        if new_cols != self._effective_columns and self._cards_by_id:
            self._effective_columns = new_cols
            self._relayout_visible_cards()

    def _clear_cards(self) -> None:
        while self._grid.count():
            li = self._grid.takeAt(0)
            w = li.widget()
            if w is not None and w is not self._empty_lbl:
                w.setParent(None)
                w.deleteLater()
        self._cards_by_id.clear()
        self._visible_ids.clear()

    def _refilter(self) -> None:
        query = self.search_edit.text().strip().lower()
        only_pinned = self._show_pinned_filter and self.pinned_btn.isChecked()

        visible: list[str] = []
        for item in self._items:
            iid = item["id"]
            if only_pinned and iid not in self._bookmarked_ids:
                continue
            if query:
                hay = f"{item['label']} {item['badge']} {iid}".lower()
                if query not in hay:
                    continue
            visible.append(iid)

        self._visible_ids = visible
        self._relayout_visible_cards()

    def _relayout_visible_cards(self) -> None:
        while self._grid.count():
            self._grid.takeAt(0)

        vis_set = set(self._visible_ids)
        for iid, card in self._cards_by_id.items():
            if iid not in vis_set:
                card.hide()

        if not self._visible_ids:
            self._empty_lbl.show()
            self._grid.addWidget(self._empty_lbl, 0, 0, 1, max(1, self._effective_columns))
            return

        self._empty_lbl.hide()
        cols = max(1, self._effective_columns)
        for idx, iid in enumerate(self._visible_ids):
            card = self._cards_by_id[iid]
            card.set_selected(iid == self._selected_id)
            card.show()
            self._grid.addWidget(card, idx // cols, idx % cols)

    # -- Playback & Interaction --

    def _start_animation(self, item_id: str) -> None:
        if item_id not in self._cards_by_id:
            return
        if self._active_anim_id and self._active_anim_id != item_id:
            prev = self._cards_by_id.get(self._active_anim_id)
            if prev is not None:
                prev.reset_frame()
        self._active_anim_id = item_id
        card = self._cards_by_id[item_id]
        # Zero-wait: advance immediately if multi-frame, then keep ticking at 85ms
        if card.frame_count() > 1:
            card.advance_frame()
            if not self._anim_timer.isActive():
                self._anim_timer.start()
        else:
            self._anim_timer.stop()

    def _stop_animation(self) -> None:
        self._anim_timer.stop()
        if self._active_anim_id and self._active_anim_id in self._cards_by_id:
            self._cards_by_id[self._active_anim_id].reset_frame()
        self._active_anim_id = None

    def _on_anim_tick(self) -> None:
        if not self._active_anim_id:
            self._anim_timer.stop()
            return
        card = self._cards_by_id.get(self._active_anim_id)
        if card is None or not card.isVisible():
            self._stop_animation()
            return
        card.advance_frame()

    def _on_card_hovered(self, item_id: str) -> None:
        self._hovered_id = item_id
        self._start_animation(item_id)
        item = self._items_by_id.get(item_id)
        if item is not None:
            self.itemHovered.emit(item_id, dict(item.get("meta") or {}))

    def _on_card_unhovered(self, item_id: str) -> None:
        if self._hovered_id == item_id:
            self._hovered_id = None
        if self._focused_id and self._focused_id in self._cards_by_id and self._cards_by_id[self._focused_id].hasFocus():
            self._start_animation(self._focused_id)
        elif self._hovered_id is None:
            self._stop_animation()

    def _on_card_focused(self, item_id: str) -> None:
        self._focused_id = item_id
        self._start_animation(item_id)
        item = self._items_by_id.get(item_id)
        if item is not None:
            self.itemHovered.emit(item_id, dict(item.get("meta") or {}))

    def _on_card_clicked(self, item_id: str) -> None:
        self.select_item(item_id)
        item = self._items_by_id.get(item_id)
        if item is not None:
            self.itemSelected.emit(item_id, dict(item.get("meta") or {}))

    def _on_card_double_clicked(self, item_id: str) -> None:
        self.select_item(item_id)
        item = self._items_by_id.get(item_id)
        if item is not None:
            self.itemActivated.emit(item_id, dict(item.get("meta") or {}))

    def _on_card_bookmark_toggled(self, item_id: str, bookmarked: bool) -> None:
        if bookmarked:
            self._bookmarked_ids.add(item_id)
        else:
            self._bookmarked_ids.discard(item_id)
        self.bookmarkToggled.emit(item_id, bookmarked)
        if self._show_pinned_filter and self.pinned_btn.isChecked():
            self._refilter()

    def eventFilter(self, watched: Any, event: QEvent) -> bool:
        if isinstance(watched, VisualPreviewCard):
            if event.type() == QEvent.Type.KeyPress:
                return self._handle_card_keypress(watched, event)  # type: ignore[arg-type]
            if event.type() == QEvent.Type.FocusOut:
                if self._focused_id == watched.item_id():
                    self._focused_id = None
                if self._hovered_id is None:
                    self._stop_animation()
        return super().eventFilter(watched, event)

    def _handle_card_keypress(self, card: VisualPreviewCard, event: QKeyEvent) -> bool:
        key = event.key()
        iid = card.item_id()
        if iid not in self._visible_ids:
            return False
        idx = self._visible_ids.index(iid)
        cols = max(1, self._effective_columns)
        n = len(self._visible_ids)

        target_idx: int | None = None
        if key == Qt.Key.Key_Right:
            target_idx = min(n - 1, idx + 1)
        elif key == Qt.Key.Key_Left:
            target_idx = max(0, idx - 1)
        elif key == Qt.Key.Key_Down:
            target_idx = min(n - 1, idx + cols) if (idx + cols) < n else idx
        elif key == Qt.Key.Key_Up:
            target_idx = max(0, idx - cols) if (idx - cols) >= 0 else idx
        elif key == Qt.Key.Key_Home:
            target_idx = 0
        elif key == Qt.Key.Key_End:
            target_idx = n - 1
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self._on_card_clicked(iid)
            return True

        if target_idx is not None:
            target_id = self._visible_ids[target_idx]
            target_card = self._cards_by_id[target_id]
            target_card.setFocus(Qt.FocusReason.TabFocusReason)
            self._scroll.ensureWidgetVisible(target_card, 12, 12)
            self._on_card_focused(target_id)
            return True
        return False


# ---------------------------------------------------------------------------
# 2) InteractiveFrameCanvas
# ---------------------------------------------------------------------------


class SpatialCanvasMixin:
    """Shared interactive spatial HUD (Pick Point, Drag Zoom, Split B/A, Safe Zones, Transform Layer)."""

    VALID_MODES = ("view", "pick_point", "drag_zoom_box", "transform_layer", "target_circle")

    def _init_spatial_hud(self) -> None:
        self._mode: str = "view"
        self._safe_zones: bool = False
        self._split_enabled: bool = False
        self._compare_pixmap: QPixmap | None = None
        self._split_ratio: float = 0.5
        self._dragging_split: bool = False

        self._picked_point_norm: tuple[float, float] | None = None
        self._target_circle_norm: tuple[float, float] = (0.0, 0.2)
        self._dragging_target_circle: bool = False
        self._target_confirm_rect: QRectF = QRectF()
        self._dragging_box: bool = False
        self._drag_start: QPointF = QPointF()
        self._drag_current: QPointF = QPointF()
        self._last_zoom_box: tuple[float, float, float, float] | None = None
        self._last_zoom_pct: float | None = None
        self._transform_layer: dict[str, Any] | None = None
        self._dragging_transform = False
        self._transform_drag_kind = ""
        self._transform_drag_origin = QPointF()
        self._transform_start = (0.0, 0.35, 1.0, 0.0)
        self._transform_start_radius = 1.0
        self._transform_start_angle = 0.0
        # Direct NLE canvas selection/drag over TimelineScene layers
        self._state: Any | None = None
        self._selected_layer_id: str = ""
        self._selected_layer_kind: str = ""
        self._dragging_scene_layer: bool = False
        self._scene_drag_kind: str = ""
        self._scene_drag_origin: QPointF = QPointF()
        self._scene_drag_snapshot: dict[str, Any] = {}
        self._scene_drag_radius: float = 1.0
        self._scene_drag_angle: float = 0.0
        self._scene_last_patch: dict[str, Any] = {}
        self.setMouseTracking(True)  # type: ignore[attr-defined]

    def set_eval_state_only(self, state: Any | None) -> None:
        self._state = state
        self.update()  # type: ignore[attr-defined]

    def set_selected_layer(self, kind: str, segment_id: str) -> None:
        self._selected_layer_kind = str(kind or "")
        self._selected_layer_id = str(segment_id or "")
        self.update()  # type: ignore[attr-defined]

    def selected_layer(self) -> tuple[str, str]:
        return self._selected_layer_kind, self._selected_layer_id

    def _scene_layer_entries(self, rect: QRectF) -> list[dict[str, Any]]:
        """Build ordered list of interactive spatial boxes (captions -> overlays -> video) at current state."""
        st = getattr(self, "_state", None)
        if st is None or not rect.isValid() or rect.width() <= 2.0:
            return []
        entries: list[dict[str, Any]] = []
        # 1. Active captions (topmost visual hit priority)
        for cap in reversed(getattr(st, "active_captions", None) or []):
            sid = str(getattr(cap, "segment_id", "") or "")
            if not sid:
                continue
            cx = rect.left() + (float(cap.x_norm) + 1.0) * 0.5 * rect.width()
            cy = rect.top() + (1.0 - float(cap.y_norm)) * 0.5 * rect.height()
            px = max(11, int(round(rect.height() * 0.052 * max(0.35, float(cap.size) * float(getattr(cap, "scale", 1.0)) / 8.5))))
            fnt = QFont("Anton" if not cap.font_path else Path(cap.font_path).stem, px)
            fnt.setPixelSize(px)
            fm = QFontMetrics(fnt)
            tw = max(44.0, float(fm.horizontalAdvance(cap.text)) + 20.0)
            th = max(24.0, float(fm.height()) + 10.0)
            entries.append({
                "kind": "caption",
                "segment_id": sid,
                "label": cap.text[:22],
                "cx": cx,
                "cy": cy,
                "w": tw,
                "h": th,
                "x_norm": float(cap.x_norm),
                "y_norm": float(cap.y_norm),
                "scale": float(getattr(cap, "scale", 1.0)),
                "font_size": float(cap.size),
                "rotation": float(getattr(cap, "rotation_deg", 0.0)),
                "ref": cap,
            })
        # 2. Active overlays
        for ov in reversed(getattr(st, "active_overlays", None) or []):
            sid = str(ov.get("segment_id") or "")
            if not sid:
                continue
            cx = rect.left() + (float(ov.get("x_norm", 0.0)) + 1.0) * 0.5 * rect.width()
            cy = rect.top() + (1.0 - float(ov.get("y_norm", 0.0))) * 0.5 * rect.height()
            sx = max(0.05, float(ov.get("scale_x", 1.0)))
            sy = max(0.05, float(ov.get("scale_y", 1.0)))
            mot = ov.get("dynamic_motion") if isinstance(ov.get("fx_card_spec"), dict) else None
            if isinstance(mot, dict):
                cw = float(getattr(st, "canvas_width", 1080) or 1080)
                tw = max(36.0, rect.width() * (float(mot.get("w_px", 560)) / cw))
                th = max(28.0, tw * (float(mot.get("h_px", 340)) / max(1.0, float(mot.get("w_px", 560)))))
            else:
                tw = max(28.0, rect.width() * 0.34 * sx)
                th = max(28.0, tw * (sy / sx))
            entries.append({
                "kind": "overlay",
                "segment_id": sid,
                "label": str(ov.get("track_name") or Path(str(ov.get("path") or "Overlay")).stem)[:22],
                "cx": cx,
                "cy": cy,
                "w": tw,
                "h": th,
                "x_norm": float(ov.get("x_norm", 0.0)),
                "y_norm": float(ov.get("y_norm", 0.0)),
                "scale_x": sx,
                "scale_y": sy,
                "rotation": float(ov.get("rotation_deg", 0.0)),
                "ref": ov,
            })
        # 3. Primary video fallback
        psid = str(getattr(st, "primary_segment_id", "") or "")
        if psid:
            tf = st.transform
            sx = max(0.1, float(tf.scale_x))
            sy = max(0.1, float(tf.scale_y))
            cx = rect.left() + (float(tf.pos_x) + 1.0) * 0.5 * rect.width()
            cy = rect.top() + (1.0 - float(tf.pos_y)) * 0.5 * rect.height()
            entries.append({
                "kind": "video",
                "segment_id": psid,
                "label": f"Video Clip #{getattr(st, 'clip_index', 0) + 1}",
                "cx": cx,
                "cy": cy,
                "w": max(40.0, rect.width() * sx),
                "h": max(40.0, rect.height() * sy),
                "x_norm": float(tf.pos_x),
                "y_norm": float(tf.pos_y),
                "scale_x": sx,
                "scale_y": sy,
                "rotation": float(tf.rotation_deg),
                "ref": tf,
            })
        return entries

    def _entry_hit_kind(self, pos: QPointF, entry: dict[str, Any]) -> str:
        cx, cy = float(entry["cx"]), float(entry["cy"])
        w, h = float(entry["w"]), float(entry["h"])
        rot = float(entry.get("rotation", 0.0))
        dx, dy = pos.x() - cx, pos.y() - cy
        ang = math.radians(rot)
        lx = math.cos(ang) * dx + math.sin(ang) * dy
        ly = -math.sin(ang) * dx + math.cos(ang) * dy
        if entry["kind"] != "video" and math.hypot(lx, ly + h * 0.5 + 18.0) <= 12.0:
            return "rotate"
        # Four corners resize handle check (returns specific corner tag so opposite corner stays anchored)
        for tag, hx, hy in (
            ("scale:tl", -w * 0.5, -h * 0.5),
            ("scale:tr", w * 0.5, -h * 0.5),
            ("scale:bl", -w * 0.5, h * 0.5),
            ("scale:br", w * 0.5, h * 0.5),
        ):
            if math.hypot(lx - hx, ly - hy) <= 15.0:
                return tag
        if abs(lx) <= w * 0.5 + 4.0 and abs(ly) <= h * 0.5 + 4.0:
            return "move"
        return ""

    def interaction_mode(self) -> str:
        return self._mode

    def set_interaction_mode(self, mode: str) -> None:
        m = str(mode or "view").strip().lower()
        if m not in self.VALID_MODES:
            raise ValueError(f"Unsupported interaction mode {mode!r}; expected one of {self.VALID_MODES}.")
        self._mode = m
        self._dragging_box = False
        self._dragging_transform = False
        if m in ("pick_point", "drag_zoom_box"):
            self.setCursor(Qt.CursorShape.CrossCursor)  # type: ignore[attr-defined]
        elif m == "transform_layer":
            self.setCursor(Qt.CursorShape.SizeAllCursor)  # type: ignore[attr-defined]
            self.setToolTip("Drag the headline to move it · drag the lower-right handle to resize · drag the top handle to rotate")  # type: ignore[attr-defined]
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)  # type: ignore[attr-defined]
            self.setToolTip("")  # type: ignore[attr-defined]
        self.update()  # type: ignore[attr-defined]

    def set_safe_zones(self, enabled: bool) -> None:
        self._safe_zones = bool(enabled)
        self.update()  # type: ignore[attr-defined]

    def set_split_compare(self, enabled: bool, compare_pixmap: QPixmap | None = None) -> None:
        self._split_enabled = bool(enabled)
        self._compare_pixmap = compare_pixmap
        self.update()  # type: ignore[attr-defined]

    def clear_overlays(self) -> None:
        self._picked_point_norm = None
        self._last_zoom_box = None
        self._last_zoom_pct = None
        self._dragging_box = False
        self.update()  # type: ignore[attr-defined]

    def set_transform_layer(
        self,
        text: str,
        *,
        x: float = 0.0,
        y: float = 0.35,
        scale: float = 1.0,
        rotation: float = 0.0,
        color: str = "#FFD60A",
    ) -> None:
        value = str(text or "").strip()
        if not value:
            self._transform_layer = None
        else:
            self._transform_layer = {
                "text": value,
                "x": _clamp(float(x), -1.0, 1.0),
                "y": _clamp(float(y), -1.0, 1.0),
                "scale": _clamp(float(scale), 0.25, 3.0),
                "rotation": _clamp(float(rotation), -180.0, 180.0),
                "color": str(color or "#FFD60A"),
            }
        self.update()  # type: ignore[attr-defined]

    def set_transform_image_layer(
        self,
        pixmap: QPixmap | None,
        *,
        x: float = 0.0,
        y: float = 0.0,
        scale: float = 1.0,
        rotation: float = 0.0,
        base_scale_x: float = 1.0,
        base_scale_y: float = 1.0,
        base_rotation: float = 0.0,
        alpha: float = 1.0,
    ) -> None:
        """Show an image as a separate, directly manipulable preview layer."""
        if pixmap is None or pixmap.isNull():
            self.clear_transform_layer()
            return
        self._transform_layer = {
            "pixmap": QPixmap(pixmap),
            "x": _clamp(float(x), -1.0, 1.0),
            "y": _clamp(float(y), -1.0, 1.0),
            "scale": _clamp(float(scale), 0.25, 3.0),
            "rotation": _clamp(float(rotation), -180.0, 180.0),
            "base_scale_x": max(0.05, min(3.0, float(base_scale_x))),
            "base_scale_y": max(0.05, min(3.0, float(base_scale_y))),
            "base_rotation": float(base_rotation),
            "alpha": _clamp(float(alpha), 0.0, 1.0),
            "color": "#d4d4d8",
        }
        self.update()  # type: ignore[attr-defined]

    def clear_transform_layer(self) -> None:
        self._transform_layer = None
        self._dragging_transform = False
        self.update()  # type: ignore[attr-defined]

    def transform_layer_values(self) -> tuple[float, float, float, float] | None:
        layer = self._transform_layer
        if not layer:
            return None
        return float(layer["x"]), float(layer["y"]), float(layer["scale"]), float(layer["rotation"])

    def _transform_geometry(self, rect: QRectF) -> tuple[QPointF, float, float, float, float] | None:
        layer = self._transform_layer
        if not layer:
            return None
        center = self.capcut_norm_to_widget(float(layer["x"]), float(layer["y"]))
        scale = float(layer["scale"])
        pixmap = layer.get("pixmap")
        if isinstance(pixmap, QPixmap) and not pixmap.isNull():
            sx = float(layer.get("base_scale_x", 1.0))
            sy = float(layer.get("base_scale_y", 1.0))
            width = max(24.0, rect.width() * 0.28 * scale * sx)
            height = width * pixmap.height() / max(1.0, pixmap.width()) * (sy / max(0.05, sx))
            if height > rect.height() * 0.82:
                factor = rect.height() * 0.82 / height
                width *= factor
                height *= factor
            return center, width, height, float(layer.get("base_rotation", 0.0)) + float(layer["rotation"]), 0.0
        font = QFont("Anton")
        font_px = max(13, int(rect.height() * 0.105 * scale))
        font.setPixelSize(font_px)
        metrics = QFontMetrics(font)
        text_w = float(metrics.horizontalAdvance(str(layer["text"])))
        max_w = max(36.0, rect.width() * 0.88)
        if text_w > max_w:
            font_px = max(10, int(font_px * max_w / max(1.0, text_w)))
            font.setPixelSize(font_px)
            metrics = QFontMetrics(font)
            text_w = float(metrics.horizontalAdvance(str(layer["text"])))
        width = min(max_w, text_w + max(18.0, font_px * 0.56))
        height = float(metrics.height()) + max(10.0, font_px * 0.5)
        return center, width, height, float(layer["rotation"]), float(font_px)

    def _transform_local_point(self, pos: QPointF, geometry: tuple[QPointF, float, float, float, float]) -> QPointF:
        center, _w, _h, rotation, _font = geometry
        dx, dy = pos.x() - center.x(), pos.y() - center.y()
        angle = math.radians(rotation)
        return QPointF(math.cos(angle) * dx + math.sin(angle) * dy, -math.sin(angle) * dx + math.cos(angle) * dy)

    def _transform_hit_kind(self, pos: QPointF, rect: QRectF) -> str:
        geometry = self._transform_geometry(rect)
        if geometry is None:
            return ""
        _center, width, height, _rotation, _font_px = geometry
        local = self._transform_local_point(pos, geometry)
        if math.hypot(local.x(), local.y() + height * 0.5 + 20.0) <= 12.0:
            return "rotate"
        if math.hypot(local.x() - width * 0.5, local.y() - height * 0.5) <= 13.0:
            return "scale"
        if abs(local.x()) <= width * 0.5 and abs(local.y()) <= height * 0.5:
            return "move"
        return ""

    def displayed_pixmap_rect(self) -> QRectF:
        return QRectF(self.contentsRect())  # type: ignore[attr-defined]

    def widget_to_capcut_norm(self, pos: QPointF) -> tuple[float, float] | None:
        """Convert widget coordinates into CapCut bottom-up normalized coordinates [-1, 1]."""
        rect = self.displayed_pixmap_rect()
        if not rect.isValid() or rect.width() <= 1.0 or rect.height() <= 1.0:
            return None
        fx = (pos.x() - rect.left()) / rect.width()
        fy = (pos.y() - rect.top()) / rect.height()
        x_norm = round(_clamp(fx * 2.0 - 1.0, -1.0, 1.0), 4)
        y_norm = round(_clamp(1.0 - fy * 2.0, -1.0, 1.0), 4)
        return (x_norm, y_norm)

    def capcut_norm_to_widget(self, x_norm: float, y_norm: float) -> QPointF:
        rect = self.displayed_pixmap_rect()
        fx = (float(x_norm) + 1.0) * 0.5
        fy = (1.0 - float(y_norm)) * 0.5
        return QPointF(rect.left() + fx * rect.width(), rect.top() + fy * rect.height())

    def _clamp_to_rect(self, pos: QPointF, rect: QRectF) -> QPointF:
        return QPointF(
            _clamp(pos.x(), rect.left(), rect.right()),
            _clamp(pos.y(), rect.top(), rect.bottom()),
        )

    def _handle_hud_mouse_press(self, event: QMouseEvent) -> bool:
        rect = self.displayed_pixmap_rect()
        pos = event.position()
        if event.button() == Qt.MouseButton.RightButton and rect.isValid() and rect.contains(pos):
            entries = self._scene_layer_entries(rect)
            hit_entry = None
            for ent in entries:
                if ent["kind"] != "video" and self._entry_hit_kind(pos, ent):
                    hit_entry = ent
                    break
            if hit_entry is None and entries:
                hit_entry = entries[-1]
            if hit_entry is not None:
                self._selected_layer_kind = hit_entry["kind"]
                self._selected_layer_id = hit_entry["segment_id"]
                self.update()  # type: ignore[attr-defined]
                if hasattr(self, "layerSelected"):
                    self.layerSelected.emit(hit_entry["kind"], hit_entry["segment_id"])  # type: ignore[attr-defined]
                if hasattr(self, "layerContextRequested"):
                    self.layerContextRequested.emit(hit_entry["kind"], hit_entry["segment_id"], event.globalPosition().toPoint())  # type: ignore[attr-defined]
                return True
            return False
        if event.button() != Qt.MouseButton.LeftButton:
            return False
        if not (rect.isValid() and rect.width() > 2.0):
            return False
        if self._split_enabled:
            split_x = rect.left() + self._split_ratio * rect.width()
            if abs(pos.x() - split_x) <= 12.0 and rect.top() <= pos.y() <= rect.bottom():
                self._dragging_split = True
                return True
        if not rect.contains(pos):
            return False
        if self._mode == "transform_layer" and self._transform_layer:
            kind = self._transform_hit_kind(pos, rect)
            if kind:
                self._dragging_transform = True
                self._transform_drag_kind = kind
                self._transform_drag_origin = pos
                layer = self._transform_layer
                self._transform_start = (
                    float(layer["x"]), float(layer["y"]),
                    float(layer["scale"]), float(layer["rotation"]),
                )
                geometry = self._transform_geometry(rect)
                if geometry:
                    center = geometry[0]
                    dx, dy = pos.x() - center.x(), pos.y() - center.y()
                    self._transform_start_radius = max(1.0, math.hypot(dx, dy))
                    self._transform_start_angle = math.degrees(math.atan2(dy, dx))
                return True
        elif self._mode == "target_circle":
            if self._target_confirm_rect.isValid() and self._target_confirm_rect.contains(pos):
                cx, cy = self._target_circle_norm
                self._picked_point_norm = (cx, cy)
                self.update()  # type: ignore[attr-defined]
                if hasattr(self, "targetPointConfirmed"):
                    self.targetPointConfirmed.emit(cx, cy)  # type: ignore[attr-defined]
                self.pointPicked.emit(cx, cy)  # type: ignore[attr-defined]
                return True
            norm = self.widget_to_capcut_norm(pos)
            if norm is not None:
                self._target_circle_norm = norm
                self._dragging_target_circle = True
                self.update()  # type: ignore[attr-defined]
                self.pointPicked.emit(norm[0], norm[1])  # type: ignore[attr-defined]
                return True
        elif self._mode == "pick_point":
            norm = self.widget_to_capcut_norm(pos)
            if norm is not None:
                self._picked_point_norm = norm
                self.update()  # type: ignore[attr-defined]
                self.pointPicked.emit(norm[0], norm[1])  # type: ignore[attr-defined]
                return True
        elif self._mode == "drag_zoom_box":
            clamped = self._clamp_to_rect(pos, rect)
            self._dragging_box = True
            self._drag_start = clamped
            self._drag_current = clamped
            self.update()  # type: ignore[attr-defined]
            return True
        elif self._mode == "view":
            entries = self._scene_layer_entries(rect)
            if entries:
                chosen = None
                chosen_kind = ""
                # Check handles of already-selected layer first (even slightly outside box)
                if self._selected_layer_id:
                    for ent in entries:
                        if ent["segment_id"] == self._selected_layer_id:
                            hk = self._entry_hit_kind(pos, ent)
                            if hk.startswith("scale") or hk == "rotate" or (ent["kind"] != "video" and hk == "move"):
                                chosen = ent
                                chosen_kind = hk
                            break
                if chosen is None:
                    for ent in entries:
                        if ent["kind"] == "video":
                            continue
                        hk = self._entry_hit_kind(pos, ent)
                        if hk:
                            chosen = ent
                            chosen_kind = hk
                            break
                if chosen is None:
                    chosen = entries[-1]  # fallback primary video clip
                    chosen_kind = "move"

                self._selected_layer_kind = chosen["kind"]
                self._selected_layer_id = chosen["segment_id"]
                self._dragging_scene_layer = True
                self._scene_drag_kind = chosen_kind
                self._scene_drag_origin = pos
                self._scene_drag_snapshot = dict(chosen)
                self._scene_last_patch = {}
                dx, dy = pos.x() - chosen["cx"], pos.y() - chosen["cy"]
                self._scene_drag_radius = max(4.0, math.hypot(dx, dy))
                self._scene_drag_angle = math.degrees(math.atan2(dy, dx))
                self.update()  # type: ignore[attr-defined]
                if hasattr(self, "layerSelected"):
                    self.layerSelected.emit(chosen["kind"], chosen["segment_id"])  # type: ignore[attr-defined]
                return True
        return False

    def _handle_hud_mouse_move(self, event: QMouseEvent) -> bool:
        rect = self.displayed_pixmap_rect()
        pos = event.position()
        if self._dragging_scene_layer and rect.isValid():
            snap = self._scene_drag_snapshot
            kind = str(snap.get("kind") or "")
            sid = str(snap.get("segment_id") or "")
            patch: dict[str, Any] = {}
            if self._scene_drag_kind == "move":
                dx = (pos.x() - self._scene_drag_origin.x()) * 2.0 / max(1.0, rect.width())
                dy = -(pos.y() - self._scene_drag_origin.y()) * 2.0 / max(1.0, rect.height())
                nx = round(_clamp(float(snap.get("x_norm", 0.0)) + dx, -1.0, 1.0), 4)
                ny = round(_clamp(float(snap.get("y_norm", 0.0)) + dy, -1.0, 1.0), 4)
                patch = {"x": nx, "y": ny}
            elif self._scene_drag_kind.startswith("scale"):
                # Corner-anchored resize: keep the opposite corner fixed while dragging chosen corner!
                tag = self._scene_drag_kind.split(":", 1)[1] if ":" in self._scene_drag_kind else "br"
                w0 = max(16.0, float(snap.get("w", 100.0)))
                h0 = max(16.0, float(snap.get("h", 60.0)))
                cx0 = float(snap.get("cx", rect.center().x()))
                cy0 = float(snap.get("cy", rect.center().y()))
                ang = math.radians(float(snap.get("rotation", 0.0)))
                anchor_lx = w0 * 0.5 if "l" in tag else -w0 * 0.5
                anchor_ly = h0 * 0.5 if "t" in tag else -h0 * 0.5
                ax = cx0 + math.cos(ang) * anchor_lx - math.sin(ang) * anchor_ly
                ay = cy0 + math.sin(ang) * anchor_lx + math.cos(ang) * anchor_ly
                span_w = max(12.0, abs(pos.x() - ax))
                span_h = max(12.0, abs(pos.y() - ay))
                ratio = max(0.20, min(4.0, max(span_w / w0, span_h / h0)))
                new_cx = ax + (0.5 * (-w0 if "l" in tag else w0) * ratio) * math.cos(ang) - (0.5 * (-h0 if "t" in tag else h0) * ratio) * math.sin(ang)
                new_cy = ay + (0.5 * (-w0 if "l" in tag else w0) * ratio) * math.sin(ang) + (0.5 * (-h0 if "t" in tag else h0) * ratio) * math.cos(ang)
                nx = round(_clamp(((new_cx - rect.left()) / max(1.0, rect.width())) * 2.0 - 1.0, -1.0, 1.0), 4)
                ny = round(_clamp(1.0 - ((new_cy - rect.top()) / max(1.0, rect.height())) * 2.0, -1.0, 1.0), 4)
                if kind == "caption":
                    new_fs = round(_clamp(float(snap.get("font_size", 8.5)) * ratio, 3.0, 48.0), 2)
                    patch = {"font_size": new_fs, "x": nx, "y": ny}
                else:
                    nsx = round(_clamp(float(snap.get("scale_x", 1.0)) * ratio, 0.1, 4.0), 3)
                    nsy = round(_clamp(float(snap.get("scale_y", 1.0)) * ratio, 0.1, 4.0), 3)
                    patch = {"scale_x": nsx, "scale_y": nsy, "x": nx, "y": ny}
            elif self._scene_drag_kind == "rotate":
                cx, cy = float(snap.get("cx", rect.center().x())), float(snap.get("cy", rect.center().y()))
                ang = math.degrees(math.atan2(pos.y() - cy, pos.x() - cx))
                delta = ang - self._scene_drag_angle
                while delta > 180:
                    delta -= 360
                while delta < -180:
                    delta += 360
                patch = {"rotation": round(_clamp(float(snap.get("rotation", 0.0)) + delta, -180.0, 180.0), 1)}
            if patch and sid:
                self._scene_last_patch = patch
                if hasattr(self, "layerEdited"):
                    self.layerEdited.emit(kind, sid, patch, False)  # type: ignore[attr-defined]
                self.update()  # type: ignore[attr-defined]
                return True
        if self._dragging_transform and self._transform_layer and rect.isValid():
            layer = self._transform_layer
            sx, sy, ss, sr = self._transform_start
            if self._transform_drag_kind == "move":
                dx = (pos.x() - self._transform_drag_origin.x()) * 2.0 / max(1.0, rect.width())
                dy = -(pos.y() - self._transform_drag_origin.y()) * 2.0 / max(1.0, rect.height())
                layer["x"] = _clamp(sx + dx, -1.0, 1.0)
                layer["y"] = _clamp(sy + dy, -1.0, 1.0)
            elif self._transform_drag_kind == "scale":
                geometry = self._transform_geometry(rect)
                if geometry:
                    center = self.capcut_norm_to_widget(sx, sy)
                    radius = max(1.0, math.hypot(pos.x() - center.x(), pos.y() - center.y()))
                    layer["scale"] = _clamp(ss * radius / self._transform_start_radius, 0.25, 3.0)
            elif self._transform_drag_kind == "rotate":
                geometry = self._transform_geometry(rect)
                if geometry:
                    center = self.capcut_norm_to_widget(sx, sy)
                    angle = math.degrees(math.atan2(pos.y() - center.y(), pos.x() - center.x()))
                    delta = angle - self._transform_start_angle
                    while delta > 180:
                        delta -= 360
                    while delta < -180:
                        delta += 360
                    layer["rotation"] = _clamp(sr + delta, -180.0, 180.0)
            self.layerTransformChanged.emit(  # type: ignore[attr-defined]
                float(layer["x"]), float(layer["y"]), float(layer["scale"]), float(layer["rotation"])
            )
            self.update()  # type: ignore[attr-defined]
            return True
        if self._dragging_target_circle and self._mode == "target_circle" and rect.isValid():
            norm = self.widget_to_capcut_norm(self._clamp_to_rect(pos, rect))
            if norm is not None:
                self._target_circle_norm = norm
                self.update()  # type: ignore[attr-defined]
            return True
        if self._dragging_split and rect.isValid() and rect.width() > 2.0:
            self._split_ratio = _clamp((pos.x() - rect.left()) / rect.width(), 0.02, 0.98)
            self.update()  # type: ignore[attr-defined]
            self.splitRatioChanged.emit(self._split_ratio)  # type: ignore[attr-defined]
            return True
        if self._dragging_box and self._mode == "drag_zoom_box" and rect.isValid():
            self._drag_current = self._clamp_to_rect(pos, rect)
            self.update()  # type: ignore[attr-defined]
            return True
        if self._split_enabled and rect.isValid() and rect.width() > 2.0:
            split_x = rect.left() + self._split_ratio * rect.width()
            if abs(pos.x() - split_x) <= 12.0 and rect.top() <= pos.y() <= rect.bottom():
                self.setCursor(Qt.CursorShape.SplitHCursor)  # type: ignore[attr-defined]
            elif self._mode == "transform_layer":
                kind = self._transform_hit_kind(pos, rect)
                self.setCursor({"move": Qt.CursorShape.SizeAllCursor, "scale": Qt.CursorShape.SizeFDiagCursor, "rotate": Qt.CursorShape.CrossCursor}.get(kind, Qt.CursorShape.ArrowCursor))  # type: ignore[attr-defined]
            elif self._mode in ("pick_point", "drag_zoom_box"):
                self.setCursor(Qt.CursorShape.CrossCursor)  # type: ignore[attr-defined]
            else:
                self.setCursor(Qt.CursorShape.ArrowCursor)  # type: ignore[attr-defined]
        elif self._mode == "transform_layer":
            kind = self._transform_hit_kind(pos, rect) if rect.isValid() else ""
            self.setCursor({"move": Qt.CursorShape.SizeAllCursor, "scale": Qt.CursorShape.SizeFDiagCursor, "rotate": Qt.CursorShape.CrossCursor}.get(kind, Qt.CursorShape.ArrowCursor))  # type: ignore[attr-defined]
        elif self._mode == "view" and rect.isValid():
            cur = Qt.CursorShape.ArrowCursor
            for ent in self._scene_layer_entries(rect):
                if ent["segment_id"] == self._selected_layer_id or ent["kind"] != "video":
                    hk = self._entry_hit_kind(pos, ent)
                    if hk == "scale":
                        cur = Qt.CursorShape.SizeFDiagCursor
                        break
                    elif hk == "rotate":
                        cur = Qt.CursorShape.CrossCursor
                        break
                    elif hk == "move" and ent["kind"] != "video":
                        cur = Qt.CursorShape.SizeAllCursor
                        break
            self.setCursor(cur)  # type: ignore[attr-defined]
        return False

    def _handle_hud_mouse_release(self, event: QMouseEvent) -> bool:
        if event.button() != Qt.MouseButton.LeftButton:
            return False
        if self._dragging_scene_layer:
            self._dragging_scene_layer = False
            patch = dict(self._scene_last_patch)
            kind = str(self._scene_drag_snapshot.get("kind") or "")
            sid = str(self._scene_drag_snapshot.get("segment_id") or "")
            self._scene_drag_kind = ""
            if patch and sid and hasattr(self, "layerEdited"):
                self.layerEdited.emit(kind, sid, patch, True)  # type: ignore[attr-defined]
            return True
        if self._dragging_transform:
            self._dragging_transform = False
            self._transform_drag_kind = ""
            return True
        if self._dragging_target_circle:
            self._dragging_target_circle = False
            self.pointPicked.emit(self._target_circle_norm[0], self._target_circle_norm[1])  # type: ignore[attr-defined]
            return True
        if self._dragging_split:
            self._dragging_split = False
            return True
        if self._dragging_box and self._mode == "drag_zoom_box":
            self._dragging_box = False
            rect = self.displayed_pixmap_rect()
            if rect.isValid() and rect.width() > 2.0 and rect.height() > 2.0:
                box = QRectF(self._drag_start, self._clamp_to_rect(event.position(), rect)).normalized()
                if box.width() >= 4.0 and box.height() >= 4.0:
                    bw_frac = max(0.01, box.width() / rect.width())
                    bh_frac = max(0.01, box.height() / rect.height())
                    zoom_pct = round(_clamp(100.0 / max(bw_frac, bh_frac), 105.0, 240.0), 1)
                    center_norm = self.widget_to_capcut_norm(box.center())
                    if center_norm is not None:
                        cx, cy = center_norm
                        nx0 = (box.left() - rect.left()) / rect.width()
                        ny0 = (box.top() - rect.top()) / rect.height()
                        nx1 = (box.right() - rect.left()) / rect.width()
                        ny1 = (box.bottom() - rect.top()) / rect.height()
                        self._last_zoom_box = (nx0, ny0, nx1, ny1)
                        self._last_zoom_pct = zoom_pct
                        self.update()  # type: ignore[attr-defined]
                        self.zoomBoxPicked.emit(cx, cy, zoom_pct)  # type: ignore[attr-defined]
                        return True
            self.update()  # type: ignore[attr-defined]
        return False

    def _paint_hud_overlays(self, painter: QPainter, rect: QRectF, *, draw_split_pixmap: bool = True) -> None:
        if not rect.isValid() or rect.width() <= 2.0 or rect.height() <= 2.0:
            return
        needs = (
            self._split_enabled
            or self._safe_zones
            or (self._mode == "pick_point" and self._picked_point_norm is not None)
            or (self._mode == "target_circle")
            or (self._mode == "drag_zoom_box" and (self._dragging_box or self._last_zoom_box is not None))
            or self._transform_layer is not None
            or bool(self._selected_layer_id)
        )
        if not needs:
            return
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if self._split_enabled:
            self._paint_split_compare(painter, rect, draw_split_pixmap=draw_split_pixmap)
        if self._safe_zones:
            self._paint_safe_zones(painter, rect)
        if self._mode == "pick_point" and self._picked_point_norm is not None:
            self._paint_crosshair(painter, rect, self._picked_point_norm)
        if self._mode == "target_circle":
            pt_w = self.capcut_norm_to_widget(self._target_circle_norm[0], self._target_circle_norm[1])
            painter.save()
            painter.setPen(QPen(QColor("#22D3EE"), 2.2))
            painter.setBrush(QColor(34, 211, 238, 36))
            painter.drawEllipse(pt_w, 22.0, 22.0)
            painter.setBrush(QColor("#22D3EE"))
            painter.drawEllipse(pt_w, 4.0, 4.0)
            btn_x = min(rect.right() - 88.0, max(rect.left() + 6.0, pt_w.x() + 26.0))
            btn_y = max(rect.top() + 6.0, min(rect.bottom() - 28.0, pt_w.y() - 12.0))
            self._target_confirm_rect = QRectF(btn_x, btn_y, 80.0, 24.0)
            painter.setBrush(QColor(14, 165, 233, 235))
            painter.setPen(QPen(QColor("#E0F2FE"), 1.2))
            painter.drawRoundedRect(self._target_confirm_rect, 6.0, 6.0)
            painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            painter.setPen(QColor("#FFFFFF"))
            painter.drawText(self._target_confirm_rect, Qt.AlignmentFlag.AlignCenter, "✓ Track")
            painter.restore()
        if self._mode == "drag_zoom_box":
            self._paint_zoom_box(painter, rect)
        if self._transform_layer is not None:
            self._paint_transform_layer(painter, rect)
        if self._dragging_scene_layer:
            self._paint_magnetic_guides(painter, rect)
        if self._selected_layer_id and self._mode == "view":
            self._paint_selected_scene_box(painter, rect)

    def _paint_magnetic_guides(self, painter: QPainter, rect: QRectF) -> None:
        cx, cy = rect.center().x(), rect.center().y()
        snap_p = self._scene_last_patch
        sx = abs(float(snap_p.get("x", 1.0))) < 0.04
        sy = abs(float(snap_p.get("y", 1.0))) < 0.04
        painter.save()
        painter.setPen(QPen(QColor("#22D3EE"), 1.0, Qt.PenStyle.DashLine))
        if sx:
            painter.drawLine(QPointF(cx, rect.top()), QPointF(cx, rect.bottom()))
        if sy:
            painter.drawLine(QPointF(rect.left(), cy), QPointF(rect.right(), cy))
        painter.restore()

    def _paint_selected_scene_box(self, painter: QPainter, rect: QRectF) -> None:
        for ent in self._scene_layer_entries(rect):
            if ent["segment_id"] != self._selected_layer_id:
                continue
            cx, cy = float(ent["cx"]), float(ent["cy"])
            w, h = float(ent["w"]), float(ent["h"])
            rot = float(ent.get("rotation", 0.0))
            box = QRectF(-w * 0.5, -h * 0.5, w, h)
            painter.save()
            painter.translate(QPointF(cx, cy))
            painter.rotate(rot)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor("#38BDF8"), 1.6, Qt.PenStyle.DashLine))
            painter.drawRect(box)
            # Corner scale handles
            painter.setPen(QPen(QColor("#0F1117"), 1.0))
            painter.setBrush(QColor("#38BDF8"))
            for hx, hy in ((-w * 0.5, -h * 0.5), (w * 0.5, -h * 0.5), (-w * 0.5, h * 0.5), (w * 0.5, h * 0.5)):
                painter.drawRect(QRectF(hx - 5.0, hy - 5.0, 10.0, 10.0))
            if ent["kind"] != "video":
                painter.setPen(QPen(QColor("#38BDF8"), 1.3))
                painter.drawLine(QPointF(0, -h * 0.5), QPointF(0, -h * 0.5 - 18.0))
                painter.setBrush(QColor("#F8FAFC"))
                painter.drawEllipse(QPointF(0, -h * 0.5 - 18.0), 5.0, 5.0)
            painter.restore()
            self._draw_pill(painter, QPointF(max(rect.left() + 4.0, cx - w * 0.5), max(rect.top() + 4.0, cy - h * 0.5 - 22.0)), f"{ent['kind'].upper()}: {ent['label']}")
            break

    def _paint_transform_layer(self, painter: QPainter, rect: QRectF) -> None:
        geometry = self._transform_geometry(rect)
        if geometry is None or self._transform_layer is None:
            return
        center, width, height, rotation, font_px = geometry
        local_rect = QRectF(-width * 0.5, -height * 0.5, width, height)
        painter.save()
        painter.translate(center)
        painter.rotate(rotation)
        pixmap = self._transform_layer.get("pixmap")
        if isinstance(pixmap, QPixmap) and not pixmap.isNull():
            target = local_rect.adjusted(0, 0, 0, 0)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            painter.setOpacity(float(self._transform_layer.get("alpha", 1.0)))
            painter.drawPixmap(target, pixmap, QRectF(pixmap.rect()))
            painter.setOpacity(1.0)
            if self._mode == "transform_layer":
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(QColor("#d4d4d8"), 1.4, Qt.PenStyle.DashLine))
                painter.drawRect(local_rect)
                painter.setPen(QPen(QColor("#d4d4d8"), 1.2))
                painter.drawLine(QPointF(0, -height * 0.5), QPointF(0, -height * 0.5 - 20))
                for point in (QPointF(-width * .5, -height * .5), QPointF(width * .5, -height * .5), QPointF(-width * .5, height * .5)):
                    painter.setBrush(QColor("#f4f4f5")); painter.drawEllipse(point, 4.0, 4.0)
                painter.setBrush(QColor("#b8c8cb")); painter.drawEllipse(QPointF(width * .5, height * .5), 7.0, 7.0)
            painter.restore()
            return
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(20, 22, 26, 218))
        painter.drawRoundedRect(local_rect, max(5.0, height * 0.18), max(5.0, height * 0.18))
        painter.setPen(QColor(str(self._transform_layer.get("color") or "#FFD60A")))
        font = QFont("Anton")
        font.setPixelSize(int(font_px))
        painter.setFont(font)
        painter.drawText(local_rect.adjusted(8, 2, -8, -2), Qt.AlignmentFlag.AlignCenter, str(self._transform_layer.get("text") or ""))
        if self._mode == "transform_layer":
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor("#d4d4d8"), 1.4, Qt.PenStyle.DashLine))
            painter.drawRoundedRect(local_rect.adjusted(-2, -2, 2, 2), 3, 3)
            painter.setPen(QPen(QColor("#d4d4d8"), 1.2))
            painter.drawLine(QPointF(0, -height * 0.5), QPointF(0, -height * 0.5 - 20))
            for point in (
                QPointF(-width * 0.5, -height * 0.5),
                QPointF(width * 0.5, -height * 0.5),
                QPointF(-width * 0.5, height * 0.5),
            ):
                painter.setBrush(QColor("#f4f4f5"))
                painter.drawEllipse(point, 4.0, 4.0)
            painter.setBrush(QColor("#b8c8cb"))
            painter.drawEllipse(QPointF(width * 0.5, height * 0.5), 7.0, 7.0)
        painter.restore()

    def _paint_split_compare(self, painter: QPainter, rect: QRectF, *, draw_split_pixmap: bool = True) -> None:
        split_x = rect.left() + self._split_ratio * rect.width()
        if draw_split_pixmap and self._compare_pixmap is not None and not self._compare_pixmap.isNull():
            painter.save()
            painter.setClipRect(QRectF(rect.left(), rect.top(), max(0.0, split_x - rect.left()), rect.height()))
            scaled = self._compare_pixmap.scaled(
                rect.size().toSize(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            painter.drawPixmap(rect.topLeft(), scaled)
            painter.restore()

        painter.setPen(QPen(QColor(ACCENT_CYAN), 2.0))
        painter.drawLine(QPointF(split_x, rect.top()), QPointF(split_x, rect.bottom()))
        cy = rect.center().y()
        painter.setBrush(QBrush(QColor(BG_BASE)))
        painter.setPen(QPen(QColor(ACCENT_CYAN), 1.8))
        painter.drawEllipse(QPointF(split_x, cy), 10.0, 10.0)
        painter.setPen(QPen(QColor(TEXT_PRIMARY), 1.4))
        painter.drawLine(QPointF(split_x - 4.0, cy), QPointF(split_x - 2.0, cy - 3.0))
        painter.drawLine(QPointF(split_x - 4.0, cy), QPointF(split_x - 2.0, cy + 3.0))
        painter.drawLine(QPointF(split_x + 4.0, cy), QPointF(split_x + 2.0, cy - 3.0))
        painter.drawLine(QPointF(split_x + 4.0, cy), QPointF(split_x + 2.0, cy + 3.0))
        self._draw_pill(painter, QPointF(rect.left() + 8.0, rect.top() + 8.0), "BEFORE")
        self._draw_pill(painter, QPointF(rect.right() - 56.0, rect.top() + 8.0), "AFTER")

    def _paint_safe_zones(self, painter: QPainter, rect: QRectF) -> None:
        safe = QRectF(
            rect.left() + rect.width() * 0.06,
            rect.top() + rect.height() * 0.14,
            rect.width() * 0.80,
            rect.height() * 0.64,
        )
        action_safe = rect.adjusted(rect.width() * 0.05, rect.height() * 0.05, -rect.width() * 0.05, -rect.height() * 0.05)
        painter.save()
        outside = QPainterPath()
        outside.addRect(rect)
        inner = QPainterPath()
        inner.addRect(safe)
        painter.fillPath(outside.subtracted(inner), QColor(17, 19, 24, 72))
        painter.setPen(QPen(QColor(56, 189, 248, 125), 1.0, Qt.PenStyle.DotLine))
        painter.drawRect(action_safe)
        painter.setPen(QPen(QColor(148, 163, 184, 175), 1.2, Qt.PenStyle.DashLine))
        painter.drawRect(safe)
        self._draw_pill(painter, QPointF(safe.left() + 4.0, safe.top() + 4.0), "9:16 REELS SAFE · ACTION 90%")
        painter.restore()

    def _paint_crosshair(self, painter: QPainter, rect: QRectF, norm: tuple[float, float]) -> None:
        pt = self.capcut_norm_to_widget(norm[0], norm[1])
        painter.save()
        painter.setPen(QPen(QColor(ACCENT_CYAN), 1.8))
        painter.setBrush(QBrush(QColor(14, 165, 233, 45)))
        painter.drawEllipse(pt, 9.0, 9.0)
        painter.drawLine(QPointF(pt.x() - 14.0, pt.y()), QPointF(pt.x() + 14.0, pt.y()))
        painter.drawLine(QPointF(pt.x(), pt.y() - 14.0), QPointF(pt.x(), pt.y() + 14.0))
        label = f"({norm[0]:+.2f}, {norm[1]:+.2f})"
        lx = _clamp(pt.x() + 12.0, rect.left() + 4.0, max(rect.left() + 4.0, rect.right() - 96.0))
        ly = _clamp(pt.y() - 22.0, rect.top() + 4.0, max(rect.top() + 4.0, rect.bottom() - 22.0))
        self._draw_pill(painter, QPointF(lx, ly), label)
        painter.restore()

    def _paint_zoom_box(self, painter: QPainter, rect: QRectF) -> None:
        box: QRectF | None = None
        zoom_pct: float | None = None
        if self._dragging_box:
            box = QRectF(self._drag_start, self._drag_current).normalized()
            if box.width() >= 4.0 and box.height() >= 4.0:
                bw = max(0.01, box.width() / rect.width())
                bh = max(0.01, box.height() / rect.height())
                zoom_pct = round(_clamp(100.0 / max(bw, bh), 105.0, 240.0), 1)
        elif self._last_zoom_box is not None:
            nx0, ny0, nx1, ny1 = self._last_zoom_box
            box = QRectF(
                rect.left() + nx0 * rect.width(),
                rect.top() + ny0 * rect.height(),
                (nx1 - nx0) * rect.width(),
                (ny1 - ny0) * rect.height(),
            )
            zoom_pct = self._last_zoom_pct
        if box is None or box.width() < 2.0 or box.height() < 2.0:
            return
        painter.save()
        painter.setBrush(QBrush(QColor(14, 165, 233, 36)))
        painter.setPen(QPen(QColor(ACCENT_CYAN), 1.8, Qt.PenStyle.DashLine))
        painter.drawRect(box)
        if zoom_pct is not None:
            self._draw_pill(
                painter,
                QPointF(box.left() + 4.0, max(rect.top() + 4.0, box.top() - 20.0)),
                f"{zoom_pct:.1f}%",
            )
        painter.restore()

    def _draw_pill(self, painter: QPainter, top_left: QPointF, text: str) -> None:
        font = QFont("Segoe UI", 8)
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        fm = QFontMetrics(font)
        tw = fm.horizontalAdvance(text) + 10
        th = fm.height() + 4
        pill = QRectF(top_left.x(), top_left.y(), float(tw), float(th))
        painter.setPen(QPen(QColor(ACCENT_CYAN), 1.0))
        painter.setBrush(QBrush(QColor(17, 19, 24, 220)))
        painter.drawRoundedRect(pill, 4.0, 4.0)
        painter.setPen(QColor(TEXT_PRIMARY))
        painter.drawText(pill, Qt.AlignmentFlag.AlignCenter, text)


class InteractiveFrameCanvas(SpatialCanvasMixin, QLabel):
    """Drop-in QLabel fallback canvas for LiveVideoPlayerWidget with CapCut spatial tools."""

    pointPicked = Signal(float, float)
    targetPointConfirmed = Signal(float, float)
    zoomBoxPicked = Signal(float, float, float)
    splitRatioChanged = Signal(float)
    layerTransformChanged = Signal(float, float, float, float)
    layerSelected = Signal(str, str)
    layerEdited = Signal(str, str, object, bool)
    layerContextRequested = Signal(str, str, object)

    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self._init_spatial_hud()

    def displayed_pixmap_rect(self) -> QRectF:
        """Return the exact KeepAspectRatio video rectangle inside contentsRect()."""
        cr = QRectF(self.contentsRect())
        if cr.width() <= 0 or cr.height() <= 0:
            return QRectF()
        pm = self.pixmap()
        if pm is None or pm.isNull():
            return cr

        dpr = max(1.0, float(pm.devicePixelRatio()))
        pw = pm.width() / dpr
        ph = pm.height() / dpr
        if pw <= 0 or ph <= 0:
            return cr

        scale = min(cr.width() / pw, cr.height() / ph)
        dw = pw * scale
        dh = ph * scale

        align = self.alignment()
        if align & Qt.AlignmentFlag.AlignLeft:
            x = cr.left()
        elif align & Qt.AlignmentFlag.AlignRight:
            x = cr.right() - dw
        else:
            x = cr.left() + (cr.width() - dw) * 0.5

        if align & Qt.AlignmentFlag.AlignTop:
            y = cr.top()
        elif align & Qt.AlignmentFlag.AlignBottom:
            y = cr.bottom() - dh
        else:
            y = cr.top() + (cr.height() - dh) * 0.5

        return QRectF(x, y, dw, dh)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self._handle_hud_mouse_press(event):
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._handle_hud_mouse_move(event):
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._handle_hud_mouse_release(event):
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def _paint_soft_overlay_item(self, painter: QPainter, rect: QRectF, ov: dict[str, Any], st: Any, cache: dict[str, QPixmap]) -> None:
        p_str = str(ov.get("path") or "")
        if not p_str:
            return
        pm: QPixmap | None = None
        if ov.get("is_video") or Path(p_str).suffix.lower() in (".mp4", ".mov", ".mkv", ".webm", ".avi"):
            import timeline_dag as tdag

            rgba = tdag.sample_overlay_rgba(p_str, float(ov.get("local_sec", 0.0)))
            if rgba is not None:
                h, w = int(rgba.shape[0]), int(rgba.shape[1])
                pm = QPixmap.fromImage(QImage(rgba.data, w, h, 4 * w, QImage.Format.Format_RGBA8888).copy())
        elif Path(p_str).exists():
            if p_str not in cache:
                loaded = QPixmap(p_str)
                if not loaded.isNull():
                    cache[p_str] = loaded
            pm = cache.get(p_str)
        if pm is None or pm.isNull():
            return
        alpha = max(0.0, min(1.0, float(ov.get("alpha", 1.0))))
        if alpha <= 0.005:
            return
        cx = rect.left() + (float(ov.get("x_norm", 0.0)) + 1.0) * 0.5 * rect.width()
        cy = rect.top() + (1.0 - float(ov.get("y_norm", 0.0))) * 0.5 * rect.height()
        sx = max(0.05, float(ov.get("scale_x", 1.0)))
        sy = max(0.05, float(ov.get("scale_y", 1.0)))
        tname = str(ov.get("track_name") or "")
        if tname.startswith("studio_claude_fx") or tname.startswith("studio_fx_subject_cutout") or tname == "subject_cutout_overlay":
            tw = rect.width() * sx
            th = rect.height() * sy
        elif int(ov.get("render_index", 14200)) >= 14200 and tname.startswith("studio_fx_photo"):
            cw = float(getattr(st, "canvas_width", 1080) or 1080)
            ch = float(getattr(st, "canvas_height", 1920) or 1920)
            fit_scale = min(cw / max(1.0, pm.width()), ch / max(1.0, pm.height()))
            tw = max(12.0, rect.width() * ((pm.width() * fit_scale * sx) / cw))
            th = tw * (pm.height() / max(1.0, pm.width())) * (sy / sx)
        else:
            tw = rect.width() * 0.34 * sx
            th = tw * (pm.height() / max(1.0, pm.width())) * (sy / sx)
        painter.save()
        painter.translate(cx, cy)
        painter.rotate(float(ov.get("rotation_deg", 0.0)))
        painter.setOpacity(alpha)
        painter.drawPixmap(QRectF(-tw * 0.5, -th * 0.5, tw, th), pm, QRectF(pm.rect()))
        painter.restore()

    def _paint_soft_scene_layers(self, painter: QPainter, rect: QRectF) -> None:
        st = getattr(self, "_state", None)
        if st is None:
            return
        cache = getattr(self, "_soft_ov_pixmaps", None)
        if cache is None:
            cache = {}
            setattr(self, "_soft_ov_pixmaps", cache)
        cutout_drawn = False
        cut_path = getattr(st, "subject_cutout_path", None)
        cut_start = float(getattr(st, "subject_cutout_start_sec", 0.0) or 0.0)
        active_ovs = list(getattr(st, "active_overlays", None) or [])
        for ov in active_ovs:
            if (not cutout_drawn) and int(ov.get("render_index", 14200)) >= 14500 and cut_path is not None and Path(cut_path).exists():
                self._paint_soft_overlay_item(
                    painter,
                    rect,
                    {
                        "path": str(cut_path),
                        "is_video": True,
                        "local_sec": max(0.0, float(getattr(st, "tl_sec", 0.0)) - cut_start),
                        "track_name": "studio_fx_subject_cutout",
                        "render_index": 14500,
                    },
                    st,
                    cache,
                )
                cutout_drawn = True
            self._paint_soft_overlay_item(painter, rect, ov, st, cache)
        if (not cutout_drawn) and cut_path is not None and Path(cut_path).exists() and any(
            str(o.get("track_name") or "").startswith("studio_fx_photo") and int(o.get("render_index", 14200)) < 14500
            for o in active_ovs
        ):
            self._paint_soft_overlay_item(
                painter,
                rect,
                {
                    "path": str(cut_path),
                    "is_video": True,
                    "local_sec": max(0.0, float(getattr(st, "tl_sec", 0.0)) - cut_start),
                    "track_name": "studio_fx_subject_cutout",
                    "render_index": 14500,
                },
                st,
                cache,
            )
        for cap in (getattr(st, "active_captions", None) or []):
            cx = rect.left() + (float(cap.x_norm) + 1.0) * 0.5 * rect.width()
            cy = rect.top() + (1.0 - float(cap.y_norm)) * 0.5 * rect.height()
            px = max(11, int(round(rect.height() * 0.052 * max(0.35, float(cap.size) * float(getattr(cap, "scale", 1.0)) / 8.5))))
            fnt = QFont("Anton" if not cap.font_path else Path(cap.font_path).stem, px)
            fnt.setPixelSize(px)
            painter.save()
            painter.translate(cx, cy)
            painter.rotate(float(getattr(cap, "rotation_deg", 0.0)))
            painter.setOpacity(max(0.0, min(1.0, float(getattr(cap, "alpha", 1.0)))))
            painter.setFont(fnt)
            fm = QFontMetrics(fnt)
            tw = fm.horizontalAdvance(cap.text) + 16
            th = fm.height() + 8
            box = QRectF(-tw * 0.5, -th * 0.5, tw, th)
            if cap.bg_hex:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(cap.bg_hex))
                painter.drawRoundedRect(box, 6.0, 6.0)
            painter.setPen(QColor("#0F0F0F"))
            painter.drawText(box.translated(1.5, 1.5), Qt.AlignmentFlag.AlignCenter, cap.text)
            painter.setPen(QColor(cap.color_hex or "#FFFFFF"))
            painter.drawText(box, Qt.AlignmentFlag.AlignCenter, cap.text)
            painter.restore()

    def paintEvent(self, event: Any) -> None:
        super().paintEvent(event)
        rect = self.displayed_pixmap_rect()
        if not rect.isValid() or rect.width() <= 2.0 or rect.height() <= 2.0:
            return
        painter = QPainter(self)
        self._paint_soft_scene_layers(painter, rect)
        self._paint_hud_overlays(painter, rect, draw_split_pixmap=True)
        painter.end()


# ---------------------------------------------------------------------------
# 3) InteractiveTimelineStripWidget
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class _TimelineSpan:
    start_sec: float
    end_sec: float
    label: str
    index: int


class InteractiveTimelineStripWidget(QWidget):
    """Multi-track horizontal timeline with ruler, colored lanes, playhead & context quick-actions."""

    timeSelected = Signal(float, int)
    quickActionRequested = Signal(str, float, int)

    QUICK_MENU_GROUPS: tuple[tuple[str, ...], ...] = (
        ("Zoom to Clip (Pan+Out)", "Drag-Zoom / Punch Here"),
        ("Add TS Caption Behind Speaker", "Add TS Caption @ Hand", "Add TS Caption @ Custom Point"),
        ("Attach Pinned SFX Here", "Apply Selected Claude FX", "Add Filter / Mask Here"),
        ("Run Quick AI Command...",),
    )

    _GUTTER_W = 58
    _RULER_H = 18
    _LANE_GAP = 2

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(96)
        self.setMinimumWidth(260)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMouseTracking(True)

        self._duration_sec: float = 10.0
        self._playhead_sec: float = 0.0
        self._selected_clip_idx: int = -1
        self._scrubbing: bool = False

        self._video_clips: list[_TimelineSpan] = []
        self._caption_cues: list[_TimelineSpan] = []
        self._asset_cues: list[_TimelineSpan] = []
        self._sfx_cues: list[_TimelineSpan] = []

    # -- Public API --

    def set_timeline_data(
        self,
        duration_sec: float,
        video_clips: list[Any] | None = None,
        caption_cues: list[Any] | None = None,
        sfx_cues: list[Any] | None = None,
        asset_cues: list[Any] | None = None,
    ) -> None:
        self._duration_sec = max(0.1, float(duration_sec or 0.0))
        self._video_clips = self._normalize_spans(video_clips, default_dur=2.0, prefix="Clip")
        self._caption_cues = self._normalize_spans(caption_cues, default_dur=1.2, prefix="Cap")
        self._asset_cues = self._normalize_spans(asset_cues, default_dur=1.5, prefix="FX")
        self._sfx_cues = self._normalize_spans(sfx_cues, default_dur=0.55, prefix="SFX")

        # Expand duration if any cue extends past explicit duration
        for span_list in (self._video_clips, self._caption_cues, self._asset_cues, self._sfx_cues):
            for sp in span_list:
                if sp.end_sec > self._duration_sec:
                    self._duration_sec = sp.end_sec

        self._playhead_sec = _clamp(self._playhead_sec, 0.0, self._duration_sec)
        self._selected_clip_idx = self._clip_index_at(self._playhead_sec)
        self.update()

    def set_playhead(self, sec: float) -> None:
        self._playhead_sec = _clamp(float(sec), 0.0, self._duration_sec)
        self._selected_clip_idx = self._clip_index_at(self._playhead_sec)
        self.update()

    def playhead_seconds(self) -> float:
        return self._playhead_sec

    def duration_seconds(self) -> float:
        return self._duration_sec

    def context_menu_actions(self) -> list[str]:
        return [item for grp in self.QUICK_MENU_GROUPS for item in grp]

    def build_context_menu(self, time_sec: float, clip_index: int) -> QMenu:
        menu = QMenu(self)
        menu.setStyleSheet(_MENU_STYLESHEET)
        for g_idx, group in enumerate(self.QUICK_MENU_GROUPS):
            if g_idx > 0:
                menu.addSeparator()
            for action_text in group:
                act = menu.addAction(action_text)
                act.triggered.connect(
                    lambda _chk=False, lbl=action_text, t=time_sec, c=clip_index: self.quickActionRequested.emit(lbl, t, c)
                )
        return menu

    # -- Normalization & Coordinate Helpers --

    def _normalize_spans(
        self,
        items: list[Any] | None,
        *,
        default_dur: float,
        prefix: str,
    ) -> list[_TimelineSpan]:
        if not items:
            return []
        spans: list[_TimelineSpan] = []
        for idx, item in enumerate(items):
            if isinstance(item, dict):
                s = item.get("start_sec", item.get("start", item.get("moment_sec", 0.0)))
                e = item.get("end_sec", item.get("end"))
                if e is None:
                    d = item.get("duration_sec", item.get("duration", default_dur))
                    e = float(s) + max(0.08, float(d))
                lbl = str(
                    item.get("label")
                    or item.get("name")
                    or item.get("text")
                    or item.get("sound_id")
                    or f"{prefix} {idx + 1}"
                )
                c_idx = int(item.get("clip_index", idx))
            else:
                s = getattr(item, "start_sec", getattr(item, "start", getattr(item, "moment_sec", 0.0)))
                e = getattr(item, "end_sec", getattr(item, "end", None))
                if e is None:
                    d = getattr(item, "duration_sec", getattr(item, "duration", default_dur))
                    e = float(s) + max(0.08, float(d))
                lbl = str(
                    getattr(item, "label", None)
                    or getattr(item, "name", None)
                    or getattr(item, "text", None)
                    or getattr(item, "sound_id", None)
                    or f"{prefix} {idx + 1}"
                )
                c_idx = int(getattr(item, "clip_index", idx))
            s_f = max(0.0, float(s))
            e_f = max(s_f + 0.05, float(e))
            spans.append(_TimelineSpan(start_sec=s_f, end_sec=e_f, label=lbl, index=c_idx))
        return spans

    def _track_rect(self) -> QRectF:
        return QRectF(
            float(self._GUTTER_W),
            2.0,
            max(10.0, float(self.width() - self._GUTTER_W - 6)),
            float(self.height() - 4),
        )

    def _x_to_time(self, x: float) -> float:
        tr = self._track_rect()
        frac = _clamp((x - tr.left()) / max(1.0, tr.width()), 0.0, 1.0)
        return round(frac * self._duration_sec, 3)

    def _time_to_x(self, sec: float) -> float:
        tr = self._track_rect()
        frac = _clamp(sec / max(0.1, self._duration_sec), 0.0, 1.0)
        return tr.left() + frac * tr.width()

    def _clip_index_at(self, sec: float) -> int:
        if not self._video_clips:
            return -1
        for sp in self._video_clips:
            if sp.start_sec <= sec <= sp.end_sec:
                return sp.index
        # Nearest previous clip if slightly past end
        if sec >= self._video_clips[-1].end_sec:
            return self._video_clips[-1].index
        return 0

    # -- Mouse Events --

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            self._scrubbing = True
            t = self._x_to_time(event.position().x())
            c_idx = self._clip_index_at(t)
            self._playhead_sec = t
            self._selected_clip_idx = c_idx
            self.update()
            self.timeSelected.emit(t, c_idx)
            event.accept()
            return
        if event.button() == Qt.MouseButton.RightButton:
            t = self._x_to_time(event.position().x())
            c_idx = self._clip_index_at(t)
            self._playhead_sec = t
            self._selected_clip_idx = c_idx
            self.update()
            menu = self.build_context_menu(t, c_idx)
            menu.exec(event.globalPosition().toPoint())
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._scrubbing and (event.buttons() & Qt.MouseButton.LeftButton):
            t = self._x_to_time(event.position().x())
            c_idx = self._clip_index_at(t)
            self._playhead_sec = t
            self._selected_clip_idx = c_idx
            self.update()
            self.timeSelected.emit(t, c_idx)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._scrubbing:
            self._scrubbing = False
            event.accept()
            return
        super().mouseReleaseEvent(event)

    # -- Painting --

    def _paint_ruler(self, painter: QPainter, tr: QRectF) -> None:
        ruler_rect = QRectF(tr.left(), 1.0, tr.width(), float(self._RULER_H))
        painter.fillRect(ruler_rect, QColor(BG_CARD))
        painter.setPen(QColor(TEXT_MUTED))
        painter.setFont(QFont("Segoe UI", 7))
        ticks = max(2, min(10, int(self._duration_sec / 2.0) + 1))
        for i in range(ticks + 1):
            sec = self._duration_sec * i / ticks
            x = self._time_to_x(sec)
            painter.drawLine(QPointF(x, float(self._RULER_H - 4)), QPointF(x, float(self._RULER_H)))
            painter.drawText(QRectF(x - 18.0, 1.0, 36.0, float(self._RULER_H - 4)), Qt.AlignmentFlag.AlignCenter, f"{sec:.1f}s")

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        outer = QRectF(0.5, 0.5, float(self.width() - 1), float(self.height() - 1))
        painter.setBrush(QBrush(QColor(BG_BASE)))
        border_color = ACCENT_CYAN if self.hasFocus() else BORDER_DEFAULT
        border_w = 1.5 if self.hasFocus() else 1.0
        painter.setPen(QPen(QColor(border_color), border_w))
        painter.drawRoundedRect(outer, 8.0, 8.0)

        tr = self._track_rect()
        # Gutter background
        gutter_rect = QRectF(1.0, 1.0, float(self._GUTTER_W - 2), float(self.height() - 2))
        painter.setBrush(QBrush(QColor(BG_CARD)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(gutter_rect, 7.0, 7.0)
        painter.setPen(QPen(QColor(BORDER_DEFAULT), 1.0))
        painter.drawLine(QPointF(float(self._GUTTER_W), 2.0), QPointF(float(self._GUTTER_W), float(self.height() - 2)))

        # Ruler
        self._paint_ruler(painter, tr)

        # Four lanes inside remaining vertical space
        lanes_top = float(self._RULER_H + 4)
        avail_h = max(40.0, float(self.height() - lanes_top - 4))
        lane_h = (avail_h - 3.0 * self._LANE_GAP) / 4.0

        lanes: list[tuple[str, list[_TimelineSpan], str]] = [
            ("Video", self._video_clips, LANE_VIDEO),
            ("Caps", self._caption_cues, LANE_CAPS),
            ("FX", self._asset_cues, LANE_FX),
            ("SFX", self._sfx_cues, LANE_SFX),
        ]

        label_font = QFont("Segoe UI", 8)
        label_font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(label_font)

        for row_idx, (lane_name, spans, color_hex) in enumerate(lanes):
            ly = lanes_top + row_idx * (lane_h + self._LANE_GAP)
            lane_bg = QRectF(tr.left(), ly, tr.width(), lane_h)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(QColor(BG_CARD)))
            painter.drawRoundedRect(lane_bg, 3.0, 3.0)

            # Lane label in gutter
            painter.setPen(QColor(TEXT_MUTED))
            painter.drawText(
                QRectF(6.0, ly, float(self._GUTTER_W - 10), lane_h),
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                lane_name,
            )

            # Spans
            base_col = QColor(color_hex)
            fill_col = QColor(base_col.red(), base_col.green(), base_col.blue(), 68)
            sel_fill = QColor(base_col.red(), base_col.green(), base_col.blue(), 125)
            for sp in spans:
                x0 = self._time_to_x(sp.start_sec)
                x1 = self._time_to_x(sp.end_sec)
                w = max(4.0, x1 - x0)
                seg_rect = QRectF(x0, ly + 1.0, w, max(4.0, lane_h - 2.0))
                is_sel_clip = (row_idx == 0) and (sp.index == self._selected_clip_idx)
                painter.setBrush(QBrush(sel_fill if is_sel_clip else fill_col))
                painter.setPen(QPen(QColor(ACCENT_CYAN if is_sel_clip else color_hex), 1.2 if is_sel_clip else 0.9))
                painter.drawRoundedRect(seg_rect, 3.0, 3.0)

                if w >= 28.0:
                    painter.setPen(QColor(TEXT_PRIMARY))
                    elided = QFontMetrics(label_font).elidedText(sp.label, Qt.TextElideMode.ElideRight, int(w - 6))
                    painter.drawText(seg_rect.adjusted(3.0, 0.0, -3.0, 0.0), Qt.AlignmentFlag.AlignVCenter, elided)

        # Playhead vertical line + cap
        px = self._time_to_x(self._playhead_sec)
        painter.setPen(QPen(QColor(PLAYHEAD_COLOR), 1.6))
        painter.drawLine(QPointF(px, 4.0), QPointF(px, float(self.height() - 3)))

        head = QPainterPath()
        head.moveTo(px - 4.5, 3.0)
        head.lineTo(px + 4.5, 3.0)
        head.lineTo(px, 9.5)
        head.closeSubpath()
        painter.setBrush(QBrush(QColor(PLAYHEAD_COLOR)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawPath(head)

        painter.end()


class AppliedLayerTimelineWidget(QWidget):
    """Scrollable visual overview of the draft's actual CapCut track segments."""

    timeSelected = Signal(float, str, str)

    _GUTTER = 148.0
    _ROW_H = 27.0

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(320, 96)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setMouseTracking(True)
        self._duration = 1.0
        self._playhead = 0.0
        self._layers: list[dict[str, Any]] = []
        self._selected: tuple[int, str] | None = None

    def set_layer_data(self, duration_sec: float, layers: list[dict[str, Any]] | None = None) -> None:
        self._duration = max(0.1, float(duration_sec or 0.0))
        self._layers = []
        for layer in layers or []:
            segs = []
            for seg in layer.get("segments") or []:
                start = max(0.0, float(seg.get("start_sec", 0.0)))
                end = max(start + 0.04, float(seg.get("end_sec", start + 0.1)))
                segs.append({**seg, "start_sec": start, "end_sec": end})
            self._layers.append({**layer, "segments": segs})
        self.setMinimumHeight(max(96, 34 + len(self._layers) * self._ROW_H))
        self._playhead = min(self._playhead, self._duration)
        self.update()

    def set_playhead(self, seconds: float) -> None:
        self._playhead = max(0.0, min(self._duration, float(seconds)))
        self.update()

    def _time_to_x(self, sec: float) -> float:
        area = max(1.0, self.width() - self._GUTTER - 8.0)
        return self._GUTTER + area * max(0.0, min(1.0, sec / self._duration))

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return super().mousePressEvent(event)
        t = self._playhead if event.position().x() < self._GUTTER else max(0.0, min(self._duration, (event.position().x() - self._GUTTER) / max(1.0, self.width() - self._GUTTER - 8.0) * self._duration))
        row = int((event.position().y() - 28.0) // self._ROW_H)
        if 0 <= row < len(self._layers):
            layer = self._layers[row]
            segment_id = ""
            for seg in layer["segments"]:
                if seg["start_sec"] <= t <= seg["end_sec"]:
                    segment_id = str(seg.get("id") or "")
                    break
            self._selected = (row, segment_id)
            self._playhead = t
            self.update()
            self.timeSelected.emit(t, str(layer.get("name") or "Layer"), segment_id)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if event.buttons() & Qt.MouseButton.LeftButton:
            t = self._playhead if event.position().x() < self._GUTTER else max(0.0, min(self._duration, (event.position().x() - self._GUTTER) / max(1.0, self.width() - self._GUTTER - 8.0) * self._duration))
            row = int((event.position().y() - 28.0) // self._ROW_H)
            if 0 <= row < len(self._layers):
                layer = self._layers[row]
                self._playhead = t
                self.update()
                self.timeSelected.emit(t, str(layer.get("name") or "Layer"), "")
                event.accept()
                return
        super().mouseMoveEvent(event)

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.fillRect(self.rect(), QColor(BG_BASE))
        painter.setPen(QColor(BORDER_DEFAULT))
        painter.drawRect(self.rect().adjusted(0, 0, -1, -1))
        track_left = self._GUTTER
        track_w = max(1.0, self.width() - track_left - 8.0)
        painter.setPen(QColor(TEXT_MUTED))
        painter.setFont(QFont("Segoe UI", 8))
        tick_count = max(2, min(12, int(self._duration / 2.0) + 1))
        for i in range(tick_count + 1):
            sec = self._duration * i / tick_count
            x = self._time_to_x(sec)
            painter.drawLine(QPointF(x, 17), QPointF(x, float(self.height())))
            painter.drawText(QRectF(x - 22, 1, 44, 14), Qt.AlignmentFlag.AlignHCenter, f"{sec:.1f}")

        colors = {
            "video": "#4E8FA8", "text": "#AA83C2", "audio": "#64A47B",
            "effect": "#D17F67", "filter": "#CFAC61", "adjust": "#73AFA6",
        }
        font = QFont("Segoe UI", 8)
        for row, layer in enumerate(self._layers):
            y = 22.0 + row * self._ROW_H
            painter.fillRect(QRectF(1, y, float(self._GUTTER - 4), self._ROW_H - 2), QColor(BG_CARD))
            name = str(layer.get("name") or layer.get("type") or f"Track {row + 1}")
            painter.setPen(QColor(TEXT_PRIMARY))
            painter.setFont(font)
            painter.drawText(QRectF(7, y, self._GUTTER - 14, self._ROW_H - 2), Qt.AlignmentFlag.AlignVCenter, QFontMetrics(font).elidedText(name, Qt.TextElideMode.ElideRight, int(self._GUTTER - 18)))
            track_rect = QRectF(track_left, y, track_w, self._ROW_H - 2)
            painter.fillRect(track_rect, QColor(BG_CARD))
            color = colors.get(str(layer.get("type") or "").lower(), "#78849A")
            for seg in layer["segments"]:
                x0, x1 = self._time_to_x(seg["start_sec"]), self._time_to_x(seg["end_sec"])
                rect = QRectF(x0, y + 2, max(4.0, x1 - x0), self._ROW_H - 6)
                selected = self._selected == (row, str(seg.get("id") or ""))
                painter.setBrush(QColor(color if selected else color + "88"))
                painter.setPen(QPen(QColor("#DCE6F2" if selected else color), 1.2 if selected else 0.8))
                painter.drawRoundedRect(rect, 3, 3)
                if rect.width() > 34:
                    painter.setPen(QColor(TEXT_PRIMARY))
                    painter.drawText(rect.adjusted(4, 0, -3, 0), Qt.AlignmentFlag.AlignVCenter, QFontMetrics(font).elidedText(str(seg.get("label") or "Clip"), Qt.TextElideMode.ElideRight, int(rect.width() - 7)))
        px = self._time_to_x(self._playhead)
        painter.setPen(QPen(QColor(PLAYHEAD_COLOR), 1.6))
        painter.drawLine(QPointF(px, 14), QPointF(px, float(self.height())))
        painter.end()


class EffectTimelineWidget(QWidget):
    """Compact editor timeline with scrubbing, clip selection, and draggable FX edges."""

    timeSelected = Signal(float)
    effectSelected = Signal(int)
    effectRangeChanged = Signal(int, float, float)
    effectTrackToggled = Signal(int, bool)

    _LEFT = 66.0
    _RULER = 24.0
    _MIN_EFFECT = 0.5

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("EffectTimeline")
        self.setMinimumHeight(142)
        self.setMaximumHeight(390)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._duration = 30.0
        self._view_start = 0.0
        self._view_span = 30.0
        self._playhead = 0.0
        self._effects: list[dict[str, Any]] = []
        self._selected = -1
        self._drag_mode = ""
        self._drag_index = -1
        self._drag_origin = 0.0
        self._drag_start = 0.0
        self._drag_end = 0.0

    def set_timeline_data(self, duration_sec: float, effects: list[dict[str, Any]] | None = None) -> None:
        old_duration = self._duration
        self._duration = max(0.5, float(duration_sec or 0.0))
        self._effects = [dict(effect) for effect in (effects or [])]
        # Show each queued effect as its own layer lane, while keeping short
        # plans compact and bounding very large plans to a scroll-free height.
        self.setMinimumHeight(min(390, max(142, 110 + len(self._effects) * 34)))
        if self._view_span >= old_duration - 0.01:
            self.fit_timeline()
        else:
            self._view_span = min(self._view_span, self._duration)
            self._view_start = min(self._view_start, max(0.0, self._duration - self._view_span))
        self._playhead = min(self._playhead, self._duration)
        if self._selected >= len(self._effects):
            self._selected = len(self._effects) - 1
        self.update()

    def set_playhead(self, sec: float) -> None:
        self._playhead = max(0.0, min(self._duration, float(sec)))
        self.update()

    def duration_seconds(self) -> float:
        return self._duration

    def playhead_seconds(self) -> float:
        return self._playhead

    def fit_timeline(self) -> None:
        self._view_start = 0.0
        self._view_span = self._duration
        self.update()

    def zoom_by(self, factor: float, center_sec: float | None = None) -> None:
        center = self._playhead if center_sec is None else float(center_sec)
        new_span = max(0.5, min(self._duration, self._view_span / max(0.1, float(factor))))
        self._view_start = max(0.0, min(self._duration - new_span, center - new_span * 0.5))
        self._view_span = new_span
        self.update()

    def focus_range(self, start_sec: float, end_sec: float) -> None:
        padding = max(0.35, (float(end_sec) - float(start_sec)) * 0.35)
        span = min(self._duration, max(2.0, float(end_sec) - float(start_sec) + padding * 2.0))
        center = (float(start_sec) + float(end_sec)) * 0.5
        self._view_span = span
        self._view_start = max(0.0, min(self._duration - span, center - span * 0.5))
        self.update()

    def _view_end(self) -> float:
        return min(self._duration, self._view_start + self._view_span)

    def _track_right(self) -> float:
        return max(self._LEFT + 12.0, float(self.width()) - 12.0)

    def _x_to_time(self, x: float) -> float:
        span = self._track_right() - self._LEFT
        return max(self._view_start, min(self._view_end(), self._view_start + (x - self._LEFT) / max(1.0, span) * self._view_span))

    def _time_to_x(self, sec: float) -> float:
        span = self._track_right() - self._LEFT
        return self._LEFT + (max(self._view_start, min(self._view_end(), sec)) - self._view_start) / self._view_span * span

    def _effect_rect(self, effect: dict[str, Any], index: int = 0) -> QRectF:
        lane_y = self._RULER + 65.0 + index * 34.0
        start = max(self._view_start, float(effect.get("start", 0.0)))
        end = min(self._view_end(), float(effect.get("end", 0.0)))
        if end <= start:
            return QRectF(0.0, lane_y, 0.0, 31.0)
        x0 = self._time_to_x(start)
        x1 = self._time_to_x(end)
        return QRectF(x0, lane_y, max(5.0, x1 - x0), 31.0)

    def _effect_at(self, point: QPointF) -> int:
        for idx in range(len(self._effects) - 1, -1, -1):
            if self._effect_rect(self._effects[idx], idx).contains(point):
                return idx
        return -1

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            t = self._x_to_time(event.position().x())
            idx = self._effect_at(event.position())
            self._playhead = t
            self.timeSelected.emit(t)
            if idx >= 0:
                self._selected = idx
                self.effectSelected.emit(idx)
                rect = self._effect_rect(self._effects[idx], idx)
                edge = 9.0
                self._drag_mode = "start" if event.position().x() <= rect.left() + edge else (
                    "end" if event.position().x() >= rect.right() - edge else "move"
                )
                self._drag_index = idx
                self._drag_origin = t
                self._drag_start = float(self._effects[idx].get("start", 0.0))
                self._drag_end = float(self._effects[idx].get("end", self._drag_start + 1.0))
            else:
                self._selected = -1
                self._drag_mode = "scrub"
                self._drag_index = -1
            self.update()
            event.accept()
            return
        super().mousePressEvent(event)

    def contextMenuEvent(self, event: Any) -> None:
        idx = self._effect_at(event.pos())
        if idx < 0:
            event.ignore()
            return
        self._selected = idx
        self.effectSelected.emit(idx)
        effect = self._effects[idx]
        tracking = bool(effect.get("track_face", False))
        menu = QMenu(self)
        action = menu.addAction("Clear face/head anchor" if tracking else "Anchor to face/head")
        action.triggered.connect(lambda _checked=False: self.effectTrackToggled.emit(idx, not tracking))
        menu.exec(event.globalPos())
        self.update()
        event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if not (event.buttons() & Qt.MouseButton.LeftButton) or not self._drag_mode:
            idx = self._effect_at(event.position())
            self.setCursor(Qt.CursorShape.SizeHorCursor if idx >= 0 else Qt.CursorShape.ArrowCursor)
            super().mouseMoveEvent(event)
            return
        t = self._x_to_time(event.position().x())
        self._playhead = t
        if self._drag_mode == "scrub":
            self.timeSelected.emit(t)
        elif 0 <= self._drag_index < len(self._effects):
            effect = self._effects[self._drag_index]
            delta = t - self._drag_origin
            if self._drag_mode == "start":
                effect["start"] = round(max(0.0, min(self._drag_end - self._MIN_EFFECT, self._drag_start + delta)), 3)
            elif self._drag_mode == "end":
                effect["end"] = round(min(self._duration, max(self._drag_start + self._MIN_EFFECT, self._drag_end + delta)), 3)
            else:
                length = self._drag_end - self._drag_start
                start = max(0.0, min(self._duration - length, self._drag_start + delta))
                effect["start"], effect["end"] = round(start, 3), round(start + length, 3)
        self.update()
        event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._drag_mode:
            if self._drag_mode != "scrub" and 0 <= self._drag_index < len(self._effects):
                effect = self._effects[self._drag_index]
                self.effectRangeChanged.emit(
                    self._drag_index,
                    float(effect.get("start", 0.0)),
                    float(effect.get("end", 0.0)),
                )
            self._drag_mode = ""
            self._drag_index = -1
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.fillRect(self.rect(), QColor("#202124"))
        painter.setPen(QPen(QColor("#3f3f46"), 1.0))
        painter.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1.0, self.height() - 1.0), 7.0, 7.0)

        x0, x1 = self._LEFT, self._track_right()
        ruler_y = self._RULER
        painter.setPen(QPen(QColor("#52525b"), 1.0))
        painter.drawLine(QPointF(x0, ruler_y), QPointF(x1, ruler_y))
        painter.setFont(QFont("Segoe UI", 8))
        for tick in range(9):
            sec = self._view_start + self._view_span * tick / 8.0
            x = self._time_to_x(sec)
            painter.setPen(QPen(QColor("#52525b"), 1.0))
            painter.drawLine(QPointF(x, ruler_y - 3), QPointF(x, ruler_y + 4))
            painter.setPen(QColor("#a1a1aa"))
            painter.drawText(QRectF(x - 20, 2, 40, 15), Qt.AlignmentFlag.AlignHCenter, f"{sec:.1f}s")

        video_y = 39.0
        fx_y = self._RULER + 65.0
        painter.setPen(QColor("#a1a1aa"))
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.DemiBold))
        painter.drawText(QRectF(8, video_y, self._LEFT - 14, 26), Qt.AlignmentFlag.AlignVCenter, "VIDEO")
        effect_lane_count = max(1, len(self._effects))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#2b2d31"))
        painter.drawRoundedRect(QRectF(x0, video_y, x1 - x0, 25), 4, 4)
        for idx in range(effect_lane_count):
            lane_y = fx_y + idx * 34.0
            painter.setPen(QColor("#a1a1aa"))
            painter.setFont(QFont("Segoe UI", 8, QFont.Weight.DemiBold))
            lane_label = f"FX {idx + 1}" if self._effects else "EFFECTS"
            painter.drawText(QRectF(8, lane_y, self._LEFT - 14, 26), Qt.AlignmentFlag.AlignVCenter, lane_label)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#2b2d31"))
            painter.drawRoundedRect(QRectF(x0, lane_y, x1 - x0, 31), 4, 4)

        for idx, effect in enumerate(self._effects):
            rect = self._effect_rect(effect, idx)
            if rect.width() <= 0:
                continue
            selected = idx == self._selected
            painter.setBrush(QColor("#557b83" if selected else "#4a5056"))
            painter.setPen(QPen(QColor("#a3c3c8" if selected else "#70767c"), 1.0))
            painter.drawRoundedRect(rect, 4, 4)
            painter.setPen(QColor("#f4f4f5"))
            name = str(effect.get("fx") or effect.get("name") or "Effect").replace("-", " ").title()
            label_rect = rect.adjusted(10, 0, -10, 0)
            painter.drawText(label_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, QFontMetrics(painter.font()).elidedText(name, Qt.TextElideMode.ElideRight, max(0, int(label_rect.width()))))
            if selected and rect.width() >= 18:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor("#d4d4d8"))
                painter.drawRoundedRect(QRectF(rect.left() + 2, rect.top() + 5, 4, rect.height() - 10), 2, 2)
                painter.drawRoundedRect(QRectF(rect.right() - 6, rect.top() + 5, 4, rect.height() - 10), 2, 2)

        px = self._time_to_x(self._playhead)
        painter.setPen(QPen(QColor("#e5e7eb"), 1.3))
        painter.drawLine(QPointF(px, 18), QPointF(px, self.height() - 8))
        painter.setBrush(QColor("#e5e7eb"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(px - 3.5, 17, 7, 7), 2, 2)
        painter.end()

    def _paint_ruler(self, painter: QPainter, tr: QRectF) -> None:
        painter.setPen(QPen(QColor(BORDER_DEFAULT), 1.0))
        painter.drawLine(QPointF(tr.left(), float(self._RULER_H)), QPointF(tr.right(), float(self._RULER_H)))

        # Adaptive step so labels never collide
        dur = self._duration_sec
        step = 1.0
        for cand in (0.5, 1.0, 2.0, 5.0, 10.0, 15.0, 30.0, 60.0):
            if (dur / cand) * 42.0 <= max(80.0, tr.width()):
                step = cand
                break
        else:
            step = 60.0

        tick_font = QFont("Segoe UI", 8)
        painter.setFont(tick_font)

        t = 0.0
        while t <= dur + 1e-6:
            x = self._time_to_x(t)
            painter.setPen(QPen(QColor(BORDER_HOVER), 1.0))
            painter.drawLine(QPointF(x, float(self._RULER_H - 5)), QPointF(x, float(self._RULER_H)))
            painter.setPen(QColor(TEXT_MUTED))
            lbl = f"{t:.0f}s" if step >= 1.0 else f"{t:.1f}s"
            painter.drawText(QRectF(x + 2.0, 2.0, 36.0, float(self._RULER_H - 4)), Qt.AlignmentFlag.AlignLeft, lbl)
            t += step


class PhotoDeckEditorWidget(QFrame):
    """Clean, visual horizontal card deck for picking/reordering revolving photos and editing per-photo text."""

    cardsChanged = Signal()
    cardSelected = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._cards: list[dict[str, str]] = []
        self._selected_index = 0
        self.setObjectName("PhotoDeckRoot")
        self.setStyleSheet(
            f"QFrame#PhotoDeckRoot {{ background-color: {BG_BASE}; border: 1px solid {BORDER_DEFAULT}; border-radius: 8px; }}"
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 8, 10, 8)
        root.setSpacing(8)

        hdr = QHBoxLayout()
        hdr.setSpacing(6)
        self._title_lbl = QLabel("Photos & Labels (0)")
        self._title_lbl.setStyleSheet(f"color: {TEXT_PRIMARY}; font-weight: 600; font-size: 12px;")
        hdr.addWidget(self._title_lbl)

        hint_lbl = QLabel("Click a photo to swap · Type a label underneath")
        hint_lbl.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 11px;")
        hdr.addWidget(hint_lbl, 1)

        add_btn = QPushButton("+ Add Photos")
        add_btn.setStyleSheet(
            f"QPushButton {{ background-color: {ACCENT_CYAN_SOFT}; border: 1px solid {ACCENT_CYAN}; color: {TEXT_PRIMARY}; border-radius: 6px; padding: 4px 10px; font-weight: 600; }}"
            f"QPushButton:hover {{ background-color: #1C3A57; }}"
        )
        add_btn.clicked.connect(self._browse_files)
        hdr.addWidget(add_btn)

        dir_btn = QPushButton("Folder…")
        dir_btn.setToolTip("Load all images from a folder at once")
        dir_btn.clicked.connect(self._browse_folder)
        hdr.addWidget(dir_btn)

        clr_btn = QPushButton("Clear")
        clr_btn.setToolTip("Remove all attached photos")
        clr_btn.clicked.connect(self.clear_cards)
        hdr.addWidget(clr_btn)
        root.addLayout(hdr)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFixedHeight(184)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setStyleSheet(
            f"QScrollArea {{ border: none; background: transparent; }}"
            f"QScrollBar:horizontal {{ background: {BG_BASE}; height: 8px; border-radius: 4px; }}"
            f"QScrollBar::handle:horizontal {{ background: {BORDER_HOVER}; border-radius: 4px; min-width: 28px; }}"
            f"QScrollBar::handle:horizontal:hover {{ background: {ACCENT_CYAN}; }}"
        )

        self._deck_host = QWidget()
        self._deck_host.setStyleSheet("background: transparent;")
        self._deck_lay = QHBoxLayout(self._deck_host)
        self._deck_lay.setContentsMargins(0, 2, 0, 4)
        self._deck_lay.setSpacing(8)
        self._scroll.setWidget(self._deck_host)
        root.addWidget(self._scroll)

        self._rebuild_deck()

    def set_cards(self, cards: list[dict[str, str]]) -> None:
        cleaned: list[dict[str, str]] = []
        for c in cards or []:
            p = str(c.get("path") or "").strip()
            if p and Path(p).is_file():
                cleaned.append({"path": str(Path(p).resolve()), "text": str(c.get("text") or "")})
        self._cards = cleaned
        self._selected_index = min(self._selected_index, max(0, len(cleaned) - 1))
        self._rebuild_deck()
        self.cardsChanged.emit()

    def get_cards(self) -> list[dict[str, str]]:
        return [dict(c) for c in self._cards]

    def selected_index(self) -> int:
        return self._selected_index

    def select_card(self, idx: int) -> None:
        if not (0 <= idx < len(self._cards)):
            return
        self._selected_index = idx
        self._rebuild_deck()
        self.cardSelected.emit(idx)

    def clear_cards(self) -> None:
        if not self._cards:
            return
        self._cards.clear()
        self._rebuild_deck()
        self.cardsChanged.emit()

    def add_files(self, paths: list[str]) -> None:
        added = False
        for raw_p in paths:
            p = Path(str(raw_p).strip())
            if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
                self._cards.append({"path": str(p.resolve()), "text": ""})
                added = True
        if added:
            self._rebuild_deck()
            self.cardsChanged.emit()

    def load_folder(self, folder: str) -> None:
        d = Path(str(folder or "").strip())
        if not d.is_dir():
            return
        files = [str(p) for p in sorted(d.iterdir()) if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")]
        if files:
            self._cards = [{"path": str(Path(p).resolve()), "text": ""} for p in files[:12]]
            self._rebuild_deck()
            self.cardsChanged.emit()

    def _browse_files(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Photos for Effect",
            str(Path.home()),
            "Images (*.png *.jpg *.jpeg *.webp)",
        )
        if files:
            self.add_files(files)

    def _browse_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select Folder of Photos", str(Path.home()))
        if folder:
            self.load_folder(folder)

    def _swap_card_photo(self, idx: int) -> None:
        if not (0 <= idx < len(self._cards)):
            return
        cur_dir = str(Path(self._cards[idx]["path"]).parent)
        fpath, _ = QFileDialog.getOpenFileName(
            self,
            f"Replace Photo #{idx + 1}",
            cur_dir,
            "Images (*.png *.jpg *.jpeg *.webp)",
        )
        if fpath and Path(fpath).is_file():
            self._cards[idx]["path"] = str(Path(fpath).resolve())
            self._rebuild_deck()
            self.cardsChanged.emit()

    def _move_card(self, idx: int, delta: int) -> None:
        nxt = idx + delta
        if not (0 <= idx < len(self._cards) and 0 <= nxt < len(self._cards)):
            return
        self._cards[idx], self._cards[nxt] = self._cards[nxt], self._cards[idx]
        self._rebuild_deck()
        self.cardsChanged.emit()

    def _remove_card(self, idx: int) -> None:
        if 0 <= idx < len(self._cards):
            self._cards.pop(idx)
            self._rebuild_deck()
            self.cardsChanged.emit()

    def _on_text_edited(self, idx: int, txt: str) -> None:
        if 0 <= idx < len(self._cards):
            self._cards[idx]["text"] = txt
            self.cardsChanged.emit()

    def _rebuild_deck(self) -> None:
        while self._deck_lay.count():
            item = self._deck_lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        n = len(self._cards)
        self._title_lbl.setText(f"Photos & Labels ({n})")

        if n == 0:
            empty = QFrame()
            empty.setStyleSheet(
                f"background-color: {BG_CARD}; border: 1px dashed {BORDER_HOVER}; border-radius: 8px;"
            )
            el = QVBoxLayout(empty)
            el.setContentsMargins(16, 18, 16, 18)
            el.setAlignment(Qt.AlignmentFlag.AlignCenter)
            msg = QLabel("No photos selected yet — click '+ Add Photos' to pick your revolving photos & add text to each one.\n(Or leave empty to auto-sample frames from your timeline clip.)")
            msg.setWordWrap(True)
            msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
            msg.setStyleSheet(f"color: {TEXT_MUTED}; border: none; font-size: 11px;")
            el.addWidget(msg)
            self._deck_lay.addWidget(empty, 1)
            return

        for idx, card in enumerate(self._cards):
            cf = QFrame()
            cf.setFixedSize(238, 164)
            cf.setStyleSheet(
                f"QFrame {{ background-color: {BG_CARD}; border: 1px solid {'#a1a1aa' if idx == self._selected_index else BORDER_DEFAULT}; border-radius: 8px; }}"
                f"QFrame:hover {{ border-color: {BORDER_HOVER}; }}"
            )
            cl = QVBoxLayout(cf)
            cl.setContentsMargins(6, 5, 6, 6)
            cl.setSpacing(4)

            top = QHBoxLayout()
            top.setSpacing(2)
            num = QLabel(f"#{idx + 1}")
            num.setStyleSheet(f"color: {ACCENT_CYAN}; font-weight: 600; font-size: 10px; border: none;")
            top.addWidget(num)
            top.addStretch()

            left_b = QToolButton()
            left_b.setText("◀")
            left_b.setEnabled(idx > 0)
            left_b.setFixedSize(18, 18)
            left_b.setStyleSheet(f"QToolButton {{ border: none; color: {TEXT_MUTED}; font-size: 9px; }} QToolButton:hover {{ color: {TEXT_PRIMARY}; }}")
            left_b.clicked.connect(lambda _=False, i=idx: self._move_card(i, -1))
            top.addWidget(left_b)

            right_b = QToolButton()
            right_b.setText("▶")
            right_b.setEnabled(idx < n - 1)
            right_b.setFixedSize(18, 18)
            right_b.setStyleSheet(f"QToolButton {{ border: none; color: {TEXT_MUTED}; font-size: 9px; }} QToolButton:hover {{ color: {TEXT_PRIMARY}; }}")
            right_b.clicked.connect(lambda _=False, i=idx: self._move_card(i, 1))
            top.addWidget(right_b)

            del_b = QToolButton()
            del_b.setText("×")
            del_b.setFixedSize(18, 18)
            del_b.setToolTip("Remove photo")
            del_b.setStyleSheet(f"QToolButton {{ border: none; color: {TEXT_MUTED}; font-size: 12px; }} QToolButton:hover {{ color: {PLAYHEAD_COLOR}; }}")
            del_b.clicked.connect(lambda _=False, i=idx: self._remove_card(i))
            top.addWidget(del_b)
            cl.addLayout(top)

            thumb_btn = QPushButton()
            thumb_btn.setFixedSize(114, 74)
            thumb_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            thumb_btn.setToolTip(f"{Path(card['path']).name} — Click to replace this photo")
            thumb_btn.setStyleSheet(
                f"QPushButton {{ background-color: {BG_ELEVATED}; border: 1px solid {BORDER_DEFAULT}; border-radius: 6px; padding: 1px; }}"
                f"QPushButton:hover {{ border-color: {ACCENT_CYAN}; }}"
            )
            pm = QPixmap(card["path"])
            if not pm.isNull():
                scaled = pm.scaled(110, 70, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                thumb_btn.setIcon(QIcon(scaled))
                thumb_btn.setIconSize(scaled.size())
            thumb_btn.clicked.connect(lambda _=False, i=idx: self._swap_card_photo(i))
            thumb_row = QHBoxLayout()
            thumb_row.setContentsMargins(0, 0, 0, 0)
            thumb_row.addWidget(thumb_btn)
            select_btn = QPushButton("Edit on preview")
            select_btn.setFixedHeight(24)
            select_btn.setMinimumWidth(104)
            select_btn.setToolTip("Select this photo to move, scale, or rotate it in the video preview")
            select_btn.clicked.connect(lambda _=False, i=idx: self.select_card(i))
            thumb_row.addWidget(select_btn)
            cl.addLayout(thumb_row)

            txt_in = QLineEdit(card.get("text", ""))
            txt_in.setPlaceholderText(f"Text #{idx + 1}...")
            txt_in.setClearButtonEnabled(True)
            txt_in.setStyleSheet(
                f"QLineEdit {{ background-color: {BG_BASE}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER_DEFAULT}; border-radius: 5px; padding: 3px 6px; font-size: 11px; }}"
                f"QLineEdit:focus {{ border-color: {ACCENT_CYAN}; }}"
            )
            txt_in.textChanged.connect(lambda txt, i=idx: self._on_text_edited(i, txt))
            cl.addWidget(txt_in)

            self._deck_lay.addWidget(cf)

        self._deck_lay.addStretch(1)


__all__ = [
    "FRAME_COUNT",
    "STRIP_FRAME_W",
    "STRIP_FRAME_H",
    "CARD_W",
    "CARD_H",
    "THUMB_W",
    "THUMB_H",
    "VisualPreviewCard",
    "VisualEffectGalleryWidget",
    "InteractiveFrameCanvas",
    "InteractiveTimelineStripWidget",
    "EffectTimelineWidget",
    "AppliedLayerTimelineWidget",
    "PhotoDeckEditorWidget",
]
