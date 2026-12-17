"""Qt6 QOpenGLWidget + GLSL Shader Viewport for CapCut-speed live previewing.

Runs real-time GPU shaders (Camera Transform, Chroma Key, SDF Masks, Color Adjust,
Blur/Glow/Chromatic/Glitch/Neon/Vignette/Flash/Grain FX, Split Before/After Wipe)
across both Desktop OpenGL 3.3 and Google ANGLE OpenGL ES 3.0 on Intel/NVIDIA GPUs,
while sharing 100% of ``SpatialCanvasMixin``'s interactive HUD tools.
"""

from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Any

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QImage, QMouseEvent, QOpenGLContext, QPainter, QPen, QPixmap
from PySide6.QtOpenGL import (
    QOpenGLBuffer,
    QOpenGLShader,
    QOpenGLShaderProgram,
    QOpenGLTexture,
    QOpenGLVertexArrayObject,
)
from PySide6.QtOpenGLWidgets import QOpenGLWidget
from PySide6.QtWidgets import QWidget

from timeline_dag import EvaluatedFrameState
from visual_widgets import SpatialCanvasMixin, TEXT_MUTED

SHADERS_DIR = Path(__file__).resolve().parent / "shaders"

_GL_COLOR_BUFFER_BIT = 0x00004000
_GL_TRIANGLE_STRIP = 0x0005
_GL_FLOAT = 0x1406
_GL_UNPACK_ALIGNMENT = 0x0CF5


def is_gpu_canvas_supported() -> bool:
    """Return False when running under headless offscreen CI platform."""
    if os.environ.get("QT_QPA_PLATFORM", "").strip().lower() == "offscreen":
        return False
    if os.environ.get("COFFEE_DISABLE_GL", "").strip() in ("1", "true", "yes"):
        return False
    return True


def build_shader_source(body: str, is_gles: bool) -> str:
    """Prepend portable #version header for ANGLE OpenGL ES 3.0 vs Desktop OpenGL 3.3."""
    if is_gles:
        header = "#version 300 es\nprecision highp float;\nprecision highp int;\n"
    else:
        header = "#version 330 core\n"
    return header + body


