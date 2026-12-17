"""Preview-first, reversible chroma keying for still-image overlays."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PySide6.QtCore import QPoint, QTimer, Qt, Signal
from PySide6.QtGui import QColor, QImage, QMouseEvent, QPainter, QPixmap
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QSlider, QVBoxLayout, QWidget


def chroma_key_bgra(
    image: np.ndarray,
    key_bgr: tuple[int, int, int],
    *,
    tolerance: int = 42,
    softness: int = 28,
    feather_px: int = 1,
    spill_suppression: int = 35,
) -> np.ndarray:
    """Return a BGRA copy with pixels near the sampled color made transparent."""
    if image.ndim != 3 or image.shape[2] not in (3, 4):
        raise ValueError("Choose a color image (RGB or RGBA) to chroma key.")
    bgr = image[:, :, :3].astype(np.float32)
    key = np.asarray(key_bgr, dtype=np.float32).reshape(1, 1, 3)
    distance = np.sqrt(np.sum((bgr - key) ** 2, axis=2))
    low = max(0.0, float(tolerance))
    high = low + max(1.0, float(softness))
    alpha = np.clip((distance - low) / (high - low), 0.0, 1.0)
    alpha = alpha * alpha * (3.0 - 2.0 * alpha)
    feather = max(0, min(12, int(feather_px)))
    if feather:
        kernel = feather * 2 + 1
        alpha = cv2.GaussianBlur(alpha, (kernel, kernel), 0)

    spill = max(0.0, min(1.0, float(spill_suppression) / 100.0)) * (1.0 - alpha)
    neutral = np.mean(bgr, axis=2, keepdims=True)
    cleaned = bgr * (1.0 - spill[:, :, None]) + neutral * spill[:, :, None]
    if image.shape[2] == 4:
        alpha *= image[:, :, 3].astype(np.float32) / 255.0
    out = np.dstack((np.clip(cleaned, 0, 255), np.clip(alpha * 255.0, 0, 255))).astype(np.uint8)
    return out


def remove_person_background_bgra(image: np.ndarray, *, feather_px: int = 2) -> np.ndarray:
    """Cut out people in a still image using the repository's local MediaPipe model."""
    model = Path(__file__).resolve().parent / "repos" / "claude-video-effects" / "models" / "selfie_segmenter.tflite"
    if not model.exists():
        raise FileNotFoundError(f"Person segmentation model is missing: {model}")
    import mediapipe as mp
    from mediapipe.tasks.python import vision
    from mediapipe.tasks.python.core.base_options import BaseOptions

    bgr = image[:, :, :3]
    rgb = np.ascontiguousarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    segmenter = vision.ImageSegmenter.create_from_options(
        vision.ImageSegmenterOptions(
            base_options=BaseOptions(model_asset_path=str(model)),
            output_confidence_masks=True,
            output_category_mask=False,
        )
    )
    try:
        result = segmenter.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
        if not result.confidence_masks:
            raise RuntimeError("The person model did not return a foreground mask.")
        confidence = result.confidence_masks[0].numpy_view().astype(np.float32)
        if confidence.shape != bgr.shape[:2]:
            confidence = cv2.resize(confidence, (bgr.shape[1], bgr.shape[0]))
    finally:
        segmenter.close()
    alpha = np.clip((confidence - 0.35) / 0.35, 0.0, 1.0)
    alpha = alpha * alpha * (3.0 - 2.0 * alpha)
    feather = max(0, min(12, int(feather_px)))
    if feather:
        radius = feather * 2 + 1
        alpha = cv2.GaussianBlur(alpha, (radius, radius), 0)
    if image.shape[2] == 4:
        alpha *= image[:, :, 3].astype(np.float32) / 255.0
    return np.dstack((bgr, np.clip(alpha * 255.0, 0, 255))).astype(np.uint8)


