"""The main AirDops window.

A normal Windows app window: native title bar, taskbar button, movable, and it
remembers where you put it. Everything is painted opaque (no see-through
glass), and it scrolls when the screen is too short to show it all.
Closing it sends it to the tray, because AirDops has to keep running for the
audio fix to work; Quit really quits.
"""

from __future__ import annotations

from typing import Optional, Protocol

from PySide6.QtCore import QPoint, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QPainter
from PySide6.QtWidgets import QFrame, QHBoxLayout, QMenu, QScrollArea, QSizePolicy, QVBoxLayout, QWidget

from .. import config
from . import art, native, theme
from .model import ViewState

MODES = ("media", "game", "call")  # segment order
from .widgets import (
    BatteryTile,
    Group,
    Label,
    LevelMeter,
    Slider,
    P,
    PopupButton,
    Row,
    Segmented,
    StatusDot,
    Switch,
    TextButton,
)

CARD_W = 344
MIN_H = 320
SCREEN_MARGIN = 24  # keep this much of the screen free around the window


class Actions(Protocol):
    def set_mode(self, mode: str) -> None: ...
    def set_setting(self, name: str, value: bool) -> None: ...
    def set_mic(self, name: str) -> None: ...
    def set_gain(self, db: float) -> None: ...
    def set_trigger(self, trigger: str) -> None: ...
    def open_bluetooth(self) -> None: ...
    def open_sound(self) -> None: ...
    def open_vbcable(self) -> None: ...
    def diagnostics(self) -> None: ...
    def open_logs(self) -> None: ...
    def open_settings_file(self) -> None: ...
    def restore(self) -> None: ...
    def quit(self) -> None: ...
    def window_closed(self) -> None: ...


def styled_menu(parent: QWidget) -> QMenu:
    """A QMenu that looks like a macOS context menu (padded, accent hover).

    Opaque; Windows 11 rounds its corners (no see-through window).
    """
    pal = P()
    m = QMenu(parent)
    m.setFont(theme.font(13))
    m.aboutToShow.connect(lambda: native.round_corners(m))
    bg = opaque(pal.group).name() if not pal.dark else QColor("#2C2C2E").name()
    fg = pal.label.name(QColor.NameFormat.HexArgb)
    dis = pal.tertiary.name(QColor.NameFormat.HexArgb)
    sep = pal.separator.name(QColor.NameFormat.HexArgb)
    border = pal.border.name(QColor.NameFormat.HexArgb)
    acc = pal.accent.name()
    m.setStyleSheet(
        f"""
        QMenu {{ background: {bg}; border: 1px solid {border}; padding: 5px; color: {fg}; }}
        QMenu::item {{ padding: 6px 22px 6px 24px; border-radius: 6px; margin: 0px; }}
        QMenu::item:selected {{ background: {acc}; color: white; }}
        QMenu::item:disabled {{ color: {dis}; }}
        QMenu::separator {{ height: 1px; background: {sep}; margin: 5px 10px; }}
        QMenu::indicator {{ width: 14px; height: 14px; left: 6px; }}
        """
    )
    return m


