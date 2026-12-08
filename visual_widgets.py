"""Pro-NLE dark visual widgets for CapCut Studio Dock.

Provides:
- VisualPreviewCard & VisualEffectGalleryWidget (12-frame sprite-strip hover/focus playback)
- InteractiveFrameCanvas (drop-in QLabel replacement with point pick, drag-zoom box, safe zones, split wipe)
- InteractiveTimelineStripWidget (multi-track visual timeline with scrubbing & right-click quick actions)
"""

from __future__ import annotations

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


class InteractiveFrameCanvas(QLabel):
    """Drop-in QLabel replacement for LiveVideoPlayerWidget with CapCut spatial tools."""

    pointPicked = Signal(float, float)
    zoomBoxPicked = Signal(float, float, float)
    splitRatioChanged = Signal(float)

    VALID_MODES = ("view", "pick_point", "drag_zoom_box")

    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self._mode: str = "view"
        self._safe_zones: bool = False
        self._split_enabled: bool = False
        self._compare_pixmap: QPixmap | None = None
        self._split_ratio: float = 0.5
        self._dragging_split: bool = False

        self._picked_point_norm: tuple[float, float] | None = None
        self._dragging_box: bool = False
        self._drag_start: QPointF = QPointF()
        self._drag_current: QPointF = QPointF()
        self._last_zoom_box: tuple[float, float, float, float] | None = None  # norm rect (x0,y0,x1,y1)
        self._last_zoom_pct: float | None = None

        self.setMouseTracking(True)

    # -- Public API --

    def interaction_mode(self) -> str:
        return self._mode

    def set_interaction_mode(self, mode: str) -> None:
        m = str(mode or "view").strip().lower()
        if m not in self.VALID_MODES:
            raise ValueError(f"Unsupported interaction mode {mode!r}; expected one of {self.VALID_MODES}.")
        self._mode = m
        self._dragging_box = False
        if m == "pick_point":
            self.setCursor(Qt.CursorShape.CrossCursor)
        elif m == "drag_zoom_box":
            self.setCursor(Qt.CursorShape.CrossCursor)
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)
        self.update()

    def set_safe_zones(self, enabled: bool) -> None:
        self._safe_zones = bool(enabled)
        self.update()

    def set_split_compare(self, enabled: bool, compare_pixmap: QPixmap | None = None) -> None:
        self._split_enabled = bool(enabled)
        self._compare_pixmap = compare_pixmap
        self.update()

    def clear_overlays(self) -> None:
        self._picked_point_norm = None
        self._last_zoom_box = None
        self._last_zoom_pct = None
        self._dragging_box = False
        self.update()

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

    # -- Mouse Events --

    def _clamp_to_rect(self, pos: QPointF, rect: QRectF) -> QPointF:
        return QPointF(
            _clamp(pos.x(), rect.left(), rect.right()),
            _clamp(pos.y(), rect.top(), rect.bottom()),
        )

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            rect = self.displayed_pixmap_rect()
            pos = event.position()
            if rect.isValid() and rect.width() > 2.0:
                if self._split_enabled:
                    split_x = rect.left() + self._split_ratio * rect.width()
                    if abs(pos.x() - split_x) <= 12.0 and rect.top() <= pos.y() <= rect.bottom():
                        self._dragging_split = True
                        event.accept()
                        return

                if rect.contains(pos):
                    if self._mode == "pick_point":
                        norm = self.widget_to_capcut_norm(pos)
                        if norm is not None:
                            self._picked_point_norm = norm
                            self.update()
                            self.pointPicked.emit(norm[0], norm[1])
                            event.accept()
                            return
                    elif self._mode == "drag_zoom_box":
                        clamped = self._clamp_to_rect(pos, rect)
                        self._dragging_box = True
                        self._drag_start = clamped
                        self._drag_current = clamped
                        self.update()
                        event.accept()
                        return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        rect = self.displayed_pixmap_rect()
        pos = event.position()
        if self._dragging_split and rect.isValid() and rect.width() > 2.0:
            self._split_ratio = _clamp((pos.x() - rect.left()) / rect.width(), 0.02, 0.98)
            self.update()
            self.splitRatioChanged.emit(self._split_ratio)
            event.accept()
            return

        if self._dragging_box and self._mode == "drag_zoom_box" and rect.isValid():
            self._drag_current = self._clamp_to_rect(pos, rect)
            self.update()
            event.accept()
            return

        if self._split_enabled and rect.isValid() and rect.width() > 2.0:
            split_x = rect.left() + self._split_ratio * rect.width()
            if abs(pos.x() - split_x) <= 12.0 and rect.top() <= pos.y() <= rect.bottom():
                self.setCursor(Qt.CursorShape.SplitHCursor)
            elif self._mode in ("pick_point", "drag_zoom_box"):
                self.setCursor(Qt.CursorShape.CrossCursor)
            else:
                self.setCursor(Qt.CursorShape.ArrowCursor)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            if self._dragging_split:
                self._dragging_split = False
                event.accept()
                return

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
                            self.update()
                            self.zoomBoxPicked.emit(cx, cy, zoom_pct)
                            event.accept()
                            return
                self.update()
        super().mouseReleaseEvent(event)

    # -- Painting --

    def paintEvent(self, event: Any) -> None:
        super().paintEvent(event)

        rect = self.displayed_pixmap_rect()
        if not rect.isValid() or rect.width() <= 2.0 or rect.height() <= 2.0:
            return

        needs_overlay = (
            self._split_enabled
            or self._safe_zones
            or (self._mode == "pick_point" and self._picked_point_norm is not None)
            or (self._mode == "drag_zoom_box" and (self._dragging_box or self._last_zoom_box is not None))
        )
        if not needs_overlay:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        if self._split_enabled:
            self._paint_split_compare(painter, rect)
        if self._safe_zones:
            self._paint_safe_zones(painter, rect)
        if self._mode == "pick_point" and self._picked_point_norm is not None:
            self._paint_crosshair(painter, rect, self._picked_point_norm)
        if self._mode == "drag_zoom_box":
            self._paint_zoom_box(painter, rect)

        painter.end()

    def _paint_split_compare(self, painter: QPainter, rect: QRectF) -> None:
        split_x = rect.left() + self._split_ratio * rect.width()
        if self._compare_pixmap is not None and not self._compare_pixmap.isNull():
            painter.save()
            painter.setClipRect(QRectF(rect.left(), rect.top(), max(0.0, split_x - rect.left()), rect.height()))
            scaled = self._compare_pixmap.scaled(
                rect.size().toSize(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            painter.drawPixmap(rect.topLeft(), scaled)
            painter.restore()

        # Vertical wipe bar
        painter.setPen(QPen(QColor(ACCENT_CYAN), 2.0))
        painter.drawLine(QPointF(split_x, rect.top()), QPointF(split_x, rect.bottom()))

        # Centered drag handle
        cy = rect.center().y()
        painter.setBrush(QBrush(QColor(BG_BASE)))
        painter.setPen(QPen(QColor(ACCENT_CYAN), 1.8))
        painter.drawEllipse(QPointF(split_x, cy), 10.0, 10.0)
        painter.setPen(QPen(QColor(TEXT_PRIMARY), 1.4))
        painter.drawLine(QPointF(split_x - 4.0, cy), QPointF(split_x - 2.0, cy - 3.0))
        painter.drawLine(QPointF(split_x - 4.0, cy), QPointF(split_x - 2.0, cy + 3.0))
        painter.drawLine(QPointF(split_x + 4.0, cy), QPointF(split_x + 2.0, cy - 3.0))
        painter.drawLine(QPointF(split_x + 4.0, cy), QPointF(split_x + 2.0, cy + 3.0))

        # Before / After micro badges
        self._draw_pill(painter, QPointF(rect.left() + 8.0, rect.top() + 8.0), "BEFORE")
        self._draw_pill(painter, QPointF(rect.right() - 56.0, rect.top() + 8.0), "AFTER")

    def _paint_safe_zones(self, painter: QPainter, rect: QRectF) -> None:
        # Standard 9:16 vertical Reels / TikTok / Shorts safe margins
        safe = QRectF(
            rect.left() + rect.width() * 0.06,
            rect.top() + rect.height() * 0.14,
            rect.width() * 0.80,
            rect.height() * 0.64,
        )
        painter.save()
        # Subtle dim outside safe area
        outside = QPainterPath()
        outside.addRect(rect)
        inner = QPainterPath()
        inner.addRect(safe)
        painter.fillPath(outside.subtracted(inner), QColor(17, 19, 24, 72))

        pen = QPen(QColor(148, 163, 184, 175), 1.2, Qt.PenStyle.DashLine)
        painter.setPen(pen)
        painter.drawRect(safe)
        self._draw_pill(painter, QPointF(safe.left() + 4.0, safe.top() + 4.0), "9:16 SAFE")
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

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._cards: list[dict[str, str]] = []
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
        self._scroll.setFixedHeight(158)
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
        self._rebuild_deck()
        self.cardsChanged.emit()

    def get_cards(self) -> list[dict[str, str]]:
        return [dict(c) for c in self._cards]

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
            cf.setFixedSize(128, 142)
            cf.setStyleSheet(
                f"QFrame {{ background-color: {BG_CARD}; border: 1px solid {BORDER_DEFAULT}; border-radius: 8px; }}"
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
            cl.addWidget(thumb_btn)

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
    "PhotoDeckEditorWidget",
]
