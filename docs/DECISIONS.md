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

## D3 — the auto-switch view gets a "Consider Fable" key (2026-12-24)

**Decided:** `f` in the TUI's auto-switch view adds Fable to `autoswitch.model`, or takes it out, so the switcher
never lands on an account whose Fable weekly limit is spent. The person, in the claude-swap/downstream session,
2026-12-24, relaying Anton's complaint that the auto-switcher ignores Fable: "it needs switching option that
considers fable quota and doesn't switch into 100% exhausted fable quota. So like a toggle for 'consider fable'".

**Why:** the engine already folds `autoswitch.model` into every account's binding window (upstream's per-model
switching), but the TUI offered no way to set it; it had to be `cswap config set autoswitch.model Fable`.

**Rejected:** a session-only toggle, as the view's threshold adjustment is. It would be lost on leaving the view,
and `cswap auto` or the menu bar would still ignore Fable; the cost taken is that the key writes the settings file
every other auto-switcher reads.

## D4 — Codex auto-switching runs in the TUI's auto-switch view, beside Claude's (2026-12-25)

**Decided:** where Codex accounts are saved, the auto-switch view (`g`) runs the Codex engine beside the Claude one,
in the same dry-run or live mode; `l` moves both, `c` leaves Codex out for the session. The person, in the
claude-swap/downstream session, 2026-12-25, answering desk #1004 (whether to build a Codex auto-switch view):
"Build codex autoswitch combined with claude, otherwise they're exclusive".

**Why:** each engine runs only while its view is on screen, so a Codex view of its own would stop Claude's
switching the moment it opened, and the reverse.

**Rejected:** a separate Codex auto-switch view (exclusive with Claude's, as above), and leaving Codex on the
command line only (`cswap codex auto`), the desk question's default. The cost taken: more code only this fork
carries across each upstream merge, and `l` now switches Codex too for anyone with Codex accounts saved, which its
confirmation says.

## D5 — `best` ranks its landing by weekly quota left per hour to the reset (2026-12-25)

**Decided:** among the accounts `best` may land on, it takes the one with the most weekly quota left per hour until
its weekly window resets, not the one with the most quota left; Codex's `best` and the TUI's Next best list follow
it. The person, in the claude-swap/downstream session, 2026-12-25: "Currently it takes into account raw numbers, ie
22% used is better than 77. In practice, the 77 one weekly resets in 3h, meaning 23% quota will be lost and 22% acc
with 6 days until reset will be used instead. Count weekly quota in the equation as ratio or remaining
quota/remaining time."

**Why:** weekly quota left at a reset is lost; quota with days to run can wait. At the edges, on the person's
word the same day ("1% with 30 seconds left til reset does not beat everything ... Not to mention divby0
protections"): the quota counted is the room under the account's own weekly line, an account with less room than
the hysteresis margin gets no pace, and the hours are floored at one five-hour window.

**Rejected:** a new opt-in strategy beside `best` (`weekly-first` already ranks by the soonest reset alone, which
ignores how much is left), since the person asked for the ranking itself to change; and changing when `best`
switches (it still leaves only at the active account's lines, unlike `consume-first`). The cost taken: two upstream
tests that pinned the old order now expect the new one, and the engine's ranking differs from upstream's at each
merge.

