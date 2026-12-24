"""Вкладка «Настройки»."""
from __future__ import annotations

from PyQt6.QtCore import QLocale, QRectF, QSize, Qt, QUrl
from PyQt6.QtGui import QColor, QDesktopServices, QFont, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (QAbstractButton, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
                             QPushButton, QSpinBox, QVBoxLayout, QWidget)

from ..branding import logo_pixmap
from ..context import AppContext
from ..i18n import LANGUAGES, current_language, resolve_language, tr
from ..paths import (APP_AUTHOR, APP_GITHUB_URL, APP_LICENSE, APP_NAME, APP_SUPPORT_URL, APP_VERSION, BIN_DIR,
                     DATA_DIR)
from ..theme import PALETTES, theme
from ..utils import open_folder
from .widgets import (Card, FlatProgressBar, ToggleSwitch, make_combo, make_label, page_header, set_combo_data)


class PaletteSwatch(QAbstractButton):
    """Образец палитры: круг цвета фона с точкой акцента и подписью. Плоско, без переливов."""

    def __init__(self, key: str, name: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.key, self._name = key, name
        self.setCheckable(True)
        self.setToolTip(name)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(76, 74)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(76, 74)

    def paintEvent(self, _e) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pal = theme.palette
        _dark, bg, _text, accent, _on = PALETTES[self.key]
        sel = self.isChecked()
        if self.underMouse():
            hover = QPainterPath()
            hover.addRoundedRect(QRectF(self.rect()).adjusted(2, 2, -2, -2), 8, 8)
            p.fillPath(hover, QColor(pal.surface_alt))
        c = QRectF(self.width() / 2 - 22, 8, 44, 44)
        p.setBrush(QColor(bg))
        p.setPen(QPen(QColor(pal.text if sel else pal.border_strong), 3 if sel else 1))
        p.drawEllipse(c.adjusted(1.5, 1.5, -1.5, -1.5) if sel else c)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(accent))
        p.drawEllipse(c.center(), 9, 9)
        f = QFont(self.font())
        f.setPixelSize(11)
        p.setFont(f)
        p.setPen(QColor(pal.text if sel else pal.text_dim))
        p.drawText(QRectF(2, 54, self.width() - 4, 18), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextSingleLine, self._name)

    def enterEvent(self, e) -> None:  # noqa: N802
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e) -> None:  # noqa: N802
        self.update()
        super().leaveEvent(e)


