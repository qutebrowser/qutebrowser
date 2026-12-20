# SPDX-FileCopyrightText: Freya Bruhin (The Compiler) <mail@qutebrowser.org>
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Top-right workspace pill bar for TabWidget."""

from __future__ import annotations

from qutebrowser.qt.core import Qt, pyqtSignal
from qutebrowser.qt.widgets import (
    QHBoxLayout,
    QInputDialog,
    QPushButton,
    QSizePolicy,
    QWidget,
)

from qutebrowser.config import config


class WorkspaceBar(QWidget):

    """Clickable pill switcher displayed in the top-right corner of TabWidget.

    Signals:
        workspace_clicked: Emitted with the workspace name when clicked.
        new_workspace_requested: Emitted with a new name from the '+' button.
    """

    workspace_clicked = pyqtSignal(str)
    new_workspace_requested = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Preferred)
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(6, 2, 6, 2)
        self._layout.setSpacing(4)
        self._workspaces: list[str] = []
        self._active: str = ''
        config.instance.changed.connect(self._on_config_changed)

    def _on_config_changed(self, option: str) -> None:
        if option.startswith(('colors.tabs.', 'fonts.tabs.')):
            self.set_workspaces(self._workspaces, self._active)

    def _clear_buttons(self) -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _style_colors(self) -> tuple[str, str, str, str, str]:
        bar_bg = str(config.val.colors.tabs.bar.bg)
        sel_bg = str(config.val.colors.tabs.selected.odd.bg)
        sel_fg = str(config.val.colors.tabs.selected.odd.fg)
        idle_fg = str(config.val.colors.tabs.odd.fg)
        accent = str(config.val.colors.tabs.indicator.start)
        return bar_bg, sel_bg, sel_fg, idle_fg, accent

    def set_workspaces(self, workspaces: list[str], active: str) -> None:
        """Rebuild workspace pill buttons to match the current state."""
        self._workspaces = list(workspaces)
        self._active = active
        self._clear_buttons()

        bar_bg, sel_bg, sel_fg, idle_fg, accent = self._style_colors()
        self.setStyleSheet(f'WorkspaceBar {{ background: {bar_bg}; }}')

        for name in self._workspaces:
            btn = QPushButton(name, self)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            btn.setFlat(True)
            if name == self._active:
                btn.setStyleSheet(
                    f'QPushButton {{'
                    f'  background: {sel_bg};'
                    f'  color: {sel_fg};'
                    f'  border: 1px solid {accent};'
                    f'  border-radius: 6px;'
                    f'  padding: 2px 9px;'
                    f'  font-weight: bold;'
                    f'}}'
                )
            else:
                btn.setStyleSheet(
                    f'QPushButton {{'
                    f'  background: transparent;'
                    f'  color: {idle_fg};'
                    f'  border: 1px solid transparent;'
                    f'  border-radius: 6px;'
                    f'  padding: 2px 9px;'
                    f'}}'
                    f'QPushButton:hover {{'
                    f'  background: {sel_bg};'
                    f'  color: {sel_fg};'
                    f'}}'
                )
            btn.clicked.connect(lambda _checked=False, ws=name: self.workspace_clicked.emit(ws))
            self._layout.addWidget(btn)

        add_btn = QPushButton('+', self)
        add_btn.setToolTip('New workspace (:workspace-new)')
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        add_btn.setFlat(True)
        add_btn.setStyleSheet(
            f'QPushButton {{'
            f'  background: transparent;'
            f'  color: {idle_fg};'
            f'  border: 1px solid transparent;'
            f'  border-radius: 6px;'
            f'  padding: 2px 7px;'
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
        if ok and name:
            self.new_workspace_requested.emit(name)