class HeroArt(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.connected = False
        self.setFixedSize(210, 100)

    def set_connected(self, on: bool) -> None:
        if on != self.connected:
            self.connected = on
            self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        art.draw_hero(p, QRectF(self.rect()).adjusted(8, 2, -8, -2), self.connected, led=P().green)


class _Surface(QWidget):
    """Opaque window background. Never transparent, so nothing behind shows through."""

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.fillRect(event.rect(), opaque(P().window))


def opaque(c: QColor) -> QColor:
    c = QColor(c)
    c.setAlpha(255)
    return c


def section(title: str) -> Label:
    lab = Label(title, 12, QFont.Weight.DemiBold, role="secondary")
    lab.setContentsMargins(16, 0, 0, 0)
    return lab


class Panel(QWidget):
    def __init__(self, actions: Actions) -> None:
        super().__init__(None)
        self.actions = actions
        self.state: Optional[ViewState] = None
        self._menu_open = False
        self._placed = False
        self._content_h = 0
        self._dark_frame: Optional[bool] = None
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowTitleHint
            | Qt.WindowType.WindowSystemMenuHint
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        self.setWindowTitle("AirDops")
        self._build()

    # ------------------------------------------------------------- build
    def _build(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        card = _Surface()
        card.setFixedWidth(CARD_W)
        outer.addWidget(card)
        card_lay = QVBoxLayout(card)
        card_lay.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.viewport().setAutoFillBackground(False)
        self.scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            "QScrollBar:vertical { background: transparent; width: 8px; margin: 12px 2px 12px 0; }"
            "QScrollBar::handle:vertical { background: rgba(128,128,128,0.45); border-radius: 3px; min-height: 30px; }"
            "QScrollBar::add-line, QScrollBar::sub-line { height: 0; }"
            "QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }"
        )
        card_lay.addWidget(self.scroll)
        content = _Surface()
        self.scroll.setWidget(content)
        self.content = content
        lay = QVBoxLayout(content)
        lay.setContentsMargins(14, 14, 14, 10)
        lay.setSpacing(0)

        # header
        self.hero = HeroArt()
        lay.addWidget(self.hero, 0, Qt.AlignmentFlag.AlignHCenter)
        lay.addSpacing(6)
        self.name = Label("AirPods", 19, QFont.Weight.Bold)
        self.name.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        lay.addWidget(self.name)
        status = QHBoxLayout()
        status.setSpacing(6)
        status.addStretch(1)
        self.dot = StatusDot()
        self.status = Label("Not Connected", 12.5, role="secondary")
        status.addWidget(self.dot, 0, Qt.AlignmentFlag.AlignVCenter)
        status.addWidget(self.status)
        status.addStretch(1)
        lay.addSpacing(2)
        lay.addLayout(status)
        lay.addSpacing(12)

        # batteries / not-connected hint
        self.batteries = QWidget()
        bl = QHBoxLayout(self.batteries)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(4)
        bl.addStretch(1)
        self.t_left = BatteryTile("left", "Left")
        self.t_right = BatteryTile("right", "Right")
        self.t_case = BatteryTile("case", "Case")
        for t in (self.t_left, self.t_right, self.t_case):
            bl.addWidget(t, 0, Qt.AlignmentFlag.AlignTop)
        bl.addStretch(1)
        lay.addWidget(self.batteries)

        self.hint = QWidget()
        hl = QVBoxLayout(self.hint)
        hl.setContentsMargins(12, 0, 12, 4)
        hl.setSpacing(4)
        self.hint_text = Label("", 12.5, role="secondary")
        self.hint_text.setWordWrap(True)
        self.hint_text.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        hl.addWidget(self.hint_text)
        self.bt_button = TextButton("Bluetooth Settings…")
        self.bt_button.clicked.connect(self.actions.open_bluetooth)
        hl.addWidget(self.bt_button, 0, Qt.AlignmentFlag.AlignHCenter)
        lay.addWidget(self.hint)
        lay.addSpacing(10)

        # mode
        self.mode = Segmented(["Media", "Game", "Call"])
        self.mode.setAccessibleName("Audio mode")
        self.mode.changed.connect(lambda i: self.actions.set_mode(MODES[i]))
        mode_wrap = QHBoxLayout()
        mode_wrap.setContentsMargins(2, 0, 2, 0)
        mode_wrap.addWidget(self.mode)
        lay.addLayout(mode_wrap)
        lay.addSpacing(7)
        self.mode_caption = Label("", 11.5, role="secondary")
        self.mode_caption.setWordWrap(True)
        self.mode_caption.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.mode_caption.setContentsMargins(10, 0, 10, 0)
        lay.addWidget(self.mode_caption)
        lay.addSpacing(12)

        # microphone
        lay.addWidget(section("Microphone"))
        lay.addSpacing(6)
        g = Group()
        self.mic_button = PopupButton(self._open_mic_menu)
        self.row_mic = g.add(Row("Input", accessory=self.mic_button))
        self.meter = LevelMeter()
        self.row_level = g.add(Row("Input Level", accessory=self.meter))
        boost = QWidget()
        bl2 = QHBoxLayout(boost)
        bl2.setContentsMargins(0, 0, 0, 0)
        bl2.setSpacing(8)
        self.boost = Slider(-6, 18, 1)
        self.boost.setFixedWidth(118)
        self.boost_label = Label("0 dB", 12, QFont.Weight.Medium, role="secondary")
        self.boost_label.setFixedWidth(44)
        self.boost_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        bl2.addWidget(self.boost)
        bl2.addWidget(self.boost_label)
        self.boost.valueChanged.connect(self._boost_preview)
        self.boost.released.connect(lambda v: self.actions.set_gain(float(v)))
        self.row_boost = g.add(Row("Mic Boost", accessory=boost))
        self.sw_ns = Switch()
        self.row_ns = g.add(Row("Noise Suppression", "Removes keyboard and fan noise", self.sw_ns))
        self.sw_gate = Switch()
        self.row_gate = g.add(Row("Voice Gate", "Mutes the mic between words", self.sw_gate))
        lay.addWidget(g)
        self.cable_link = TextButton("Get VB-Cable (free) to turn on noise suppression", size=11.5)
        self.cable_link.clicked.connect(self.actions.open_vbcable)
        lay.addSpacing(2)
        lay.addWidget(self.cable_link, 0, Qt.AlignmentFlag.AlignHCenter)
        lay.addSpacing(8)

        # game mode extras
        lay.addWidget(section("Game Mode"))
        lay.addSpacing(6)
        g3 = Group()
        self.sw_duck = Switch()
        self.row_duck = g3.add(Row("Keep Game Volume", "No ducking during voice chat", self.sw_duck))
        self.sw_spatial = Switch()
        self.row_spatial = g3.add(Row("Spatial Sound", "Windows Sonic · wider soundstage", self.sw_spatial))
        lay.addWidget(g3)
        self.spatial_link = TextButton("Turn on Windows Sonic in Sound Settings", size=11.5)
        self.spatial_link.clicked.connect(self.actions.open_sound)
        lay.addSpacing(2)
        lay.addWidget(self.spatial_link, 0, Qt.AlignmentFlag.AlignHCenter)
        lay.addSpacing(8)

        # general
        lay.addWidget(section("AirPods & App"))
        lay.addSpacing(6)
        g2 = Group()
        self.sw_ear = Switch()
        g2.add(Row("Automatic Ear Detection", "Pauses when an AirPod comes out", self.sw_ear))
        self.trigger_button = PopupButton(self._open_trigger_menu)
        self.row_trigger = g2.add(Row("Pause When", accessory=self.trigger_button))
        self.sw_batt = Switch()
        g2.add(Row("Low Battery Alerts", "", self.sw_batt))
        self.sw_login = Switch()
        g2.add(Row("Open at Login", "", self.sw_login))
        lay.addWidget(g2)
        lay.addSpacing(8)

        # footer
        foot = QHBoxLayout()
        foot.setContentsMargins(4, 0, 0, 0)
        self.version = Label("", 11, role="tertiary")
        foot.addWidget(self.version)
        foot.addStretch(1)
        more = TextButton("More", role="secondary", size=12.5)
        more.clicked.connect(lambda: self._open_more(more))
        quit_btn = TextButton("Quit", role="secondary", size=12.5)
        quit_btn.clicked.connect(self.actions.quit)
        foot.addWidget(more)
        foot.addWidget(quit_btn)
        lay.addLayout(foot)

        for sw, name in (
            (self.sw_ns, "noise_suppression"),
            (self.sw_gate, "voice_gate"),
            (self.sw_duck, "prevent_ducking"),
            (self.sw_spatial, "spatial_sound"),
            (self.sw_ear, "auto_pause"),
            (self.sw_batt, "battery_notifications"),
            (self.sw_login, "start_with_windows"),
        ):
            sw.toggled.connect(lambda on, n=name: self.actions.set_setting(n, on))

        self.card = card
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
        self.setFixedWidth(CARD_W)
        self.setMinimumHeight(MIN_H)

    # ------------------------------------------------------------ menus
    def _exec_menu(self, menu: QMenu, at: QPoint) -> None:
        self._menu_open = True
        try:
            menu.exec(at)
        finally:
            self._menu_open = False

    def _open_mic_menu(self, button: PopupButton) -> None:
        st = self.state
        if st is None:
            return
        m = styled_menu(self)
        auto = m.addAction("Automatic (built-in mic)")
        auto.setCheckable(True)
        auto.setChecked(not st.preferred_mic)
        auto.triggered.connect(lambda: self.actions.set_mic(""))
        if st.mics:
            m.addSeparator()
        for name in st.mics:
            a = m.addAction(name)
            a.setCheckable(True)
            a.setChecked(bool(st.preferred_mic) and st.preferred_mic.lower() in name.lower())
            a.triggered.connect(lambda _=False, n=name: self.actions.set_mic(n))
        self._exec_menu(m, button.mapToGlobal(QPoint(0, button.height() + 4)))

    def _boost_preview(self, v: float) -> None:
        self.boost_label.setText(f"{v:+.0f} dB" if v else "0 dB")

    def update_level(self, level: float) -> None:
        if self.on_screen() and not self.row_level.isHidden():
            self.meter.set_level(level)

    def _open_trigger_menu(self, button: PopupButton) -> None:
        st = self.state
        m = styled_menu(self)
        for key, text in (("one", "Either AirPod Is Removed"), ("both", "Both AirPods Are Removed")):
            a = m.addAction(text)
            a.setCheckable(True)
            a.setChecked(bool(st) and st.auto_pause_trigger == key)
            a.triggered.connect(lambda _=False, k=key: self.actions.set_trigger(k))
        self._exec_menu(m, button.mapToGlobal(QPoint(0, button.height() + 4)))

    def _open_more(self, anchor: QWidget) -> None:
        m = styled_menu(self)
        m.addAction("Bluetooth Settings…", self.actions.open_bluetooth)
        m.addAction("Sound Settings…", self.actions.open_sound)
        if self.state and self.state.hotkey:
            hk = m.addAction(f"Next Mode (Media, Game, Call):  {self.state.hotkey}")
            hk.setEnabled(False)
        m.addSeparator()
        m.addAction("Run Diagnostics", self.actions.diagnostics)
        m.addAction("Open Log Folder", self.actions.open_logs)
        m.addAction("Edit Settings File", self.actions.open_settings_file)
        m.addSeparator()
        m.addAction("Restore Windows Audio Settings", self.actions.restore)
        self._exec_menu(m, anchor.mapToGlobal(QPoint(0, anchor.height() + 4)))

    # ----------------------------------------------------------- update
    def set_state(self, st: ViewState) -> None:
        if st == self.state:
            return
        first = self.state is None
        self.state = st
        self.hero.set_connected(st.connected)
        self.name.setText(st.name if st.connected else (st.name or "AirPods"))
        self.status.setText(st.status_line())
        self.dot.set_role("green" if st.connected else "tertiary")

        show_batt = st.connected and st.battery_known
        self.batteries.setVisible(show_batt)
        self.hint.setVisible(not show_batt)
        if show_batt:
            if st.single_unit:
                self.t_left.caption = "Battery"
                self.t_right.hide()
                self.t_case.hide()
            else:
                self.t_left.caption = "Left"
                self.t_right.show()
                self.t_case.show()
            self.t_left.set_value(st.left, st.left_charging)
            self.t_right.set_value(st.right, st.right_charging)
            self.t_case.set_value(st.case, st.case_charging, st.case_seen)
        elif st.connected:
            self.hint_text.setText("Battery levels appear when your AirPods are out of the case nearby.")
            self.bt_button.hide()
        else:
            self.hint_text.setText("Open the case near your PC, or connect your AirPods in Bluetooth settings.")
            self.bt_button.show()

        self.mode.set_index(MODES.index(st.mode) if st.mode in MODES else 0, animate=not first and self.on_screen())
        self.mode_caption.setText(st.mode_caption())

        game = st.mode == "game"
        self.mic_button.setText(st.mic_name if (st.connected and st.mic_name) else (st.preferred_mic or "Automatic"))
        self.row_mic.setEnabled(game)
        self.sw_ns.setChecked(st.noise_suppression)
        self.row_ns.setEnabled(game and st.cable_installed)
        ns_sub = "Removes keyboard and fan noise"
        if st.connected and game and st.noise_suppression and st.ns_active:
            ns_sub = "On · cleaning up your voice"
        self.row_ns.set_subtitle(ns_sub)
        live = st.connected and game and st.ns_active
        self.row_level.setVisible(live)
        self.row_boost.setVisible(live)
        if not self.boost._drag:
            self.boost.set_value(st.mic_gain_db)
            self._boost_preview(st.mic_gain_db)
        self.sw_gate.setChecked(st.voice_gate)
        self.row_gate.setEnabled(game and st.cable_installed and st.noise_suppression)
        self.cable_link.setVisible(not st.cable_installed)
        self.sw_duck.setChecked(st.prevent_ducking)
        self.sw_spatial.setChecked(st.spatial_sound)
        self.row_spatial.setEnabled(st.spatial != "unsupported")
        self.row_spatial.set_subtitle(st.spatial_subtitle())
        self.spatial_link.setVisible(st.spatial == "denied")
        self.sw_ear.setChecked(st.auto_pause)
        self.row_trigger.setVisible(st.auto_pause)
        self.trigger_button.setText("Either AirPod Is Removed" if st.auto_pause_trigger == "one" else "Both Are Removed")
        self.sw_batt.setChecked(st.battery_notifications)
        self.sw_login.setChecked(st.start_with_windows)
        self.version.setText(f"AirDops {st.version}")
        self._fit()
        self.update()

    def _fit(self, max_h: Optional[int] = None) -> None:
        """As tall as the content, but never taller than the screen; scrolls past that."""
        self.content.adjustSize()
        want = max(MIN_H, self.content.sizeHint().height())
        if max_h is None:
            max_h = self._screen_room()
        if want == self._content_h and max_h == self.maximumHeight():
            return
        self._content_h = want
        cap = max(MIN_H, min(want, max_h))
        self.setMaximumHeight(cap)
        # Follow the content (rows appear and disappear) unless it doesn't fit.
        self.resize(CARD_W, cap)
        if self._placed and self.isVisible():
            self._keep_on_screen()

    def _screen_room(self) -> int:
        screen = self.screen() or QGuiApplication.primaryScreen()
        if not screen:
            return 4000
        # Leave room for the title bar Windows adds above the content.
        return screen.availableGeometry().height() - SCREEN_MARGIN - self._frame_extra()

    def _frame_extra(self) -> int:
        fg, g = self.frameGeometry(), self.geometry()
        extra = fg.height() - g.height()
        return extra if 0 < extra < 120 else 40

    # ---------------------------------------------------------- painting
    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.fillRect(event.rect(), opaque(P().window))

    def apply_theme(self) -> None:
        """Repaint after a light/dark switch and match the Windows title bar."""
        self._dark_frame = None
        self._title_bar()
        self.update()
        for w in self.findChildren(QWidget):
            w.update()

    def _title_bar(self) -> None:
        dark = P().dark
        if dark == self._dark_frame:
            return
        self._dark_frame = dark
        native.dark_title_bar(self, dark)

    # ---------------------------------------------------------- showing
    def on_screen(self) -> bool:
        return self.isVisible() and not self.isMinimized()

    def present(self) -> None:
        """Show the window (or bring it back from the tray/taskbar) and focus it."""
        self._fit()
        if not self._placed:
            self._place()
        if self.isMinimized():
            self.showNormal()
        else:
            self.show()
        self._title_bar()
        self.raise_()
        self.activateWindow()

    def _place(self) -> None:
        self._placed = True
        saved = config.load_window_pos()
        if saved is not None:
            self.move(QPoint(*saved))
            self._keep_on_screen()
            return
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        avail = screen.availableGeometry()
        frame = self.frameGeometry().size()
        h = self.height() + self._frame_extra()
        self.move(avail.center().x() - frame.width() // 2, avail.center().y() - h // 2)
        self._keep_on_screen()

    def _keep_on_screen(self) -> None:
        """Pull the window back if it ended up off every screen (monitor unplugged, resolution change)."""
        frame = self.frameGeometry()
        screen = QGuiApplication.screenAt(frame.center()) or QGuiApplication.screenAt(frame.topLeft())
        screen = screen or self.screen() or QGuiApplication.primaryScreen()
        if screen is None:
            return
        avail = screen.availableGeometry()
        title = self._frame_extra()
        w, h = frame.width(), self.height() + title
        x = max(avail.left(), min(frame.x(), avail.right() - w + 1))
        y = max(avail.top(), min(frame.y(), avail.bottom() - h + 1))
        if (x, y) != (frame.x(), frame.y()):
            self.move(x, y)

    def remember_position(self) -> None:
        if self._placed and not self.isMinimized():
            pos = self.frameGeometry().topLeft()
            config.save_window_pos(pos.x(), pos.y())

    def closeEvent(self, e) -> None:  # noqa: N802
        # The X sends AirDops to the tray; it has to keep running to keep the fix on.
        self.remember_position()
        e.ignore()
        self.hide()
        self.actions.window_closed()

    def hideEvent(self, e) -> None:  # noqa: N802
        self.remember_position()
        super().hideEvent(e)

    def showEvent(self, e) -> None:  # noqa: N802
        super().showEvent(e)
        self._title_bar()
