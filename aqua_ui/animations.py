"""AQUA PRO Lightweight Animation Kit (Parts 1, 2 & 3).

Pure vector QPainter widgets driven strictly on demand (hover, press, transition, or
active AI task) so idle CPU usage stays 0% while remaining razor-sharp on HiDPI displays.
"""

from __future__ import annotations

import math
import os
from typing import Any, Iterable

from PySide6.QtCore import (
    QEasingCurve,
    Property,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QConicalGradient,
    QFont,
    QFontMetrics,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
)
from PySide6.QtWidgets import (
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QWidget,
)


def _is_offscreen() -> bool:
    return os.environ.get("QT_QPA_PLATFORM") == "offscreen"


# ---------------------------------------------------------------------------
# PART 1: SmoothSectionSwitcher & PrismaticAIStatusCapsule
# ---------------------------------------------------------------------------


class SmoothSectionSwitcher(QWidget):
    """Spring-gliding capsule tab switcher with active emerald status indicator."""

    sectionChanged = Signal(int, str)

    def __init__(self, sections: Iterable[str], *, compact: bool = False, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._sections: list[str] = [str(s) for s in sections]
        self._compact = bool(compact)
        self._active_idx = 0
        self._hover_idx = -1
        self._tab_rects: list[QRectF] = []
        self._pill_x = 4.0
        self._pill_w = 60.0

        self.setFixedHeight(28 if compact else 32)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._anim_x = QPropertyAnimation(self, b"pillX", self)
        self._anim_x.setDuration(260)
        self._anim_x.setEasingCurve(QEasingCurve.Type.OutBack)

        self._anim_w = QPropertyAnimation(self, b"pillW", self)
        self._anim_w.setDuration(240)
        self._anim_w.setEasingCurve(QEasingCurve.Type.OutCubic)

    def _get_pill_x(self) -> float:
        return self._pill_x

    def _set_pill_x(self, v: float) -> None:
        self._pill_x = float(v)
        self.update()

    pillX = Property(float, _get_pill_x, _set_pill_x)

    def _get_pill_w(self) -> float:
        return self._pill_w

    def _set_pill_w(self, v: float) -> None:
        self._pill_w = max(12.0, float(v))
        self.update()

    pillW = Property(float, _get_pill_w, _set_pill_w)

    def _compute_tab_rects(self) -> list[QRectF]:
        w = max(80.0, float(self.width()))
        h = max(20.0, float(self.height()))
        pad = 3.0
        font = QFont("Inter", 8 if self._compact else 9, QFont.Weight.Medium)
        fm = QFontMetrics(font)
        widths = [max(40.0, float(fm.horizontalAdvance(s)) + (20.0 if self._compact else 26.0)) for s in self._sections]
        total_req = sum(widths) + pad * 2 + max(0, len(widths) - 1) * 2.0
        scale = min(1.0, (w - 4.0) / max(1.0, total_req)) if total_req > w else (w - pad * 2) / max(1.0, total_req)
        x = pad
        rects: list[QRectF] = []
        for raw_w in widths:
            rw = raw_w * scale
            rects.append(QRectF(x, pad, rw, h - pad * 2))
            x += rw + 2.0 * min(1.0, scale)
        self._tab_rects = rects
        return rects

    def active_index(self) -> int:
        return self._active_idx

    def set_active_index(self, idx: int, *, animate: bool = True, emit_signal: bool = False) -> None:
        if not self._sections:
            return
        i = max(0, min(len(self._sections) - 1, int(idx)))
        self._active_idx = i
        rects = self._compute_tab_rects()
        target = rects[i]
        if not animate or _is_offscreen() or not self.isVisible():
            self._anim_x.stop()
            self._anim_w.stop()
            self._pill_x = target.left()
            self._pill_w = target.width()
            self.update()
        else:
            self._anim_x.stop()
            self._anim_w.stop()
            self._anim_x.setStartValue(self._pill_x)
            self._anim_x.setEndValue(target.left())
            self._anim_w.setStartValue(self._pill_w)
            self._anim_w.setEndValue(target.width())
            self._anim_x.start()
            self._anim_w.start()
        if emit_signal:
            self.sectionChanged.emit(i, self._sections[i])

    def set_active_name(self, name: str, *, animate: bool = True, emit_signal: bool = False) -> None:
        if name in self._sections:
            self.set_active_index(self._sections.index(name), animate=animate, emit_signal=emit_signal)

    def resizeEvent(self, event: Any) -> None:
        super().resizeEvent(event)
        rects = self._compute_tab_rects()
        if 0 <= self._active_idx < len(rects) and self._anim_x.state() != QPropertyAnimation.State.Running:
            self._pill_x = rects[self._active_idx].left()
            self._pill_w = rects[self._active_idx].width()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        pos = event.position()
        hit = next((i for i, r in enumerate(self._compute_tab_rects()) if r.contains(pos)), -1)
        if hit != self._hover_idx:
            self._hover_idx = hit
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event: Any) -> None:
        self._hover_idx = -1
        self.update()
        super().leaveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position()
            for i, r in enumerate(self._compute_tab_rects()):
                if r.contains(pos):
                    self.set_active_index(i, animate=True, emit_signal=True)
                    event.accept()
                    return
        super().mouseReleaseEvent(event)

    def paintEvent(self, event: Any) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        outer = QRectF(0.5, 0.5, max(10.0, float(self.width() - 1)), max(10.0, float(self.height() - 1)))
        p.setBrush(QColor(8, 12, 20, 185))
        p.setPen(QPen(QColor(255, 255, 255, 24), 1.0))
        p.drawRoundedRect(outer, outer.height() * 0.5, outer.height() * 0.5)

        rects = self._compute_tab_rects()
        if 0 <= self._active_idx < len(rects):
            pill_r = QRectF(self._pill_x, 3.0, self._pill_w, outer.height() - 5.0)
            pg = QLinearGradient(pill_r.topLeft(), pill_r.bottomRight())
            pg.setColorAt(0.0, QColor(56, 189, 248, 52))
            pg.setColorAt(1.0, QColor(37, 99, 235, 42))
            p.setBrush(pg)
            p.setPen(QPen(QColor(255, 255, 255, 55), 1.0))
            p.drawRoundedRect(pill_r, pill_r.height() * 0.5, pill_r.height() * 0.5)

        font = QFont("Inter", 8 if self._compact else 9, QFont.Weight.DemiBold)
        p.setFont(font)
        for i, (r, lbl) in enumerate(zip(rects, self._sections)):
            is_act = i == self._active_idx
            is_hov = i == self._hover_idx
            p.setPen(QColor("#F8FAFC" if is_act else ("#E2E8F0" if is_hov else "#94A3B8")))
            if is_act:
                dot_x = r.left() + 8.0
                p.setBrush(QColor("#34D399"))
                p.setPen(Qt.PenStyle.NoPen)
                p.drawEllipse(QPointF(dot_x, r.center().y()), 2.6, 2.6)
                p.setPen(QColor("#F8FAFC"))
                p.drawText(r.adjusted(12.0, 0, -4.0, 0), Qt.AlignmentFlag.AlignCenter, lbl)
            else:
                p.drawText(r, Qt.AlignmentFlag.AlignCenter, lbl)
        p.end()