class _ImagePreview(QLabel):
    colorSampled = Signal(int, int)

    def __init__(self, *, sampleable: bool = False, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._pixmap: QPixmap | None = None
        self._sampleable = sampleable
        self.setMinimumSize(300, 220)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMouseTracking(sampleable)
        self.setCursor(Qt.CursorShape.CrossCursor if sampleable else Qt.CursorShape.ArrowCursor)

    def set_frame(self, image: np.ndarray) -> None:
        if image.shape[2] == 4:
            rgba = cv2.cvtColor(image, cv2.COLOR_BGRA2RGBA)
        else:
            rgba = cv2.cvtColor(image[:, :, :3], cv2.COLOR_BGR2RGBA)
        h, w = rgba.shape[:2]
        qimage = QImage(rgba.data, w, h, int(rgba.strides[0]), QImage.Format.Format_RGBA8888).copy()
        self._pixmap = QPixmap.fromImage(qimage)
        self.update()

    def _displayed_rect(self):
        if self._pixmap is None or self._pixmap.isNull():
            return None
        scaled = self._pixmap.size().scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio)
        x = (self.width() - scaled.width()) / 2.0
        y = (self.height() - scaled.height()) / 2.0
        return x, y, float(scaled.width()), float(scaled.height())

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#191a1c"))
        rect = self._displayed_rect()
        if rect is not None and self._pixmap is not None:
            x, y, w, h = rect
            if not self._sampleable:
                tile = 12
                for yy in range(int(y), int(y + h), tile):
                    for xx in range(int(x), int(x + w), tile):
                        if ((xx - int(x)) // tile + (yy - int(y)) // tile) % 2 == 0:
                            painter.fillRect(xx, yy, tile, tile, QColor("#33363a"))
            painter.drawPixmap(int(x), int(y), int(w), int(h), self._pixmap)
        painter.end()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self._sampleable and event.button() == Qt.MouseButton.LeftButton and self._pixmap is not None:
            rect = self._displayed_rect()
            if rect:
                x, y, w, h = rect
                point = event.position()
                if x <= point.x() < x + w and y <= point.y() < y + h:
                    ix = int((point.x() - x) / w * self._pixmap.width())
                    iy = int((point.y() - y) / h * self._pixmap.height())
                    self.colorSampled.emit(ix, iy)
                    event.accept()
                    return
        super().mousePressEvent(event)


class ChromaKeyDialog(QDialog):
    """Preview a person cutout or keyed image and save a reversible PNG copy."""

    def __init__(self, image_path: Path, output_dir: Path, parent: QWidget | None = None, *, mode: str = "chroma") -> None:
        super().__init__(parent)
        self._person_mode = str(mode).lower() == "person"
        self.setWindowTitle("Remove Person Background" if self._person_mode else "Chroma Key Image")
        self.setMinimumSize(760, 570)
        self.setModal(True)
        self._path = Path(image_path)
        self._output_dir = Path(output_dir)
        raw = cv2.imread(str(self._path), cv2.IMREAD_UNCHANGED)
        if raw is None or raw.ndim != 3 or raw.shape[2] not in (3, 4):
            raise ValueError("Could not open this image. Choose a PNG, JPG, or WebP color image.")
        self._source = raw
        source_h, source_w = raw.shape[:2]
        scale = min(1.0, 960.0 / max(source_w, source_h))
        self._preview_source = cv2.resize(raw, (max(1, int(source_w * scale)), max(1, int(source_h * scale))), interpolation=cv2.INTER_AREA) if scale < 1.0 else raw.copy()
        self._key_bgr: tuple[int, int, int] | None = None
        self.output_path: Path | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 14)
        root.setSpacing(9)
        title = QLabel(f"{'Person cutout' if self._person_mode else 'Chroma key'} · {self._path.name}")
        title.setStyleSheet("font-size: 16px; font-weight: 600; color: #f4f4f5;")
        root.addWidget(title)
        hint_text = (
            "Isolate a person with the local segmentation model. Review the transparent preview and save a separate copy."
            if self._person_mode
            else "Click a background color in the original. Tune the edge and spill, then save a separate transparent PNG."
        )
        hint = QLabel(hint_text)
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #a1a1aa;")
        root.addWidget(hint)

        previews = QHBoxLayout()
        previews.setSpacing(10)
        self._source_view = _ImagePreview(sampleable=not self._person_mode)
        self._source_view.set_frame(self._preview_source)
        self._source_view.colorSampled.connect(self._sample_color)
        self._result_view = _ImagePreview()
        previews.addWidget(self._labeled_preview("Original · click to sample" if not self._person_mode else "Original", self._source_view), 1)
        previews.addWidget(self._labeled_preview("Transparent preview", self._result_view), 1)
        root.addLayout(previews, 1)

        color_row = QHBoxLayout()
        self._color_swatch = QLabel("Not sampled")
        self._color_swatch.setMinimumWidth(110)
        self._color_swatch.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._color_swatch.setStyleSheet("background: #292b2f; color: #c8cbd0; border: 1px solid #44474d; padding: 5px 8px;")
        color_row.addWidget(QLabel("Key color:"))
        color_row.addWidget(self._color_swatch)
        color_row.addStretch(1)
        root.addLayout(color_row)

        controls = QHBoxLayout()
        self._tolerance = self._add_slider(controls, "Tolerance", 0, 180, 42, "Color distance removed around the sample.")
        self._softness = self._add_slider(controls, "Edge softness", 0, 100, 28, "Width of the gradual transparency transition.")
        self._feather = self._add_slider(controls, "Feather", 0, 8, 1, "Soften the alpha edge by a small pixel radius.")
        self._spill = self._add_slider(controls, "Spill cleanup", 0, 100, 35, "Reduce sampled-color fringe near transparent edges.")
        root.addLayout(controls)
        if self._person_mode:
            self._color_swatch.hide()
            self._tolerance.parentWidget().hide()
            self._softness.parentWidget().hide()
            self._feather.parentWidget().hide()
            self._spill.parentWidget().hide()
        self._tolerance.valueChanged.connect(self._schedule_preview)
        self._softness.valueChanged.connect(self._schedule_preview)
        self._feather.valueChanged.connect(self._schedule_preview)
        self._spill.valueChanged.connect(self._schedule_preview)
        self._preview_timer = QTimer(self)
        self._preview_timer.setSingleShot(True)
        self._preview_timer.setInterval(90)
        self._preview_timer.timeout.connect(self._render_preview)
        if self._person_mode:
            QTimer.singleShot(0, self._render_preview)

        footer = QHBoxLayout()
        self._status = QLabel("Preparing person cutout preview…" if self._person_mode else "Sample a background color to see the transparent preview.")
        self._status.setStyleSheet("color: #a1a1aa;")
        footer.addWidget(self._status, 1)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        footer.addWidget(cancel)
        self._save = QPushButton("Save person cutout" if self._person_mode else "Save keyed copy")
        self._save.setObjectName("PrimaryBtn")
        self._save.setEnabled(False)
        self._save.clicked.connect(self._save_copy)
        footer.addWidget(self._save)
        root.addLayout(footer)

    @staticmethod
    def _labeled_preview(title: str, view: _ImagePreview) -> QWidget:
        host = QWidget()
        layout = QVBoxLayout(host)
        layout.setContentsMargins(0, 0, 0, 0)
        label = QLabel(title)
        label.setStyleSheet("color: #c8cbd0; font-weight: 600;")
        layout.addWidget(label)
        layout.addWidget(view, 1)
        return host

    @staticmethod
    def _add_slider(layout: QHBoxLayout, title: str, minimum: int, maximum: int, value: int, tip: str) -> QSlider:
        group = QWidget()
        col = QVBoxLayout(group)
        col.setContentsMargins(0, 0, 0, 0)
        label_row = QHBoxLayout()
        label = QLabel(title)
        value_label = QLabel(str(value))
        value_label.setStyleSheet("color: #aeb4ba;")
        label_row.addWidget(label)
        label_row.addStretch(1)
        label_row.addWidget(value_label)
        col.addLayout(label_row)
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(minimum, maximum)
        slider.setValue(value)
        slider.setToolTip(tip)
        slider.valueChanged.connect(value_label.setNum)
        col.addWidget(slider)
        layout.addWidget(group, 1)
        return slider

    def _sample_color(self, x: int, y: int) -> None:
        h, w = self._preview_source.shape[:2]
        sx = min(self._source.shape[1] - 1, max(0, int(x / max(1, w) * self._source.shape[1])))
        sy = min(self._source.shape[0] - 1, max(0, int(y / max(1, h) * self._source.shape[0])))
        pixel = self._source[sy, sx, :3]
        self._key_bgr = tuple(int(channel) for channel in pixel)
        b, g, r = self._key_bgr
        self._color_swatch.setText(f"#{r:02X}{g:02X}{b:02X}")
        self._color_swatch.setStyleSheet(f"background: #{r:02X}{g:02X}{b:02X}; color: #111318; border: 1px solid #44474d; padding: 5px 8px;")
        self._save.setEnabled(True)
        self._status.setText("Preview updates as you tune the controls. Original file stays unchanged.")
        self._schedule_preview()

    def _schedule_preview(self, *_args: Any) -> None:
        if self._person_mode or self._key_bgr is not None:
            self._preview_timer.start()

    def _render_preview(self) -> None:
        if self._person_mode:
            try:
                keyed = remove_person_background_bgra(self._preview_source, feather_px=self._feather.value())
                self._result_view.set_frame(keyed)
                self._save.setEnabled(True)
                self._status.setText("Person matte ready. Inspect the edge, then save a separate copy.")
            except Exception as exc:
                self._status.setText(f"Person cutout failed: {exc}")
            return
        if self._key_bgr is None:
            return
        keyed = chroma_key_bgra(
            self._preview_source,
            self._key_bgr,
            tolerance=self._tolerance.value(),
            softness=self._softness.value(),
            feather_px=self._feather.value(),
            spill_suppression=self._spill.value(),
        )
        self._result_view.set_frame(keyed)

    def _save_copy(self) -> None:
        if self._person_mode:
            try:
                keyed = remove_person_background_bgra(self._source, feather_px=self._feather.value())
            except Exception as exc:
                self._status.setText(f"Could not make person cutout: {exc}")
                return
            output_suffix = "_person_cutout"
        else:
            if self._key_bgr is None:
                return
            keyed = chroma_key_bgra(
                self._source,
                self._key_bgr,
                tolerance=self._tolerance.value(),
                softness=self._softness.value(),
                feather_px=self._feather.value(),
                spill_suppression=self._spill.value(),
            )
            output_suffix = "_keyed"
        self._output_dir.mkdir(parents=True, exist_ok=True)
        base = self._path.stem + output_suffix
        out = self._output_dir / f"{base}.png"
        suffix = 2
        while out.exists():
            out = self._output_dir / f"{base}_{suffix}.png"
            suffix += 1
        bgra = keyed if keyed.shape[2] == 4 else cv2.cvtColor(keyed, cv2.COLOR_RGBA2BGRA)
        if not cv2.imwrite(str(out), bgra):
            self._status.setText("Could not save the keyed image. Check the output folder permissions.")
            return
        self.output_path = out
        self.accept()
