import contextlib
from unittest.mock import Mock

import pytest
from textual.widgets import DataTable

from textual.app import SuspendNotSupported

from claude_swap.tui.modals import ConfirmModal, OutputModal

from claude_swap.models import AccountSnapshot, AccountsSnapshot
from claude_swap.tui.codex_watch import CodexWatchApp
from claude_swap.usage_store import UsageEntry


@pytest.mark.asyncio
async def test_watch_displays_and_switches_selected_codex_account(tmp_path):
    switcher = Mock(backup_dir=tmp_path)
    switcher.accounts_snapshot.return_value = AccountsSnapshot("1", tuple(
        AccountSnapshot(str(slot), f"user{slot}@example.test", "Plus", "",
                        slot == 1, "oauth", True, UsageEntry(last_good={"weekly": {"pct": 41}}))
        for slot in (1, 2)
    ), 1.0)
    app = CodexWatchApp(switcher)
    async with app.run_test() as pilot:
        await app.workers.wait_for_complete()
        table = app.screen.query_one(DataTable)
        assert table.row_count == 2
        assert "Weekly 41%" in str(table.get_cell("2", "quota"))
        table.move_cursor(row=1)
        await pilot.press("s")
        await app.workers.wait_for_complete()
        switcher.switch_to.assert_called_once_with("2", json_output=True)
        await pilot.press("d")
        await app.workers.wait_for_complete()
        switcher.set_account_disabled.assert_called_once_with("2", True)


@pytest.mark.asyncio
async def test_watch_adds_current_login_and_removes_selected_account(tmp_path):
    switcher = Mock(backup_dir=tmp_path)
    switcher.accounts_snapshot.return_value = AccountsSnapshot("1", (
        AccountSnapshot("1", "user1@example.test", "Plus", "", True, "oauth", True, UsageEntry()),
    ), 1.0)
    switcher.add_account.side_effect = lambda: print("Added Codex Account 1 (user1@example.test)")
    app = CodexWatchApp(switcher)
    async with app.run_test() as pilot:
        await app.workers.wait_for_complete()
        await pilot.press("a")
        assert isinstance(app.screen, ConfirmModal)
        app.screen.dismiss(True)
        await pilot.pause()
        await app.workers.wait_for_complete()
        switcher.add_account.assert_called_once_with()
        await pilot.press("x")
        assert isinstance(app.screen, ConfirmModal)
        app.screen.dismiss(False)
        await pilot.pause()
        await app.workers.wait_for_complete()
        switcher.remove_account.assert_not_called()
        await pilot.press("x")
        app.screen.dismiss(True)
        await pilot.pause()
        await app.workers.wait_for_complete()
        switcher.remove_account.assert_called_once_with("1", assume_yes=True)


def _one_account_switcher(tmp_path):
    switcher = Mock(backup_dir=tmp_path)
    switcher.accounts_snapshot.return_value = AccountsSnapshot("1", (
        AccountSnapshot("1", "user1@example.test", "Plus", "", True, "oauth", True, UsageEntry()),
    ), 1.0)
    return switcher


def _suspend_recorder(app, switcher):
    """Replace app.suspend; record whether login_account ran inside it."""
    seen = []

    @contextlib.contextmanager
    def suspend():
        seen.append(("enter", switcher.login_account.call_count))
        yield
        seen.append(("exit", switcher.login_account.call_count))

    app.suspend = suspend
    return seen


@pytest.mark.asyncio
async def test_signin_runs_codex_login_with_the_terminal_handed_over(tmp_path):
    switcher = _one_account_switcher(tmp_path)
    switcher.login_account.side_effect = lambda: print(
        "Saved Codex Account 2 (user2@example.test)\nThe sign-in's private Codex home is kept at /x")
    app = CodexWatchApp(switcher)
    seen = _suspend_recorder(app, switcher)
    async with app.run_test() as pilot:
        await app.workers.wait_for_complete()
        await pilot.press("l")
        assert isinstance(app.screen, ConfirmModal)
        switcher.login_account.assert_not_called()
        app.screen.dismiss(True)
        await pilot.pause()
        await app.workers.wait_for_complete()
        switcher.login_account.assert_called_once_with()
        assert seen == [("enter", 0), ("exit", 1)]
        assert isinstance(app.screen, OutputModal)
        assert "private Codex home" in app.screen._output


@pytest.mark.asyncio
async def test_signin_cancelled_runs_nothing(tmp_path):
    switcher = _one_account_switcher(tmp_path)
    app = CodexWatchApp(switcher)
    seen = _suspend_recorder(app, switcher)
    async with app.run_test() as pilot:
        await app.workers.wait_for_complete()
        await pilot.press("l")
        app.screen.dismiss(False)
        await pilot.pause()
        switcher.login_account.assert_not_called()
        assert seen == []
        assert not isinstance(app.screen, OutputModal)


@pytest.mark.asyncio
async def test_signin_failure_shows_the_whole_output(tmp_path):
    from claude_swap.exceptions import SwitchError

    switcher = _one_account_switcher(tmp_path)

    def fail():
        raise SwitchError("Could not save. The new sign-in is kept in /x; "
                          "once the cause is fixed, save it with: CODEX_HOME=/x cswap codex add")

    switcher.login_account.side_effect = fail
    app = CodexWatchApp(switcher)
    _suspend_recorder(app, switcher)
    async with app.run_test() as pilot:
        await app.workers.wait_for_complete()
        await pilot.press("l")
        app.screen.dismiss(True)
        await pilot.pause()
        assert isinstance(app.screen, OutputModal)
        assert app.screen._title.endswith("failed")
        assert "CODEX_HOME=/x cswap codex add" in app.screen._output


@pytest.mark.asyncio
async def test_signin_where_the_terminal_cannot_be_handed_over(tmp_path):
    switcher = _one_account_switcher(tmp_path)
    app = CodexWatchApp(switcher)

    def suspend():
        raise SuspendNotSupported("no")

    app.suspend = suspend
    async with app.run_test() as pilot:
        await app.workers.wait_for_complete()
        app.screen._on_signin_confirm(True)
        await pilot.pause()
        switcher.login_account.assert_not_called()
        assert not isinstance(app.screen, OutputModal)
