"""Tests for ``cswap codex login``: a sign-in that never revokes the active login."""

from __future__ import annotations

import json
import os
import stat
import sys

import pytest

from claude_swap import cli, codex
from claude_swap.exceptions import ConfigError, SwitchError

from tests.test_codex import _auth, _write_live

_FAKE_CODEX = """#!{python}
import json, os, pathlib, sys
home = pathlib.Path(os.environ["CODEX_HOME"])
record = pathlib.Path(os.environ["FAKE_CODEX_RECORD"])
record.write_text(json.dumps({{
    "argv": sys.argv[1:],
    "home": str(home),
    "config": (home / "config.toml").read_text() if (home / "config.toml").exists() else None,
    "home_entries": sorted(p.name for p in home.iterdir()),
}}))
code = int(os.environ.get("FAKE_CODEX_EXIT", "0"))
if code == 0:
    (home / "auth.json").write_text(os.environ["FAKE_CODEX_AUTH"])
sys.exit(code)
"""


@pytest.fixture
def signin(tmp_path, monkeypatch):
    backup = tmp_path / "backup"
    home = tmp_path / "codex-home"
    home.mkdir()
    bindir = tmp_path / "bin"
    bindir.mkdir()
    fake = bindir / "codex"
    fake.write_text(_FAKE_CODEX.format(python=sys.executable), encoding="utf-8")
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    record = tmp_path / "record.json"
    monkeypatch.setenv("CODEX_HOME", str(home))
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv("FAKE_CODEX_RECORD", str(record))
    monkeypatch.setattr(codex, "get_backup_root", lambda: backup)
    instance = codex.CodexAccountSwitcher()

    def sign_in_as(auth: dict, *, exit_code: int = 0, **kwargs) -> dict:
        monkeypatch.setenv("FAKE_CODEX_AUTH", json.dumps(auth))
        monkeypatch.setenv("FAKE_CODEX_EXIT", str(exit_code))
        instance.login_account(**kwargs)
        return json.loads(record.read_text())

    return instance, home, sign_in_as, record


def _renewed(email: str, account_id: str) -> dict:
    auth = _auth(email, account_id)
    auth["tokens"]["access_token"] = f"new-access-{account_id}"
    auth["tokens"]["refresh_token"] = f"new-refresh-{account_id}"
    return auth


def _saved(instance, number: str) -> dict:
    return json.loads((instance.credentials_dir / f"account-{number}.json").read_text())


def _sequence(instance) -> dict:
    return json.loads(instance.sequence_file.read_text())


def test_login_adds_a_new_account_and_leaves_the_live_login_alone(signin):
    instance, home, sign_in_as, _ = signin
    one = _auth("one@example.com", "account-one")
    _write_live(home, one)
    instance.add_account(assume_yes=True)
    live_before = (home / "auth.json").read_bytes()

    seen = sign_in_as(_auth("two@example.com", "account-two"))

    assert (home / "auth.json").read_bytes() == live_before
    assert _saved(instance, "2") == _auth("two@example.com", "account-two")
    assert instance.current_account_number() == "1"
    assert _sequence(instance)["activeAccountNumber"] == 1
    # Codex signed in inside a private home of its own, told to use the file store.
    assert seen["argv"] == ["login"]
    assert seen["home"] != str(home)
    assert seen["home_entries"] == ["config.toml"]
    assert seen["config"] == 'cli_auth_credentials_store = "file"\n'
    private = instance.provider_dir / "logins"
    assert os.path.dirname(seen["home"]) == str(private)
    if sys.platform != "win32":
        assert stat.S_IMODE(os.stat(seen["home"]).st_mode) == 0o700
        assert stat.S_IMODE(private.stat().st_mode) == 0o700


def test_login_renews_an_inactive_account_in_place(signin):
    instance, home, sign_in_as, _ = signin
    _write_live(home, _auth("two@example.com", "account-two"))
    instance.add_account(assume_yes=True)
    _write_live(home, _auth("one@example.com", "account-one"))
    instance.add_account(assume_yes=True)
    live_before = (home / "auth.json").read_bytes()

    sign_in_as(_renewed("two@example.com", "account-two"))

    assert [a["number"] for a in instance.list_accounts()["accounts"]] == [1, 2]
    assert _saved(instance, "1") == _renewed("two@example.com", "account-two")
    assert (home / "auth.json").read_bytes() == live_before
    assert instance.current_account_number() == "2"


