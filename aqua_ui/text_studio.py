"""Dedicated Text & Unlimited Fonts Studio matching CapCut's Text Master Section.

Provides:
  - One-click '+ Add Default Text' and starter headline templates that drop directly onto
    the Timeline & Program Monitor preview and switch the Center Inspector into Text Mode.
  - Unlimited Fonts browser indexing all installed Windows fonts + on-demand Google Fonts API
    downloading & caching `.ttf` files into `_studio_cache/fonts/`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontDatabase
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

import font_catalog as fcat


class TextStudioPanel(QFrame):
    """Dedicated Text & Font Browser inside the Left Master Resource Panel."""

    addTextRequested = Signal(str, object)       # text_content, style_dict
    fontSelected = Signal(str, str)              # family_name, resolved_ttf_path

    STARTER_TEXT_CARDS: tuple[tuple[str, str, dict[str, Any]], ...] = (
        ("Default Text", "Add Title", {"font_size": 10.0, "color_hex": "#FFFFFF", "border_hex": "#0F0F0F", "y": 0.0}),
        ("Bold Hook", "TOP 3 REASONS", {"font_size": 13.0, "color_hex": "#FFD60A", "border_hex": "#0F0F0F", "y": 0.28}),
        ("Subtitle", "Clean subtitle line", {"font_size": 8.0, "color_hex": "#F8FAFC", "bg_hex": "#0F172A", "y": -0.58}),
        ("Cyan Glow", "NEON FOCUS", {"font_size": 11.5, "color_hex": "#38BDF8", "border_hex": "#0C4A6E", "y": 0.15}),
    )

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self._fonts_loaded = False

        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(8)

        # Quick Add Text bar
        input_row = QHBoxLayout()
        self.quick_text_edit = QLineEdit()
        self.quick_text_edit.setPlaceholderText("Enter text to add on video...")
        self.quick_text_edit.setText("New Text")
        input_row.addWidget(self.quick_text_edit, 1)

        self.add_default_btn = QPushButton("+ Add Text")
        self.add_default_btn.setObjectName("PrimaryBtn")
        self.add_default_btn.setToolTip("Add text at playhead onto Video Preview & Timeline")
        self.add_default_btn.clicked.connect(self._emit_default_text)
        input_row.addWidget(self.add_default_btn)
        lay.addLayout(input_row)

        # Quick starter text styles (1 card click -> drop onto preview + timeline)
        grid = QGridLayout()
        grid.setSpacing(6)
        for idx, (lbl, sample_txt, style_meta) in enumerate(self.STARTER_TEXT_CARDS):
            b = QPushButton(f"+ {lbl}\n\"{sample_txt}\"")
            b.setObjectName("AquaToolBtn")
            b.setMinimumHeight(44)
            b.clicked.connect(lambda _c=False, t=sample_txt, s=style_meta: self.addTextRequested.emit(t, dict(s)))
            grid.addWidget(b, idx // 2, idx % 2)
        lay.addLayout(grid)

        # Unlimited Fonts Browser (Google Fonts API + All Local System Fonts)
        f_hdr = QHBoxLayout()
        lbl_f = QLabel("Unlimited Fonts (System + Google API)")
        lbl_f.setStyleSheet("color: #E2E8F0; font-size: 11px; font-weight: 600;")
        f_hdr.addWidget(lbl_f, 1)
        self.font_count_lbl = QLabel("")
        self.font_count_lbl.setObjectName("AquaSpecTag")
        f_hdr.addWidget(self.font_count_lbl)
        lay.addLayout(f_hdr)

        flt_row = QHBoxLayout()
        self.font_search = QLineEdit()
        self.font_search.setPlaceholderText("Search or type any Google Font name...")
        self.font_search.setClearButtonEnabled(True)
        self.font_search.textChanged.connect(self._reload_fonts)
        flt_row.addWidget(self.font_search, 1)

        self.font_cat_combo = QComboBox()
        self.font_cat_combo.addItems(["All", "Display", "Sans", "Serif", "Handwriting", "Monospace", "Local"])
        self.font_cat_combo.currentTextChanged.connect(lambda _c: self._reload_fonts())
        flt_row.addWidget(self.font_cat_combo)
        lay.addLayout(flt_row)

        self.font_list = QListWidget()
        self.font_list.setMinimumHeight(140)
        self.font_list.itemClicked.connect(self._on_font_clicked)
        self.font_list.itemDoubleClicked.connect(self._on_font_clicked)
        lay.addWidget(self.font_list, 1)

        self.font_status_lbl = QLabel("Click any font to apply or download from Google Fonts.")
        self.font_status_lbl.setObjectName("Muted")
        self.font_status_lbl.setWordWrap(True)
        lay.addWidget(self.font_status_lbl)

        self._reload_fonts()

    def _emit_default_text(self) -> None:
        txt = self.quick_text_edit.text().strip() or "New Text"
        self.addTextRequested.emit(txt, {"font_size": 10.5, "color_hex": "#FFFFFF", "border_hex": "#0F0F0F", "y": 0.0})

    def _reload_fonts(self) -> None:
        items = fcat.list_all_fonts(self.font_search.text(), self.font_cat_combo.currentText())
        self.font_list.clear()
        self.font_count_lbl.setText(f"{len(items)} fonts")
        for entry in items[:160]:
            fam = entry["family"]
            cat = entry["category"]
            src = entry["source"]
            badge = "Ready" if entry.get("path") else "Cloud DL"
            it = QListWidgetItem(f"{fam}   [{cat} · {badge}]")
            it.setData(Qt.ItemDataRole.UserRole, entry)
            self.font_list.addItem(it)

    def _on_font_clicked(self, item: QListWidgetItem) -> None:
        entry = dict(item.data(Qt.ItemDataRole.UserRole) or {})
        fam = str(entry.get("family") or "")
        fp = str(entry.get("path") or "")
        if not fp or not Path(fp).exists():
            self.font_status_lbl.setText(f"Fetching '{fam}' from Google Fonts API...")
            dl = fcat.fetch_google_font_ttf(fam)
            if dl and dl.exists():
                fp = str(dl)
                entry["path"] = fp
                entry["source"] = "cached"
                item.setData(Qt.ItemDataRole.UserRole, entry)
                item.setText(f"{fam}   [{entry.get('category', 'Google')} · Ready]")
                try:
                    QFontDatabase.addApplicationFont(fp)
                except Exception:
                    pass
                self.font_status_lbl.setText(f"✓ Downloaded & applied '{fam}'")
            else:
                self.font_status_lbl.setText(f"Could not download '{fam}' (offline?); pick any Local font.")
                return
        else:
            try:
                QFontDatabase.addApplicationFont(fp)
            except Exception:
                pass
            self.font_status_lbl.setText(f"Selected font: {fam}")
        self.fontSelected.emit(fam, fp)