def setting_row(title: str, desc: str, control: QWidget) -> QWidget:
    w = QWidget()
    lay = QHBoxLayout(w)
    lay.setContentsMargins(0, 4, 0, 4)
    lay.setSpacing(16)
    text = QVBoxLayout()
    text.setSpacing(1)
    text.addWidget(make_label(title, "RowTitle"))
    if desc:
        text.addWidget(make_label(desc, "Dim", wrap=True))
    lay.addLayout(text, 1)
    lay.addWidget(control, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    return w


def section(title: str) -> tuple[Card, QVBoxLayout]:
    card = Card()
    lay = QVBoxLayout(card)
    lay.setContentsMargins(24, 20, 24, 20)
    lay.setSpacing(10)
    lay.addWidget(make_label(title, "CardTitle"))
    return card, lay


class SettingsPage(QWidget):
    def __init__(self, ctx: AppContext) -> None:
        super().__init__()
        self.ctx = ctx
        self.s = ctx.settings
        self._build()
        self._load()
        self._wire()
        self._refresh_versions()

    # ------------------------------------------------------------ построение
    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(36, 30, 36, 30)
        root.setSpacing(18)
        root.addWidget(page_header(tr("set.title"), tr("set.subtitle")))

        # --- папка ---
        card, lay = section(tr("set.sec_folder"))
        row = QHBoxLayout()
        self.dir_edit = QLineEdit()
        self.dir_edit.setReadOnly(True)
        self.dir_btn = QPushButton(tr("set.choose"))
        self.open_dir_btn = QPushButton(tr("set.open"))
        for b in (self.dir_btn, self.open_dir_btn):
            b.setMinimumHeight(44)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        row.addWidget(self.dir_edit, 1)
        row.addWidget(self.dir_btn)
        row.addWidget(self.open_dir_btn)
        lay.addLayout(row)
        root.addWidget(card)

        # --- оформление ---
        card, lay = section(tr("set.sec_look"))
        lay.addWidget(make_label(tr("set.palette"), "RowTitle"))
        lay.addWidget(make_label(tr("set.palette_desc"), "Dim"))
        sw_row = QHBoxLayout()
        sw_row.setContentsMargins(0, 4, 0, 0)
        sw_row.setSpacing(0)
        self.swatches: list[PaletteSwatch] = []
        for key in PALETTES:
            sw = PaletteSwatch(key, tr(f"pal.{key}"))
            self.swatches.append(sw)
            sw_row.addWidget(sw)
        sw_row.addStretch(1)
        lay.addLayout(sw_row)
        root.addWidget(card)

        # --- язык ---
        card, lay = section(tr("set.sec_lang"))
        self.lang_combo = make_combo([(tr("set.lang_auto"), "auto")] + [(name, code) for code, name in LANGUAGES.items()])
        self.lang_combo.setMinimumWidth(240)
        lay.addWidget(setting_row(tr("set.language"), tr("set.language_desc"), self.lang_combo))
        root.addWidget(card)

        # --- загрузка ---
        card, lay = section(tr("set.sec_download"))
        self.container = make_combo([("MP4", "mp4"), ("MKV", "mkv"), ("WEBM", "webm")])
        self.audio_fmt = make_combo([("MP3", "mp3"), ("M4A", "m4a"), ("OPUS", "opus"), ("FLAC", "flac"), ("WAV", "wav")])
        for c in (self.container, self.audio_fmt):
            c.setMinimumWidth(140)
        lay.addWidget(setting_row(tr("set.container"), tr("set.container_desc"), self.container))
        lay.addWidget(setting_row(tr("set.audio_fmt"), tr("set.audio_fmt_desc"), self.audio_fmt))
        self.t_thumb = ToggleSwitch()
        self.t_meta = ToggleSwitch()
        self.t_subs = ToggleSwitch()
        self.t_sponsor = ToggleSwitch()
        lay.addWidget(setting_row(tr("set.thumb"), tr("set.thumb_desc"), self.t_thumb))
        lay.addWidget(setting_row(tr("set.meta"), tr("set.meta_desc"), self.t_meta))
        lay.addWidget(setting_row(tr("set.subs"), tr("set.subs_desc"), self.t_subs))
        self.subs_langs = QLineEdit()
        self.subs_langs.setPlaceholderText("ru,en")
        self.subs_langs.setMinimumWidth(180)
        lay.addWidget(setting_row(tr("set.subs_langs"), tr("set.subs_langs_desc"), self.subs_langs))
        lay.addWidget(setting_row(tr("set.sponsor"), tr("set.sponsor_desc"), self.t_sponsor))
        self.template = QLineEdit()
        self.template.setMinimumWidth(300)
        lay.addWidget(setting_row(tr("set.template"), tr("set.template_desc"), self.template))
        root.addWidget(card)

        # --- сеть ---
        card, lay = section(tr("set.sec_net"))
        self.rate = QLineEdit()
        self.rate.setPlaceholderText(tr("set.rate_ph"))
        self.rate.setMinimumWidth(220)
        self.frag = QSpinBox()
        self.frag.setRange(1, 16)
        self.frag.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.frag.setFixedWidth(90)
        self.proxy = QLineEdit()
        self.proxy.setPlaceholderText(tr("set.proxy_ph"))
        self.proxy.setMinimumWidth(260)
        lay.addWidget(setting_row(tr("set.rate"), tr("set.rate_desc"), self.rate))
        lay.addWidget(setting_row(tr("set.frag"), tr("set.frag_desc"), self.frag))
        lay.addWidget(setting_row(tr("set.proxy"), tr("set.proxy_desc"), self.proxy))
        self.t_notify = ToggleSwitch()
        lay.addWidget(setting_row(tr("set.notify"), tr("set.notify_desc"), self.t_notify))
        root.addWidget(card)

        # --- движок ---
        card, lay = section(tr("set.sec_engine"))
        self.ver_yt = make_label("…", "RowTitle")
        self.ver_ff = make_label("…", "RowTitle")
        lay.addWidget(setting_row("yt-dlp", tr("set.ytdlp_desc", path=BIN_DIR), self.ver_yt))
        lay.addWidget(setting_row("FFmpeg", tr("set.ffmpeg_desc"), self.ver_ff))
        self.t_autoupd = ToggleSwitch()
        lay.addWidget(setting_row(tr("set.auto_update"), tr("set.auto_update_desc"), self.t_autoupd))
        self.update_btn = QPushButton(tr("set.update_btn"))
        self.update_btn.setMinimumHeight(40)
        self.update_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        lay.addWidget(self.update_btn, 0, Qt.AlignmentFlag.AlignLeft)
        self.upd_bar = FlatProgressBar()
        self.upd_bar.hide()
        lay.addWidget(self.upd_bar)
        self.upd_status = make_label("", "Dim", wrap=True)
        self.upd_status.hide()
        lay.addWidget(self.upd_status)
        self.data_btn = QPushButton(tr("set.open_data"))
        self.data_btn.setObjectName("Small")
        self.data_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        lay.addWidget(self.data_btn, 0, Qt.AlignmentFlag.AlignLeft)
        root.addWidget(card)

        # --- о программе: как в мобильной версии, две равноправные ссылки ---
        card, lay = section(tr("set.sec_about"))
        head = QHBoxLayout()
        head.setSpacing(16)
        self.about_logo = QLabel()
        self.about_logo.setFixedSize(56, 56)
        head.addWidget(self.about_logo)
        title = QVBoxLayout()
        title.setSpacing(4)
        title.addWidget(make_label(APP_NAME, "ItemTitle"))
        ver = make_label(f"v{APP_VERSION}", "Pill")
        title.addWidget(ver, 0, Qt.AlignmentFlag.AlignLeft)
        head.addLayout(title)
        head.addStretch(1)
        lay.addLayout(head)
        self._refresh_about_logo()
        theme.changed.connect(self._refresh_about_logo)
        lay.addWidget(make_label(tr("set.about_text"), "Dim"))
        author = QHBoxLayout()
        author.setSpacing(10)
        author.addWidget(make_label(tr("set.author"), "Dim"))
        author.addWidget(make_label(APP_AUTHOR, "Pill"))
        author.addStretch(1)
        lay.addLayout(author)
        links = QHBoxLayout()
        links.setSpacing(8)
        self.github_btn = QPushButton("GitHub")
        self.support_btn = QPushButton(tr("set.support"))
        for b_, w_ in ((self.github_btn, 130), (self.support_btn, 200)):
            b_.setCursor(Qt.CursorShape.PointingHandCursor)
            b_.setMinimumWidth(w_)
            b_.setMinimumHeight(38)
            links.addWidget(b_)
        links.addStretch(1)
        if APP_GITHUB_URL:
            self.github_btn.setToolTip(APP_GITHUB_URL)
        else:
            self.github_btn.setEnabled(False)
            self.github_btn.setToolTip(tr("set.github_tip"))
        if APP_SUPPORT_URL:
            self.support_btn.setToolTip(APP_SUPPORT_URL)
        else:
            self.support_btn.setEnabled(False)
        lay.addLayout(links)
        lay.addWidget(make_label(tr("set.license", license=APP_LICENSE), "Dim", wrap=True))
        root.addWidget(card)

        # --- сброс: отдельно от «О программе» ---
        self.reset_btn = QPushButton(tr("set.reset"))
        self.reset_btn.setObjectName("Danger")
        self.reset_btn.setMinimumHeight(40)
        self.reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        root.addWidget(self.reset_btn, 0, Qt.AlignmentFlag.AlignLeft)
        root.addStretch(1)

    def _refresh_about_logo(self) -> None:
        pal = theme.palette
        self.about_logo.setPixmap(logo_pixmap(56, self.devicePixelRatioF(), pal.accent, pal.on_accent))

    # ------------------------------------------------------------ загрузка значений
    def _load(self) -> None:
        s = self.s
        widgets = [self.container, self.audio_fmt, self.t_thumb, self.t_meta, self.t_subs,
                   self.t_sponsor, self.t_notify, self.t_autoupd, self.lang_combo, self.subs_langs, self.template, self.rate, self.frag, self.proxy]
        for w in widgets:
            w.blockSignals(True)
        self.dir_edit.setText(s.get("download_dir"))
        self._select_swatch(s.get("theme"))
        set_combo_data(self.container, s.get("video_container"))
        set_combo_data(self.audio_fmt, s.get("audio_format"))
        self.t_thumb.setChecked(s.get("embed_thumbnail"))
        self.t_meta.setChecked(s.get("embed_metadata"))
        self.t_subs.setChecked(s.get("embed_subs"))
        self.t_sponsor.setChecked(s.get("sponsorblock"))
        self.t_notify.setChecked(s.get("notifications"))
        self.t_autoupd.setChecked(s.get("engine_auto_update"))
        set_combo_data(self.lang_combo, s.get("language"))
        self.subs_langs.setText(s.get("subs_langs"))
        self.template.setText(s.get("filename_template"))
        self.rate.setText(s.get("rate_limit"))
        self.frag.setValue(s.get("fragments"))
        self.proxy.setText(s.get("proxy"))
        for w in widgets:
            w.blockSignals(False)

    def _wire(self) -> None:
        s = self.s
        self.dir_btn.clicked.connect(self._choose_dir)
        self.open_dir_btn.clicked.connect(lambda: open_folder(s.get("download_dir")))
        for sw in self.swatches:
            sw.clicked.connect(lambda _=False, w=sw: self._pick_palette(w))
        self.container.currentIndexChanged.connect(lambda: s.set("video_container", self.container.currentData()))
        self.audio_fmt.currentIndexChanged.connect(lambda: s.set("audio_format", self.audio_fmt.currentData()))
        for key, tog in (("embed_thumbnail", self.t_thumb), ("embed_metadata", self.t_meta), ("embed_subs", self.t_subs),
                         ("sponsorblock", self.t_sponsor), ("notifications", self.t_notify),
                         ("engine_auto_update", self.t_autoupd)):
            tog.toggled.connect(lambda on, k=key: s.set(k, on))
        for key, edit in (("subs_langs", self.subs_langs), ("filename_template", self.template),
                          ("rate_limit", self.rate), ("proxy", self.proxy)):
            edit.editingFinished.connect(lambda k=key, e=edit: s.set(k, e.text().strip()))
        self.frag.valueChanged.connect(lambda v: s.set("fragments", v))
        self.lang_combo.currentIndexChanged.connect(self._on_language)
        self.update_btn.clicked.connect(self._update_engine)
        self.data_btn.clicked.connect(lambda: open_folder(str(DATA_DIR)))
        self.github_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(APP_GITHUB_URL)))
        self.support_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(APP_SUPPORT_URL)))
        self.reset_btn.clicked.connect(self._reset)
        eng = self.ctx.engine
        eng.updateStatus.connect(self._on_upd_status)
        eng.updateProgress.connect(lambda v: self.upd_bar.setValue(v))
        eng.updateFinished.connect(self._on_upd_finished)

    # ------------------------------------------------------------ тема
    def _select_swatch(self, key: str) -> None:
        for sw in self.swatches:
            sw.setChecked(sw.key == key)
            sw.update()

    def _set_theme(self) -> None:
        theme.configure(self.s.get("theme"))
        theme.apply()

    def _pick_palette(self, sw: PaletteSwatch) -> None:
        self.s.set("theme", sw.key)
        self._set_theme()
        self._select_swatch(sw.key)

    # ------------------------------------------------------------ язык
    def _on_language(self) -> None:
        code = self.lang_combo.currentData() or "auto"
        self.s.set("language", code)
        if resolve_language(code, QLocale.system().uiLanguages()) == current_language():
            return
        if QMessageBox.question(self, tr("set.restart_title"), tr("set.restart_text")) == QMessageBox.StandardButton.Yes:
            self.ctx.restart_requested = True   # main.py перезапустит программу после закрытия окна
            self.window().close()

    # ------------------------------------------------------------ папка
    def _choose_dir(self) -> None:
        path = QFileDialog.getExistingDirectory(self, tr("set.pick_dir"), self.s.get("download_dir"))
        if path:
            self.s.set("download_dir", path)
            self.dir_edit.setText(path)

    # ------------------------------------------------------------ движок
    def _refresh_versions(self) -> None:
        self.ver_yt.setText("…")
        self.ver_ff.setText("…")
        self.ctx.engine.versions(lambda yt, ff: (self.ver_yt.setText(yt), self.ver_ff.setText(ff)))

    def _update_engine(self) -> None:
        if self.ctx.downloads.is_busy():
            QMessageBox.information(self, APP_NAME, tr("set.wait_dl"))
            return
        self.update_btn.setEnabled(False)
        self.upd_bar.reset()
        self.upd_bar.show()
        self.upd_status.show()
        self.upd_status.setObjectName("Dim")
        self.ctx.engine.update_ytdlp()

    def _on_upd_status(self, text: str) -> None:
        self.upd_status.setText(text)

    def _on_upd_finished(self, ok: bool, message: str) -> None:
        self.update_btn.setEnabled(True)
        self.upd_status.setText(("✓ " if ok else "✕ ") + message)
        self.upd_status.setObjectName("Success" if ok else "Error")
        self.upd_status.style().unpolish(self.upd_status)
        self.upd_status.style().polish(self.upd_status)
        if ok:
            self._refresh_versions()
        else:
            self.upd_bar.hide()

    def _reset(self) -> None:
        if QMessageBox.question(self, tr("set.reset_title"), tr("set.reset_text")) != QMessageBox.StandardButton.Yes:
            return
        self.s.reset()
        self._load()
        self._set_theme()
