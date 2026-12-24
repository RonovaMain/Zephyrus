"""Кастомные виджеты в строгом плоском стиле: однотонные кнопки, сегмент-переключатель, тумблер, прогресс-бар.

Никаких градиентов, теней и эмодзи: только заливка одним цветом палитры и линейные значки.
"""
from __future__ import annotations

import math

from PyQt6.QtCore import QEasingCurve, QPointF, QPropertyAnimation, QRectF, QSize, Qt, QTimer, pyqtProperty, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import QAbstractButton, QComboBox, QFrame, QLabel, QListView, QSizePolicy, QVBoxLayout, QWidget

from ..theme import mix, theme

RADIUS = 8        # кнопки, поля, сегменты
CARD_RADIUS = 12  # карточки


def make_label(text: str = "", obj: str = "", wrap: bool = False) -> QLabel:
    lab = QLabel(text)
    if obj:
        lab.setObjectName(obj)
    lab.setWordWrap(wrap)
    return lab


def make_combo(items: list[tuple[str, str]] | None = None) -> QComboBox:
    cb = QComboBox()
    cb.setView(QListView())  # нужен для корректной стилизации выпадающего списка
    cb.setCursor(Qt.CursorShape.PointingHandCursor)
    for text, data in items or []:
        cb.addItem(text, data)
    return cb


def set_combo_data(cb: QComboBox, data: str) -> None:
    i = cb.findData(data)
    if i >= 0:
        cb.setCurrentIndex(i)


def divider() -> QFrame:
    line = QFrame()
    line.setObjectName("Divider")
    line.setFixedHeight(1)
    return line


# ------------------------------------------------------------------ линейные значки
def draw_icon(p: QPainter, name: str, rect: QRectF, color: QColor, width: float = 1.9) -> None:
    """Значок на сетке 24×24: download, history, key, settings, film."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.translate(rect.topLeft())
    k = min(rect.width(), rect.height()) / 24.0
    p.scale(k, k)
    pen = QPen(color, width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    if name == "download":
        p.drawLine(QPointF(12, 4), QPointF(12, 15))
        p.drawPolyline([QPointF(7, 10.5), QPointF(12, 15.5), QPointF(17, 10.5)])
        p.drawPolyline([QPointF(5, 18), QPointF(5, 20), QPointF(19, 20), QPointF(19, 18)])
    elif name == "history":
        p.drawEllipse(QPointF(12, 12), 8.5, 8.5)
        p.drawPolyline([QPointF(12, 7), QPointF(12, 12), QPointF(15.5, 14)])
    elif name == "key":
        p.drawEllipse(QPointF(8, 15.5), 4.2, 4.2)
        p.drawLine(QPointF(11, 12.5), QPointF(19.5, 4))
        p.drawLine(QPointF(16.5, 7), QPointF(19, 9.5))
        p.drawLine(QPointF(14, 9.5), QPointF(16, 11.5))
    elif name == "settings":
        p.drawEllipse(QPointF(12, 12), 3.2, 3.2)
        p.drawEllipse(QPointF(12, 12), 7.2, 7.2)
        for i in range(8):
            a = math.radians(i * 45)
            p.drawLine(QPointF(12 + 7.2 * math.cos(a), 12 + 7.2 * math.sin(a)),
                       QPointF(12 + 9.6 * math.cos(a), 12 + 9.6 * math.sin(a)))
    elif name == "film":
        p.drawRoundedRect(QRectF(3.5, 5.5, 17, 13), 2.5, 2.5)
        tri = QPainterPath()
        tri.moveTo(10.5, 9.2)
        tri.lineTo(14.8, 12)
        tri.lineTo(10.5, 14.8)
        tri.closeSubpath()
        p.drawPath(tri)
    p.restore()


class Card(QFrame):
    """Плоская карточка: заливка поверхности и тонкая рамка. Скругление 12 px задаёт QSS."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")


# ------------------------------------------------------------------ кнопки
class PrimaryButton(QAbstractButton):
    """Главная кнопка: плоская заливка акцентным цветом, скругление 8 px."""

    def __init__(self, text: str = "", parent: QWidget | None = None, radius: int = RADIUS) -> None:
        super().__init__(parent)
        self.setText(text)
        self._radius = radius
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(46)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(self.fontMetrics().horizontalAdvance(self.text()) + 48, 46)

    def paintEvent(self, _e) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pal = theme.palette
        r = QRectF(self.rect())
        if self.isEnabled():
            fill = pal.accent
            if self.isDown():
                fill = mix(fill, "#000000", 0.14)
            elif self.underMouse():
                fill = mix(fill, "#FFFFFF" if pal.dark else "#000000", 0.10)
            text = QColor(pal.on_accent)
        else:
            fill = mix(pal.bg, pal.text, 0.12)
            text = QColor(pal.text_faint)
        path = QPainterPath()
        path.addRoundedRect(r, self._radius, self._radius)
        p.fillPath(path, QColor(fill))
        f = QFont(self.font())
        f.setPixelSize(14)
        f.setBold(True)
        p.setFont(f)
        p.setPen(text)
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, self.text())

    def enterEvent(self, e) -> None:  # noqa: N802
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e) -> None:  # noqa: N802
        self.update()
        super().leaveEvent(e)


