"""Темы: восемь плоских однотонных палитр (как в мобильной версии). Генерирует QSS и палитру."""
from __future__ import annotations

import ctypes
from dataclasses import dataclass
from string import Template

from PyQt6.QtCore import QObject, QPointF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPalette, QPen, QPixmap
from PyQt6.QtWidgets import QApplication, QWidget

from .paths import CACHE_DIR, IS_WINDOWS

# Палитра — цельная тема из трёх цветов: фон, текст и один акцент. Те же восемь, что и в Zephyrus для Android.
# Всё остальное (карточки, поля, рамки) получается плоским смешением фона с текстом — никаких градиентов.
# ключ: (тёмная, фон, текст, акцент, текст на акценте)
PALETTES: dict[str, tuple[bool, str, str, str, str]] = {
    "default": (True, "#2B2D31", "#DBDEE1", "#F0675B", "#1E1F22"),
    "cream": (False, "#FAF3DD", "#2B2722", "#C94A33", "#FFFFFF"),
    "sky": (True, "#24282E", "#DDE3EA", "#5BA7F0", "#0F1A26"),
    "mint": (True, "#232A28", "#DCE6E2", "#4DBF93", "#0D1F18"),
    "violet": (True, "#28262E", "#E2DFEA", "#A58CF3", "#1A1428"),
    "amber": (True, "#2B2923", "#E8E3D6", "#E6AE45", "#251C08"),
    "graphite": (True, "#1A1A1C", "#E4E4E6", "#E4E4E6", "#1A1A1C"),
    "snow": (False, "#F3F4F6", "#1E2024", "#2E3440", "#FFFFFF"),
}
DEFAULT_THEME = "default"


def _rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def mix(a: str, b: str, t: float) -> str:
    """Смешать два цвета: t=0 → a, t=1 → b."""
    ra, ga, ba = _rgb(a)
    rb, gb, bb = _rgb(b)
    return "#{:02X}{:02X}{:02X}".format(round(ra + (rb - ra) * t), round(ga + (gb - ga) * t), round(ba + (bb - ba) * t))


def qcolor(h: str, alpha: int = 255) -> QColor:
    c = QColor(h)
    c.setAlpha(alpha)
    return c


@dataclass(frozen=True)
class Palette:
    key: str
    dark: bool
    bg: str
    surface: str        # карточки
    surface_alt: str    # поля, кнопки, строки
    hover: str          # наведение
    border: str
    border_strong: str
    text: str
    text_dim: str
    text_faint: str
    accent: str
    accent_soft: str    # выбранный пункт, метки
    accent_text: str
    on_accent: str
    danger: str
    danger_soft: str
    success: str


def make_palette(key: str) -> Palette:
    """Те же формулы, что в schemeOf() мобильной версии."""
    key = key if key in PALETTES else DEFAULT_THEME
    dark, bg, text, accent, on_accent = PALETTES[key]
    white, black = "#FFFFFF", "#000000"
    if dark:
        surface, alt, hover = mix(bg, white, 0.035), mix(bg, white, 0.06), mix(bg, white, 0.09)
        soft, soft_text = mix(bg, accent, 0.24), mix(accent, white, 0.30)
        danger, success = "#FF7B72", "#4ADE9B"
    else:
        surface, alt, hover = mix(bg, white, 0.55), mix(bg, black, 0.035), mix(bg, black, 0.06)
        soft, soft_text = mix(bg, accent, 0.20), mix(accent, black, 0.35)
        danger, success = "#B3261E", "#1F8F5F"
    return Palette(
        key, dark, bg, surface, alt, hover,
        mix(bg, text, 0.16), mix(bg, text, 0.42), text, mix(bg, text, 0.72), mix(bg, text, 0.50),
        accent, soft, soft_text, on_accent, danger, mix(bg, danger, 0.22), success)


