# SPDX-License-Identifier: GPL-3.0-or-later

from types import SimpleNamespace

import pytest

from qutebrowser.qt.core import QCoreApplication, Qt
from qutebrowser.qt.gui import QInputMethodQueryEvent
from qutebrowser.qt.widgets import QLineEdit
from qutebrowser.browser.eventfilter import TabEventFilter
from qutebrowser.utils.usertypes import KeyMode


@pytest.mark.qt6_only
@pytest.mark.parametrize("mode", [mode for mode in KeyMode if mode != KeyMode.register])
def test_web_input_method_query(qtbot, mode):
    editor = QLineEdit("existing text")
    qtbot.add_widget(editor)
    tab = SimpleNamespace(private_api=SimpleNamespace(event_target=lambda: editor))
    manager = SimpleNamespace(mode=mode, manage_web_ime=True)
    event_filter = TabEventFilter(tab, manager, parent=editor)
    editor.installEventFilter(event_filter)

    query = Qt.InputMethodQuery
    event = QInputMethodQueryEvent(query.ImEnabled | query.ImSurroundingText)
    QCoreApplication.sendEvent(editor, event)

    assert event.value(query.ImEnabled) == (mode in (KeyMode.insert, KeyMode.passthrough))
    assert event.value(query.ImSurroundingText) == "existing text"