class ToggleSwitch(QAbstractButton):
    """Тумблер в стиле Material 3: включён — акцентная дорожка, выключен — контурная."""

    def __init__(self, checked: bool = False, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self._pos = 1.0 if checked else 0.0
        self._anim = QPropertyAnimation(self, b"knob", self)
        self._anim.setDuration(120)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.toggled.connect(self._on_toggled)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(46, 26)

    def _get_knob(self) -> float:
        return self._pos

    def _set_knob(self, v: float) -> None:
        self._pos = v
        self.update()

    knob = pyqtProperty(float, _get_knob, _set_knob)

    def _on_toggled(self, on: bool) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._pos)
        self._anim.setEndValue(1.0 if on else 0.0)
        self._anim.start()

    def setChecked(self, on: bool) -> None:  # noqa: N802
        super().setChecked(on)
        if hasattr(self, "_anim"):
            self._pos = 1.0 if on else 0.0
            self.update()

    def paintEvent(self, _e) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pal = theme.palette
        if not self.isEnabled():
            p.setOpacity(0.45)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        t = self._pos
        track = QPainterPath()
        track.addRoundedRect(r, r.height() / 2, r.height() / 2)
        p.fillPath(track, QColor(mix(pal.surface_alt, pal.accent, t)))
        p.setPen(QPen(QColor(mix(pal.border_strong, pal.accent, t)), 1.5))
        p.drawPath(track)
        d = 12 + 6 * t
        cy = r.center().y()
        cx = (r.left() + 6 + d / 2) * (1 - t) + (r.right() - 6 - d / 2) * t
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(mix(pal.border_strong, pal.on_accent, t)))
        p.drawEllipse(QPointF(cx, cy), d / 2, d / 2)


