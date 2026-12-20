# SPDX-FileCopyrightText: Freya Bruhin (The Compiler) <mail@qutebrowser.org>
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Compact top-right workspace icon bar and HJKL icon/emoji picker."""

from __future__ import annotations

from qutebrowser.qt.core import Qt, pyqtSignal
from qutebrowser.qt.gui import QColor, QKeyEvent
from qutebrowser.qt.widgets import (
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLayoutItem,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from qutebrowser.config import config

DEFAULT_WORKSPACE_ICONS: list[str] = [
    '🏠', '💼', '💻', '🎮', '🎵', '📺',
    '🚀', '📚', '🔥', '⭐', '🧪', '🎨',
    '🔒', '🛠️', '📷', '💬', '🌐', '⚡',
    '🧠', '📁', '🎯', '☕', '🌙', '💎',
    '󰋜', '󰨞', '󰊗', '󰎈', '󰒋', '󰌾',
]

_PICKER_COLS = 6


def default_icon_for(name: str, icons: dict[str, str]) -> str:
    """Return the configured icon for a workspace, or a compact fallback."""
    if name in icons and icons[name]:
        return icons[name]
    low = name.lower()
    if low == 'main':
        return '🏠'
    if 'work' in low or 'dev' in low or 'code' in low:
        return '💼'
    if 'music' in low or 'audio' in low:
        return '🎵'
    if 'game' in low:
        return '🎮'
    if 'video' in low or 'yt' in low or 'media' in low:
        return '📺'
    return name[:1].upper() if name else '•'


def _rgba(hex_color: str, alpha: float) -> str:
    c = QColor(hex_color)
    if not c.isValid():
        return f'rgba(203, 166, 247, {alpha:.2f})'
    return f'rgba({c.red()}, {c.green()}, {c.blue()}, {alpha:.2f})'


class WorkspaceIconPicker(QDialog):

    """Keyboard-first (HJKL) icon/emoji picker dialog for workspaces."""

    def __init__(self, title: str = 'Pick workspace icon',
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.selected_icon: str | None = None
        self._index: int = 0
        self._buttons: list[QPushButton] = []

        bar_bg = str(config.val.colors.tabs.bar.bg)
        sel_bg = str(config.val.colors.tabs.selected.odd.bg)
        fg = str(config.val.colors.tabs.selected.odd.fg)
        accent = str(config.val.colors.tabs.indicator.start)
        muted = str(config.val.colors.tabs.odd.fg)

        self.setStyleSheet(
            f'QDialog {{ background: {bar_bg}; border: 1px solid {accent}; border-radius: 10px; }}'
            f'QLabel {{ color: {muted}; font-size: 9pt; }}'
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 10, 12, 10)
        root.setSpacing(8)

        header = QLabel(title, self)
        header.setStyleSheet(f'color: {fg}; font-weight: bold; font-size: 10pt;')
        root.addWidget(header)

        grid = QGridLayout()
        grid.setSpacing(4)
        for idx, icon in enumerate(DEFAULT_WORKSPACE_ICONS):
            btn = QPushButton(icon, self)
            btn.setFixedSize(38, 34)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            btn.clicked.connect(lambda _c=False, ic=icon: self._choose(ic))
            row, col = divmod(idx, _PICKER_COLS)
            grid.addWidget(btn, row, col)
            self._buttons.append(btn)
        root.addLayout(grid)

        hint = QLabel('h/j/k/l: move   Enter: pick   Esc: cancel', self)
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(hint)

        self._sel_bg = sel_bg
        self._accent = accent
        self._fg = fg
        self._update_highlight()

    def _choose(self, icon: str) -> None:
        self.selected_icon = icon
        self.accept()

    def _update_highlight(self) -> None:
        for idx, btn in enumerate(self._buttons):
            if idx == self._index:
                btn.setStyleSheet(
                    f'QPushButton {{'
                    f'  background: {_rgba(self._accent, 0.30)};'
                    f'  color: {self._fg};'
                    f'  border: 1px solid {self._accent};'
                    f'  border-radius: 7px;'
                    f'  font-size: 14pt;'
                    f'}}'
                )
            else:
                btn.setStyleSheet(
                    f'QPushButton {{'
                    f'  background: {self._sel_bg};'
                    f'  color: {self._fg};'
                    f'  border: 1px solid transparent;'
                    f'  border-radius: 7px;'
                    f'  font-size: 14pt;'
                    f'}}'
                    f'QPushButton:hover {{'
                    f'  background: {_rgba(self._accent, 0.18)};'
                    f'}}'
                )

    def keyPressEvent(self, event: QKeyEvent | None) -> None:
        """Handle HJKL, arrow, Enter, and Escape navigation."""
        if event is None:
            return
        key = event.key()
        count = len(self._buttons)
        if key in (Qt.Key.Key_L, Qt.Key.Key_Right):
            self._index = (self._index + 1) % count
            self._update_highlight()
            return
        if key in (Qt.Key.Key_H, Qt.Key.Key_Left):
            self._index = (self._index - 1) % count
            self._update_highlight()
            return
        if key in (Qt.Key.Key_J, Qt.Key.Key_Down):
            self._index = min(count - 1, self._index + _PICKER_COLS)
            self._update_highlight()
            return
        if key in (Qt.Key.Key_K, Qt.Key.Key_Up):
            self._index = max(0, self._index - _PICKER_COLS)
            self._update_highlight()
            return
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._choose(DEFAULT_WORKSPACE_ICONS[self._index])
            return
        if key in (Qt.Key.Key_Escape, Qt.Key.Key_Q):
            self.reject()
            return
        super().keyPressEvent(event)


class WorkspaceBar(QWidget):

    """Compact clickable icon pill switcher in the top-right corner of TabWidget."""

    workspace_clicked = pyqtSignal(str)
    new_workspace_requested = pyqtSignal(str, str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(4, 2, 6, 2)
        self._layout.setSpacing(3)
        self._workspaces: list[str] = []
        self._active: str = ''
        self._icons: dict[str, str] = {}
        config.instance.changed.connect(self._on_config_changed)

    def _on_config_changed(self, option: str) -> None:
        if option.startswith(('colors.tabs.', 'fonts.tabs.')):
            self.set_workspaces(self._workspaces, self._active, self._icons)

    def _clear_buttons(self) -> None:
        while self._layout.count():
            item: QLayoutItem | None = self._layout.takeAt(0)
            if item is None:
                continue
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _style_colors(self) -> tuple[str, str, str, str, str]:
        try:
            bar_bg = str(config.val.colors.tabs.bar.bg)
            sel_bg = str(config.val.colors.tabs.selected.odd.bg)
            sel_fg = str(config.val.colors.tabs.selected.odd.fg)
            idle_fg = str(config.val.colors.tabs.odd.fg)
            accent = str(config.val.colors.tabs.indicator.start)
            return bar_bg, sel_bg, sel_fg, idle_fg, accent
        except (AttributeError, KeyError):
            return '#11111b', '#313244', '#cdd6f4', '#a6adc8', '#cba6f7'

    def set_workspaces(self, workspaces: list[str], active: str,
                       icons: dict[str, str] | None = None) -> None:
        """Rebuild compact workspace icon buttons."""
        self._workspaces = list(workspaces)
        self._active = active
        if icons is not None:
            self._icons = dict(icons)
        self._clear_buttons()

        bar_bg, sel_bg, sel_fg, idle_fg, accent = self._style_colors()
        self.setStyleSheet(f'WorkspaceBar {{ background: {bar_bg}; }}')

        active_bg = _rgba(accent, 0.28)
        hover_bg = _rgba(accent, 0.14)

        for name in self._workspaces:
            glyph = default_icon_for(name, self._icons)
            btn = QPushButton(glyph, self)
            btn.setToolTip(f'{name}  (:workspace-icon to change)')
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            btn.setFlat(True)
            btn.setFixedSize(30, 24)
            if name == self._active:
                btn.setStyleSheet(
                    f'QPushButton {{'
                    f'  background: {active_bg};'
                    f'  color: #ffffff;'
                    f'  border: 1.5px solid {accent};'
                    f'  border-radius: 6px;'
                    f'  padding: 0px;'
                    f'  margin: 0px;'
                    f'  font-size: 11pt;'
                    f'}}'
                )
            else:
                btn.setStyleSheet(
                    f'QPushButton {{'
                    f'  background: transparent;'
                    f'  color: {idle_fg};'
                    f'  border: 1px solid transparent;'
                    f'  border-radius: 6px;'
                    f'  padding: 0px;'
                    f'  margin: 0px;'
                    f'  font-size: 11pt;'
                    f'}}'
                    f'QPushButton:hover {{'
                    f'  background: {hover_bg};'
                    f'  color: {sel_fg};'
                    f'}}'
                )
            btn.clicked.connect(lambda _c=False, ws=name: self.workspace_clicked.emit(ws))
            self._layout.addWidget(btn)

        add_btn = QPushButton('+', self)
        add_btn.setToolTip('New workspace (:workspace-new)')
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        add_btn.setFlat(True)
        add_btn.setFixedSize(24, 24)
        add_btn.setStyleSheet(
            f'QPushButton {{'
            f'  background: transparent;'
            f'  color: {idle_fg};'
            f'  border: 1px solid transparent;'
            f'  border-radius: 6px;'
            f'  padding: 0px;'
            f'  margin: 0px;'
            f'  font-size: 11pt;'
            f'  font-weight: bold;'
            f'}}'
            f'QPushButton:hover {{'
            f'  background: {sel_bg};'
            f'  color: {accent};'
            f'}}'
        )
        add_btn.clicked.connect(self._prompt_new_workspace)
        self._layout.addWidget(add_btn)

    def _prompt_new_workspace(self) -> None:
        name, ok = QInputDialog.getText(self, 'New workspace', 'Workspace name:')
        name = name.strip()
        if not ok or not name:
            return
        picker = WorkspaceIconPicker(f'Icon for "{name}"', self)
        icon = picker.selected_icon if picker.exec() == QDialog.DialogCode.Accepted else ''
        self.new_workspace_requested.emit(name, icon or '')
