# SPDX-FileCopyrightText: Ryan Roden-Corrent (rcorre) <ryan@rcorre.net>
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Tests for bookmarks/quickmarks."""

import unittest.mock

import pytest
from qutebrowser.qt.core import QUrl

from qutebrowser.browser import urlmarks


@pytest.fixture
def bm_file(config_tmpdir):
    bm_dir = config_tmpdir / 'bookmarks'
    bm_dir.mkdir()
    bm_file = bm_dir / 'urls'
    return bm_file


def test_init(bm_file, fake_save_manager):
    bm_file.write('\n'.join([
        'http://example.com Example Site',
        'http://example.com/foo Foo',
        'http://example.com/bar Bar',
        'http://example.com/notitle',
    ]))

    bm = urlmarks.BookmarkManager()
    fake_save_manager.add_saveable.assert_called_once_with(
        'bookmark-manager',
        unittest.mock.ANY,
        unittest.mock.ANY,
        filename=str(bm_file),
    )

    assert list(bm.marks.items()) == [
        ('http://example.com', 'Example Site'),
        ('http://example.com/foo', 'Foo'),
        ('http://example.com/bar', 'Bar'),
        ('http://example.com/notitle', ''),
    ]


def test_add(bm_file, fake_save_manager, qtbot):
    bm = urlmarks.BookmarkManager()

    with qtbot.wait_signal(bm.changed):
        bm.add(QUrl('http://example.com'), 'Example Site')
    assert list(bm.marks.items()) == [
        ('http://example.com', 'Example Site'),
    ]

    with qtbot.wait_signal(bm.changed):
        bm.add(QUrl('http://example.com/notitle'), '')
    assert list(bm.marks.items()) == [
        ('http://example.com', 'Example Site'),
        ('http://example.com/notitle', ''),
    ]


def test_add_toggle(bm_file, fake_save_manager, qtbot):
    bm = urlmarks.BookmarkManager()

    with qtbot.wait_signal(bm.changed):
        bm.add(QUrl('http://example.com'), '', toggle=True)
    assert 'http://example.com' in bm.marks

    with qtbot.wait_signal(bm.changed):
        bm.add(QUrl('http://example.com'), '', toggle=True)
    assert 'http://example.com' not in bm.marks

    with qtbot.wait_signal(bm.changed):
        bm.add(QUrl('http://example.com'), '', toggle=True)
    assert 'http://example.com' in bm.marks


def test_add_dupe(bm_file, fake_save_manager, qtbot):
    bm = urlmarks.BookmarkManager()

    bm.add(QUrl('http://example.com'), '')
    with pytest.raises(urlmarks.AlreadyExistsError):
        bm.add(QUrl('http://example.com'), '')


def test_delete(bm_file, fake_save_manager, qtbot):
    bm = urlmarks.BookmarkManager()

    bm.add(QUrl('http://example.com/foo'), 'Foo')
    bm.add(QUrl('http://example.com/bar'), 'Bar')
    bm.add(QUrl('http://example.com/baz'), 'Baz')
    bm.save()

    with qtbot.wait_signal(bm.changed):
        bm.delete('http://example.com/bar')
    assert list(bm.marks.items()) == [
        ('http://example.com/foo', 'Foo'),
        ('http://example.com/baz', 'Baz'),
    ]


def test_save(bm_file, fake_save_manager, qtbot):
    bm = urlmarks.BookmarkManager()

    bm.add(QUrl('http://example.com'), 'Example Site')
    bm.add(QUrl('http://example.com/notitle'), '')
    bm.save()
    assert bm_file.read().splitlines() == [
        'http://example.com Example Site',
        'http://example.com/notitle ',
    ]


def test_reload(bm_file, fake_save_manager, qtbot):
    bm_file.write('\n'.join([
        'http://example.com Example Site',
    ]))

    bm = urlmarks.BookmarkManager()

    bm_file.write('\n'.join([
        'http://example.org Example Site',
    ]))

    with qtbot.wait_signal(bm.changed):
        bm.reload()

    assert list(bm.marks.items()) == [
        ('http://example.org', 'Example Site'),
    ]


@pytest.fixture
def qm_file(config_tmpdir):
    qm_file = config_tmpdir / 'quickmarks'
    qm_file.write('nine http://example.com/old?a=1&b=2\n')
    return qm_file


def test_quickmark_add_override_shows_existing_url(qm_file, fake_save_manager,
                                                  monkeypatch):
    """The override prompt should show the URL currently saved (#7622)."""
    qm = urlmarks.QuickmarkManager()
    confirm = unittest.mock.Mock()
    monkeypatch.setattr(urlmarks.message, 'confirm_async', confirm)

    qm.quickmark_add('http://example.com/new', 'nine')

    # The mark must not be replaced before the user confirms.
    assert qm.marks['nine'] == 'http://example.com/old?a=1&b=2'
    confirm.assert_called_once()
    kwargs = confirm.call_args.kwargs
    assert kwargs['title'] == 'Override existing quickmark?'
    # The current URL is shown, escaped for the prompt's rich text.
    assert 'http://example.com/old?a=1&amp;b=2' in kwargs['text']
    assert '&b=2' not in kwargs['text']

    kwargs['yes_action']()
    assert qm.marks['nine'] == 'http://example.com/new'


def test_quickmark_add_new_name_skips_prompt(qm_file, fake_save_manager,
                                             monkeypatch):
    qm = urlmarks.QuickmarkManager()
    confirm = unittest.mock.Mock()
    monkeypatch.setattr(urlmarks.message, 'confirm_async', confirm)

    qm.quickmark_add('http://example.com/new', 'ten')

    confirm.assert_not_called()
    assert qm.marks['ten'] == 'http://example.com/new'