QSS = Template(r"""
QWidget { color: $text; font-family: $font; font-size: 13px; }
QMainWindow, QDialog, QMessageBox, QInputDialog { background: $bg; }
QToolTip { background: $surface_alt; color: $text; border: 1px solid $border; border-radius: 4px; padding: 5px 8px; }
QLabel { background: transparent; }
QLabel#PageTitle { font-size: 22px; font-weight: 600; }
QLabel#PageSubtitle, QLabel#Dim { color: $text_dim; }
QLabel#Brand { font-size: 20px; font-weight: 600; }
QLabel#CardTitle { font-size: 13px; font-weight: 600; color: $accent; }
QLabel#ItemTitle { font-size: 15px; font-weight: 600; }
QLabel#RowTitle { font-weight: 600; }
QLabel#Stat { font-size: 15px; font-weight: 600; }
QLabel#Error { color: $danger; }
QLabel#Success { color: $success; }
QLabel#Pill { background: $accent_soft; color: $accent_text; border-radius: 4px; padding: 3px 8px; font-weight: 600; }
QFrame#Divider { background: $border; border: none; max-height: 1px; min-height: 1px; }

QFrame#Card { background: $surface; border: 1px solid $border; border-radius: 12px; }
QFrame#Sidebar { background: $bg; border: none; border-right: 1px solid $border; }
QFrame#Row { background: $surface_alt; border: 1px solid $border; border-radius: 8px; }

QPushButton { background: transparent; border: 1px solid $border_strong; border-radius: 8px; padding: 9px 16px; font-weight: 600; color: $text; }
QPushButton:hover { background: $hover; }
QPushButton:pressed { background: $surface_alt; }
QPushButton:disabled { color: $text_faint; border-color: $border; }
QPushButton#Danger { color: $danger; border-color: $border_strong; }
QPushButton#Danger:hover { background: $danger_soft; border-color: $danger; }
QPushButton#Danger[small="true"] { padding: 6px 12px; }
QPushButton#Danger:disabled { color: $text_faint; border-color: $border; background: transparent; }
QPushButton#Small { padding: 6px 12px; }
QToolButton { background: transparent; border: none; border-radius: 8px; padding: 7px; }
QToolButton:hover { background: $hover; }
QToolButton:disabled { color: $text_faint; }

QLineEdit, QSpinBox, QDoubleSpinBox { background: $surface_alt; border: 1px solid $border_strong; border-radius: 8px; padding: 9px 12px;
    selection-background-color: $accent; selection-color: $on_accent; }
QLineEdit:hover, QSpinBox:hover { border-color: $text_dim; }
QLineEdit:focus, QSpinBox:focus { border: 2px solid $accent; padding: 8px 11px; }
QLineEdit:read-only { color: $text_dim; }

QComboBox { background: $surface_alt; border: 1px solid $border_strong; border-radius: 8px; padding: 8px 12px; min-height: 22px; }
QComboBox:hover { border-color: $text_dim; }
QComboBox:focus, QComboBox:on { border: 2px solid $accent; padding: 7px 11px; }
QComboBox::drop-down { subcontrol-origin: padding; subcontrol-position: center right; width: 30px; border: none; }
QComboBox::down-arrow { image: url($arrow); width: 12px; height: 12px; }
QComboBox QAbstractItemView { background: $surface; border: 1px solid $border; padding: 4px; outline: 0;
    selection-background-color: $accent_soft; selection-color: $text; }
QComboBox QAbstractItemView::item { min-height: 28px; padding: 2px 8px; border-radius: 4px; }

QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical { background: transparent; width: 12px; margin: 2px; }
QScrollBar::handle:vertical { background: $border_strong; border-radius: 3px; min-height: 36px; margin: 0 3px; }
QScrollBar::handle:vertical:hover { background: $text_dim; }
QScrollBar:horizontal { background: transparent; height: 12px; margin: 2px; }
QScrollBar::handle:horizontal { background: $border_strong; border-radius: 3px; min-width: 36px; margin: 3px 0; }
QScrollBar::handle:horizontal:hover { background: $text_dim; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }

QTableView { background: transparent; border: none; gridline-color: transparent; outline: 0;
    selection-background-color: $accent_soft; selection-color: $text; }
QTableView::item { padding: 6px 10px; border-bottom: 1px solid $border; }
QHeaderView { background: transparent; }
QHeaderView::section { background: transparent; color: $text_dim; border: none; border-bottom: 1px solid $border_strong;
    padding: 8px 10px; font-weight: 600; }
QTableCornerButton::section { background: transparent; border: none; }

QListWidget { background: $surface_alt; border: 1px solid $border; border-radius: 8px; padding: 4px; outline: 0; }
QListWidget::item { padding: 6px 10px; border-radius: 4px; }
QListWidget::item:selected { background: $accent_soft; color: $text; }

QPlainTextEdit { background: $surface_alt; border: 1px solid $border; border-radius: 8px; padding: 10px;
    font-family: "Cascadia Mono", Consolas, "DejaVu Sans Mono", monospace; font-size: 12px; color: $text_dim; }

QMenu { background: $surface; border: 1px solid $border; border-radius: 8px; padding: 4px; }
QMenu::item { padding: 7px 20px; border-radius: 4px; }
QMenu::item:selected { background: $accent_soft; }
QMenu::separator { height: 1px; background: $border; margin: 4px 8px; }
QProgressBar { background: $surface_alt; border: none; border-radius: 3px; text-align: center; }
QProgressBar::chunk { background: $accent; border-radius: 3px; }
""")


