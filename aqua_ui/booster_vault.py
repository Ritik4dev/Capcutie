"""AQUA PRO Left Docked AI Booster & Preset Vault matching Screenshots 1, 2, 3 & 4."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSlider,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from aqua_ui import StaggeredRevealOrchestrator
from aqua_ui.animations import (
    AcousticTickRulerSlider,
    ChromaticPrismPillButton,
    FrostedPerforatedToggle,
    PrismaticAIStatusCapsule,
    SmoothPanelTransitionStack,
    SmoothSectionSwitcher,
)
from aqua_ui.liquid_cards import ClipCutActionCard, LiquidPresetGridWidget, SFXWaveformCard
from aqua_ui.nle_dialogs import ProjectMediaBinWidget


class AIBoosterVaultPanel(QFrame):
    """6-tab AQUA PRO AI Booster dock wired cleanly to Coffee's real editing engines."""

    presetApplied = Signal(str)
    captionPresetApplied = Signal(str)
    autoTranscribeRequested = Signal()
    reelExtractRequested = Signal(str)
    sfxPlaceRequested = Signal(str)
    sfxHoverRequested = Signal(str)
    clipCutActionRequested = Signal(str)
    restyleVariationRequested = Signal(str, float)
    openLegacyToolRequested = Signal(str)
    toggleSettingChanged = Signal(str, bool)

    TAB_NAMES: tuple[str, ...] = (
        "Presets",
        "Reel Ripper",
        "Captions",
        "SFX",
        "Clip Cutting",
        "Refresh Style",
        "Media Bin",
    )

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("AquaGlassPanel")
        self._animator = StaggeredRevealOrchestrator(self)
        self._tab_buttons: list[QPushButton] = []
        self._sfx_cards: list[SFXWaveformCard] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Sliding Capsule Navigation Bar (hidden cleanly when hosted inside CapCutResourceBrowser)
        self._nav_wrap = QFrame(self)
        self._nav_wrap.setStyleSheet("border-bottom: 1px solid rgba(255,255,255,0.08); background: rgba(13,18,28,0.65); padding: 3px 6px;")
        nw_lay = QVBoxLayout(self._nav_wrap)
        nw_lay.setContentsMargins(6, 4, 6, 4)
        self.section_switcher = SmoothSectionSwitcher(self.TAB_NAMES, compact=True)
        self.section_switcher.sectionChanged.connect(lambda idx, _nm: self.set_tab(idx))
        nw_lay.addWidget(self.section_switcher)
        root.addWidget(self._nav_wrap)

        # Scrollable Page Stack with 220ms Smooth Fade Transition
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.stack = SmoothPanelTransitionStack(scroll)
        self.stack.addWidget(self._build_presets_tab())
        self.stack.addWidget(self._build_reel_ripper_tab())
        self.stack.addWidget(self._build_captions_tab())
        self.stack.addWidget(self._build_sfx_tab())
        self.stack.addWidget(self._build_clip_cutting_tab())
        self.stack.addWidget(self._build_refresh_style_tab())
        self.media_bin = ProjectMediaBinWidget(self)
        self.stack.addWidget(self.media_bin)
        scroll.setWidget(self.stack)
        root.addWidget(scroll, 1)

    def set_hosted_mode(self, hosted: bool) -> None:
        if hasattr(self, "_nav_wrap"):
            self._nav_wrap.setVisible(not hosted)

    def set_tab(self, idx: int) -> None:
        i = max(0, min(self.stack.count() - 1, int(idx)))
        self.stack.setCurrentIndex(i)
        if hasattr(self, "section_switcher"):
            self.section_switcher.set_active_index(i, animate=True, emit_signal=False)
        # Lightweight staggered card micro-reveal
        if i == 0:
            self._animator.animate_cards(self.preset_grid.cards(), stagger_ms=42)
        elif i == 2:
            self._animator.animate_cards(self.caption_grid.cards(), stagger_ms=42)
        elif i == 3:
            self._animator.animate_cards(self._sfx_cards[:6], stagger_ms=36)
        elif i == 4:
            self._animator.animate_cards(self._clip_cut_cards, stagger_ms=42)
        elif i == 5:
            self._animator.animate_cards(self.restyle_grid.cards(), stagger_ms=42)

    # ------------------------------------------------------------------
    # Tab 1: Presets (Screenshot 1 & 3)
    # ------------------------------------------------------------------

    def _build_presets_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(10)

        lbl = QLabel("Presets")
        lbl.setStyleSheet("color: #CBD5E1; font-weight: 600; font-size: 12px;")
        lay.addWidget(lbl)

        self.preset_grid = LiquidPresetGridWidget(
            [
                {"id": "cinematic-teal", "title": "Cinematic Teal", "subtitle": "Cool contrast grade", "thumb_kind": "cinematic_teal"},
                {"id": "deep-ocean", "title": "Deep Ocean", "subtitle": "Balanced teal/navy", "thumb_kind": "deep_ocean", "active": True, "badge": "ACTIVE"},
                {"id": "golden-horizon", "title": "Golden Horizon", "subtitle": "Warm amber grade", "thumb_kind": "golden_horizon"},
                {"id": "liquid-drift", "title": "Liquid Drift", "subtitle": "Smooth motion ramp", "thumb_kind": "liquid_drift"},
            ]
        )
        self.preset_grid.applyRequested.connect(self.presetApplied.emit)
        lay.addWidget(self.preset_grid)

        lay.addStretch(1)

        qm_box = QFrame()
        qm_box.setStyleSheet("background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); border-radius: 8px;")
        ql = QVBoxLayout(qm_box)
        ql.setContentsMargins(10, 8, 10, 8)
        ql.setSpacing(6)
        ql_title = QLabel("Quick Match Presets")
        ql_title.setStyleSheet("color: #E2E8F0; font-weight: 600;")
        ql.addWidget(ql_title)

        self.chk_beat_sync = FrostedPerforatedToggle("Beat-Sync (128 BPM)")
        self.chk_beat_sync.toggled.connect(lambda c: self.toggleSettingChanged.emit("beat_sync", c))
        self.chk_style_ingest = FrostedPerforatedToggle("Style Ingestion")
        self.chk_style_ingest.toggled.connect(lambda c: self.toggleSettingChanged.emit("style_ingestion", c))
        ql.addWidget(self.chk_beat_sync)
        ql.addWidget(self.chk_style_ingest)
        lay.addWidget(qm_box)
        return w

    # ------------------------------------------------------------------
    # Tab 2: Reel Ripper (Screenshot 4 top)
    # ------------------------------------------------------------------

    def _build_reel_ripper_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(8)

        lbl = QLabel("Reel Ripper • Extract from Reel")
        lbl.setStyleSheet("color: #E2E8F0; font-weight: 600; font-size: 12px;")
        lay.addWidget(lbl)

        url_row = QHBoxLayout()
        self.reel_url_edit = QLineEdit()
        self.reel_url_edit.setPlaceholderText("instagram.com/reel/... or local path")
        self.reel_extract_btn = ChromaticPrismPillButton("Extract Style")
        self.reel_extract_btn.clicked.connect(lambda: self.reelExtractRequested.emit(self.reel_url_edit.text().strip()))
        url_row.addWidget(self.reel_url_edit, 1)
        url_row.addWidget(self.reel_extract_btn)
        lay.addLayout(url_row)

        self.reel_status_capsule = PrismaticAIStatusCapsule("Ready")
        lay.addWidget(self.reel_status_capsule)

        src_hdr = QLabel("Reel Breakdown")
        src_hdr.setObjectName("Muted")
        lay.addWidget(src_hdr)

        mid = QHBoxLayout()
        self.reel_thumb = QLabel("No reel loaded")
        self.reel_thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.reel_thumb.setFixedSize(96, 150)
        self.reel_thumb.setStyleSheet(
            "background: rgba(15, 23, 42, 0.85); "
            "border: 1px solid rgba(56, 189, 248, 0.35); border-radius: 8px; color: #94A3B8; font-size: 10px;"
        )
        mid.addWidget(self.reel_thumb)

        bk_col = QVBoxLayout()
        bk_col.setSpacing(6)
        self.breakdown_labels: list[QLabel] = []
        for title, sub in (
            ("Color Profile", "Analyzed on extract"),
            ("Audio & Beats", "Detected on extract"),
            ("Caption Style", "Parsed on extract"),
            ("Speed Curve", "Measured on extract"),
        ):
            card = QFrame()
            card.setStyleSheet("background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.10); border-radius: 7px; padding: 4px;")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(6, 4, 6, 4)
            cl.setSpacing(1)
            t = QLabel(title)
            t.setStyleSheet("color: #F8FAFC; font-weight: 600; font-size: 10px;")
            s = QLabel(sub)
            s.setStyleSheet("color: #38BDF8; font-size: 9px;")
            cl.addWidget(t)
            cl.addWidget(s)
            self.breakdown_labels.append(t)
            bk_col.addWidget(card)
        mid.addLayout(bk_col, 1)
        lay.addLayout(mid)
        lay.addStretch(1)
        return w

    def set_reel_breakdown(self, lines: list[str]) -> None:
        for lbl, txt in zip(self.breakdown_labels, lines):
            lbl.setText(txt)

    # ------------------------------------------------------------------
    # Tab 3: Captions (Screenshot 2 State 01)
    # ------------------------------------------------------------------

    def _build_captions_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(8)

        lbl = QLabel("Captions & Typography")
        lbl.setStyleSheet("color: #E2E8F0; font-weight: 600; font-size: 12px;")
        lay.addWidget(lbl)

        self.caption_grid = LiquidPresetGridWidget(
            [
                {"id": "TS: Clean Pop", "title": "Kinetic Pop", "subtitle": "Dynamic word punch", "thumb_kind": "caption_kinetic", "caption_sample": "HELL YES!", "active": True, "badge": "ACTIVE"},
                {"id": "Hormozi Gold", "title": "Documentary Serif", "subtitle": "Editorial serif", "thumb_kind": "caption_serif", "caption_sample": "The shoreline shifted..."},
                {"id": "Cyber Cyan Glow", "title": "Neon Karaoke", "subtitle": "Glowing stroke", "thumb_kind": "caption_neon", "caption_sample": "RIDING THE SWELL"},
                {"id": "Minimal Slate", "title": "Minimal Glass", "subtitle": "Lower-third pill", "thumb_kind": "caption_glass", "caption_sample": "SURFING TEAL COAST"},
            ]
        )
        self.caption_grid.applyRequested.connect(self.captionPresetApplied.emit)
        lay.addWidget(self.caption_grid)

        cap_act_row = QHBoxLayout()
        cap_act_row.setSpacing(6)
        trans_btn = QPushButton("Auto-Transcribe (Whisper)")
        trans_btn.setObjectName("AquaToolBtn")
        trans_btn.clicked.connect(self.autoTranscribeRequested.emit)
        cap_act_row.addWidget(trans_btn, 1)
        ts_full_btn = QPushButton("TS Captions Studio →")
        ts_full_btn.setObjectName("AquaToolBtn")
        ts_full_btn.clicked.connect(lambda: self.openLegacyToolRequested.emit("tscaps"))
        cap_act_row.addWidget(ts_full_btn)
        lay.addLayout(cap_act_row)

        self.chk_word_hl = FrostedPerforatedToggle("Word-by-Word Highlight", checked=True)
        lay.addWidget(self.chk_word_hl)

        lang_row = QHBoxLayout()
        lang_row.addWidget(QLabel("Language:"))
        self.lang_combo = QComboBox()
        self.lang_combo.addItems(["English (US) • Auto", "Hindi / Hinglish", "Auto-Detect"])
        lang_row.addWidget(self.lang_combo, 1)
        lay.addLayout(lang_row)
        lay.addStretch(1)
        return w

    # ------------------------------------------------------------------
    # Tab 4: SFX Vault (Screenshot 2 State 02)
    # ------------------------------------------------------------------

    def _build_sfx_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(8)

        lbl = QLabel("Sound FX (SFX) Vault")
        lbl.setStyleSheet("color: #E2E8F0; font-weight: 600; font-size: 12px;")
        lay.addWidget(lbl)

        self._sfx_list_lay = QVBoxLayout()
        self._sfx_list_lay.setSpacing(8)
        lay.addLayout(self._sfx_list_lay)
        self.populate_sfx_cards(
            [
                {"sound_id": "whoosh-riser", "title": "Whoosh & Riser", "subtitle": "Dynamic transition sweep • 2.4s", "active": False},
                {"sound_id": "sub-bass-drop", "title": "Sub Bass Drop", "subtitle": "Impact beat drop • 32Hz • 3.1s", "active": True},
                {"sound_id": "foley-ambience", "title": "Foley Ambience", "subtitle": "Crashing wave foley • 8.5s", "active": False},
                {"sound_id": "camera-shutter", "title": "Camera Shutter", "subtitle": "Fast cut transient • 0.6s", "active": False},
            ]
        )

        self.chk_duck_sfx = FrostedPerforatedToggle("Auto-Ducking SFX", checked=True)
        self.chk_beat_sfx = FrostedPerforatedToggle("Beat-Sync Trigger", checked=True)
        lay.addWidget(self.chk_duck_sfx)
        lay.addWidget(self.chk_beat_sfx)

        self.sfx_search = QLineEdit()
        self.sfx_search.setPlaceholderText("Search sound effects...")
        self.sfx_search.textChanged.connect(self._filter_sfx_cards)
        lay.addWidget(self.sfx_search)
        sfx_full_btn = QPushButton("Open Full Sound Library & Foley Folders →")
        sfx_full_btn.setObjectName("AquaToolBtn")
        sfx_full_btn.clicked.connect(lambda: self.openLegacyToolRequested.emit("sfx"))
        lay.addWidget(sfx_full_btn)
        lay.addStretch(1)
        return w

    def populate_sfx_cards(self, items: list[dict[str, Any]]) -> None:
        while self._sfx_list_lay.count():
            it = self._sfx_list_lay.takeAt(0)
            if it.widget() is not None:
                it.widget().deleteLater()
        self._sfx_cards.clear()
        for idx, spec in enumerate(items[:8]):
            c = SFXWaveformCard(
                sound_id=str(spec.get("sound_id") or spec.get("id") or f"sfx_{idx}"),
                title=str(spec.get("title") or spec.get("name") or "SFX"),
                subtitle=str(spec.get("subtitle") or spec.get("category") or "Transient SFX"),
                peaks=spec.get("peaks"),
                active=bool(spec.get("active", idx == 1)),
            )
            c.selected.connect(self._on_sfx_selected)
            c.dragToTimelineRequested.connect(self.sfxPlaceRequested.emit)
            c.hoverAuditionRequested.connect(self.sfxHoverRequested.emit)
            self._sfx_cards.append(c)
            self._sfx_list_lay.addWidget(c)

    def _on_sfx_selected(self, sound_id: str) -> None:
        for c in self._sfx_cards:
            c.set_active(c.sound_id == sound_id)

    def _filter_sfx_cards(self, text: str) -> None:
        q = text.strip().lower()
        for c in self._sfx_cards:
            c.setVisible(not q or q in c.title.lower() or q in c.subtitle.lower())

    # ------------------------------------------------------------------
    # Tab 5: Clip Cutting (Screenshot 2 State 03)
    # ------------------------------------------------------------------

    def _build_clip_cutting_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(8)

        lbl = QLabel("Clip Cutting & Slicing")
        lbl.setStyleSheet("color: #E2E8F0; font-weight: 600; font-size: 12px;")
        lay.addWidget(lbl)

        self._clip_cut_cards: list[ClipCutActionCard] = []
        specs = (
            ("silence_remover", "AI Silence Remover", "Auto-cuts dead air & pauses", "Run Silence Remover", "silence", False),
            ("beat_slicer", "Beat-Cut 128 BPM Auto-Slicer", "Chop clips to musical rhythm", "Slice on Beats", "beat", True),
            ("hook_finder", "Hook Finder", "Extract high-retention moments", "Find Hooks", "heatmap", False),
            ("broll_insert", "B-Roll Auto-Inserter", "Insert overlays from assets", "Auto-Insert B-Roll", "broll", False),
        )
        for aid, title, sub, btn, viz, act in specs:
            card = ClipCutActionCard(aid, title, sub, btn, viz, active=act)
            card.triggered.connect(lambda x, cid=aid: self._on_cut_card_clicked(cid))
            self._clip_cut_cards.append(card)
            lay.addWidget(card)

        self.chk_ripple_tl = FrostedPerforatedToggle("Ripple Edit Timeline", checked=True)
        lay.addWidget(self.chk_ripple_tl)
        self.min_clip_ruler = AcousticTickRulerSlider("Min Clip Length (0.1s)", minimum=2, maximum=30, value=8, suffix="ds")
        lay.addWidget(self.min_clip_ruler)
        lay.addStretch(1)
        return w

    def _on_cut_card_clicked(self, action_id: str) -> None:
        for c in self._clip_cut_cards:
            c.set_active(c.action_id == action_id)
        self.clipCutActionRequested.emit(action_id)

    # ------------------------------------------------------------------
    # Tab 6: Refresh Style (Screenshot 4 lower left)
    # ------------------------------------------------------------------

    def _build_refresh_style_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(8)

        lbl = QLabel("Refresh Style • 1-Click Variations")
        lbl.setStyleSheet("color: #E2E8F0; font-weight: 600; font-size: 12px;")
        lay.addWidget(lbl)

        self.restyle_grid = LiquidPresetGridWidget(
            [
                {"id": "remix_palette", "title": "Remix Palette 🎨", "subtitle": "Swap color grading & LUTs", "thumb_kind": "cinematic_teal", "button": "Select", "active": True, "badge": "READY"},
                {"id": "swap_pacing", "title": "Swap Pacing ⚡", "subtitle": "Re-sync cuts to 128 BPM", "thumb_kind": "golden_horizon", "button": "Select"},
                {"id": "alt_font", "title": "Alternate Font 🖌️", "subtitle": "Kinetic subtitle styles", "thumb_kind": "caption_serif", "button": "Select"},
                {"id": "kinetic_motion", "title": "Kinetic Motion 🌊", "subtitle": "Update transitions & ramps", "thumb_kind": "liquid_drift", "button": "Select"},
            ]
        )
        lay.addWidget(self.restyle_grid)

        self.apply_restyle_btn = ChromaticPrismPillButton("Apply Restyle →")
        self.apply_restyle_btn.clicked.connect(
            lambda: self.restyleVariationRequested.emit(self.restyle_grid.active_id() or "remix_palette", self.blend_slider.value() / 100.0)
        )
        lay.addWidget(self.apply_restyle_btn)

        self.blend_slider = AcousticTickRulerSlider("Blend Intensity", minimum=0, maximum=100, value=84, suffix="%")
        lay.addWidget(self.blend_slider)
        lay.addStretch(1)
        return w
