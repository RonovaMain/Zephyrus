"""Фирменный знак Zephyrus, нарисованный кодом (QPainter) — не нужны внешние картинки.

Тот же знак, что в мобильной версии: плоский скруглённый квадрат одного цвета и символ загрузки.
Значок приложения всегда коралловый (палитра по умолчанию); в самом окне знак берёт акцент текущей палитры.
"""
from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QIcon, QImage, QPainter, QPainterPath, QPen, QPixmap

ICON_BG = "#F0675B"
ICON_FG = "#1E1F22"


def draw_logo(p: QPainter, size: float, bg: str = ICON_BG, fg: str = ICON_FG, background: bool = True) -> None:
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    s = float(size)
    if background:
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, s, s), s * 0.22, s * 0.22)
        p.fillPath(path, QColor(bg))
    pen = QPen(QColor(fg), s * 0.085)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawLine(QPointF(0.50 * s, 0.24 * s), QPointF(0.50 * s, 0.58 * s))
    p.drawPolyline([QPointF(0.34 * s, 0.42 * s), QPointF(0.50 * s, 0.58 * s), QPointF(0.66 * s, 0.42 * s)])
    p.drawPolyline([QPointF(0.27 * s, 0.70 * s), QPointF(0.27 * s, 0.78 * s),
                    QPointF(0.73 * s, 0.78 * s), QPointF(0.73 * s, 0.70 * s)])
    p.restore()


def logo_pixmap(size: int, dpr: float = 1.0, bg: str = ICON_BG, fg: str = ICON_FG) -> QPixmap:
    pm = QPixmap(int(size * dpr), int(size * dpr))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    draw_logo(p, size, bg, fg)
    p.end()
    return pm


def logo_icon() -> QIcon:
    icon = QIcon()
    for sz in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(logo_pixmap(sz))
    return icon


def logo_image(size: int) -> QImage:
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    draw_logo(p, size)
    p.end()
    return img
