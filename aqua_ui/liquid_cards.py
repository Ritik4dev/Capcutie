"""AQUA PRO liquid color-inversion 2x2 cards, SFX waveform cards & Clip Cutting cards."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from PySide6.QtCore import (
    QEasingCurve,
    Property,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QTimer,
    Qt,
    Signal,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import QGridLayout, QSizePolicy, QVBoxLayout, QWidget


def _lerp_color(c0: QColor, c1: QColor, t: float) -> QColor:
    u = max(0.0, min(1.0, float(t)))
    return QColor(
        int(round(c0.red() + (c1.red() - c0.red()) * u)),
        int(round(c0.green() + (c1.green() - c0.green()) * u)),
        int(round(c0.blue() + (c1.blue() - c0.blue()) * u)),
        int(round(c0.alpha() + (c1.alpha() - c0.alpha()) * u)),
    )


class LiquidInversionCard(QWidget):
    """2x2 Liquid Color-Inversion card (AP-PRESET-LIQUID-042) with 320ms spring flood."""

    clicked = Signal(str)
    applied = Signal(str)

    def __init__(
        self,
        item_id: str,
        title: str,
        subtitle: str,
        *,
        thumb_kind: str = "deep_ocean",
        caption_sample: str = "",
        badge_text: str = "ACTIVE • AI MATCHED",
        button_text: str = "Apply",
        pixmap: QPixmap | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.item_id = str(item_id)
        self.title = str(title)
        self.subtitle = str(subtitle)
        self.thumb_kind = str(thumb_kind)
        self.caption_sample = str(caption_sample)
        self.badge_text = str(badge_text)
        self.button_text = str(button_text)
        self._pixmap = pixmap

        self._active = False
        self._hovered = False
        self._pressed = False
        self._liquid_t = 0.0
        self._origin = QPointF(0.5, 0.5)
        self._btn_rect = QRectF()

        self.setMinimumSize(134, 152)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(164)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._anim = QPropertyAnimation(self, b"liquidProgress", self)
        self._anim.setDuration(320)
        self._anim.setEasingCurve(QEasingCurve.Type.OutBack)

    def _get_liquid(self) -> float:
        return self._liquid_t

    def _set_liquid(self, val: float) -> None:
        self._liquid_t = max(0.0, min(1.15, float(val)))
        self.update()

    liquidProgress = Property(float, _get_liquid, _set_liquid)

    def is_active(self) -> bool:
        return self._active

    def set_pixmap(self, pm: QPixmap | None) -> None:
        self._pixmap = pm
        self.update()

    def set_active(self, active: bool, *, animate: bool = True, click_pos: QPointF | None = None) -> None:
        want = bool(active)
        if click_pos is not None and self.width() > 0 and self.height() > 0:
            self._origin = QPointF(click_pos.x() / self.width(), click_pos.y() / self.height())
        if want == self._active and (not animate or abs(self._liquid_t - (1.0 if want else 0.0)) < 0.02):
            return
        self._active = want
        target = 1.0 if want else 0.0
        import os
        if not animate or os.environ.get("QT_QPA_PLATFORM") == "offscreen":
            self._anim.stop()
            self._liquid_t = target
            self.update()
            return
        self._anim.stop()
        self._anim.setStartValue(self._liquid_t)
        self._anim.setEndValue(target)
        self._anim.setEasingCurve(QEasingCurve.Type.OutBack if want else QEasingCurve.Type.OutCubic)
        self._anim.start()

    def enterEvent(self, event: Any) -> None:
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event: Any) -> None:
        self._hovered = False
        self._pressed = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._pressed = True
            self.update()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            was_pressed = self._pressed
            self._pressed = False
            self.update()
            if was_pressed and self.rect().contains(event.position().toPoint()):
                if self._btn_rect.contains(event.position()):
                    self.clicked.emit(self.item_id)
                    self.applied.emit(self.item_id)
                else:
                    self._origin = QPointF(
                        event.position().x() / max(1.0, float(self.width())),
                        event.position().y() / max(1.0, float(self.height())),
                    )
                    self.clicked.emit(self.item_id)
                event.accept()
                return
        super().mouseReleaseEvent(event)

    def _draw_artwork(self, painter: QPainter, art: QRectF, inv: float) -> None:
        painter.save()
        clip_path = QPainterPath()
        clip_path.addRoundedRect(art, 8.0, 8.0)
        painter.setClipPath(clip_path)

        if self._pixmap is not None and not self._pixmap.isNull():
            painter.drawPixmap(art, self._pixmap, QRectF(self._pixmap.rect()))
            if inv > 0.05:
                painter.fillRect(art, QColor(14, 30, 56, int(round(90 * inv))))
            painter.restore()
            return

        kind = self.thumb_kind
        if kind in ("caption_kinetic", "caption_serif", "caption_neon", "caption_glass"):
            if kind == "caption_neon":
                bg_grad = QLinearGradient(art.topLeft(), art.bottomRight())
                bg_grad.setColorAt(0.0, QColor("#0B111C"))
                bg_grad.setColorAt(1.0, QColor("#18273B"))
                painter.fillRect(art, bg_grad)
                f = QFont("Plus Jakarta Sans", 11, QFont.Weight.Bold)
                painter.setFont(f)
                painter.setPen(QColor("#22D3EE"))
                painter.drawText(art.adjusted(6, 4, -6, -4), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, f"“{self.caption_sample or 'RIDING THE SWELL'}”")
            elif kind == "caption_serif":
                painter.fillRect(art, QColor("#F8FAFC" if inv < 0.5 else "#121C2E"))
                f = QFont("Georgia", 10, QFont.Weight.DemiBold)
                painter.setFont(f)
                painter.setPen(_lerp_color(QColor("#0F172A"), QColor("#F8FAFC"), inv))
                painter.drawText(art.adjusted(8, 4, -8, -4), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, f"“{self.caption_sample or 'The shoreline shifted...'}”")
            elif kind == "caption_glass":
                painter.fillRect(art, QColor("#DCE4EE" if inv < 0.5 else "#16263C"))
                pill = art.adjusted(10, art.height() * 0.28, -10, -art.height() * 0.20)
                painter.setPen(QPen(QColor(255, 255, 255, 160), 1.0))
                painter.setBrush(QColor(255, 255, 255, 135 if inv < 0.5 else 35))
                painter.drawRoundedRect(pill, 7.0, 7.0)
                f = QFont("Inter", 8, QFont.Weight.DemiBold)
                painter.setFont(f)
                painter.setPen(_lerp_color(QColor("#0F172A"), QColor("#E0F2FE"), inv))
                painter.drawText(pill, Qt.AlignmentFlag.AlignCenter, self.caption_sample or "SURFING TEAL COAST")
            else:
                bg_grad = QLinearGradient(art.topLeft(), art.bottomRight())
                bg_grad.setColorAt(0.0, _lerp_color(QColor("#CBD5E1"), QColor("#0F2D4E"), max(0.35, inv)))
                bg_grad.setColorAt(1.0, _lerp_color(QColor("#94A3B8"), QColor("#091526"), max(0.35, inv)))
                painter.fillRect(art, bg_grad)
                f = QFont("Plus Jakarta Sans", 11, QFont.Weight.Bold)
                f.setItalic(True)
                painter.setFont(f)
                painter.setPen(QColor("#F8FAFC"))
                painter.drawText(art.adjusted(6, 12, -6, -4), Qt.AlignmentFlag.AlignCenter, f"“{self.caption_sample or 'HELL YES!'}”")
        else:
            # Scenic Aqua/Teal/Amber vector wave preview matching Screenshots 1 & 3
            g = QLinearGradient(art.topLeft(), art.bottomRight())
            if kind == "golden_horizon":
                g.setColorAt(0.0, QColor("#1E293B"))
                g.setColorAt(0.55, QColor("#9E6340"))
                g.setColorAt(1.0, QColor("#D99B72"))
            elif kind == "liquid_drift":
                g.setColorAt(0.0, QColor("#0E2A42"))
                g.setColorAt(0.5, QColor("#22D3EE"))
                g.setColorAt(1.0, QColor("#4A2528"))
            elif kind == "cinematic_teal":
                g.setColorAt(0.0, QColor("#0F2936"))
                g.setColorAt(1.0, QColor("#1E5F74"))
            else:
                g.setColorAt(0.0, QColor("#0E243B"))
                g.setColorAt(0.55, QColor("#1D4E73"))
                g.setColorAt(1.0, QColor("#38BDF8"))
            painter.fillRect(art, g)

            # Stylized vector ocean waves / horizon line
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            for row_i in range(3):
                wy = art.top() + art.height() * (0.45 + row_i * 0.17)
                wave = QPainterPath(QPointF(art.left(), wy))
                wave.cubicTo(
                    QPointF(art.left() + art.width() * 0.35, wy - 10 + row_i * 3),
                    QPointF(art.left() + art.width() * 0.68, wy + 10 - row_i * 2),
                    QPointF(art.right(), wy - 2),
                )
                painter.setPen(QPen(QColor(224, 242, 254, 150 - row_i * 35), 1.4))
                painter.drawPath(wave)
            if kind == "golden_horizon":
                painter.setBrush(QColor("#FDE68A"))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawEllipse(QPointF(art.center().x(), art.top() + art.height() * 0.42), 11.0, 11.0)
        painter.restore()

    def paintEvent(self, event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        t = max(0.0, min(1.0, self._liquid_t))
        outer = QRectF(1.5, 1.5, max(10.0, w - 3.0), max(10.0, h - 3.0))

        # Slight tactile press scale mirroring Framer whileTap: 0.97
        if self._pressed:
            painter.translate(w * 0.5, h * 0.5)
            painter.scale(0.975, 0.975)
            painter.translate(-w * 0.5, -h * 0.5)

        card_path = QPainterPath()
        card_path.addRoundedRect(outer, 12.0, 12.0)

        # Porcelain Rest Base
        base_bg = QColor("#FFFFFF") if self._hovered else QColor("#EEF2F6")
        painter.fillPath(card_path, base_bg)

        # Liquid Color-Inversion Obsidian-Cobalt Flood (animates from click origin)
        if t > 0.005:
            painter.save()
            painter.setClipPath(card_path)
            ox = outer.left() + self._origin.x() * outer.width()
            oy = outer.top() + self._origin.y() * outer.height()
            max_r = math.hypot(max(ox, w - ox), max(oy, h - oy)) * 1.15
            liq_grad = QLinearGradient(outer.topLeft(), outer.bottomRight())
            liq_grad.setColorAt(0.0, QColor("#183B5E"))
            liq_grad.setColorAt(0.58, QColor("#0E1728"))
            liq_grad.setColorAt(1.0, QColor("#3A1D29"))

            if t >= 0.98:
                painter.fillRect(outer, liq_grad)
            else:
                flood = QRadialGradient(QPointF(ox, oy), max(4.0, max_r * t))
                flood.setColorAt(0.0, QColor("#163454"))
                flood.setColorAt(0.75, QColor("#0F172A"))
                flood.setColorAt(0.94, QColor(56, 189, 248, 220))
                flood.setColorAt(1.0, QColor(56, 189, 248, 0))
                painter.fillRect(outer, flood)

            # Subtle caustic liquid shimmer arc inside active card
            caustic = QPainterPath(QPointF(outer.left(), outer.top() + h * 0.62))
            caustic.cubicTo(
                QPointF(outer.left() + w * 0.4, outer.top() + h * 0.48),
                QPointF(outer.left() + w * 0.7, outer.top() + h * 0.72),
                QPointF(outer.right(), outer.top() + h * 0.52),
            )
            painter.setPen(QPen(QColor(56, 189, 248, int(round(55 * t))), 2.0))
            painter.drawPath(caustic)
            painter.restore()

        # Specular Cyan Rim when active vs faint slate hairline when resting
        rim_col = _lerp_color(QColor(15, 23, 42, 32), QColor("#38BDF8"), t)
        painter.setPen(QPen(rim_col, 1.6 if t > 0.4 else 1.0))
        painter.drawRoundedRect(outer, 12.0, 12.0)

        # Preview Artwork Area
        art = QRectF(outer.left() + 8.0, outer.top() + 8.0, outer.width() - 16.0, 68.0)
        self._draw_artwork(painter, art, t)

        # Active pill badge on caption/active cards
        if t > 0.55 and self.badge_text:
            badge_r = QRectF(art.left() + 6.0, art.top() + 5.0, min(art.width() - 12.0, 118.0), 16.0)
            painter.setPen(QPen(QColor("#38BDF8"), 0.8))
            painter.setBrush(QColor(13, 25, 42, 210))
            painter.drawRoundedRect(badge_r, 8.0, 8.0)
            painter.setFont(QFont("Inter", 7, QFont.Weight.Bold))
            painter.setPen(QColor("#BAE6FD"))
            painter.drawText(badge_r, Qt.AlignmentFlag.AlignCenter, self.badge_text[:20])

        # Typography (smooth color inversion porcelain dark <-> luminous white/aqua)
        title_col = _lerp_color(QColor("#0F172A"), QColor("#F8FAFC"), t)
        sub_col = _lerp_color(QColor("#475569"), QColor("#38BDF8"), t)
        display_title = f"★ {self.title.upper()}" if self._active else self.title
        display_sub = self.badge_text if self._active else self.subtitle

        painter.setFont(QFont("Plus Jakarta Sans", 9, QFont.Weight.Bold))
        painter.setPen(title_col)
        painter.drawText(
            QRectF(outer.left() + 10.0, art.bottom() + 6.0, outer.width() - 20.0, 18.0),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            display_title,
        )

        painter.setFont(QFont("Inter", 7, QFont.Weight.Medium))
        painter.setPen(sub_col)
        painter.drawText(
            QRectF(outer.left() + 10.0, art.bottom() + 24.0, outer.width() - 20.0, 14.0),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            display_sub,
        )

        # Tactile Bottom Apply Button
        btn_r = QRectF(outer.left() + 10.0, outer.bottom() - 32.0, outer.width() - 20.0, 24.0)
        self._btn_rect = btn_r
        btn_bg = _lerp_color(QColor("#FFFFFF"), QColor(36, 99, 152, 225), t)
        btn_border = _lerp_color(QColor(15, 23, 42, 42), QColor("#38BDF8"), t)
        btn_fg = _lerp_color(QColor("#0F172A"), QColor("#F8FAFC"), t)
        painter.setBrush(btn_bg)
        painter.setPen(QPen(btn_border, 1.0))
        painter.drawRoundedRect(btn_r, 6.0, 6.0)
        painter.setFont(QFont("Inter", 8, QFont.Weight.DemiBold))
        painter.setPen(btn_fg)
        painter.drawText(btn_r, Qt.AlignmentFlag.AlignCenter, self.button_text)
        painter.end()


class LiquidPresetGridWidget(QWidget):
    """Reusable 2x2 Liquid Color-Inversion card container matching Screenshot 1/2/3/4."""

    selectionChanged = Signal(str)
    applyRequested = Signal(str)

    def __init__(self, items: list[dict[str, Any]], *, columns: int = 2, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._cards: dict[str, LiquidInversionCard] = {}
        self._active_id: str = ""
        lay = QGridLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        for idx, spec in enumerate(items):
            cid = str(spec["id"])
            card = LiquidInversionCard(
                item_id=cid,
                title=str(spec.get("title") or cid),
                subtitle=str(spec.get("subtitle") or ""),
                thumb_kind=str(spec.get("thumb_kind") or "deep_ocean"),
                caption_sample=str(spec.get("caption_sample") or ""),
                badge_text=str(spec.get("badge") or "ACTIVE • AI MATCHED"),
                button_text=str(spec.get("button") or "Apply"),
            )
            card.clicked.connect(self.select_card)
            card.applied.connect(self._on_apply)
            self._cards[cid] = card
            lay.addWidget(card, idx // max(1, columns), idx % max(1, columns))
            if spec.get("active"):
                self._active_id = cid
                card.set_active(True, animate=False)

    def cards(self) -> list[LiquidInversionCard]:
        return list(self._cards.values())

    def active_id(self) -> str:
        return self._active_id

    def select_card(self, item_id: str) -> None:
        self._active_id = str(item_id)
        for cid, card in self._cards.items():
            card.set_active(cid == self._active_id, animate=True)
        self.selectionChanged.emit(self._active_id)

    def _on_apply(self, item_id: str) -> None:
        self.select_card(item_id)
        self.applyRequested.emit(item_id)


class SFXWaveformCard(QWidget):
    """Luminous Porcelain / Active-Liquid SFX card with custom Cyan #22D3EE waveform."""

    selected = Signal(str)
    dragToTimelineRequested = Signal(str)
    hoverAuditionRequested = Signal(str)

    def __init__(
        self,
        sound_id: str,
        title: str,
        subtitle: str,
        *,
        peaks: list[float] | None = None,
        active: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.sound_id = str(sound_id)
        self.title = str(title)
        self.subtitle = str(subtitle)
        self._peaks = peaks or [abs(math.sin(i * 0.38) * math.sin(i * 0.09)) for i in range(44)]
        self._active = bool(active)
        self._btn_rect = QRectF()
        self._drag_start: QPointF | None = None
        self._hover_timer = QTimer(self)
        self._hover_timer.setSingleShot(True)
        self._hover_timer.setInterval(190)
        self._hover_timer.timeout.connect(lambda: self.hoverAuditionRequested.emit(self.sound_id))
        self.setFixedHeight(78)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def enterEvent(self, event: Any) -> None:
        self._hover_timer.start()
        super().enterEvent(event)

    def leaveEvent(self, event: Any) -> None:
        self._hover_timer.stop()
        super().leaveEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start = event.position()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if (
            self._drag_start is not None
            and (event.buttons() & Qt.MouseButton.LeftButton)
            and (event.position() - self._drag_start).manhattanLength() >= 12.0
        ):
            from PySide6.QtCore import QMimeData
            from PySide6.QtGui import QDrag
            import json
            drag = QDrag(self)
            mime = QMimeData()
            mime.setData("application/x-coffee-item", json.dumps({"drop_kind": "sfx", "id": self.sound_id, "title": self.title}).encode("utf-8"))
            drag.setMimeData(mime)
            self._drag_start = None
            drag.exec(Qt.DropAction.CopyAction)
            return
        super().mouseMoveEvent(event)

    def set_active(self, active: bool) -> None:
        self._active = bool(active)
        self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.selected.emit(self.sound_id)
            if self._btn_rect.contains(event.position()):
                self.dragToTimelineRequested.emit(self.sound_id)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def paintEvent(self, event: Any) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        outer = QRectF(1.5, 1.5, max(10.0, w - 3.0), max(10.0, h - 3.0))

        if self._active:
            bg = QLinearGradient(outer.topLeft(), outer.bottomRight())
            bg.setColorAt(0.0, QColor("#173654"))
            bg.setColorAt(0.65, QColor("#0F172A"))
            bg.setColorAt(1.0, QColor("#2D1D2B"))
            p.setBrush(bg)
            p.setPen(QPen(QColor("#38BDF8"), 1.6))
        else:
            p.setBrush(QColor("#EEF2F6"))
            p.setPen(QPen(QColor(15, 23, 42, 30), 1.0))
        p.drawRoundedRect(outer, 10.0, 10.0)

        fg_title = QColor("#F8FAFC" if self._active else "#0F172A")
        fg_sub = QColor("#94A3B8" if self._active else "#475569")

        # Drag dots
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(fg_sub)
        for dx in (11.0, 16.0):
            for dy in (outer.center().y() - 6.0, outer.center().y(), outer.center().y() + 6.0):
                p.drawEllipse(QPointF(dx, dy), 1.2, 1.2)

        # Left Info
        p.setFont(QFont("Plus Jakarta Sans", 9, QFont.Weight.Bold))
        p.setPen(fg_title)
        p.drawText(QRectF(25.0, 9.0, w * 0.44, 18.0), Qt.AlignmentFlag.AlignVCenter, self.title)

        p.setFont(QFont("Inter", 7))
        p.setPen(fg_sub)
        p.drawText(QRectF(25.0, 26.0, w * 0.44, 14.0), Qt.AlignmentFlag.AlignVCenter, self.subtitle)

        btn_r = QRectF(25.0, h - 28.0, 88.0, 20.0)
        self._btn_rect = btn_r
        p.setBrush(QColor(30, 58, 95, 220) if self._active else QColor("#FFFFFF"))
        p.setPen(QPen(QColor("#38BDF8" if self._active else "#CBD5E1"), 1.0))
        p.drawRoundedRect(btn_r, 5.0, 5.0)
        p.setFont(QFont("Inter", 7, QFont.Weight.DemiBold))
        p.setPen(fg_title)
        p.drawText(btn_r, Qt.AlignmentFlag.AlignCenter, "⠿ Drag to A1")

        # Right PCM Waveform graphic (#22D3EE luminous harmonic envelope)
        wf_rect = QRectF(w * 0.50, 12.0, w * 0.46, h - 24.0)
        cy = wf_rect.center().y()
        n = max(12, len(self._peaks))
        step_x = wf_rect.width() / n
        wave_col = QColor("#22D3EE" if self._active else "#0284C7")
        p.setPen(QPen(wave_col, 1.6))
        for i, amp in enumerate(self._peaks):
            x = wf_rect.left() + i * step_x
            bar_h = max(2.0, min(wf_rect.height() * 0.46, float(amp) * wf_rect.height() * 0.46))
            p.drawLine(QPointF(x, cy - bar_h), QPointF(x, cy + bar_h))
        p.end()


class ClipCutActionCard(QWidget):
    """Clip Cutting action card with custom silence/beat/heatmap/broll visualization."""

    triggered = Signal(str)

    def __init__(
        self,
        action_id: str,
        title: str,
        subtitle: str,
        button_text: str,
        visual_kind: str = "silence",
        *,
        active: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.action_id = str(action_id)
        self.title = str(title)
        self.subtitle = str(subtitle)
        self.button_text = str(button_text)
        self.visual_kind = str(visual_kind)
        self._active = bool(active)
        self._btn_rect = QRectF()
        self.setFixedHeight(92)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_active(self, active: bool) -> None:
        self._active = bool(active)
        self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.triggered.emit(self.action_id)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def paintEvent(self, event: Any) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        outer = QRectF(1.5, 1.5, max(10.0, w - 3.0), max(10.0, h - 3.0))

        if self._active:
            bg = QLinearGradient(outer.topLeft(), outer.bottomRight())
            bg.setColorAt(0.0, QColor("#173654"))
            bg.setColorAt(0.65, QColor("#0F172A"))
            bg.setColorAt(1.0, QColor("#2D1D2B"))
            p.setBrush(bg)
            p.setPen(QPen(QColor("#38BDF8"), 1.6))
        else:
            p.setBrush(QColor("#EEF2F6"))
            p.setPen(QPen(QColor(15, 23, 42, 30), 1.0))
        p.drawRoundedRect(outer, 10.0, 10.0)

        fg_title = QColor("#F8FAFC" if self._active else "#0F172A")
        fg_sub = QColor("#94A3B8" if self._active else "#475569")

        p.setFont(QFont("Plus Jakarta Sans", 9, QFont.Weight.Bold))
        p.setPen(fg_title)
        p.drawText(QRectF(12.0, 10.0, w * 0.54, 18.0), Qt.AlignmentFlag.AlignVCenter, self.title)

        p.setFont(QFont("Inter", 7))
        p.setPen(fg_sub)
        p.drawText(QRectF(12.0, 29.0, w * 0.54, 14.0), Qt.AlignmentFlag.AlignVCenter, self.subtitle)

        btn_r = QRectF(12.0, h - 33.0, 128.0, 23.0)
        self._btn_rect = btn_r
        p.setBrush(QColor(30, 58, 95, 225) if self._active else QColor("#FFFFFF"))
        p.setPen(QPen(QColor("#38BDF8" if self._active else "#CBD5E1"), 1.0))
        p.drawRoundedRect(btn_r, 6.0, 6.0)
        p.setFont(QFont("Inter", 7, QFont.Weight.DemiBold))
        p.setPen(fg_title)
        p.drawText(btn_r, Qt.AlignmentFlag.AlignCenter, self.button_text)

        # Right graphic preview matching State 03 Clip Cutting Tab
        viz = QRectF(w * 0.60, 10.0, w * 0.37, h - 20.0)
        p.save()
        clip_p = QPainterPath()
        clip_p.addRoundedRect(viz, 6.0, 6.0)
        p.setClipPath(clip_p)

        if self.visual_kind == "silence":
            p.fillRect(viz, QColor("#DCE4ED"))
            gap = QRectF(viz.left() + viz.width() * 0.38, viz.top(), viz.width() * 0.24, viz.height())
            p.fillRect(gap, QColor("#B6C2D0"))
            cy = viz.center().y()
            p.setPen(QPen(QColor("#0F172A"), 1.4))
            for i in range(28):
                x = viz.left() + i * (viz.width() / 28.0)
                if gap.left() <= x <= gap.right():
                    continue
                amp = 4.0 + 18.0 * abs(math.sin(i * 0.7))
                p.drawLine(QPointF(x, cy - amp), QPointF(x, cy + amp))
            p.setPen(QPen(QColor("#38BDF8"), 1.5))
            p.drawLine(QPointF(gap.left(), viz.top()), QPointF(gap.left(), viz.bottom()))
            p.drawLine(QPointF(gap.right(), viz.top()), QPointF(gap.right(), viz.bottom()))
        elif self.visual_kind == "beat":
            p.fillRect(viz, QColor("#0B1626"))
            cy = viz.center().y()
            for i in range(32):
                x = viz.left() + i * (viz.width() / 32.0)
                amp = 6.0 + 22.0 * abs(math.sin(i * 0.45))
                p.setPen(QPen(QColor("#22D3EE"), 1.6))
                p.drawLine(QPointF(x, cy - amp), QPointF(x, cy + amp))
            bx = viz.center().x()
            p.setPen(QPen(QColor("#E0F2FE"), 1.6))
            p.drawLine(QPointF(bx, viz.top()), QPointF(bx, viz.bottom()))
        elif self.visual_kind == "heatmap":
            hm = QLinearGradient(viz.topLeft(), viz.bottomRight())
            hm.setColorAt(0.0, QColor("#1E3A8A"))
            hm.setColorAt(0.45, QColor("#22D3EE"))
            hm.setColorAt(0.75, QColor("#FACC15"))
            hm.setColorAt(1.0, QColor("#DC2626"))
            p.fillRect(viz, hm)
            p.setPen(QPen(QColor("#F8FAFC"), 1.4))
            curve = QPainterPath(QPointF(viz.left(), viz.bottom() - 10))
            curve.cubicTo(
                QPointF(viz.left() + viz.width() * 0.3, viz.top() + 14),
                QPointF(viz.left() + viz.width() * 0.7, viz.bottom() - 14),
                QPointF(viz.right(), viz.top() + 10),
            )
            p.drawPath(curve)
        else:
            p.fillRect(viz, QColor("#CBD5E1"))
            cw = (viz.width() - 12.0) / 3.0
            for j in range(3):
                cr = QRectF(viz.left() + 3.0 + j * (cw + 3.0), viz.top() + 10.0, cw, viz.height() - 20.0)
                g = QLinearGradient(cr.topLeft(), cr.bottomRight())
                g.setColorAt(0.0, QColor(["#0E7490", "#9A3412", "#1E3A5F"][j]))
                g.setColorAt(1.0, QColor("#0F172A"))
                p.setBrush(g)
                p.setPen(Qt.PenStyle.NoPen)
                p.drawRoundedRect(cr, 4.0, 4.0)
        p.restore()
        p.end()