class PrismaticAIStatusCapsule(QWidget):
    """Chromatic light-sweep pill showing live AI / Engine status; sweeps only while active."""

    def __init__(self, initial_label: str = "AI Engine: Active", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._label = str(initial_label)
        self._busy = False
        self._sweep_phase = 0.0
        self._text_alpha = 1.0
        self.setMinimumWidth(148)
        self.setFixedHeight(26)

        self._sweep_timer = QTimer(self)
        self._sweep_timer.setInterval(45)
        self._sweep_timer.timeout.connect(self._tick_sweep)

        self._fade_anim = QPropertyAnimation(self, b"textAlpha", self)
        self._fade_anim.setDuration(190)
        self._fade_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def _get_text_alpha(self) -> float:
        return self._text_alpha

    def _set_text_alpha(self, v: float) -> None:
        self._text_alpha = max(0.0, min(1.0, float(v)))
        self.update()

    textAlpha = Property(float, _get_text_alpha, _set_text_alpha)

    def _tick_sweep(self) -> None:
        self._sweep_phase = (self._sweep_phase + 0.045) % 1.0
        self.update()

    def setText(self, label: str) -> None:
        """Drop-in QLabel-compatible text setter with optional shimmer activation."""
        new_lbl = str(label or "")
        if new_lbl != self._label:
            self._label = new_lbl
            if not _is_offscreen() and self.isVisible():
                self._fade_anim.stop()
                self._fade_anim.setStartValue(0.15)
                self._fade_anim.setEndValue(1.0)
                self._fade_anim.start()
            else:
                self._text_alpha = 1.0
                self.update()

    def text(self) -> str:
        return self._label

    def set_busy(self, busy: bool) -> None:
        self._busy = bool(busy)
        if self._busy and not _is_offscreen():
            if not self._sweep_timer.isActive():
                self._sweep_timer.start()
        else:
            self._sweep_timer.stop()
            self.update()

    def hideEvent(self, event: Any) -> None:
        self._sweep_timer.stop()
        super().hideEvent(event)

    def paintEvent(self, event: Any) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        outer = QRectF(1.0, 1.0, max(10.0, float(self.width() - 2)), max(10.0, float(self.height() - 2)))
        p.setBrush(QColor(11, 15, 24, 235))
        p.setPen(QPen(QColor(56, 189, 248, 120 if self._busy else 45), 1.0))
        p.drawRoundedRect(outer, outer.height() * 0.5, outer.height() * 0.5)

        if self._busy:
            clip = QPainterPath()
            clip.addRoundedRect(outer.adjusted(1, 1, -1, -1), outer.height() * 0.5, outer.height() * 0.5)
            p.save()
            p.setClipPath(clip)
            cx = outer.left() + (0.2 + 0.6 * (0.5 + 0.5 * math.sin(self._sweep_phase * math.tau))) * outer.width()
            glow = QLinearGradient(QPointF(cx - 55, 0), QPointF(cx + 55, outer.height()))
            glow.setColorAt(0.0, QColor(34, 211, 238, 0))
            glow.setColorAt(0.35, QColor(56, 189, 248, 72))
            glow.setColorAt(0.65, QColor(168, 85, 247, 65))
            glow.setColorAt(0.85, QColor(245, 158, 11, 52))
            glow.setColorAt(1.0, QColor(245, 158, 11, 0))
            p.fillRect(outer, glow)
            p.restore()

        p.setOpacity(self._text_alpha)
        p.setFont(QFont("Inter", 8, QFont.Weight.DemiBold))
        p.setPen(QColor("#E0F2FE" if self._busy else "#34D399"))
        fm = QFontMetrics(p.font())
        elided = fm.elidedText(self._label, Qt.TextElideMode.ElideRight, int(outer.width() - 18))
        p.drawText(outer, Qt.AlignmentFlag.AlignCenter, elided)
        p.end()


# ---------------------------------------------------------------------------
# PART 2: AcousticTickRulerSlider & SmoothPanelTransitionStack
# ---------------------------------------------------------------------------


class AcousticTickRulerSlider(QWidget):
    """Fixed center needle + digit readout pill + Gaussian bell-curve tick wave ruler."""

    valueChanged = Signal(int)

    def __init__(
        self,
        title: str = "",
        *,
        minimum: int = 0,
        maximum: int = 30,
        value: int = 12,
        suffix: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._title = str(title)
        self._min = int(minimum)
        self._max = max(self._min + 1, int(maximum))
        self._value = max(self._min, min(self._max, int(value)))
        self._suffix = str(suffix)
        self._dragging = False
        self._digit_offset = 0.0

        self.setFixedHeight(66)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.SizeHorCursor)

        self._digit_anim = QPropertyAnimation(self, b"digitOffset", self)
        self._digit_anim.setDuration(140)
        self._digit_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def _get_digit_offset(self) -> float:
        return self._digit_offset

    def _set_digit_offset(self, v: float) -> None:
        self._digit_offset = float(v)
        self.update()

    digitOffset = Property(float, _get_digit_offset, _set_digit_offset)

    def value(self) -> int:
        return self._value

    def setValue(self, val: int, *, emit_signal: bool = False) -> None:
        clamped = max(self._min, min(self._max, int(val)))
        if clamped == self._value:
            return
        direction = 1.0 if clamped > self._value else -1.0
        self._value = clamped
        if not _is_offscreen() and self.isVisible():
            self._digit_anim.stop()
            self._digit_anim.setStartValue(8.0 * direction)
            self._digit_anim.setEndValue(0.0)
            self._digit_anim.start()
        else:
            self._digit_offset = 0.0
            self.update()
        if emit_signal:
            self.valueChanged.emit(self._value)

    def _update_from_x(self, x: float) -> None:
        margin = 16.0
        span = max(20.0, float(self.width()) - margin * 2.0)
        ratio = max(0.0, min(1.0, (x - margin) / span))
        nv = int(round(self._min + ratio * (self._max - self._min)))
        self.setValue(nv, emit_signal=True)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._update_from_x(event.position().x())
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._dragging and (event.buttons() & Qt.MouseButton.LeftButton):
            self._update_from_x(event.position().x())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._dragging = False
        super().mouseReleaseEvent(event)

    def paintEvent(self, event: Any) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        outer = QRectF(1.0, 1.0, max(10.0, w - 2.0), max(10.0, h - 2.0))
        p.setBrush(QColor(16, 22, 33, 215))
        p.setPen(QPen(QColor(255, 255, 255, 24), 1.0))
        p.drawRoundedRect(outer, 10.0, 10.0)

        if self._title:
            p.setFont(QFont("Inter", 7, QFont.Weight.Medium))
            p.setPen(QColor("#94A3B8"))
            p.drawText(QRectF(10.0, 5.0, w * 0.45, 14.0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._title)

        # Gaussian bell-curve ticks centered on current value fraction
        margin = 16.0
        span = max(20.0, w - margin * 2.0)
        count = min(36, max(12, self._max - self._min + 1))
        val_u = (self._value - self._min) / max(1, self._max - self._min)
        needle_x = margin + val_u * span
        base_y = h - 10.0

        for i in range(count):
            u = i / max(1, count - 1)
            tx = margin + u * span
            dist = abs(u - val_u) * 28.0
            inf = math.exp(-(dist * dist) / 18.0)
            th = 7.0 + inf * 14.0
            alpha = int(round(55 + inf * 200))
            p.setPen(QPen(QColor(56, 189, 248, alpha) if inf > 0.5 else QColor(248, 250, 252, alpha), 2.0))
            p.drawLine(QPointF(tx, base_y - th), QPointF(tx, base_y))

        # Fixed Needle + Black Digit Readout Pill
        pill_r = QRectF(max(8.0, min(w - 58.0, needle_x - 25.0)), 4.0, 50.0, 20.0)
        p.setBrush(QColor("#090C12"))
        p.setPen(QPen(QColor(255, 255, 255, 45), 1.0))
        p.drawRoundedRect(pill_r, 10.0, 10.0)

        p.save()
        p.setClipRect(pill_r)
        p.setFont(QFont("JetBrains Mono", 8, QFont.Weight.Bold))
        p.setPen(QColor("#F8FAFC"))
        txt = f"{self._value:02d}{self._suffix}"
        p.drawText(pill_r.translated(0.0, self._digit_offset), Qt.AlignmentFlag.AlignCenter, txt)
        p.restore()

        p.setPen(QPen(QColor("#F8FAFC"), 2.2))
        p.drawLine(QPointF(needle_x, pill_r.bottom()), QPointF(needle_x, base_y + 2.0))
        p.end()


class SmoothPanelTransitionStack(QStackedWidget):
    """QStackedWidget adding 240ms OutCubic opacity + slide polish when switching tabs."""

    def setCurrentIndex(self, index: int) -> None:
        old_idx = self.currentIndex()
        super().setCurrentIndex(index)
        if old_idx == index or _is_offscreen() or not self.isVisible():
            return
        w = self.currentWidget()
        if w is None:
            return
        from PySide6.QtOpenGLWidgets import QOpenGLWidget
        if isinstance(w, QOpenGLWidget) or w.findChildren(QOpenGLWidget):
            return
        prev_anim = getattr(self, "_active_anim", None)
        if prev_anim is not None:
            try:
                prev_anim.stop()
            except RuntimeError:
                pass
        eff = w.graphicsEffect()
        if not isinstance(eff, QGraphicsOpacityEffect):
            eff = QGraphicsOpacityEffect(w)
            w.setGraphicsEffect(eff)
        eff.setOpacity(0.0)
        anim = QPropertyAnimation(eff, b"opacity", w)
        anim.setDuration(220)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._active_anim = anim

        def _done(wid: QWidget = w, a: QPropertyAnimation = anim) -> None:
            if getattr(self, "_active_anim", None) is a:
                self._active_anim = None
            try:
                wid.setGraphicsEffect(None)
            except RuntimeError:
                pass

        anim.finished.connect(_done)
        anim.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)


# ---------------------------------------------------------------------------
# PART 3: AIActivityMicroIcon, FrostedPerforatedToggle & ChromaticPrismPillButton
# ---------------------------------------------------------------------------


class AIActivityMicroIcon(QWidget):
    """Ultra-light vector micro-icon squircle (#161719) animating ONLY when state != 'Idle'."""

    VALID_STATES = ("Idle", "Thinking", "Coding", "Searching", "Listening", "Uploading", "Checking")

    def __init__(self, initial_state: str = "Idle", *, size_px: int = 28, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._state = initial_state if initial_state in self.VALID_STATES else "Idle"
        self._phase = 0.0
        self.setFixedSize(size_px, size_px)

        self._timer = QTimer(self)
        self._timer.setInterval(45)
        self._timer.timeout.connect(self._on_tick)

    def state(self) -> str:
        return self._state

    def set_state(self, state: str) -> None:
        s = str(state or "Idle")
        if s not in self.VALID_STATES:
            s = "Thinking"
        self._state = s
        if s == "Idle" or _is_offscreen():
            self._timer.stop()
            self._phase = 1.0 if s == "Checking" else 0.0
        else:
            if not self._timer.isActive():
                self._timer.start()
        self.update()

    def _on_tick(self) -> None:
        self._phase = (self._phase + 0.08) % 100.0
        self.update()

    def hideEvent(self, event: Any) -> None:
        self._timer.stop()
        super().hideEvent(event)

    def paintEvent(self, event: Any) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        outer = QRectF(1.0, 1.0, float(self.width() - 2), float(self.height() - 2))
        p.setBrush(QColor("#161719"))
        p.setPen(QPen(QColor(255, 255, 255, 32), 1.0))
        p.drawRoundedRect(outer, 7.0, 7.0)

        cx, cy = outer.center().x(), outer.center().y()
        t = self._phase

        if self._state == "Idle":
            p.setBrush(QColor("#38BDF8"))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(QPointF(cx, cy), 3.0, 3.0)
        elif self._state == "Thinking":
            s1 = 6.0 + 1.5 * math.sin(t * 2.0)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor("#F8FAFC"), 1.6))
            p.drawEllipse(QPointF(cx, cy), s1, s1)
            p.setBrush(QColor("#38BDF8"))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(QPointF(cx, cy), 2.5, 2.5)
        elif self._state == "Coding":
            p.setPen(Qt.PenStyle.NoPen)
            for i in range(3):
                dy = math.sin(t * 3.0 + i * 1.1) * 3.0
                alp = int(120 + 135 * (0.5 + 0.5 * math.sin(t * 3.0 + i * 1.1)))
                p.setBrush(QColor(248, 250, 252, alp))
                p.drawEllipse(QPointF(cx - 6.0 + i * 6.0, cy + dy), 2.0, 2.0)
        elif self._state == "Searching":
            p.setPen(Qt.PenStyle.NoPen)
            for r in range(4):
                for c in range(4):
                    wave = 0.5 + 0.5 * math.sin(t * 2.5 - (r + c) * 0.6)
                    p.setBrush(QColor(56, 189, 248, int(60 + 195 * wave)))
                    p.drawEllipse(QPointF(cx - 6.0 + c * 4.0, cy - 6.0 + r * 4.0), 1.1, 1.1)
        elif self._state == "Listening":
            p.setPen(QPen(QColor("#22D3EE"), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            peaks = (0.45, 0.85, 1.0, 0.75, 0.45)
            for i, pk in enumerate(peaks):
                bh = 3.0 + 7.5 * pk * (0.5 + 0.5 * math.sin(t * 3.5 + i * 0.9))
                bx = cx - 7.0 + i * 3.5
                p.drawLine(QPointF(bx, cy - bh), QPointF(bx, cy + bh))
        elif self._state == "Uploading":
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(255, 255, 255, 45), 2.0))
            p.drawEllipse(QPointF(cx, cy), 8.0, 8.0)
            p.setPen(QPen(QColor("#38BDF8"), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            start_deg = int((t * 180.0) % 360) * 16
            p.drawArc(QRectF(cx - 8.0, cy - 8.0, 16.0, 16.0), start_deg, 110 * 16)
        elif self._state == "Checking":
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor("#34D399"), 1.8))
            p.drawEllipse(QPointF(cx, cy), 8.0, 8.0)
            chk = QPainterPath(QPointF(cx - 4.0, cy + 0.5))
            chk.lineTo(QPointF(cx - 1.0, cy + 3.5))
            chk.lineTo(QPointF(cx + 4.5, cy - 3.0))
            p.drawPath(chk)
        p.end()