class GLPreviewCanvas(SpatialCanvasMixin, QOpenGLWidget):
    """Hardware GPU shader canvas matching InteractiveFrameCanvas's API and signals."""

    pointPicked = Signal(float, float)
    zoomBoxPicked = Signal(float, float, float)
    splitRatioChanged = Signal(float)
    layerTransformChanged = Signal(float, float, float, float)
    layerSelected = Signal(str, str)
    layerEdited = Signal(str, str, object, bool)
    layerContextRequested = Signal(str, str, object)

    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._init_spatial_hud()
        self._placeholder_text = str(text or "Ready")
        self._frame_rgb: np.ndarray | None = None
        self._frame_w: int = 0
        self._frame_h: int = 0
        self._tex_dirty: bool = False
        self._state: EvaluatedFrameState | None = None

        self._gl_ready: bool = False
        self._gl_error: str = ""
        self._program: QOpenGLShaderProgram | None = None
        self._vao: QOpenGLVertexArrayObject | None = None
        self._vbo: QOpenGLBuffer | None = None
        self._tex: QOpenGLTexture | None = None
        self._tex_w: int = 0
        self._tex_h: int = 0

        self._overlay_pixmaps: dict[str, QPixmap] = {}

    def setText(self, text: str) -> None:
        self._placeholder_text = str(text or "")
        self.update()

    def set_frame_state(self, rgb_frame: np.ndarray | None, state: EvaluatedFrameState | None = None) -> None:
        """Upload raw RGB uint8 frame pointer + evaluated DAG uniforms and repaint."""
        if rgb_frame is not None and rgb_frame.ndim == 3 and rgb_frame.shape[2] >= 3:
            arr = np.ascontiguousarray(rgb_frame[:, :, :3], dtype=np.uint8)
            self._frame_rgb = arr
            self._frame_h, self._frame_w = int(arr.shape[0]), int(arr.shape[1])
            self._tex_dirty = True
        self._state = state
        self.update()

    def set_eval_state_only(self, state: EvaluatedFrameState | None) -> None:
        """Re-shade current cached texture with updated GPU uniforms in <1 ms."""
        self._state = state
        self.update()

    def setPixmap(self, pm: QPixmap) -> None:
        """Compatibility shim: accept QPixmap (used for still scrub frames)."""
        if pm.isNull():
            return
        qimg = pm.toImage().convertToFormat(QImage.Format.Format_RGB888)
        w, h = qimg.width(), qimg.height()
        bpl = qimg.bytesPerLine()
        ptr = qimg.constBits()
        arr = np.frombuffer(ptr, dtype=np.uint8, count=h * bpl).reshape((h, bpl))
        rgb = np.ascontiguousarray(arr[:, : w * 3].reshape((h, w, 3)))
        self.set_frame_state(rgb, self._state)

    def displayed_pixmap_rect(self) -> QRectF:
        """Return exact KeepAspectRatio video rectangle matching shader viewport scaling."""
        cr = QRectF(self.rect())
        if cr.width() <= 0 or cr.height() <= 0:
            return QRectF()
        pw = float(self._frame_w or 0)
        ph = float(self._frame_h or 0)
        if pw <= 0 or ph <= 0:
            return cr
        scale = min(cr.width() / pw, cr.height() / ph)
        dw, dh = pw * scale, ph * scale
        return QRectF(
            cr.left() + (cr.width() - dw) * 0.5,
            cr.top() + (cr.height() - dh) * 0.5,
            dw,
            dh,
        )

    # -- OpenGL Lifecycle & Shader Compilation --

    def _compile_program(self, is_gles: bool) -> QOpenGLShaderProgram:
        vert_body = (SHADERS_DIR / "nle_compositor.vert").read_text(encoding="utf-8")
        frag_body = (SHADERS_DIR / "nle_compositor.frag").read_text(encoding="utf-8")
        prog = QOpenGLShaderProgram(self)
        if not prog.addShaderFromSourceCode(QOpenGLShader.ShaderTypeBit.Vertex, build_shader_source(vert_body, is_gles)):
            raise RuntimeError(f"Vertex shader error:\n{prog.log()}")
        if not prog.addShaderFromSourceCode(QOpenGLShader.ShaderTypeBit.Fragment, build_shader_source(frag_body, is_gles)):
            raise RuntimeError(f"Fragment shader error:\n{prog.log()}")
        if not prog.link():
            raise RuntimeError(f"Shader link error:\n{prog.log()}")
        return prog

    def initializeGL(self) -> None:
        ctx = QOpenGLContext.currentContext()
        is_gles = bool(ctx.isOpenGLES()) if ctx is not None else False
        try:
            self._program = self._compile_program(is_gles)
        except Exception as exc:
            self._gl_error = str(exc)
            self._gl_ready = False
            return

        # Fullscreen strip quad: (x, y, u, v) with top-down video UVs
        quad = np.array([
            -1.0,  1.0, 0.0, 0.0,
            -1.0, -1.0, 0.0, 1.0,
             1.0,  1.0, 1.0, 0.0,
             1.0, -1.0, 1.0, 1.0,
        ], dtype=np.float32)

        self._vao = QOpenGLVertexArrayObject(self)
        self._vao.create()
        self._vao.bind()

        self._vbo = QOpenGLBuffer(QOpenGLBuffer.Type.VertexBuffer)
        self._vbo.create()
        self._vbo.bind()
        self._vbo.allocate(quad.tobytes(), quad.nbytes)

        self._program.bind()
        self._program.enableAttributeArray(0)
        self._program.enableAttributeArray(1)
        self._program.setAttributeBuffer(0, _GL_FLOAT, 0, 2, 16)
        self._program.setAttributeBuffer(1, _GL_FLOAT, 8, 2, 16)
        self._program.release()

        self._vbo.release()
        self._vao.release()
        self._gl_ready = True

    def _upload_frame_texture(self) -> None:
        if self._frame_rgb is None or not self._tex_dirty:
            return
        ctx = QOpenGLContext.currentContext()
        if ctx is None:
            return
        fn = ctx.functions()
        h, w = self._frame_h, self._frame_w
        if self._tex is None or self._tex_w != w or self._tex_h != h:
            if self._tex is not None:
                self._tex.destroy()
            self._tex = QOpenGLTexture(QOpenGLTexture.Target.Target2D)
            self._tex.setFormat(QOpenGLTexture.TextureFormat.RGBA8_UNorm)
            self._tex.setSize(w, h)
            self._tex.setMinMagFilters(
                QOpenGLTexture.Filter.Linear,
                QOpenGLTexture.Filter.Linear,
            )
            self._tex.setWrapMode(QOpenGLTexture.WrapMode.ClampToEdge)
            self._tex.allocateStorage()
            self._tex_w, self._tex_h = w, h

        fn.glPixelStorei(_GL_UNPACK_ALIGNMENT, 1)
        self._tex.setData(
            QOpenGLTexture.PixelFormat.RGB,
            QOpenGLTexture.PixelType.UInt8,
            self._frame_rgb.tobytes(),
        )
        self._tex_dirty = False

    def _apply_uniforms(self, prog: QOpenGLShaderProgram, rect: QRectF) -> None:
        w = max(1.0, float(self.width()))
        h = max(1.0, float(self.height()))
        prog.setUniformValue("u_viewport_scale", float(rect.width() / w), float(rect.height() / h))
        prog.setUniformValue("u_tex", 0)
        prog.setUniformValue("u_texel_size", 1.0 / max(1, self._tex_w), 1.0 / max(1, self._tex_h))
        aspect = float(self._tex_w) / max(1.0, float(self._tex_h))
        prog.setUniformValue("u_aspect", aspect)

        st = self._state
        prog.setUniformValue("u_time", float(st.tl_sec) if st else 0.0)
        prog.setUniformValue("u_split_enabled", 1 if self._split_enabled else 0)
        prog.setUniformValue("u_split_ratio", float(self._split_ratio))

        if st is None:
            prog.setUniformValue("u_pos", 0.0, 0.0)
            prog.setUniformValue("u_scale", 1.0, 1.0)
            prog.setUniformValue("u_rot_rad", 0.0)
            prog.setUniformValue("u_alpha", 1.0)
            prog.setUniformValue("u_chroma_on", 0)
            prog.setUniformValue("u_chroma_color", 0.0, 0.85, 0.0)
            prog.setUniformValue("u_chroma_intensity", 0.2)
            prog.setUniformValue("u_chroma_shadow", 0.0)
            prog.setUniformValue("u_chroma_edge", 0.05)
            prog.setUniformValue("u_chroma_spill", 0.1)
            prog.setUniformValue("u_mask_shape", 0)
            prog.setUniformValue("u_mask_center", 0.0, 0.0)
            prog.setUniformValue("u_mask_size", 0.5, 0.5)
            prog.setUniformValue("u_mask_rot_rad", 0.0)
            prog.setUniformValue("u_mask_feather", 0.05)
            prog.setUniformValue("u_mask_round", 0.0)
            prog.setUniformValue("u_mask_invert", 0)
            prog.setUniformValue("u_brightness", 0.0)
            prog.setUniformValue("u_contrast", 1.0)
            prog.setUniformValue("u_saturation", 1.0)
            prog.setUniformValue("u_temperature", 0.0)
            prog.setUniformValue("u_tint", 0.0)
            prog.setUniformValue("u_fade", 0.0)
            prog.setUniformValue("u_vignette", 0.0)
            prog.setUniformValue("u_sharpen", 0.0)
            prog.setUniformValue("u_fx_mode", 0)
            prog.setUniformValue("u_fx_intensity", 0.5)
            return

        tf = st.transform
        prog.setUniformValue("u_pos", float(tf.pos_x), float(tf.pos_y))
        prog.setUniformValue("u_scale", float(tf.scale_x), float(tf.scale_y))
        prog.setUniformValue("u_rot_rad", math.radians(float(tf.rotation_deg)))
        prog.setUniformValue("u_alpha", float(tf.alpha))

        ch = st.chroma
        prog.setUniformValue("u_chroma_on", 1 if ch.enabled else 0)
        prog.setUniformValue("u_chroma_color", float(ch.color_rgb[0]), float(ch.color_rgb[1]), float(ch.color_rgb[2]))
        prog.setUniformValue("u_chroma_intensity", float(ch.intensity))
        prog.setUniformValue("u_chroma_shadow", float(ch.shadow))
        prog.setUniformValue("u_chroma_edge", float(ch.edge_smooth))
        prog.setUniformValue("u_chroma_spill", float(ch.spill))

        mk = st.mask
        prog.setUniformValue("u_mask_shape", int(mk.shape_id))
        prog.setUniformValue("u_mask_center", float(mk.center_x), float(mk.center_y))
        prog.setUniformValue("u_mask_size", float(mk.width), float(mk.height))
        prog.setUniformValue("u_mask_rot_rad", math.radians(float(mk.rotation_deg)))
        prog.setUniformValue("u_mask_feather", float(mk.feather))
        prog.setUniformValue("u_mask_round", float(mk.round_corner))
        prog.setUniformValue("u_mask_invert", 1 if mk.invert else 0)

        col = st.color
        prog.setUniformValue("u_brightness", float(col.brightness))
        prog.setUniformValue("u_contrast", float(col.contrast))
        prog.setUniformValue("u_saturation", float(col.saturation))
        prog.setUniformValue("u_temperature", float(col.temperature))
        prog.setUniformValue("u_tint", float(col.tint))
        prog.setUniformValue("u_fade", float(col.fade))
        prog.setUniformValue("u_vignette", float(col.vignette))
        prog.setUniformValue("u_sharpen", float(col.sharpen))

        fx = st.fx
        prog.setUniformValue("u_fx_mode", int(fx.mode_id))
        prog.setUniformValue("u_fx_intensity", float(fx.intensity))

    def _get_cached_overlay_pixmap(self, path_str: str) -> QPixmap | None:
        if path_str in self._overlay_pixmaps:
            return self._overlay_pixmaps[path_str]
        p = Path(path_str)
        if not p.exists() or p.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp", ".bmp"):
            return None
        pm = QPixmap(str(p))
        if pm.isNull():
            return None
        if len(self._overlay_pixmaps) > 32:
            self._overlay_pixmaps.clear()
        self._overlay_pixmaps[path_str] = pm
        return pm

    def _paint_active_layers_hud(self, painter: QPainter, rect: QRectF) -> None:
        st = self._state
        if st is None:
            return
        for ov in st.active_overlays:
            pm = self._get_cached_overlay_pixmap(str(ov.get("path") or ""))
            if pm is None:
                continue
            cx = rect.left() + (float(ov.get("x_norm", 0.0)) + 1.0) * 0.5 * rect.width()
            cy = rect.top() + (1.0 - float(ov.get("y_norm", 0.0))) * 0.5 * rect.height()
            sx = max(0.05, float(ov.get("scale_x", 1.0)))
            sy = max(0.05, float(ov.get("scale_y", 1.0)))
            tw = rect.width() * 0.34 * sx
            th = tw * (pm.height() / max(1.0, pm.width())) * (sy / sx)
            painter.save()
            painter.translate(cx, cy)
            painter.rotate(float(ov.get("rotation_deg", 0.0)))
            painter.setOpacity(max(0.0, min(1.0, float(ov.get("alpha", 1.0)))))
            painter.drawPixmap(QRectF(-tw * 0.5, -th * 0.5, tw, th), pm, QRectF(pm.rect()))
            painter.restore()

        for cap in st.active_captions:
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

    def paintGL(self) -> None:
        ctx = QOpenGLContext.currentContext()
        if ctx is not None:
            fn = ctx.functions()
            fn.glClearColor(0.055, 0.063, 0.082, 1.0)
            fn.glClear(_GL_COLOR_BUFFER_BIT)

        rect = self.displayed_pixmap_rect()
        if self._gl_ready and self._program is not None and self._vao is not None and self._frame_rgb is not None:
            self._upload_frame_texture()
            if self._tex is not None:
                self._vao.bind()
                self._program.bind()
                self._tex.bind(0)
                self._apply_uniforms(self._program, rect)
                if ctx is not None:
                    ctx.functions().glDrawArrays(_GL_TRIANGLE_STRIP, 0, 4)
                self._tex.release(0)
                self._program.release()
                self._vao.release()

        painter = QPainter(self)
        if self._frame_rgb is None:
            painter.setPen(QColor(TEXT_MUTED))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self._placeholder_text)
        else:
            self._paint_active_layers_hud(painter, rect)
            self._paint_hud_overlays(painter, rect, draw_split_pixmap=False)
        painter.end()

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