class ThemeManager(QObject):
    changed = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._palette = make_palette(DEFAULT_THEME)

    # ---------- состояние ----------
    @property
    def palette(self) -> Palette:
        return self._palette

    @property
    def key(self) -> str:
        return self._palette.key

    def configure(self, key: str) -> None:
        self._palette = make_palette(key)

    # ---------- применение ----------
    def _arrow_png(self, color: str) -> str:
        path = CACHE_DIR / "ui" / f"arrow_{color.lstrip('#')}.png"
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            pm = QPixmap(24, 24)
            pm.fill(Qt.GlobalColor.transparent)
            p = QPainter(pm)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            pen = QPen(QColor(color), 2.6)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            p.drawPolyline([QPointF(6, 9), QPointF(12, 15), QPointF(18, 9)])
            p.end()
            pm.save(str(path), "PNG")
        return path.as_posix()

    def apply(self, app: QApplication | None = None) -> None:
        app = app or QApplication.instance()
        p = self._palette
        app.setStyle("Fusion")
        qpal = QPalette()
        qpal.setColor(QPalette.ColorRole.Window, QColor(p.bg))
        qpal.setColor(QPalette.ColorRole.WindowText, QColor(p.text))
        qpal.setColor(QPalette.ColorRole.Base, QColor(p.surface_alt))
        qpal.setColor(QPalette.ColorRole.AlternateBase, QColor(p.surface))
        qpal.setColor(QPalette.ColorRole.Text, QColor(p.text))
        qpal.setColor(QPalette.ColorRole.Button, QColor(p.surface_alt))
        qpal.setColor(QPalette.ColorRole.ButtonText, QColor(p.text))
        qpal.setColor(QPalette.ColorRole.ToolTipBase, QColor(p.surface_alt))
        qpal.setColor(QPalette.ColorRole.ToolTipText, QColor(p.text))
        qpal.setColor(QPalette.ColorRole.Highlight, QColor(p.accent))
        qpal.setColor(QPalette.ColorRole.HighlightedText, QColor(p.on_accent))
        qpal.setColor(QPalette.ColorRole.PlaceholderText, QColor(p.text_faint))
        app.setPalette(qpal)

        font = '"Segoe UI Variable Text","Segoe UI","Inter","Noto Sans","Ubuntu",sans-serif'
        app.setStyleSheet(QSS.safe_substitute(
            font=font, arrow=self._arrow_png(p.text_dim), **p.__dict__))
        self.changed.emit()
        for w in app.topLevelWidgets():
            self.style_window(w)
            for child in w.findChildren(QWidget):
                child.update()

    def style_window(self, w: QWidget) -> None:
        """Тёмный/цветной заголовок окна Windows 10/11 (DWM)."""
        if not IS_WINDOWS or not w.isWindow():
            return
        try:
            hwnd = int(w.winId())
            dwm = ctypes.windll.dwmapi
            dark = ctypes.c_int(1 if self._palette.dark else 0)
            if dwm.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark), 4) != 0:
                dwm.DwmSetWindowAttribute(hwnd, 19, ctypes.byref(dark), 4)

            def colorref(h: str) -> ctypes.c_int:
                r, g, b = _rgb(h)
                return ctypes.c_int(r | (g << 8) | (b << 16))

            caption, text = colorref(self._palette.bg), colorref(self._palette.text)
            dwm.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(caption), 4)  # Windows 11: цвет заголовка
            dwm.DwmSetWindowAttribute(hwnd, 36, ctypes.byref(text), 4)
        except Exception:  # noqa: BLE001
            pass


theme = ThemeManager()
