"""Preview-first local asset picker for Smart Assets."""

from __future__ import annotations

import cv2
import hashlib
import webbrowser
import winsound
from pathlib import Path

from PySide6.QtCore import QThread, Qt, Signal
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QComboBox,
    QCheckBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)
import sfx_planner


SUPPORTED_SUFFIXES = {".png", ".webp", ".jpg", ".jpeg", ".bmp", ".svg", ".mp4", ".mov", ".m4v", ".avi", ".wav", ".mp3", ".m4a", ".aac", ".ogg"}
IMAGE_SUFFIXES = {".png", ".webp", ".jpg", ".jpeg", ".bmp", ".svg"}
VIDEO_SUFFIXES = {".mp4", ".mov", ".m4v", ".avi"}
_ACTIVE_AUDIO_WORKERS: list["AudioPreviewWorker"] = []


class AudioPreviewWorker(QThread):
    ready = Signal(int, str)
    failed = Signal(int, str)

    def __init__(self, generation: int, source: Path) -> None:
        super().__init__(None)
        self.generation = generation
        self.source = source

    def run(self) -> None:
        try:
            wave_path = sfx_planner.ensure_wav_for_playback(self.source)
            if wave_path.suffix.lower() != ".wav" or not wave_path.is_file():
                raise RuntimeError("Could not prepare WAV playback. Check that FFmpeg is installed and the file is readable.")
            self.ready.emit(self.generation, str(wave_path))
        except Exception as exc:
            self.failed.emit(self.generation, str(exc))


def _release_audio_worker(worker: AudioPreviewWorker) -> None:
    try:
        _ACTIVE_AUDIO_WORKERS.remove(worker)
    except ValueError:
        pass
    worker.deleteLater()


