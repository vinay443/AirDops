"""iPhone-style "AirPods Connected" banner that slides in above the tray.

Fully opaque: no see-through window, no fade. Windows 11 rounds its corners.
"""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QEasingCurve, QPoint, QPropertyAnimation, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QFont, QFontMetricsF, QGuiApplication, QPainter, QPen
from PySide6.QtWidgets import QWidget

from . import art, native, theme
from .model import ViewState
from .widgets import P, draw_bolt

W, H = 340, 80
GAP = 12  # distance from the taskbar / screen edge
RADIUS = 8  # matches Windows 11's rounded window corners


class Toast(QWidget):
    clicked = Signal()

    def __init__(self) -> None:
        super().__init__(None)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFixedSize(W, H)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.state: Optional[ViewState] = None
        self.title = "AirPods"
        self.subtitle = "Connected"
        self._f_title = theme.font(15, QFont.Weight.DemiBold)
        self._f_sub = theme.font(12.5)
        self._f_pct = theme.font(12.5, QFont.Weight.DemiBold)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.dismiss)
        self._rounded = False
        self._move = QPropertyAnimation(self, b"pos", self)
        self._move.setDuration(320)
        self._move.setEasingCurve(QEasingCurve.Type.OutBack)

    def set_state(self, st: ViewState, title: Optional[str] = None, subtitle: Optional[str] = None) -> None:
        self.state = st
        self.title = title or st.name
        self.subtitle = subtitle or f"Connected · {st.mode_label}"
        self.update()

    def popup(self, st: ViewState, title: Optional[str] = None, subtitle: Optional[str] = None, ms: int = 4000) -> None:
        self.set_state(st, title, subtitle)
        screen = QGuiApplication.primaryScreen()
        avail = screen.availableGeometry()
        full = screen.geometry()
        x = avail.right() - self.width() - GAP + 1
        if avail.top() > full.top():  # taskbar at the top
            end = QPoint(x, avail.top() + GAP)
            start = QPoint(x, end.y() - 24)
        else:
            end = QPoint(x, avail.bottom() - self.height() - GAP + 1)
            start = QPoint(x, end.y() + 24)
        self.move(start)
        self.show()
        if not self._rounded:
            self._rounded = native.round_corners(self)
        self.raise_()
        self._move.stop()
        self._move.setStartValue(start)
        self._move.setEndValue(end)
        self._move.start()
        self._timer.start(ms)

    def dismiss(self) -> None:
        self._timer.stop()
        self._move.stop()
        self.hide()

    def mouseReleaseEvent(self, e) -> None:  # noqa: N802
        self.clicked.emit()
        self.dismiss()

    def enterEvent(self, e) -> None:  # noqa: N802
        self._timer.stop()

    def leaveEvent(self, e) -> None:  # noqa: N802
        self._timer.start(1800)

    def paintEvent(self, event) -> None:  # noqa: N802
        pal = P()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        card = QRectF(0, 0, W, H)
        # Opaque edge to edge; on Windows 11 the window manager rounds the corners.
        p.fillRect(self.rect(), pal.window)
        p.setPen(QPen(pal.border, 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(card.adjusted(0.5, 0.5, -0.5, -0.5), RADIUS, RADIUS)

        art_box = QRectF(card.left() + 14, card.top() + 10, 82, 60)
        art.draw_hero(p, art_box, True, led=pal.green)

        tx = art_box.right() + 10
        p.setFont(self._f_title)
        p.setPen(pal.label)
        fm = QFontMetricsF(self._f_title)
        right_reserved = 74 if (self.state and self.state.battery_known) else 18
        title = fm.elidedText(self.title, Qt.TextElideMode.ElideRight, card.right() - tx - right_reserved)
        two_lines = QFontMetricsF(self._f_sub).horizontalAdvance(self.subtitle) > card.right() - tx - right_reserved
        p.drawText(QRectF(tx, card.top() + (12 if two_lines else 19), 220, 22), Qt.AlignmentFlag.AlignLeft, title)
        p.setFont(self._f_sub)
        p.setPen(pal.secondary)
        sub_w = card.right() - tx - right_reserved
        fm_sub = QFontMetricsF(self._f_sub)
        if fm_sub.horizontalAdvance(self.subtitle) <= sub_w:
            p.drawText(QRectF(tx, card.top() + 42, sub_w, 18), Qt.AlignmentFlag.AlignLeft, self.subtitle)
        else:
            # Longer messages wrap onto two lines instead of being cut off.
            p.drawText(
                QRectF(tx, card.top() + 38, sub_w, 36),
                int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop) | int(Qt.TextFlag.TextWordWrap),
                fm_sub.elidedText(self.subtitle, Qt.TextElideMode.ElideRight, sub_w * 2 - 10),
            )

        st = self.state
        if st and st.battery_known and st.lowest is not None:
            level = st.lowest
            charging = st.left_charging or st.right_charging
            color = theme.battery_color(pal, level, charging)
            bx = card.right() - 64
            by = card.center().y() - 8
            body = QRectF(bx, by, 26, 13)
            p.setPen(QPen(pal.secondary, 1.2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(body, 3.5, 3.5)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(pal.secondary)
            p.drawRoundedRect(QRectF(body.right() + 1.2, by + 4, 2, 5), 1, 1)
            p.setBrush(color)
            fill = QRectF(bx + 2, by + 2, max(2.0, 22 * level / 100), 9)
            p.drawRoundedRect(fill, 2, 2)
            if charging:
                draw_bolt(p, QRectF(bx + 9, by + 1.5, 8, 10), pal.label)
            p.setFont(self._f_pct)
            p.setPen(pal.label)
            p.drawText(QRectF(bx - 4, by + 15, 40, 18), Qt.AlignmentFlag.AlignHCenter, f"{level}%")