def test_renewing_the_active_account_survives_switching_away_and_back(signin, capsys):
    instance, home, sign_in_as, _ = signin
    _write_live(home, _auth("two@example.com", "account-two"))
    instance.add_account(assume_yes=True)
    _write_live(home, _auth("one@example.com", "account-one"))
    instance.add_account(assume_yes=True)
    new = _renewed("one@example.com", "account-one")

    sign_in_as(new)

    assert json.loads((home / "auth.json").read_text()) == new
    assert _saved(instance, "2") == new
    assert "its live login was renewed too" in capsys.readouterr().out
    # Switching away saves the live login into its slot: the new one, not the old.
    instance.switch_to("1", json_output=True)
    assert _saved(instance, "2") == new
    instance.switch_to("2", json_output=True)
    assert json.loads((home / "auth.json").read_text()) == new


def test_another_account_put_into_the_live_slot_leaves_the_live_login(signin, monkeypatch):
    instance, home, sign_in_as, _ = signin
    monkeypatch.setattr("builtins.input", lambda prompt: "y")
    _write_live(home, _auth("one@example.com", "account-one"))
    instance.add_account(assume_yes=True)
    live_before = (home / "auth.json").read_bytes()

    sign_in_as(_auth("two@example.com", "account-two"), slot=1)

    assert (home / "auth.json").read_bytes() == live_before
    assert _saved(instance, "1") == _auth("two@example.com", "account-two")


def test_a_failed_sign_in_saves_nothing(signin):
    instance, home, sign_in_as, _ = signin
    _write_live(home, _auth("one@example.com", "account-one"))
    instance.add_account(assume_yes=True)
    live_before = (home / "auth.json").read_bytes()
    sequence_before = instance.sequence_file.read_bytes()

    with pytest.raises(SwitchError, match="did not finish"):
        sign_in_as(_auth("two@example.com", "account-two"), exit_code=1)

    assert (home / "auth.json").read_bytes() == live_before
    assert instance.sequence_file.read_bytes() == sequence_before
    assert sorted(p.name for p in instance.credentials_dir.iterdir()) == ["account-1.json"]


def test_a_sign_in_that_leaves_no_login_names_its_home(signin):
    instance, home, sign_in_as, _ = signin
    _write_live(home, _auth("one@example.com", "account-one"))
    instance.add_account(assume_yes=True)

    with pytest.raises(SwitchError, match="codex add") as raised:
        sign_in_as({"auth_mode": "chatgpt", "tokens": {}})

    assert str(instance.provider_dir / "logins") in str(raised.value)
    assert sorted(p.name for p in instance.credentials_dir.iterdir()) == ["account-1.json"]


def test_device_auth_is_passed_to_codex(signin):
    instance, home, sign_in_as, _ = signin

    seen = sign_in_as(_auth("one@example.com", "account-one"), device_auth=True)

    assert seen["argv"] == ["login", "--device-auth"]
    assert not (home / "auth.json").exists()
    assert _saved(instance, "1") == _auth("one@example.com", "account-one")


def test_login_without_codex_on_path_is_refused(signin, monkeypatch, tmp_path):
    instance, home, _, record = signin
    empty = tmp_path / "empty"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))

    with pytest.raises(ConfigError, match="not found"):
        instance.login_account()

    assert not record.exists()


def test_cli_dispatches_codex_login(monkeypatch):
    calls = []

    def login_account(self, slot=None, device_auth=False):
        calls.append((slot, device_auth))

    monkeypatch.setattr(codex.CodexAccountSwitcher, "__init__", lambda self, debug=False: None)
    monkeypatch.setattr(codex.CodexAccountSwitcher, "login_account", login_account)

    cli._codex_command(["login", "--slot", "3", "--device-auth"])

    assert calls == [(3, True)]
