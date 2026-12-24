# Decisions

The person's decisions about this fork, one entry each, never edited: a later call that changes one names it as
amended. Earlier decisions live in `SECURITY_AUDIT.md` and `docs/seats/DOWNSTREAM.md`.

## D1 — cswap gets its own Codex sign-in command, `cswap codex login` (2026-12-19)

**Decided:** build `cswap codex login`. It signs in to a Codex account, new or renewed, in a private Codex home of
its own, then saves it as `cswap codex add` would, without touching the active login. The person, in the
claude-swap/downstream session, 2026-12-19, answering desk #859: "build it".

**Why:** plain `codex login` logs out the login in `CODEX_HOME` and has OpenAI revoke it. On 2026-12-15 that is
most likely how account 2 (Business) lost its login, when account 3 was signed in while account 2 was active. The
safe way without the command is four typed commands, and one slip back to plain `codex login` breaks a paid
account silently.

**Rejected:** no command, only the written steps in `docs/codex.md` (kept there as the fallback). Its cost was the
typing and the silent breakage on a slip; the cost taken instead is more login-handling code in the fork's own copy,
read again at each upstream adoption.

## D2 — the dashboard gets a Codex sign-in menu item (2026-12-24)

**Decided:** the TUI's **Add account…** menu gets **Sign in to another Codex account…**, and the Codex accounts
screen the key `l`, both running D1's `cswap codex login` sign-in with the terminal handed over. The person, in the
claude-swap/downstream session, 2026-12-24: "plus add Add codex account menu item".

**Why:** the dashboard could only save the Codex login already live ("From current Codex login"), which sends the
person to plain `codex login` first, the step D1 exists to avoid.

**Rejected:** a top-level menu entry of its own. It would duplicate the Add account submenu, where the Claude
sign-in and the existing Codex entry already sit; the cost taken is one level of menu to reach it.
