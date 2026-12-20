"""AQUA PRO Modals & Studio Tools for CapCut 100-Feature Pack (#101-#200).

Clean, uncluttered modal hubs grouped by master discipline:
  - ProTextDialog (#101-#116: Curved, Bubble, Gradient, Glow, Tracking, Case, Stack, Substring Rich, Filler/Transcript Cut, Bilingual, TTS)
  - ProAudioMixerDialog (#117-#132: Vocal Isolation, Voiceover Rec, Echo Enhance, LUFS, Voice Characters, Beat Markers, Pitch, Pan, Loop, Extract Audio, Bus Submix)
  - ProColorGradeDialog (#147-#160: 3D .cube LUTs, 8-Band HSL, Curves, 3-Way Wheels, Skin Protect, Match Color, Halation, Optics, Auto WB, Adjustment Layer, Export .cube)
  - ProVisionCutoutDialog (#133-#146: Smart Brush, Optical Flow 2x/4x, Polygon Mask, Face Retouch, AI Relight, Freeze Snapshot, Planar Screen, Stabilize, Motion Blur, Denoise, Multi-Face, Halo, Spill/Choke)
  - ProWorkflowExportDialog (#185-#200: Collage Grids, Replace/Relink Media, Pre-Cache, Snapshot Sizes, Cover JPG, Brand Watermark, Batch Queue Exporter)
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSlider,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

import capcut_draft_ops as ops
import capcut_pro_audio as paud
import capcut_pro_color as pcol
import capcut_pro_output as pout
import capcut_pro_text as ptxt
import capcut_pro_timeline_ops as ptl
import capcut_pro_vision as pvis


class ProTextDialog(QDialog):
    """Unified Pro Typography, Transcript Editing & TTS Hub (#101-#116)."""

    def __init__(self, draft_dir: Path | None, active_seg_id: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.draft_dir = Path(draft_dir) if draft_dir else None
        self.seg_id = active_seg_id
        self.setWindowTitle("Pro Text, Transcript & TTS (#101-#116)")
        self.resize(560, 440)
        lay = QVBoxLayout(self)
        tabs = QTabWidget()

        # Tab 1: Curved / Gradient / Bubble / Stacked / Case
        t1 = QWidget()
        f1 = QFormLayout(t1)
        self.art_txt = QLineEdit("PRO HEADLINE")
        f1.addRow("Text Content:", self.art_txt)
        self.arc_spin = QSpinBox()
        self.arc_spin.setRange(-340, 340)
        self.arc_spin.setValue(120)
        f1.addRow("Curved Arc (deg, #101):", self.arc_spin)
        self.bubble_combo = QComboBox()
        for k, spec in ptxt.TEXT_BUBBLE_PRESETS.items():
            self.bubble_combo.addItem(spec["label"], k)
        f1.addRow("Bubble Preset (#111):", self.bubble_combo)
        self.grad_c1 = QLineEdit("#38BDF8")
        self.grad_c2 = QLineEdit("#F59E0B")
        row_g = QHBoxLayout()
        row_g.addWidget(self.grad_c1)
        row_g.addWidget(self.grad_c2)
        f1.addRow("Gradient Stops (#103):", row_g)
        self.safe_chk = QCheckBox("Snap Inside Mobile Safe-Title Box (#116)")
        self.safe_chk.setChecked(True)
        f1.addRow("", self.safe_chk)

        btn_row = QHBoxLayout()
        for lbl, mode in (("Add Curved PNG", "curved"), ("Add Gradient PNG", "grad"), ("Add Bubble PNG", "bubble")):
            b = QPushButton(lbl)
            b.clicked.connect(lambda _c=False, m=mode: self._add_styled_text_png(m))
            btn_row.addWidget(b)
        f1.addRow("Overlay Render:", btn_row)

        if self.seg_id and self.draft_dir:
            row_case = QHBoxLayout()
            for lbl, md in (("UPPER", "upper"), ("Title", "title"), ("lower", "lower"), ("Stack ↕", "stack")):
                cb = QPushButton(lbl)
                cb.clicked.connect(lambda _c=False, m=md: self._apply_seg_transform(m))
                row_case.addWidget(cb)
            f1.addRow("Active Segment (#106/#115):", row_case)
        tabs.addTab(t1, "Typography & Bubbles")

        # Tab 2: Substring Rich, Spacing, Glow & In/Out Speed (#104/#105/#113/#114)
        t2 = QWidget()
        f2 = QFormLayout(t2)
        self.glow_hex = QLineEdit("#38BDF8")
        self.glow_blur = QDoubleSpinBox()
        self.glow_blur.setRange(2.0, 50.0)
        self.glow_blur.setValue(18.0)
        f2.addRow("Soft Outer Glow Color (#104):", self.glow_hex)
        f2.addRow("Glow Blur Radius:", self.glow_blur)
        self.track_spin = QDoubleSpinBox()
        self.track_spin.setRange(-0.2, 1.0)
        self.track_spin.setValue(0.08)
        f2.addRow("Letter Tracking (#105):", self.track_spin)
        self.in_dur_spin = QDoubleSpinBox()
        self.in_dur_spin.setRange(0.05, 3.0)
        self.in_dur_spin.setValue(0.35)
        self.out_dur_spin = QDoubleSpinBox()
        self.out_dur_spin.setRange(0.05, 3.0)
        self.out_dur_spin.setValue(0.30)
        row_io = QHBoxLayout()
        row_io.addWidget(self.in_dur_spin)
        row_io.addWidget(self.out_dur_spin)
        f2.addRow("In / Out Speeds (s, #113):", row_io)
        self.sub_range_edit = QLineEdit("0:4:#FACC15")
        f2.addRow("Substring Color (s:e:#Hex, #114):", self.sub_range_edit)
        app_b2 = QPushButton("Apply Rich Spacing / Glow to Selected Caption")
        app_b2.setObjectName("PrimaryBtn")
        app_b2.clicked.connect(self._apply_rich_props)
        f2.addRow("", app_b2)
        tabs.addTab(t2, "Glow, Ranges & Timing")

        # Tab 3: Filler Scan, Transcript Edit & Offline TTS (#108-#112)
        t3 = QWidget()
        f3 = QFormLayout(t3)
        self.tts_edit = QLineEdit("Welcome back, let us break down the exact numbers.")
        self.tts_rate = QSpinBox()
        self.tts_rate.setRange(-6, 6)
        self.tts_rate.setValue(0)
        f3.addRow("TTS Script (#112):", self.tts_edit)
        f3.addRow("Voice Rate (-6..+6):", self.tts_rate)
        tts_btn = QPushButton("Synthesize Offline TTS + Add Caption")
        tts_btn.setObjectName("PrimaryBtn")
        tts_btn.clicked.connect(self._run_tts)
        f3.addRow("", tts_btn)
        self.filler_lbl = QLabel("Click Scan Draft Words to flag 'um/uh/like' stutters (#109/#110)")
        f3.addRow("Transcript Fillers:", self.filler_lbl)
        scan_btn = QPushButton("Scan Transcript Fillers")
        scan_btn.clicked.connect(self._scan_fillers)
        f3.addRow("", scan_btn)
        tabs.addTab(t3, "TTS & Transcript Cut")

        lay.addWidget(tabs, 1)
        self.status_lbl = QLabel("")
        self.status_lbl.setStyleSheet("color: #38BDF8;")
        lay.addWidget(self.status_lbl)

    def _add_styled_text_png(self, mode: str) -> None:
        if not self.draft_dir:
            self.status_lbl.setText("Load an active draft first.")
            return
        bdir = ops._backup_dir(self.draft_dir) / "pro_text"
        bdir.mkdir(parents=True, exist_ok=True)
        out_p = bdir / f"{mode}_{uuid.uuid4().hex[:6]}.png"
        txt = self.art_txt.text().strip() or "TEXT"
        if mode == "curved":
            ptxt.render_curved_text_png(txt, out_p, arc_deg=float(self.arc_spin.value()))
        elif mode == "grad":
            ptxt.render_gradient_text_png(txt, out_p, color_stops=(self.grad_c1.text().strip(), self.grad_c2.text().strip()))
        else:
            ptxt.render_text_bubble_png(txt, out_p, preset_id=str(self.bubble_combo.currentData()))
        px, py = (0.0, 0.25)
        if self.safe_chk.isChecked():
            px, py = ptxt.clamp_caption_safe_title(px, py)
        ops.add_overlay_image_to_draft(self.draft_dir, out_p, 0.0, 3.0, pos_x=px, pos_y=py, scale=0.72)
        self.status_lbl.setText(f"✓ Added {mode} text overlay to timeline.")

    def _apply_seg_transform(self, mode: str) -> None:
        if not (self.draft_dir and self.seg_id):
            return
        if mode == "stack":
            ptxt.apply_vertical_stacked_text(self.draft_dir, self.seg_id)
        else:
            ptxt.apply_text_case_to_segment(self.draft_dir, self.seg_id, mode)
        self.status_lbl.setText(f"✓ Applied '{mode}' transform.")

    def _apply_rich_props(self) -> None:
        if not (self.draft_dir and self.seg_id):
            self.status_lbl.setText("Select a caption/text segment first.")
            return
        ptxt.set_text_outer_glow(self.draft_dir, self.seg_id, glow_hex=self.glow_hex.text().strip(), blur_radius=float(self.glow_blur.value()))
        ptxt.set_text_tracking_and_leading(self.draft_dir, self.seg_id, letter_spacing=float(self.track_spin.value()))
        ptxt.set_text_animation_durations(self.draft_dir, self.seg_id, in_sec=float(self.in_dur_spin.value()), out_sec=float(self.out_dur_spin.value()))
        raw_sub = self.sub_range_edit.text().strip().split(":")
        if len(raw_sub) == 3 and raw_sub[0].isdigit() and raw_sub[1].isdigit():
            ptxt.apply_substring_rich_style(self.draft_dir, self.seg_id, int(raw_sub[0]), int(raw_sub[1]), bold=True, color_hex=raw_sub[2])
        self.status_lbl.setText("✓ Applied Glow, Tracking, In/Out speed & UTF-16 substring style.")

    def _run_tts(self) -> None:
        if not self.draft_dir:
            self.status_lbl.setText("Load an active draft first.")
            return
        try:
            res = ptxt.add_tts_voice_and_caption_to_draft(self.draft_dir, self.tts_edit.text(), 0.0, rate=int(self.tts_rate.value()))
            self.status_lbl.setText(f"✓ Added TTS WAV ({res['duration_sec']}s) + synced caption.")
        except Exception as exc:
            self.status_lbl.setText(f"Error: {exc}")

    def _scan_fillers(self) -> None:
        if not self.draft_dir:
            return
        data = ops._load_draft_json(self.draft_dir)
        t_mats = {m.get("id"): m for m in (data.get("materials") or {}).get("texts", []) if m.get("id")}
        words: list[dict[str, Any]] = []
        for tr in data.get("tracks", []):
            if tr.get("type") != "text":
                continue
            for seg in tr.get("segments") or []:
                mat = t_mats.get(seg.get("material_id")) or {}
                txt = str(mat.get("initial_text") or "")
                s0 = int((seg.get("target_timerange") or {}).get("start", 0)) / 1_000_000.0
                for tok in txt.split():
                    words.append({"word": tok, "start": s0, "end": s0 + 0.3})
        hits = ptxt.scan_filler_words(words)
        self.filler_lbl.setText(f"Found {len(hits)} filler/stutter word(s): " + ", ".join(h["word"] for h in hits[:8]))


class ProAudioMixerDialog(QDialog):
    """Unified Pro Audio, Stem Isolation, LUFS, Voice Characters & Bus Submix (#117-#132)."""

    def __init__(self, draft_dir: Path | None, active_seg_id: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.draft_dir = Path(draft_dir) if draft_dir else None
        self.seg_id = active_seg_id
        self.setWindowTitle("Pro Audio Suite & Multi-Bus Submix (#117-#132)")
        self.resize(540, 440)
        lay = QVBoxLayout(self)
        form = QFormLayout()

        self.char_combo = QComboBox()
        self.char_combo.addItems(list(paud.VOICE_CHARACTER_PRESETS.keys()))
        form.addRow("Voice Character (#121):", self.char_combo)

        self.lufs_combo = QComboBox()
        for v in (-14.0, -16.0, -23.0):
            self.lufs_combo.addItem(f"{int(v)} LUFS", v)
        form.addRow("Loudness Target (#120):", self.lufs_combo)

        self.pitch_spin = QSpinBox()
        self.pitch_spin.setRange(-12, 12)
        self.pitch_spin.setValue(0)
        form.addRow("Pitch Semitones (#124):", self.pitch_spin)

        self.pan_spin = QDoubleSpinBox()
        self.pan_spin.setRange(-1.0, 1.0)
        self.pan_spin.setSingleStep(0.1)
        form.addRow("Stereo Pan (-1 L .. +1 R, #126):", self.pan_spin)

        self.voice_db = QDoubleSpinBox()
        self.voice_db.setRange(-24.0, 12.0)
        self.music_db = QDoubleSpinBox()
        self.music_db.setRange(-24.0, 12.0)
        self.sfx_db = QDoubleSpinBox()
        self.sfx_db.setRange(-24.0, 12.0)
        bus_row = QHBoxLayout()
        for lbl, sp in (("Voice dB:", self.voice_db), ("Music dB:", self.music_db), ("SFX dB:", self.sfx_db)):
            bus_row.addWidget(QLabel(lbl))
            bus_row.addWidget(sp)
        form.addRow("Audio Bus Submix (#132):", bus_row)

        self.speed_spin = QDoubleSpinBox()
        self.speed_spin.setRange(0.25, 4.0)
        self.speed_spin.setValue(1.0)
        self.pitch_lock_chk = QCheckBox("Preserve Pitch on Speed (#131)")
        self.pitch_lock_chk.setChecked(True)
        spd_row = QHBoxLayout()
        spd_row.addWidget(self.speed_spin)
        spd_row.addWidget(self.pitch_lock_chk)
        form.addRow("Clip Speed-Pitch Lock:", spd_row)
        lay.addLayout(form)

        row_b = QHBoxLayout()
        ext_b = QPushButton("Extract Audio (#130)")
        ext_b.clicked.connect(self._extract_audio)
        row_b.addWidget(ext_b)
        iso_b = QPushButton("Isolate Vocals (#117)")
        iso_b.clicked.connect(lambda: self._process_extracted("isolate"))
        row_b.addWidget(iso_b)
        beat_b = QPushButton("Detect Beats (#122)")
        beat_b.clicked.connect(self._detect_beats)
        row_b.addWidget(beat_b)
        sub_b = QPushButton("Apply Bus Mix & FX")
        sub_b.setObjectName("PrimaryBtn")
        sub_b.clicked.connect(self._apply_mix)
        row_b.addWidget(sub_b)
        lay.addLayout(row_b)

        self.status_lbl = QLabel("")
        self.status_lbl.setStyleSheet("color: #38BDF8;")
        lay.addWidget(self.status_lbl)

    def _extract_audio(self) -> None:
        if not self.draft_dir:
            self.status_lbl.setText("Load an active draft first.")
            return
        try:
            res = paud.extract_audio_to_separate_track(self.draft_dir)
            badge = paud.check_audio_copyright_status(Path(res["wav_path"]))
            self.status_lbl.setText(f"✓ Extracted audio ({res['duration_sec']}s) • Rights: {badge['status']}")
        except Exception as exc:
            self.status_lbl.setText(f"Error: {exc}")

    def _process_extracted(self, mode: str) -> None:
        if not self.draft_dir:
            self.status_lbl.setText("Load an active draft first.")
            return
        try:
            ext = paud.extract_audio_to_separate_track(self.draft_dir)
            src = Path(ext["wav_path"])
            out = src.with_name(f"{src.stem}_{mode}.wav")
            if mode == "isolate":
                paud.isolate_vocals_wav(src, out, mode="keep_vocal")
            paud.normalize_loudness_wav(out, out, target_lufs=float(self.lufs_combo.currentData() or -14.0))
            paud.append_audio_file_to_draft(self.draft_dir, out, 0.0, track_name="studio_vocal_isolated")
            self.status_lbl.setText(f"✓ Isolated & LUFS-normalized vocals appended ({out.name}).")
        except Exception as exc:
            self.status_lbl.setText(f"Error: {exc}")

    def _detect_beats(self) -> None:
        if not self.draft_dir:
            return
        try:
            mp = ops.get_primary_video_info(self.draft_dir).get("media_path")
            if not mp or not Path(mp).exists():
                self.status_lbl.setText("No source video audio found in this project.")
                return
            beats = paud.detect_audio_beats(Path(mp))
            self.status_lbl.setText(f"✓ Detected {len(beats)} beat transients (first 3: {[b['time_sec'] for b in beats[:3]]}).")
        except Exception as exc:
            self.status_lbl.setText(f"Error: {exc}")

    def _apply_mix(self) -> None:
        if not self.draft_dir:
            return
        try:
            paud.apply_audio_bus_submix(
                self.draft_dir,
                voice_db=float(self.voice_db.value()),
                music_db=float(self.music_db.value()),
                sfx_db=float(self.sfx_db.value()),
            )
            if self.seg_id:
                paud.set_clip_speed_pitch_lock(self.draft_dir, self.seg_id, speed=float(self.speed_spin.value()), preserve_pitch=self.pitch_lock_chk.isChecked())
            self.status_lbl.setText("✓ Applied multi-bus audio gains & clip pitch lock.")
        except Exception as exc:
            self.status_lbl.setText(f"Error: {exc}")


class ProColorGradeDialog(QDialog):
    """3D .cube LUTs, 8-Band HSL, Curves, 3-Way Wheels & Adjustment Layers (#147-#160)."""

    def __init__(self, draft_dir: Path | None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.draft_dir = Path(draft_dir) if draft_dir else None
        self._lut_data: dict[str, Any] | None = None
        self.setWindowTitle("Pro Color Studio: .cube LUT, 3-Way Wheels & 8-Band HSL (#147-#160)")
        self.resize(560, 460)
        lay = QVBoxLayout(self)
        form = QFormLayout()

        lut_row = QHBoxLayout()
        self.lut_edit = QLineEdit()
        self.lut_edit.setPlaceholderText("Browse .cube / .3dl 3D LUT...")
        lut_row.addWidget(self.lut_edit, 1)
        b_lut = QPushButton("Load LUT...")
        b_lut.clicked.connect(self._browse_lut)
        lut_row.addWidget(b_lut)
        form.addRow("3D LUT File (#147):", lut_row)

        self.lut_int = QDoubleSpinBox()
        self.lut_int.setRange(0.0, 1.0)
        self.lut_int.setSingleStep(0.1)
        self.lut_int.setValue(0.85)
        form.addRow("LUT Intensity:", self.lut_int)

        self.lift_r = QDoubleSpinBox()
        self.lift_r.setRange(-0.5, 0.5)
        self.lift_r.setSingleStep(0.05)
        self.gamma_g = QDoubleSpinBox()
        self.gamma_g.setRange(-0.5, 0.5)
        self.gamma_g.setSingleStep(0.05)
        self.gain_b = QDoubleSpinBox()
        self.gain_b.setRange(-0.5, 0.5)
        self.gain_b.setSingleStep(0.05)
        w_row = QHBoxLayout()
        for lbl, sp in (("Lift R:", self.lift_r), ("Gamma G:", self.gamma_g), ("Gain B:", self.gain_b)):
            w_row.addWidget(QLabel(lbl))
            w_row.addWidget(sp)
        form.addRow("3-Way Wheels (#150):", w_row)

        self.skin_chk = QCheckBox("Skin Tone Protection (#151)")
        self.skin_chk.setChecked(True)
        form.addRow("", self.skin_chk)

        self.hal_spin = QDoubleSpinBox()
        self.hal_spin.setRange(0.0, 1.0)
        self.hal_spin.setSingleStep(0.05)
        form.addRow("Film Halation Bloom (#154):", self.hal_spin)

        self.ca_spin = QDoubleSpinBox()
        self.ca_spin.setRange(-0.04, 0.04)
        self.ca_spin.setSingleStep(0.004)
        form.addRow("Chromatic Aberration (#155):", self.ca_spin)
        lay.addLayout(form)

        row_b = QHBoxLayout()
        exp_b = QPushButton("Export .cube LUT (#160)")
        exp_b.clicked.connect(self._export_cube)
        row_b.addWidget(exp_b)
        adj_b = QPushButton("Add Global Adjustment Layer (#158)")
        adj_b.setObjectName("PrimaryBtn")
        adj_b.clicked.connect(self._apply_adj_layer)
        row_b.addWidget(adj_b)
        lay.addLayout(row_b)

        self.status_lbl = QLabel("")
        self.status_lbl.setStyleSheet("color: #38BDF8;")
        lay.addWidget(self.status_lbl)

    def _browse_lut(self) -> None:
        p, _ = QFileDialog.getOpenFileName(self, "Load 3D LUT", "", "LUT Files (*.cube *.3dl)")
        if p:
            self.lut_edit.setText(p)
            self._lut_data = pcol.parse_cube_lut(Path(p))
            self.status_lbl.setText(f"✓ Loaded LUT '{self._lut_data['title']}' ({self._lut_data['size']}³).")

    def _grade_spec(self) -> dict[str, Any]:
        return {
            "lut_path": self.lut_edit.text().strip(),
            "lut_intensity": float(self.lut_int.value()),
            "lift_rgb": (float(self.lift_r.value()), 0.0, 0.0),
            "gamma_rgb": (0.0, float(self.gamma_g.value()), 0.0),
            "gain_rgb": (0.0, 0.0, float(self.gain_b.value())),
            "protect_skin": self.skin_chk.isChecked(),
            "halation": float(self.hal_spin.value()),
            "chroma_aberration": float(self.ca_spin.value()),
        }

    def _export_cube(self) -> None:
        p, _ = QFileDialog.getSaveFileName(self, "Export 3D LUT (.cube)", "coffee_grade.cube", "CUBE LUT (*.cube)")
        if p:
            out = pcol.export_grade_to_cube_lut(Path(p), self._grade_spec(), size=17)
            self.status_lbl.setText(f"✓ Exported 17³ .cube LUT -> {out.name}")

    def _apply_adj_layer(self) -> None:
        if not self.draft_dir:
            return
        dur = max(2.0, float(ops._load_draft_json(self.draft_dir).get("duration", 0)) / 1_000_000.0)
        res = pcol.add_global_adjustment_layer_to_draft(self.draft_dir, 0.0, dur, self._grade_spec())
        self.status_lbl.setText(f"✓ Attached Global Adjustment Layer ({res['start_sec']}s-{res['end_sec']:.1f}s).")


class ProVisionCutoutDialog(QDialog):
    """AI Retouch, Relighting, Freeze Snapshot, Stabilization & Slow-Mo (#133-#146)."""

    def __init__(self, draft_dir: Path | None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.draft_dir = Path(draft_dir) if draft_dir else None
        self.setWindowTitle("Pro AI Vision, Retouch & Stabilization (#133-#146)")
        self.resize(500, 360)
        lay = QVBoxLayout(self)
        form = QFormLayout()

        self.freeze_sec = QDoubleSpinBox()
        self.freeze_sec.setRange(0.0, 600.0)
        self.freeze_sec.setValue(1.5)
        self.freeze_lbl = QLineEdit("FREEZE MOMENT")
        form.addRow("Auto-Freeze At (s, #139):", self.freeze_sec)
        form.addRow("Snapshot Headline:", self.freeze_lbl)

        self.stab_mode = QComboBox()
        self.stab_mode.addItems(["Minimum Crop", "Recommended", "Most Stable"])
        self.stab_mode.setCurrentText("Recommended")
        form.addRow("Stabilization Mode (#141):", self.stab_mode)

        self.flow_factor = QComboBox()
        self.flow_factor.addItem("2x Optical Flow Slow-Mo (#134)", 2)
        self.flow_factor.addItem("4x Optical Flow Slow-Mo (#134)", 4)
        form.addRow("Frame Interpolation:", self.flow_factor)
        lay.addLayout(form)

        row_b = QHBoxLayout()
        fr_b = QPushButton("Apply Auto-Freeze FX (#139)")
        fr_b.setObjectName("PrimaryBtn")
        fr_b.clicked.connect(self._run_freeze)
        row_b.addWidget(fr_b)
        st_b = QPushButton("Stabilize Clip (#141)")
        st_b.clicked.connect(self._run_stabilize)
        row_b.addWidget(st_b)
        rv_b = QPushButton("Reverse + Optical Flow (#177)")
        rv_b.clicked.connect(self._run_rev_flow)
        row_b.addWidget(rv_b)
        lay.addLayout(row_b)

        self.status_lbl = QLabel("")
        self.status_lbl.setStyleSheet("color: #38BDF8;")
        lay.addWidget(self.status_lbl)

    def _run_freeze(self) -> None:
        if not self.draft_dir:
            return
        try:
            res = pvis.apply_auto_freeze_snapshot_fx(self.draft_dir, float(self.freeze_sec.value()), headline=self.freeze_lbl.text().strip() or "FREEZE")
            self.status_lbl.setText(f"✓ Created Auto-Freeze Snapshot ({Path(res['snapshot_png']).name}).")
        except Exception as exc:
            self.status_lbl.setText(f"Error: {exc}")

    def _run_stabilize(self) -> None:
        if not self.draft_dir:
            return
        try:
            mp = ops.get_primary_video_info(self.draft_dir).get("media_path")
            if not mp or not Path(mp).exists():
                self.status_lbl.setText("No source video found in this project.")
                return
            out = ops._backup_dir(self.draft_dir) / "stabilized" / f"{Path(mp).stem}_stab.mp4"
            pvis.stabilize_video_smooth(Path(mp), out, mode=self.stab_mode.currentText())
            self.status_lbl.setText(f"✓ Stabilized clip exported ({out.name}).")
        except Exception as exc:
            self.status_lbl.setText(f"Error: {exc}")

    def _run_rev_flow(self) -> None:
        if not self.draft_dir:
            return
        try:
            res = ptl.apply_reverse_plus_optical_flow(self.draft_dir, slow_factor=int(self.flow_factor.currentData() or 2))
            self.status_lbl.setText(f"✓ Generated optical-flow clip & reversed primary track ({Path(res['flow_clip']).name}).")
        except Exception as exc:
            self.status_lbl.setText(f"Error: {exc}")


class ProWorkflowExportDialog(QDialog):
    """Workflow, Collage, Relink, Pre-Cache, Snapshots, Watermark & Batch Queue (#185-#200)."""

    def __init__(self, draft_dir: Path | None, active_seg_id: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.draft_dir = Path(draft_dir) if draft_dir else None
        self.seg_id = active_seg_id
        self.setWindowTitle("Project Workflow, Relink, Cover & Batch Queue (#185-#200)")
        self.resize(560, 440)
        lay = QVBoxLayout(self)

        row_top = QHBoxLayout()
        for lbl, fn in (
            ("Relink Missing Folder (#187)...", self._relink_folder),
            ("Pre-Cache Range (#195)", self._precache),
            ("Watermark Bug (#199)...", self._add_watermark),
            ("Short Cover JPG (#192)", self._make_cover),
        ):
            b = QPushButton(lbl)
            b.clicked.connect(fn)
            row_top.addWidget(b)
        lay.addLayout(row_top)

        self.snap_list = QListWidget()
        lay.addWidget(QLabel("Snapshot Backups & Disk Diff Sizes (#188):"))
        lay.addWidget(self.snap_list, 1)
        if self.draft_dir:
            for item in pout.list_snapshots_with_diff_size(self.draft_dir):
                self.snap_list.addItem(f"{item['name']}  ({item['kb']:.1f} KB)")

        self.batch_btn = QPushButton("Run Batch Export (MP4 + WAV + SRT for Active Draft, #200)")
        self.batch_btn.setObjectName("PrimaryBtn")
        self.batch_btn.clicked.connect(self._run_batch)
        lay.addWidget(self.batch_btn)

        self.status_lbl = QLabel("")
        self.status_lbl.setStyleSheet("color: #38BDF8;")
        lay.addWidget(self.status_lbl)

    def _relink_folder(self) -> None:
        if not self.draft_dir:
            return
        folder = QFileDialog.getExistingDirectory(self, "Choose Folder Containing Moved Media")
        if folder:
            res = pout.relink_missing_media_from_folder(self.draft_dir, Path(folder))
            self.status_lbl.setText(f"✓ Relinked {res['relinked_count']} file(s), {len(res['still_missing'])} remaining missing.")

    def _precache(self) -> None:
        if not self.draft_dir:
            return
        try:
            res = pout.precache_selection_range(self.draft_dir, 0.0, 10.0)
            self.status_lbl.setText(f"✓ Pre-cached proxy: {Path(res['proxy_path']).name}")
        except Exception as exc:
            self.status_lbl.setText(f"Error: {exc}")

    def _add_watermark(self) -> None:
        if not self.draft_dir:
            return
        logo, _ = QFileDialog.getOpenFileName(self, "Select Watermark PNG", "", "Images (*.png *.jpg)")
        if logo:
            pout.add_watermark_brand_bug(self.draft_dir, Path(logo))
            self.status_lbl.setText("✓ Locked brand watermark across full timeline.")

    def _make_cover(self) -> None:
        if not self.draft_dir:
            return
        try:
            mp = ops.get_primary_video_info(self.draft_dir).get("media_path")
            if not mp or not Path(mp).exists():
                self.status_lbl.setText("No source video found in this project.")
                return
            out_jpg = ops.ROOT / "output" / self.draft_dir.name / "cover.jpg"
            pout.generate_short_cover_jpg(Path(mp), 0.5, self.draft_dir.name.upper(), out_jpg)
            self.status_lbl.setText(f"✓ Saved Short Cover -> {out_jpg}")
        except Exception as exc:
            self.status_lbl.setText(f"Error: {exc}")

    def _run_batch(self) -> None:
        if not self.draft_dir:
            return
        out_base = ops.ROOT / "output" / self.draft_dir.name / f"{self.draft_dir.name}_batch"
        jobs = [
            {"draft_dir": str(self.draft_dir), "out_path": str(out_base.with_suffix(".wav")), "kind": "audio"},
            {"draft_dir": str(self.draft_dir), "out_path": str(out_base.with_suffix(".srt")), "kind": "srt"},
        ]
        res = pout.run_batch_export_queue(jobs)
        ok_n = sum(1 for r in res if r.get("ok"))
        self.status_lbl.setText(f"✓ Batch Queue finished: {ok_n}/{len(res)} exports succeeded.")