class FrostedPerforatedToggle(QWidget):
    """QCheckBox drop-in tactile toggle with spring frosted 3x5 dimpled glass cap."""

    toggled = Signal(bool)

    def __init__(self, text: str = "", *, checked: bool = False, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._text = str(text)
        self._checked = bool(checked)
        self._slide = 1.0 if self._checked else 0.0
        self.setFixedHeight(26)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._anim = QPropertyAnimation(self, b"slidePos", self)
        self._anim.setDuration(240)
        self._anim.setEasingCurve(QEasingCurve.Type.OutBack)

    def _get_slide(self) -> float:
        return self._slide

    def _set_slide(self, v: float) -> None:
        self._slide = max(0.0, min(1.08, float(v)))
        self.update()

    slidePos = Property(float, _get_slide, _set_slide)

    def isChecked(self) -> bool:
        return self._checked

    def setChecked(self, checked: bool) -> None:
        want = bool(checked)
        if want == self._checked:
            return
        self._checked = want
        target = 1.0 if want else 0.0
        if _is_offscreen() or not self.isVisible():
            self._anim.stop()
            self._slide = target
            self.update()
        else:
            self._anim.stop()
            self._anim.setStartValue(self._slide)
            self._anim.setEndValue(target)
            self._anim.start()
        self.toggled.emit(self._checked)

    def toggle(self) -> None:
        self.setChecked(not self._checked)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.toggle()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def paintEvent(self, event: Any) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        h = float(self.height())
        w = float(self.width())

        # Label left, Perforated toggle capsule right
        cap_w, cap_h = 54.0, 22.0
        cap_x = max(4.0, w - cap_w - 2.0)
        cap_y = (h - cap_h) * 0.5
        pill = QRectF(cap_x, cap_y, cap_w, cap_h)

        if self._text:
            p.setFont(QFont("Inter", 8, QFont.Weight.Medium))
            p.setPen(QColor("#E2E8F0" if self._checked else "#94A3B8"))
            p.drawText(QRectF(2.0, 0.0, max(20.0, cap_x - 8.0), h), Qt.AlignmentFlag.AlignVCenter, self._text)

        # Track
        t_val = max(0.0, min(1.0, self._slide))
        p.setBrush(QColor(15, 20, 30, 235))
        p.setPen(QPen(QColor(56, 189, 248, int(40 + 130 * t_val)), 1.0))
        p.drawRoundedRect(pill, cap_h * 0.5, cap_h * 0.5)

        if t_val > 0.02:
            glow = QLinearGradient(pill.topLeft(), pill.bottomRight())
            glow.setColorAt(0.0, QColor(16, 185, 129, int(115 * t_val)))
            glow.setColorAt(0.55, QColor(56, 189, 248, int(125 * t_val)))
            glow.setColorAt(1.0, QColor(56, 189, 248, 0))
            p.setBrush(glow)
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRoundedRect(pill.adjusted(1, 1, -1, -1), cap_h * 0.5, cap_h * 0.5)

        if t_val > 0.45:
            p.setFont(QFont("Inter", 6, QFont.Weight.Bold))
            p.setPen(QColor(255, 255, 255, int(230 * t_val)))
            p.drawText(QRectF(pill.left() + 6.0, pill.top(), 18.0, cap_h), Qt.AlignmentFlag.AlignVCenter, "ON")

        # Sliding Frosted Cap with 3x4 micro-dimpled grip dots
        thumb_w = 28.0
        tx = pill.left() + 2.0 + t_val * (cap_w - thumb_w - 4.0)
        thumb = QRectF(tx, pill.top() + 2.0, thumb_w, cap_h - 4.0)
        p.setBrush(QColor(255, 255, 255, 68))
        p.setPen(QPen(QColor(255, 255, 255, 125), 1.0))
        p.drawRoundedRect(thumb, thumb.height() * 0.5, thumb.height() * 0.5)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 190))
        for r in range(3):
            for c in range(4):
                p.drawEllipse(QPointF(thumb.center().x() - 6.0 + c * 4.0, thumb.center().y() - 3.5 + r * 3.5), 0.9, 0.9)
        p.end()


