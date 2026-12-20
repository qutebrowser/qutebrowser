# SPDX-FileCopyrightText: Freya Bruhin (The Compiler) <mail@qutebrowser.org>
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Unit tests for native per-window workspaces."""

from unittest.mock import Mock

import pytest

from qutebrowser.mainwindow import tabwidget, workspaces
from qutebrowser.utils import usertypes


class TestWorkspaces:

    """Tests for TabWidget workspace management and WorkspaceBar helpers."""

    @pytest.fixture
    def widget(self, qtbot, monkeypatch, config_stub):
        w = tabwidget.TabWidget(0)
        qtbot.add_widget(w)
        monkeypatch.setattr(tabwidget.objects, 'backend',
                            usertypes.Backend.QtWebKit)
        w.show()
        return w

    def _add_tab(self, widget, fake_web_tab, title='tab', workspace='Main'):
        tab = fake_web_tab()
        tab.data.workspace = workspace
        widget.addTab(tab, title)
        return tab

    def test_single_workspace_default_behavior(self, widget, fake_web_tab):
        """With one workspace, all tabs stay visible and cycling is a no-op."""
        self._add_tab(widget, fake_web_tab, 'one')
        self._add_tab(widget, fake_web_tab, 'two')

        assert widget.workspaces == ['Main']
        assert widget.active_workspace == 'Main'
        assert widget.visible_tab_indices() == [0, 1]
        assert widget.cycle_workspace(1) == 'Main'
        assert widget.cycle_workspace(-1) == 'Main'

    def test_narrow_single_workspace_hides_bar(self, widget, fake_web_tab):
        """Corner bar stays hidden on narrow single-workspace windows."""
        widget.resize(200, 40)
        self._add_tab(widget, fake_web_tab, 'one')
        widget.update_workspace_visibility()
        assert not widget.workspace_bar().isVisible()

    def test_switch_empty_and_populated_workspaces(self, widget, fake_web_tab):
        """Switching to an empty workspace requests a new tab; populated focuses it."""
        self._add_tab(widget, fake_web_tab, 'main-1', workspace='Main')
        self._add_tab(widget, fake_web_tab, 'main-2', workspace='Main')

        requested = []
        widget.new_tab_requested.connect(
            lambda url, bg, rel: requested.append((url, bg, rel)))

        # Create empty workspace & switch -> emits new_tab_requested
        assert widget.add_workspace('Work', switch=True)
        assert widget.active_workspace == 'Work'
        assert len(requested) == 1
        assert widget.visible_tab_indices() == []

        # Populate Work and verify visibility filtering when switching back/forth
        self._add_tab(widget, fake_web_tab, 'work-1', workspace='Work')
        widget.update_workspace_visibility()
        assert widget.visible_tab_indices() == [2]
        assert not widget.tab_bar().isTabVisible(0)
        assert not widget.tab_bar().isTabVisible(1)
        assert widget.tab_bar().isTabVisible(2)

        assert widget.set_active_workspace('Main')
        assert widget.currentIndex() == 0
        assert widget.visible_tab_indices() == [0, 1]
        assert widget.tab_bar().isTabVisible(0)
        assert not widget.tab_bar().isTabVisible(2)
        assert len(requested) == 1

    def test_move_active_tab_to_workspace(self, widget, fake_web_tab):
        """Moving the active tab creates destination if missing and updates focus."""
        t0 = self._add_tab(widget, fake_web_tab, 'one', workspace='Main')
        t1 = self._add_tab(widget, fake_web_tab, 'two', workspace='Main')
        widget.setCurrentIndex(0)

        # Move without following: focus moves to remaining visible tab in Main
        assert widget.move_tab_to_workspace(0, 'Docs', follow=False)
        assert t0.data.workspace == 'Docs'
        assert t1.data.workspace == 'Main'
        assert 'Docs' in widget.workspaces
        assert widget.active_workspace == 'Main'
        assert widget.currentIndex() == 1
        assert widget.visible_tab_indices() == [1]

        # Move with following: switches active workspace to destination
        assert widget.move_tab_to_workspace(1, 'Media', follow=True)
        assert widget.active_workspace == 'Media'
        assert widget.currentIndex() == 1
        assert widget.visible_tab_indices() == [1]

    def test_rename_and_delete_workspace(self, widget, fake_web_tab):
        """Renaming preserves tabs and icons; deleting migrates tabs to fallback."""
        t0 = self._add_tab(widget, fake_web_tab, 'main-1', workspace='Main')
        widget.add_workspace('Dev', switch=True, icon='💻')
        t1 = self._add_tab(widget, fake_web_tab, 'dev-1', workspace='Dev')

        # Reject invalid/duplicate renames
        assert not widget.rename_workspace('')
        assert not widget.rename_workspace('Main')

        # Rename preserves tabs and icon mapping
        assert widget.rename_workspace('Code')
        assert widget.active_workspace == 'Code'
        assert 'Code' in widget.workspaces
        assert 'Dev' not in widget.workspaces
        assert widget.workspace_icons.get('Code') == '💻'
        assert t1.data.workspace == 'Code'

        # Deleting migrates tabs to fallback workspace and drops icon
        assert widget.delete_workspace('Code')
        assert widget.workspaces == ['Main']
        assert widget.active_workspace == 'Main'
        assert 'Code' not in widget.workspace_icons
        assert t0.data.workspace == 'Main'
        assert t1.data.workspace == 'Main'

        # Cannot delete the last remaining workspace
        assert not widget.delete_workspace('Main')

    def test_default_icons(self):
        """Verify icon helper prefers custom icon, then smart defaults."""
        assert workspaces.default_icon_for('Main', {'Main': '🔥'}) == '🔥'
        assert workspaces.default_icon_for('Main', {}) == '🏠'
        assert workspaces.default_icon_for('Work', {}) == '💼'
        assert workspaces.default_icon_for('Music', {}) == '🎵'
        assert workspaces.default_icon_for('Gaming', {}) == '🎮'
        assert workspaces.default_icon_for('Notes', {}) == 'N'

    def test_session_roundtrip_and_legacy_default(self):
        """Session save/restore preserves workspace metadata and defaults old tabs."""
        from qutebrowser.misc import sessions

        mgr = sessions.SessionManager()
        fake_tab = Mock()
        fake_tab.data.pinned = False
        fake_tab.data.workspace = 'Work'
        fake_item = Mock()
        fake_item.url.return_value.isValid.return_value = True
        fake_item.url.return_value.scheme.return_value = 'https'
        fake_item.url.return_value.host.return_value = 'example.com'
        fake_item.url.return_value.toEncoded.return_value = b'https://example.com/'
        fake_item.originalUrl.return_value = fake_item.url.return_value
        fake_item.title.return_value = 'Example'
        fake_tab.history = Mock()
        fake_tab.history.current_idx.return_value = 0
        fake_item.userData.return_value = None
        fake_item.lastVisited.return_value.toString.return_value = '2026-01-01T00:00:00'
        fake_tab.scroller.pos_px.return_value.x.return_value = 0
        fake_tab.scroller.pos_px.return_value.y.return_value = 0
        fake_tab.zoom.factor.return_value = 1.0

        item_data = mgr._save_tab_item(fake_tab, 0, fake_item)
        assert item_data['workspace'] == 'Work'

        # Legacy tab item without 'workspace' keeps default 'Main'
        assert hasattr(tabwidget.browsertab.TabData(), 'workspace')
        assert tabwidget.browsertab.TabData().workspace == 'Main'
