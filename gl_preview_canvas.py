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
from PySide6.QtGui import QColor, QFont, QFontDatabase, QFontMetrics, QImage, QMouseEvent, QOpenGLContext, QPainter, QPen, QPixmap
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
    targetPointConfirmed = Signal(float, float)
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
        self._uniform_locs: dict[str, int] = {}

        self._overlay_pixmaps: dict[str, QPixmap] = {}
        self._font_family_cache: dict[str, str] = {}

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
        self._uniform_locs.clear()
        self._gl_ready = True

    def resizeGL(self, w: int, h: int) -> None:
        ctx = QOpenGLContext.currentContext()
        if ctx is not None:
            dpr = float(self.devicePixelRatioF() or 1.0)
            ctx.functions().glViewport(0, 0, max(1, int(round(w * dpr))), max(1, int(round(h * dpr))))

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

        rgba = np.empty((h, w, 4), dtype=np.uint8)
        rgba[:, :, :3] = self._frame_rgb
        rgba[:, :, 3] = 255
        fn.glPixelStorei(_GL_UNPACK_ALIGNMENT, 4)
        self._tex.setData(
            QOpenGLTexture.PixelFormat.RGBA,
            QOpenGLTexture.PixelType.UInt8,
            rgba.tobytes(),
        )
        self._tex_dirty = False

    def _set_uniform(self, prog: QOpenGLShaderProgram, name: str, *vals: int | float) -> None:
        loc = self._uniform_locs.get(name)
        if loc is None:
            loc = int(prog.uniformLocation(name))
            self._uniform_locs[name] = loc
        if loc < 0:
            return
        if len(vals) == 1:
            v = vals[0]
            if isinstance(v, bool):
                prog.setUniformValue1i(loc, 1 if v else 0)
            elif isinstance(v, int):
                prog.setUniformValue1i(loc, v)
            else:
                prog.setUniformValue1f(loc, float(v))
        elif len(vals) == 2:
            prog.setUniformValue(loc, float(vals[0]), float(vals[1]))
        elif len(vals) == 3:
            prog.setUniformValue(loc, float(vals[0]), float(vals[1]), float(vals[2]))
        elif len(vals) == 4:
            prog.setUniformValue(loc, float(vals[0]), float(vals[1]), float(vals[2]), float(vals[3]))

    def _apply_uniforms(self, prog: QOpenGLShaderProgram, rect: QRectF) -> None:
        w = max(1.0, float(self.width()))
        h = max(1.0, float(self.height()))
        self._set_uniform(prog, "u_viewport_scale", float(rect.width() / w), float(rect.height() / h))
        self._set_uniform(prog, "u_tex", 0)
        self._set_uniform(prog, "u_texel_size", 1.0 / max(1, self._tex_w), 1.0 / max(1, self._tex_h))
        aspect = float(self._tex_w) / max(1.0, float(self._tex_h))
        self._set_uniform(prog, "u_aspect", aspect)

        st = self._state
        self._set_uniform(prog, "u_time", float(st.tl_sec) if st else 0.0)
        self._set_uniform(prog, "u_split_enabled", 1 if self._split_enabled else 0)
        self._set_uniform(prog, "u_split_ratio", float(self._split_ratio))

        if st is None:
            self._set_uniform(prog, "u_pos", 0.0, 0.0)
            self._set_uniform(prog, "u_scale", 1.0, 1.0)
            self._set_uniform(prog, "u_rot_rad", 0.0)
            self._set_uniform(prog, "u_alpha", 1.0)
            self._set_uniform(prog, "u_chroma_on", 0)
            self._set_uniform(prog, "u_chroma_color", 0.0, 0.85, 0.0)
            self._set_uniform(prog, "u_chroma_intensity", 0.2)
            self._set_uniform(prog, "u_chroma_shadow", 0.0)
            self._set_uniform(prog, "u_chroma_edge", 0.05)
            self._set_uniform(prog, "u_chroma_spill", 0.1)
            self._set_uniform(prog, "u_mask_shape", 0)
            self._set_uniform(prog, "u_mask_center", 0.0, 0.0)
            self._set_uniform(prog, "u_mask_size", 0.5, 0.5)
            self._set_uniform(prog, "u_mask_rot_rad", 0.0)
            self._set_uniform(prog, "u_mask_feather", 0.05)
            self._set_uniform(prog, "u_mask_round", 0.0)
            self._set_uniform(prog, "u_mask_invert", 0)
            self._set_uniform(prog, "u_brightness", 0.0)
            self._set_uniform(prog, "u_contrast", 1.0)
            self._set_uniform(prog, "u_saturation", 1.0)
            self._set_uniform(prog, "u_temperature", 0.0)
            self._set_uniform(prog, "u_tint", 0.0)
            self._set_uniform(prog, "u_fade", 0.0)
            self._set_uniform(prog, "u_vignette", 0.0)
            self._set_uniform(prog, "u_sharpen", 0.0)
            self._set_uniform(prog, "u_fx_mode", 0)
            self._set_uniform(prog, "u_fx_intensity", 0.5)
            self._set_uniform(prog, "u_glass_count", 0)
            return

        tf = st.transform
        self._set_uniform(prog, "u_pos", float(tf.pos_x), float(tf.pos_y))
        self._set_uniform(prog, "u_scale", float(tf.scale_x), float(tf.scale_y))
        self._set_uniform(prog, "u_rot_rad", math.radians(float(tf.rotation_deg)))
        self._set_uniform(prog, "u_alpha", float(tf.alpha))

        ch = st.chroma
        self._set_uniform(prog, "u_chroma_on", 1 if ch.enabled else 0)
        self._set_uniform(prog, "u_chroma_color", float(ch.color_rgb[0]), float(ch.color_rgb[1]), float(ch.color_rgb[2]))
        self._set_uniform(prog, "u_chroma_intensity", float(ch.intensity))
        self._set_uniform(prog, "u_chroma_shadow", float(ch.shadow))
        self._set_uniform(prog, "u_chroma_edge", float(ch.edge_smooth))
        self._set_uniform(prog, "u_chroma_spill", float(ch.spill))

        mk = st.mask
        self._set_uniform(prog, "u_mask_shape", int(mk.shape_id))
        self._set_uniform(prog, "u_mask_center", float(mk.center_x), float(mk.center_y))
        self._set_uniform(prog, "u_mask_size", float(mk.width), float(mk.height))
        self._set_uniform(prog, "u_mask_rot_rad", math.radians(float(mk.rotation_deg)))
        self._set_uniform(prog, "u_mask_feather", float(mk.feather))
        self._set_uniform(prog, "u_mask_round", float(mk.round_corner))
        self._set_uniform(prog, "u_mask_invert", 1 if mk.invert else 0)

        col = st.color
        self._set_uniform(prog, "u_brightness", float(col.brightness))
        self._set_uniform(prog, "u_contrast", float(col.contrast))
        self._set_uniform(prog, "u_saturation", float(col.saturation))
        self._set_uniform(prog, "u_temperature", float(col.temperature))
        self._set_uniform(prog, "u_tint", float(col.tint))
        self._set_uniform(prog, "u_fade", float(col.fade))
        self._set_uniform(prog, "u_vignette", float(col.vignette))
        self._set_uniform(prog, "u_sharpen", float(col.sharpen))

        fx = st.fx
        self._set_uniform(prog, "u_fx_mode", int(fx.mode_id))
        self._set_uniform(prog, "u_fx_intensity", float(fx.intensity))

        grects = list(getattr(st, "glass_rects", []) or [])
        self._set_uniform(prog, "u_glass_count", min(2, len(grects)))
        for idx, name_pair in enumerate((("u_glass_box0", "u_glass_param0"), ("u_glass_box1", "u_glass_param1"))):
            if idx < len(grects):
                gr = grects[idx]
                self._set_uniform(prog, name_pair[0], gr["cx_uv"], gr["cy_uv"], gr["hw_uv"], gr["hh_uv"])
                self._set_uniform(prog, name_pair[1], gr["radius_uv"], gr["blur_px"], gr["refract"], gr["alpha"])
            else:
                self._set_uniform(prog, name_pair[0], 0.0, 0.0, 0.0, 0.0)
                self._set_uniform(prog, name_pair[1], 0.0, 0.0, 0.0, 0.0)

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

    def _overlay_to_pixmap(self, ov: dict[str, Any]) -> QPixmap | None:
        if isinstance(ov.get("fx_card_spec"), dict) and isinstance(ov.get("dynamic_motion"), dict):
            import chart_renderer as cr

            mot = ov["dynamic_motion"]
            rgba = np.ascontiguousarray(
                cr.render_glass_card_fg_rgba(
                    ov["fx_card_spec"],
                    float(mot.get("prog", 1.0)),
                    int(mot.get("w_px", 560)),
                    int(mot.get("h_px", 360)),
                ),
                dtype=np.uint8,
            )
            h, w = int(rgba.shape[0]), int(rgba.shape[1])
            qim = QImage(rgba.data, w, h, 4 * w, QImage.Format.Format_RGBA8888).copy()
            return QPixmap.fromImage(qim)
        path_str = str(ov.get("path") or "")
        if not path_str:
            return None
        if ov.get("is_video") or Path(path_str).suffix.lower() in (".mp4", ".mov", ".mkv", ".webm", ".avi"):
            import timeline_dag as tdag

            rgba = tdag.sample_overlay_rgba(path_str, float(ov.get("local_sec", 0.0)))
            if rgba is None:
                return None
            rgba = np.ascontiguousarray(rgba, dtype=np.uint8)
            h, w = int(rgba.shape[0]), int(rgba.shape[1])
            qim = QImage(rgba.data, w, h, 4 * w, QImage.Format.Format_RGBA8888).copy()
            return QPixmap.fromImage(qim)
        return self._get_cached_overlay_pixmap(path_str)

    def _paint_single_overlay(self, painter: QPainter, rect: QRectF, ov: dict[str, Any], st: Any) -> None:
        pm = self._overlay_to_pixmap(ov)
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
        if isinstance(ov.get("fx_card_spec"), dict) and isinstance(ov.get("dynamic_motion"), dict):
            cw = float(getattr(st, "canvas_width", 1080) or 1080)
            tw = max(16.0, rect.width() * (pm.width() / cw))
            th = tw * (pm.height() / max(1.0, pm.width()))
        elif tname.startswith("studio_claude_fx") or tname.startswith("studio_fx_subject_cutout") or tname == "subject_cutout_overlay":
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

    def _resolve_font_family(self, font_path: str) -> str:
        fp = str(font_path or "").strip()
        if not fp:
            return "Arial"
        if fp in self._font_family_cache:
            return self._font_family_cache[fp]
        fam = ""
        if Path(fp).exists():
            fid = QFontDatabase.addApplicationFont(fp)
            if fid >= 0:
                fams = QFontDatabase.applicationFontFamilies(fid)
                if fams:
                    fam = str(fams[0])
        if not fam:
            fam = Path(fp).stem.split("-")[0] or "Arial"
        self._font_family_cache[fp] = fam
        return fam

    def _paint_active_layers_hud(self, painter: QPainter, rect: QRectF) -> None:
        st = self._state
        if st is None:
            return
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        cutout_drawn = False
        cut_path = getattr(st, "subject_cutout_path", None)
        cut_start = float(getattr(st, "subject_cutout_start_sec", 0.0) or 0.0)
        c_tf = getattr(st, "cutout_transform", None) or getattr(st, "transform", None)
        cut_dict = (
            {
                "path": str(cut_path),
                "is_video": Path(cut_path).suffix.lower() != ".png",
                "local_sec": max(0.0, float(getattr(st, "tl_sec", 0.0)) - cut_start),
                "track_name": "studio_fx_subject_cutout",
                "render_index": 14500,
                "x_norm": float(getattr(c_tf, "pos_x", 0.0)),
                "y_norm": float(getattr(c_tf, "pos_y", 0.0)),
                "scale_x": float(getattr(c_tf, "scale_x", 1.0)),
                "scale_y": float(getattr(c_tf, "scale_y", 1.0)),
                "rotation_deg": float(getattr(c_tf, "rotation_deg", 0.0)),
                "alpha": float(getattr(c_tf, "alpha", 1.0)),
            }
            if cut_path is not None
            else None
        )
        for ov in st.active_overlays:
            r_idx = int(ov.get("render_index", 14200))
            if (not cutout_drawn) and r_idx >= 14500 and cut_dict is not None and Path(cut_path).exists():
                self._paint_single_overlay(painter, rect, cut_dict, st)
                cutout_drawn = True
            self._paint_single_overlay(painter, rect, ov, st)
        if (not cutout_drawn) and cut_dict is not None and Path(cut_path).exists() and any(
            int(o.get("render_index", 14200)) < 14500
            for o in st.active_overlays
        ):
            self._paint_single_overlay(painter, rect, cut_dict, st)

        for cap in st.active_captions:
            cx = rect.left() + (float(cap.x_norm) + 1.0) * 0.5 * rect.width()
            cy = rect.top() + (1.0 - float(cap.y_norm)) * 0.5 * rect.height()
            px = max(12, int(round(rect.height() * 0.052 * max(0.35, float(cap.size) * float(getattr(cap, "scale", 1.0)) / 8.5))))
            # Render 2x supersampled crisp caption bitmap so OpenGL painter never smears glyphs
            ss = 2
            fam = self._resolve_font_family(cap.font_path)
            fnt = QFont(fam)
            fnt.setPixelSize(px * ss)
            fnt.setBold(True)
            fm = QFontMetrics(fnt)
            tw_ss = fm.horizontalAdvance(cap.text) + 28 * ss
            th_ss = fm.height() + 14 * ss
            buf = QImage(max(4, tw_ss), max(4, th_ss), QImage.Format.Format_RGBA8888)
            buf.fill(Qt.GlobalColor.transparent)
            tp = QPainter(buf)
            tp.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            tp.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
            tp.setFont(fnt)
            tbox = QRectF(0, 0, tw_ss, th_ss)
            if cap.bg_hex:
                tp.setPen(Qt.PenStyle.NoPen)
                tp.setBrush(QColor(cap.bg_hex))
                tp.drawRoundedRect(tbox, 12.0, 12.0)
            tp.setPen(QColor(cap.stroke_hex or "#0F0F0F"))
            for ox, oy in ((-2, -2), (2, -2), (-2, 2), (2, 2), (0, 3)):
                tp.drawText(tbox.translated(ox, oy), Qt.AlignmentFlag.AlignCenter, cap.text)
            tp.setPen(QColor(cap.color_hex or "#FFFFFF"))
            tp.drawText(tbox, Qt.AlignmentFlag.AlignCenter, cap.text)
            tp.end()

            tw, th = tw_ss / ss, th_ss / ss
            box = QRectF(-tw * 0.5, -th * 0.5, tw, th)
            painter.save()
            painter.translate(cx, cy)
            painter.rotate(float(getattr(cap, "rotation_deg", 0.0)))
            painter.setOpacity(max(0.0, min(1.0, float(getattr(cap, "alpha", 1.0)))))
            painter.drawImage(box, buf)
            painter.restore()

    def paintGL(self) -> None:
        ctx = QOpenGLContext.currentContext()
        if ctx is not None:
            fn = ctx.functions()
            fn.glClearColor(0.055, 0.063, 0.082, 1.0)
            fn.glClear(_GL_COLOR_BUFFER_BIT)

        rect = self.displayed_pixmap_rect()
        rendered_gl = False
        if self._gl_ready and self._program is not None and self._vao is not None and self._frame_rgb is not None:
            self._upload_frame_texture()
            if self._tex is not None:
                self._vao.bind()
                self._program.bind()
                self._tex.bind(0)
                self._apply_uniforms(self._program, rect)
                if ctx is not None:
                    ctx.functions().glDrawArrays(_GL_TRIANGLE_STRIP, 0, 4)
                    rendered_gl = True
                self._tex.release(0)
                self._program.release()
                self._vao.release()

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        if self._frame_rgb is None:
            painter.fillRect(self.rect(), QColor("#0E121B"))
            painter.setPen(QColor("#CBD5E1"))
            painter.drawText(self.rect().adjusted(16, 16, -16, -16), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self._placeholder_text)
        else:
            if not rendered_gl:
                qimg = QImage(
                    self._frame_rgb.data,
                    self._frame_w,
                    self._frame_h,
                    self._frame_w * 3,
                    QImage.Format.Format_RGB888,
                )
                painter.drawImage(rect, qimg)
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