class ChromaticPrismPillButton(QWidget):
    """Hero smoked-glass pill with 360deg rotating chromatic dispersion halo on hover."""

    clicked = Signal()

    def __init__(self, label: str, *, menu: QMenu | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._label = str(label)
        self._menu = menu
        self._hovered = False
        self._pressed = False
        self._halo_deg = 0.0
        self.setFixedHeight(32)
        self.setMinimumWidth(116)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._spin_timer = QTimer(self)
        self._spin_timer.setInterval(30)
        self._spin_timer.timeout.connect(self._spin_step)

    def setMenu(self, menu: QMenu) -> None:
        self._menu = menu

    def setText(self, text: str) -> None:
        self._label = str(text)
        self.update()

    def _spin_step(self) -> None:
        self._halo_deg = (self._halo_deg + 8.0) % 360.0
        self.update()

    def enterEvent(self, event: Any) -> None:
        self._hovered = True
        if not _is_offscreen() and not self._spin_timer.isActive():
            self._spin_timer.start()
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event: Any) -> None:
        self._hovered = False
        self._pressed = False
        self._spin_timer.stop()
        self.update()
        super().leaveEvent(event)

    def hideEvent(self, event: Any) -> None:
        self._spin_timer.stop()
        super().hideEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._pressed = True
            self.update()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            was = self._pressed
            self._pressed = False
            self.update()
            if was and self.rect().contains(event.position().toPoint()):
                self.clicked.emit()
                if self._menu is not None:
                    self._menu.exec(self.mapToGlobal(self.rect().bottomLeft()))
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def paintEvent(self, event: Any) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        if self._pressed:
            p.translate(w * 0.5, h * 0.5)
            p.scale(0.97, 0.97)
            p.translate(-w * 0.5, -h * 0.5)

        outer = QRectF(1.0, 1.0, max(10.0, w - 2.0), max(10.0, h - 2.0))
        p.setBrush(QColor(11, 15, 24, 240))
        p.setPen(QPen(QColor(255, 255, 255, 55 if self._hovered else 32), 1.0))
        p.drawRoundedRect(outer, outer.height() * 0.5, outer.height() * 0.5)

        # Left circular chromatic dispersion orb
        orb_r = outer.height() - 6.0
        orb_rect = QRectF(outer.left() + 4.0, outer.top() + 3.0, orb_r, orb_r)
        cg = QConicalGradient(orb_rect.center(), -self._halo_deg)
        cg.setColorAt(0.0, QColor("#38BDF8"))
        cg.setColorAt(0.25, QColor("#A855F7"))
        cg.setColorAt(0.50, QColor("#F59E0B"))
        cg.setColorAt(0.75, QColor("#10B981"))
        cg.setColorAt(1.0, QColor("#38BDF8"))
        p.setBrush(cg)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(orb_rect)

        inner_orb = orb_rect.adjusted(2.5, 2.5, -2.5, -2.5)
        p.setBrush(QColor("#111724"))
        p.setPen(QPen(QColor(255, 255, 255, 50), 1.0))
        p.drawEllipse(inner_orb)
        p.setBrush(QColor("#F8FAFC"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(inner_orb.center().x() - 3.0, inner_orb.center().y() - 3.0, 6.0, 6.0), 1.5, 1.5)

        p.setFont(QFont("Inter", 8, QFont.Weight.DemiBold))
        p.setPen(QColor("#F8FAFC"))
        p.drawText(QRectF(orb_rect.right() + 6.0, outer.top(), max(20.0, outer.right() - orb_rect.right() - 12.0), outer.height()), Qt.AlignmentFlag.AlignCenter, self._label)
        p.end()