class Segmented(QWidget):
    """Сегментный переключатель: плоская дорожка, выбранный сегмент подкрашен акцентом."""
    currentChanged = pyqtSignal(int)

    def __init__(self, items: list[str], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._items = list(items)
        self._index = 0
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(44)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def setItems(self, items: list[str]) -> None:  # noqa: N802
        self._items = list(items)
        self.update()

    def currentIndex(self) -> int:  # noqa: N802
        return self._index

    def setCurrentIndex(self, i: int, animate: bool = True) -> None:  # noqa: N802
        i = max(0, min(i, len(self._items) - 1))
        changed = i != self._index
        self._index = i
        self.update()
        if changed:
            self.currentChanged.emit(i)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(max(1, len(self._items)) * 170, 44)

    def mousePressEvent(self, e) -> None:  # noqa: N802
        n = max(1, len(self._items))
        seg = (self.width() - 8) / n
        self.setCurrentIndex(int((e.position().x() - 4) // seg))

    def paintEvent(self, _e) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.isEnabled():
            p.setOpacity(0.45)
        pal = theme.palette
        n = max(1, len(self._items))
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        track = QPainterPath()
        track.addRoundedRect(r, RADIUS, RADIUS)
        p.fillPath(track, QColor(pal.surface_alt))
        p.setPen(QPen(QColor(pal.border_strong), 1))
        p.drawPath(track)
        pad = 3.0
        seg = (r.width() - 2 * pad) / n
        hl = QRectF(r.left() + pad + self._index * seg, r.top() + pad, seg, r.height() - 2 * pad)
        hp = QPainterPath()
        hp.addRoundedRect(hl, RADIUS - 2, RADIUS - 2)
        p.fillPath(hp, QColor(pal.accent_soft))
        f = QFont(self.font())
        f.setPixelSize(13)
        f.setBold(True)
        p.setFont(f)
        for i, text in enumerate(self._items):
            p.setPen(QColor(pal.accent_text if i == self._index else pal.text_dim))
            p.drawText(QRectF(r.left() + pad + i * seg, r.top() + pad, seg, r.height() - 2 * pad),
                       Qt.AlignmentFlag.AlignCenter, text)


class FlatProgressBar(QWidget):
    """Плоский индикатор: тонкая дорожка и заливка акцентом, 6 px."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._shown = 0.0
        self._target = 0.0
        self._indeterminate = False
        self._phase = 0.0
        self.setFixedHeight(6)
        self._anim = QPropertyAnimation(self, b"shown", self)
        self._anim.setDuration(200)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)

    def _get_shown(self) -> float:
        return self._shown

    def _set_shown(self, v: float) -> None:
        self._shown = v
        self.update()

    shown = pyqtProperty(float, _get_shown, _set_shown)

    def setValue(self, v: float) -> None:  # noqa: N802
        self._target = max(0.0, min(100.0, v))
        self._anim.stop()
        self._anim.setStartValue(self._shown)
        self._anim.setEndValue(self._target)
        self._anim.start()

    def reset(self) -> None:
        self._anim.stop()
        self._shown = self._target = 0.0
        self.setIndeterminate(False)
        self.update()

    def setIndeterminate(self, on: bool) -> None:  # noqa: N802
        if on == self._indeterminate:
            return
        self._indeterminate = on
        if on:
            self._timer.start()
        else:
            self._timer.stop()
        self.update()

    def _tick(self) -> None:
        self._phase = (self._phase + 0.012) % 1.0
        self.update()

    def paintEvent(self, _e) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pal = theme.palette
        r = QRectF(self.rect())
        track = QPainterPath()
        track.addRoundedRect(r, 3, 3)
        p.fillPath(track, QColor(mix(pal.bg, pal.text, 0.10)))
        p.setClipPath(track)
        if self._indeterminate:
            cw = r.width() * 0.35
            x = -cw + self._phase * (r.width() + cw)
            fill = QRectF(x, r.top(), cw, r.height())
        else:
            width = r.width() * self._shown / 100.0
            if width <= 0:
                return
            fill = QRectF(r.left(), r.top(), width, r.height())
        p.fillRect(fill, QColor(pal.accent))


class NavButton(QAbstractButton):
    """Пункт бокового меню: линейный значок и текст; активный — акцентным цветом и полоской слева."""

    def __init__(self, icon: str, text: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._icon, self._text = icon, text
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(44)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(200, 44)

    def enterEvent(self, e) -> None:  # noqa: N802
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e) -> None:  # noqa: N802
        self.update()
        super().leaveEvent(e)

    def paintEvent(self, _e) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pal = theme.palette
        r = QRectF(self.rect()).adjusted(0, 2, 0, -2)
        path = QPainterPath()
        path.addRoundedRect(r, RADIUS, RADIUS)
        checked = self.isChecked()
        if checked:
            p.fillPath(path, QColor(pal.surface_alt))
            bar = QPainterPath()
            bar.addRoundedRect(QRectF(r.left(), r.top() + 10, 3, r.height() - 20), 1.5, 1.5)
            p.fillPath(bar, QColor(pal.accent))
        elif self.underMouse():
            p.fillPath(path, QColor(pal.surface_alt))
        color = QColor(pal.accent if checked else pal.text_dim)
        draw_icon(p, self._icon, QRectF(r.left() + 16, r.center().y() - 10, 20, 20), color)
        tf = QFont(self.font())
        tf.setPixelSize(14)
        tf.setBold(checked)
        p.setFont(tf)
        p.setPen(QColor(pal.text if checked else pal.text_dim))
        p.drawText(QRectF(r.left() + 48, r.top(), r.width() - 52, r.height()),
                   Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self._text)


class RoundedImage(QWidget):
    """Обложка со скруглением 8 px. Пока картинки нет — плоская заглушка с линейным значком."""

    def __init__(self, w: int = 176, h: int = 99, radius: int = RADIUS, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._pm: QPixmap | None = None
        self._radius = radius
        self.setFixedSize(w, h)

    def setPixmap(self, pm: QPixmap | None) -> None:  # noqa: N802
        self._pm = pm
        self.update()

    def paintEvent(self, _e) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        pal = theme.palette
        r = QRectF(self.rect())
        path = QPainterPath()
        path.addRoundedRect(r, self._radius, self._radius)
        p.setClipPath(path)
        if self._pm is None or self._pm.isNull():
            p.fillRect(r, QColor(pal.surface_alt))
            draw_icon(p, "film", QRectF(r.center().x() - 16, r.center().y() - 16, 32, 32), QColor(pal.text_faint), 1.6)
            return
        scaled = self._pm.scaled(self.size() * self.devicePixelRatioF(), Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                 Qt.TransformationMode.SmoothTransformation)
        x = (scaled.width() / self.devicePixelRatioF() - r.width()) / 2
        y = (scaled.height() / self.devicePixelRatioF() - r.height()) / 2
        p.drawPixmap(QPointF(-x, -y), scaled)


def page_header(title: str, subtitle: str) -> QWidget:
    """Заголовок страницы: название, пояснение и тонкая линия — как верхняя панель в мобильной версии."""
    box = QWidget()
    lay = QVBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(2)
    lay.addWidget(make_label(title, "PageTitle"))
    lay.addWidget(make_label(subtitle, "PageSubtitle", wrap=True))
    lay.addSpacing(12)
    lay.addWidget(divider())
    return box
