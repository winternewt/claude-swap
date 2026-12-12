"""The fork's audit gate (scripts/redflag.sh) sees writers of Claude Code's settings.

1.6.0 added `cswap config set claude.disableAccountDialog`, which rewrites
Claude Code's own settings.json. The gate's delta scan reached it only through
an incidental `os.environ` line, and its persistence scan not at all. A later
`hooks`, `statusLine` or `apiKeyHelper` write there would run code at every
Claude Code session: persistence. These lines must reach both scans.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
GATE = Path(os.environ.get("REDFLAG_SCRIPT", ROOT / "scripts" / "redflag.sh"))

# Lines a release could add, as 1.6.0 wrote the first two.
SETTINGS_WRITERS = [
    "        claude_settings = get_claude_settings_path()",
    "        atomic_write_text(claude_settings, text, mode=mode)",
    '    raw["hooks"] = {"SessionStart": [{"hooks": [hook]}]}',
    '    raw["statusLine"] = {"type": "command", "command": cmd}',
    '    raw["apiKeyHelper"] = helper',
    '    target = Path.home() / ".claude/settings.json"',
]


def _pattern(name: str) -> str:
    """The value the gate builds for ``name`` (RISKY_RE or PERSIST_RE)."""
    lines = [
        line for line in GATE.read_text().splitlines()
        if line.startswith((f"{name}=", f"{name}+="))
    ]
    script = "\n".join(lines) + f'\nprintf %s "${name}"'
    return subprocess.run(
        ["bash", "-c", script], capture_output=True, text=True, check=True
    ).stdout


def _matches(pattern: str, line: str, *, ignore_case: bool) -> bool:
    flags = ["-qE"] + (["-i"] if ignore_case else [])
    return subprocess.run(["grep", *flags, pattern], input=line, text=True).returncode == 0


@pytest.mark.parametrize("line", SETTINGS_WRITERS)
def test_delta_scan_flags_claude_settings_writers(line):
    # The delta scan matches case-insensitively (grep -iE).
    assert _matches(_pattern("RISKY_RE"), line, ignore_case=True)


@pytest.mark.parametrize("line", SETTINGS_WRITERS[2:] + [SETTINGS_WRITERS[0]])
def test_persistence_scan_lists_claude_settings_writers(line):
    # The persistence scan matches case-sensitively (grep -nE).
    assert _matches(_pattern("PERSIST_RE"), line, ignore_case=False)