class AssetLibraryDialog(QDialog):
    """Browse a local folder, preview assets, then import explicit selections."""

    def __init__(self, folder: Path, parent: QWidget | None = None, *, icon_output_dir: Path | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Smart Assets — Preview & Import")
        self.resize(900, 570)
        self.import_paths: list[Path] = []
        self.source_label = "Local files"
        self._files: list[Path] = []
        self._icon_output_dir = Path(icon_output_dir) if icon_output_dir else folder / "coffee_imported_icons"
        self._audio_generation = 0
        self._audio_source: Path | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)
        header = QHBoxLayout()
        self.folder_label = QLabel()
        self.folder_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        header.addWidget(self.folder_label, 1)
        browse = QPushButton("Choose folder…")
        browse.clicked.connect(self._choose_folder)
        header.addWidget(browse)
        dooicons_btn = QPushButton("Open Dooicons")
        dooicons_btn.setToolTip("Browse Dooicons in your browser; download an icon yourself, then preview it here.")
        dooicons_btn.clicked.connect(self._open_dooicons)
        header.addWidget(dooicons_btn)
        root.addLayout(header)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Filter this folder by file name")
        self.search.textChanged.connect(self._filter)
        root.addWidget(self.search)
        self.recursive_check = QCheckBox("Include subfolders")
        self.recursive_check.toggled.connect(lambda _checked: self._set_folder(self._folder))
        root.addWidget(self.recursive_check)

        split = QSplitter(Qt.Orientation.Horizontal)
        self.files_list = QListWidget()
        self.files_list.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.files_list.currentItemChanged.connect(self._preview_current)
        self.files_list.itemSelectionChanged.connect(self._update_import_button)
        split.addWidget(self.files_list)

        preview = QWidget()
        pv = QVBoxLayout(preview)
        pv.setContentsMargins(10, 0, 0, 0)
        self.preview_image = QLabel("Select a file to preview")
        self.preview_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_image.setMinimumSize(360, 300)
        self.preview_image.setStyleSheet("background:#17191f;border:1px solid #343946;border-radius:8px;color:#aeb4c1")
        pv.addWidget(self.preview_image, 1)
        self.details = QLabel("Images and video show a visual preview. Audio files show format and file details.")
        self.details.setWordWrap(True)
        self.details.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        pv.addWidget(self.details)
        audio_row = QHBoxLayout()
        self.play_audio_button = QPushButton("▶ Preview audio")
        self.play_audio_button.clicked.connect(self._play_audio_preview)
        self.play_audio_button.setVisible(False)
        audio_row.addWidget(self.play_audio_button)
        self.stop_audio_button = QPushButton("■ Stop")
        self.stop_audio_button.clicked.connect(self._stop_audio_preview)
        self.stop_audio_button.setEnabled(False)
        self.stop_audio_button.setVisible(False)
        audio_row.addWidget(self.stop_audio_button)
        audio_row.addStretch()
        pv.addLayout(audio_row)
        self.source_combo = QComboBox()
        self.source_combo.addItems(["Local files", "Dooicons (reuse license unverified)", "PNGimg (CC BY-NC 4.0; attribution required)", "Other source (check license)"])
        self.source_combo.currentIndexChanged.connect(self._update_import_button)
        pv.addWidget(QLabel("Source / license reminder"))
        pv.addWidget(self.source_combo)
        self.license_check = QCheckBox("I checked the source terms and have permission to use these files")
        self.license_check.toggled.connect(self._update_import_button)
        pv.addWidget(self.license_check)
        split.addWidget(preview)
        split.setStretchFactor(0, 1)
        split.setStretchFactor(1, 2)
        root.addWidget(split, 1)

        foot = QHBoxLayout()
        self.count_label = QLabel()
        foot.addWidget(self.count_label, 1)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        foot.addWidget(cancel)
        self.import_button = QPushButton("Import selected")
        self.import_button.setObjectName("PrimaryBtn")
        self.import_button.setEnabled(False)
        self.import_button.clicked.connect(self._accept_selection)
        foot.addWidget(self.import_button)
        root.addLayout(foot)
        self._set_folder(folder)

    def _choose_folder(self) -> None:
        chosen = QFileDialog.getExistingDirectory(self, "Browse local assets", self.folder_label.text())
        if chosen:
            self._set_folder(Path(chosen))

    def _open_dooicons(self) -> None:
        self.source_combo.setCurrentIndex(1)
        self.details.setText("Dooicons license could not be verified from this integration. Browse and download an icon yourself, then return here to preview its SVG or PNG. Check the vendor's terms before importing.")
        webbrowser.open("https://dooicons.vercel.app/")

    def _set_folder(self, folder: Path) -> None:
        self._folder = folder
        self.folder_label.setText(str(folder))
        try:
            candidates = folder.rglob("*") if self.recursive_check.isChecked() else folder.iterdir()
            self._files = sorted((p for p in candidates if p.is_file() and p.suffix.lower() in SUPPORTED_SUFFIXES), key=lambda p: str(p).casefold())
        except OSError as exc:
            self._files = []
            QMessageBox.warning(self, "Cannot browse folder", str(exc))
        self._filter(self.search.text())

    def _filter(self, query: str) -> None:
        needle = query.strip().casefold()
        self.files_list.clear()
        for path in self._files:
            if needle and needle not in path.name.casefold():
                continue
            item = QListWidgetItem(path.name)
            item.setData(Qt.ItemDataRole.UserRole, str(path))
            item.setToolTip(str(path))
            self.files_list.addItem(item)
        self.count_label.setText(f"{self.files_list.count()} supported file(s) shown · files are not imported until confirmed")
        if self.files_list.count():
            self.files_list.setCurrentRow(0)
        else:
            self.preview_image.setPixmap(QPixmap())
            self.preview_image.setText("No supported assets in this folder")
            self.details.setText("Supported: image, video and audio files.")
        self._update_import_button()

    def _preview_current(self, current: QListWidgetItem | None, _previous: QListWidgetItem | None = None) -> None:
        self._stop_audio_preview(invalidate=True)
        self.play_audio_button.setEnabled(True)
        self.play_audio_button.setVisible(False)
        self.stop_audio_button.setVisible(False)
        if current is None:
            return
        path = Path(current.data(Qt.ItemDataRole.UserRole))
        suffix = path.suffix.lower()
        self.preview_image.setPixmap(QPixmap())
        if suffix in IMAGE_SUFFIXES:
            pixmap = _load_image_pixmap(path, 640)
            if pixmap.isNull():
                self.preview_image.setText("Could not decode image")
                self.details.setText(str(path))
                return
            self.preview_image.setPixmap(pixmap.scaled(self.preview_image.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            if suffix == ".svg":
                renderer = QSvgRenderer(str(path))
                size = renderer.defaultSize()
                self.details.setText(f"{path.name}\nSVG vector · {size.width()} × {size.height()} viewBox · {path.stat().st_size / 1024:.1f} KB")
            else:
                self.details.setText(f"{path.name}\nImage · {pixmap.width()} × {pixmap.height()} px · {path.stat().st_size / 1024:.1f} KB")
        elif suffix in VIDEO_SUFFIXES:
            cap = cv2.VideoCapture(str(path))
            ok, frame = cap.read()
            fps = cap.get(cv2.CAP_PROP_FPS) or 0
            frames = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0
            cap.release()
            if ok:
                h, w = frame.shape[:2]
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                from PySide6.QtGui import QImage
                image = QImage(rgb.data, w, h, rgb.strides[0], QImage.Format.Format_RGB888).copy()
                self.preview_image.setPixmap(QPixmap.fromImage(image).scaled(self.preview_image.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
                duration = frames / fps if fps > 0 else 0
                self.details.setText(f"{path.name}\nVideo · {w} × {h} px · {duration:.2f} s · {path.stat().st_size / (1024 * 1024):.2f} MB")
            else:
                self.preview_image.setText("Video thumbnail unavailable")
                self.details.setText(f"{path.name}\nVideo · {path.stat().st_size / (1024 * 1024):.2f} MB")
        else:
            self._audio_source = path
            self.play_audio_button.setVisible(True)
            self.preview_image.setText("♫  Audio asset")
            self.details.setText(f"{path.name}\nAudio · {path.suffix[1:].upper()} · {path.stat().st_size / 1024:.1f} KB\nClick Preview audio to play. Compressed formats are prepared as a temporary WAV cache.")

    def _play_audio_preview(self) -> None:
        if not self._audio_source or not self._audio_source.is_file():
            return
        self._stop_audio_preview(invalidate=True)
        generation = self._audio_generation
        self.play_audio_button.setEnabled(False)
        self.details.setText(f"{self._audio_source.name}\nPreparing audio preview…")
        worker = AudioPreviewWorker(generation, self._audio_source)
        _ACTIVE_AUDIO_WORKERS.append(worker)
        worker.ready.connect(self._on_audio_ready)
        worker.failed.connect(self._on_audio_failed)
        worker.finished.connect(lambda w=worker: _release_audio_worker(w))
        worker.start()

    def _on_audio_ready(self, generation: int, wave_path: str) -> None:
        if generation != self._audio_generation or self._audio_source is None:
            return
        try:
            winsound.PlaySound(wave_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
        except Exception as exc:
            self._on_audio_failed(generation, str(exc))
            return
        self.play_audio_button.setEnabled(True)
        self.stop_audio_button.setEnabled(True)
        self.stop_audio_button.setVisible(True)
        self.details.setText(f"{self._audio_source.name}\nPlaying audio preview.")

    def _on_audio_failed(self, generation: int, message: str) -> None:
        if generation != self._audio_generation:
            return
        self.play_audio_button.setEnabled(True)
        if self._audio_source:
            self.details.setText(f"{self._audio_source.name}\nAudio preview failed: {message}")

    def _stop_audio_preview(self, *_signal_args: object, invalidate: bool = True) -> None:
        if invalidate:
            self._audio_generation += 1
        try:
            winsound.PlaySound(None, winsound.SND_PURGE)
        except Exception:
            pass
        if hasattr(self, "stop_audio_button"):
            self.stop_audio_button.setEnabled(False)

    def reject(self) -> None:
        self._stop_audio_preview()
        super().reject()

    def accept(self) -> None:
        self._stop_audio_preview()
        super().accept()

    def closeEvent(self, event) -> None:
        self._stop_audio_preview()
        super().closeEvent(event)

    def _update_import_button(self, *_signal_args: object) -> None:
        count = len(self.files_list.selectedItems())
        source_requires_check = self.source_combo.currentIndex() != 0
        self.import_button.setEnabled(count > 0 and (not source_requires_check or self.license_check.isChecked()))
        self.import_button.setText(f"Import {count} selected" if count else "Import selected")

    def _accept_selection(self) -> None:
        self.import_paths = []
        try:
            for item in self.files_list.selectedItems():
                path = Path(item.data(Qt.ItemDataRole.UserRole))
                if path.suffix.lower() == ".svg":
                    path = self._convert_svg_for_smart_assets(path)
                self.import_paths.append(path)
        except Exception as exc:
            QMessageBox.warning(self, "Could Not Import SVG", str(exc))
            self.import_paths = []
            return
        self.source_label = self.source_combo.currentText()
        self.accept()

    def _convert_svg_for_smart_assets(self, source: Path) -> Path:
        renderer = QSvgRenderer(str(source))
        if not renderer.isValid():
            raise ValueError(f"{source.name} is not a valid SVG file.")
        raw = renderer.defaultSize()
        w, h = max(1, raw.width()), max(1, raw.height())
        scale = min(1.0, 2048.0 / max(w, h))
        w, h = max(1, round(w * scale)), max(1, round(h * scale))
        pixmap = QPixmap(w, h)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        renderer.render(painter)
        painter.end()
        digest = hashlib.sha256(source.read_bytes()).hexdigest()[:12]
        self._icon_output_dir.mkdir(parents=True, exist_ok=True)
        output = self._icon_output_dir / f"{source.stem[:80]}_{digest}.png"
        if not pixmap.save(str(output), "PNG"):
            raise OSError(f"Could not write converted icon to {output}")
        return output


def _load_image_pixmap(path: Path, size: int) -> QPixmap:
    if path.suffix.lower() == ".svg":
        renderer = QSvgRenderer(str(path))
        if not renderer.isValid():
            return QPixmap()
        view_box = renderer.viewBox().size()
        w, h = max(1, view_box.width()), max(1, view_box.height())
        scale = min(size / w, size / h)
        pixmap = QPixmap(max(1, round(w * scale)), max(1, round(h * scale)))
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        renderer.render(painter)
        painter.end()
        return pixmap
    pixmap = QPixmap(str(path))
    if pixmap.isNull():
        return pixmap
    return pixmap.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)


def image_thumbnail(path: Path, size: int = 72) -> QPixmap:
    """Return a bounded local image thumbnail for the imported asset bin."""
    return _load_image_pixmap(path, size)
