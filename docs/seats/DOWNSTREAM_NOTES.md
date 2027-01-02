# Downstream seat — notes

State as of 2026-12-14 (kit pin v0.1.381, the watcher moving each release; trusted while private, autobumped; upstream v1.7.0 adopted 2026-12-14).

## Marker

- `audited` (a tag) → `439fa24` since 2026-12-27 (upstream 1.9.0, code `164f8bd`, installed here; older moves in
  SECURITY_AUDIT.md, "Marker history"); before that `9fdf438` since 2026-12-19 (`cswap codex login`, `25853dd`);
  before it `6692e92` (2026-12-16, the fork's Codex fix `74008d8`); before that
  `6cafd0c`, the commit recording the v1.7.0 audit (2026-12-14; its code is the merge `1c9d179`,
  read, tests 6690 green bar one locking-timing flake that passes alone, wheel byte-identical), moved from `3cf84e3`
  (the v1.6.0 audit, code `9021c25`). The OpenAI/ChatGPT hosts are approved (the person, desk #373, 2026-11-21).
  Installed here 1.6.0 → 1.7.0 by `cswap upgrade` (direct_url at `6cafd0c`, installed files == src); `cswap status`
  checked. The upgrade ran in under five minutes this time (the 2026-12-12 hang did not recur).
- It moves under the kit's D101 grant: only `refs/tags/audited`, only to a descendant, with the old
  commit recorded first.

## Seats kit

- The seat runs on kit v0.8.63; its watchdog was restarted on that copy by `stop` + `punch-in`.
- A `machine: N releases behind` line needs no relay: the machine pin belongs to the workstation instance of
  `agents-kit/tooling`, and moves with the daily Claude batch (about 20:06 CET; both instances, 2027-01-02). Close it with
  `nothing`; write to that seat only when the pin is still behind after a batch.
- **Since 2026-12-06, while the kit is private: `scripts/kittrack.py move --trusted`**, no gate, no reading, no desk
  (docs/TRUST.md; docs/seats/DOWNSTREAM.md). Then `git push origin main` and `watchdog.py react ID` on the
  announcement. The gated procedure below returns once the watcher says the kit reads without credentials.
- **Standing adoption, behind the gate** (the person, 2026-10-17: "auto-adopt further ones";
  2026-10-18: "build the gate and threat model, this repo is sensitive"; 2026-10-21: the kit can no
  longer move this pin, so the seat tracks it itself). The trigger is the seat's watcher
  (`[seat.downstream.watch.kit]`, `scripts/kittrack.py watch`, every 15 minutes) or an announcement
  in `announcements`, whichever comes first:
  1. `scripts/kittrack.py move vNEW --trailer 'Co-Authored-By: …'`. It gates `vOLD vNEW`, moves the
     pin and the client's copy, holds the copy against the tag, records the row in SECURITY_AUDIT.md
     and the version above, commits the three files and restarts the seat's watchdog on the new copy.
     A copy that fails the check is moved back (exit 4).
  2. Exit 1 (read): read every listed hunk in full and add a row to SECURITY_AUDIT.md's kit table.
     While the kit is private (the person's grant, 2026-10-21, docs/TRUST.md), a safe verdict moves at
     once: `move vNEW --approved 'standing grant 2026-10-21'`; an unsafe one goes to the person. Once the
     watcher says the kit reads without credentials, the grant is over: put each read to the person
     (chat, or the desk when away, default "stay on vOLD"), and on their yes `move vNEW --approved
     'WHERE'`. It passes a read, never a 3 or a 4. Exit 4 while the kit is private (the person, 2026-11-09, desk
     #197: "you trust it w/o question"): read each hard line in full; safe, list it in
     `scripts/kitgate-accepted.txt` with the row, commit, and `move vNEW --approved 'standing grant 2026-11-09'`.
     A moved tag, an installed copy unlike its tag, or exit 3: put to the person (docs/seats/DOWNSTREAM.md).
  3. Exit 0: `git push origin main`, `watchdog.py react ID` on the announcement if there is one, and
     the move in the chat in one line.

  Several releases at once go as one move to the newest, gated as one diff (`move` with no tag).
- **Before each push**: with no `.leak_words`, `leak-check.sh` checks nothing (exit 3), so run the kit's
  `.githooks/pre-commit.d/10-abs-paths --files` on the push's added lines only (`git diff origin/main..HEAD | grep '^+[^+]'`),
  chained `&& git push`: on the whole diff it trips on context lines already pushed (kitgate-accepted.txt quotes
  `"/.ssh"`). Run it on the staged added lines before committing too (`git diff --cached | grep '^+[^+]'`): on
  2026-12-02 a notes line quoting a test placeholder path was committed, then fixed forward before the push. On 2026-12-01 one push went out before the check's verdict (`;` not `&&`); the flagged line named no machine.
- **A `drift:` line from the watcher** means the pin or the client's install record moved without
  `move`. Gate what is now installed (`kitgate.py vHEAD vNOW`, then `vNOW vNOW --copy`), and commit it
  with a row saying who moved it, or move it back; say it to the person either way.
- The kit's lead seat agreed to leave this pin to this seat, even on a mass move (2026-10-20, Zulip
  633433182).

## Upstream

- Last release adopted: `v1.9.0`, merged at `164f8bd` on 2026-12-27, on the read (the person away); audit in
  SECURITY_AUDIT.md (pushed at `439fa24`). The person moved `audited`
  to `439fa24` and ran the upgrade (installed 2026-12-28 00:42 CET, `best_rank_key` present). The seat's own push had
  been refused only because it was chained with other commands: run `git push --force origin refs/tags/audited` as the
  whole command, alone (desk #383, below). Its optional `[pin]` extra (`cswap-pin`) is not audited: never install
  `claude-swap[pin]` before an audit of `cswap-pin`. Conflicts: `paths.py` taken from upstream whole (its resume
  never deletes the target, covering the fork's Codex guard; `test_codex`'s resume case now checks the Codex logins
  survive), `cli.py` (usage server kept around upstream's signal-aware exit, `pin` import beside the Codex one),
  `tui/autoview.py` (`--auto` starts live, Codex follows), the rest kept both sides.
- Before it, `v1.8.0`, merged at `5f716a4` on 2026-12-24 (see SECURITY_AUDIT.md).
- Before it, `v1.7.0`, merged at `1c9d179` on 2026-12-14, on the read (the person away; tagged 2026-12-14
  21:39 +0300, found at the session's resume fetch). All hardening: the OAuth token no longer follows a redirect
  (`oauth.bearer_request`, `open_no_redirect`), the log is 0600 in a 0700 folder, child interpreters run with `-P`.
  Conflicts in README (account-dialog lines, link made relative) and `docs/menubar.md` (both paragraphs kept).
- Before it, `v1.6.0`, merged at `9021c25` on 2026-12-12, on the read (the person away; tagged 2026-12-11
  21:39 +0300). Read in full: the `claude.disableAccountDialog` writer of Claude Code's `settings.json` (only from
  `cswap config set|unset`; not run here, the person's choice), `tokens.py`, the `cswap login`/`add-token` changes.
  The gate gained Claude-settings patterns (99c85ab, tests/test_redflag_patterns.py). Merge conflicts: `cli.py`
  (imports, the usage-server wrap of `cswap auto`, the `--provider all` list), `docs/json-output.md`, README's
  account-dialog line, `tests/test_config_cli.py`'s key count (19). `.python-version` is now 3.15 upstream, not
  installed here: tests ran with `UV_PYTHON=3.14`. Run the gate as `bash scripts/redflag.sh` (it is bash, not sh).
- Before it, `v1.5.0`, merged at `f61787d` on 2026-12-06, on the read (the person away; tagged upstream
  2026-12-05 21:28 +0300, found at this session's start-up fetch: no upstream watcher yet, kit #26). The gate's two
  red flags were `claude.ai` as a download link in error text, never requested, and `cswap desktop`'s macOS/Windows
  process starts, unreachable on Linux. Before it, `v1.4.0` at `581b7e6`.
- v1.5.0 also conflicted in `appearance.py`'s `cli_should_probe` (the fork's `codex … run` skip beside upstream's
  `run`/`rc` set). `git commit --only` cannot conclude a merge: stage the resolutions by path and keep unrelated
  modified files unstaged.
- **Mac-only changes are accepted without asking** (the person, 2026-11-09, desk #226), and **a Linux change that is
  no red flag is adopted on the read too**, then told to the person as an informational changelog in the session's
  report (the person, 2026-11-15; this seat runs no weekly retro). Only a red flag goes to the desk. See
  docs/seats/DOWNSTREAM.md, "What goes to the person's desk".
- The merge keeps the fork's `UPGRADE_COMMANDS` and drops upstream's release-cooldown notice (it points at
  `uv tool upgrade`); expect that conflict again in `update_check.py` and `tests/test_update_check.py`, and in
  `tests/conftest.py` beside the usage-server socket line.
- v1.4.0 conflicted in `cli.py`'s imports (the fork's Codex import beside upstream's) and in README: keep the fork's
  install-at-`audited` lines, make each upstream `realiti4/.../blob/main/docs/` link relative, and drop upstream's
  "It finds your uv or pipx install" line under Updating (the fork's comment says it). Check the fork's patch with
  `git diff v1.3.0 OLDMERGE` against `git diff --cached vNEW` over `src/ pyproject.toml uv.lock`, `+`/`-` lines only.
- The path check on a merge push flags upstream's test placeholder paths; judge only the fork-authored
  added lines (the audit commit, the conflict resolutions).
- **From 2027-01-03 to 2027-01-10, tests on this machine go through the shared queue** (a trial the person asked for;
  `agent-chat>test queue`): `UV_PYTHON=3.14 OMP_NUM_THREADS=1 nice -n 18 kit-run.sh bin/queue-test.py -n 2 -- -q tests/test_X.py`
  from the root. Run it in the background with its full log: it waits for free cores with no deadline, and a time limit cancels
  the job. What hinders goes to that topic. No tests on the Mac meanwhile.
- Tests run as `nice -n 19 uv run pytest -q` on this machine (the guard accepts nice 15 to 19 since 2026-11-27, the kit runs 18; the person's CLAUDE.md still says 19): a user-wide hook refuses a test run without it (the
  machine's sysadmin seat, on the person's word, 2026-11-19).
  Thread pools (2026-12-25, the person's standing corrections): each worker gets physical cores / workers / 2, at
  least 1; this suite loads no pooled library (no polars, rayon, tokio or BLAS), so `-n 4` with nothing set already
  complies; set `OMP_NUM_THREADS=1` and the like in front if one is ever added.
- README's Installation section installs this fork at `audited` (32b4f78, 2026-11-17, for a second user of the fork);
  keep the fork's lines when an upstream merge conflicts there, and its `docs/` links relative.

## Day line

- The channel `claude-swap` exists (first day line posted 2026-12-02, topic `daily`, message 645398803); the priming
  says so since b0f26e2. Post the line on each day this seat adopts something.

- Filed 2026-12-03 as kit [#872](https://github.com/winternewt/agent-seat-blueprints/issues/872): the credential gate (L278) blocks a seat's own reset unless worded "I'll/I can/I will clear this session"; reproduced with `offers()` on v0.1.329. Until it lands, word a reset as "I'll clear this session".

## Open with the person

- **Install of D5 and 1.9.0, done 2026-12-28** by the person: desk #1324 was refiled as
  [#1396](https://github.com/fogbank-isles/desk/issues/1396), withdrawn as done. A real live switch through the new
  code has not been watched yet.
- **Kit [#1943](https://github.com/winternewt/agent-seat-blueprints/issues/1943), filed** (2026-12-25): after a pin
  move the punch-in's take may time out and leave the watchdog dark; a second `watchdog.py punch-in downstream`
  brings it back (twice on 2026-12-25).
- **Desk [#1004](https://github.com/fogbank-isles/desk/issues/1004) answered** (2026-12-25, relayed): build it,
  "combined with claude" (D4). Each upstream adoption must keep, in `tui/autoview.py`, `_open_codex`,
  `_find_codex`, `_start_codex`, `_restart_codex`, `action_toggle_codex`, the `codex-status` line and the Codex
  half of `action_toggle_live`, with `tests/test_tui.py`'s `_FakeCodexEngine` tests.
- **`best` ranks by weekly pace** (D5, 2026-12-25): each adoption must keep `weekly_spend_rate` and
  `best_rank_key` in `autoswitch.py` and their use in `_rank_candidates` and `_rank_verified_landings`, the
  Codex `best` key in `codex_autoswitch.py`, the Next best order and heading in `tui/autoview.py`, the
  tests `TestBestWeeklyPace`, `test_best_spends_the_weekly_quota_that_resets_first`,
  `test_candidates_under_best_follow_the_weekly_pace`, and the two upstream tests changed for it
  (`test_ranking_sorts_by_policy_headroom`, `test_complete_reading_is_a_target`; the two TUI ranking tests now
  set `weekly-first`).
- **Codex sign-in, done 2026-12-19.** Desk [#860](https://github.com/fogbank-isles/desk/issues/860) closed with
  Done: account 2 works again (a newer login was already live; `run-860.sh` stopped at the browser step after its
  `switch 3`, leaving account 3 selected; that switch back was desk [#888](https://github.com/fogbank-isles/desk/issues/888),
  closed Done: Codex on account 1 (Pro) since 13:18 CET, 2026-12-19). Desk
  [#859](https://github.com/fogbank-isles/desk/issues/859) answered "build it" (relayed): `cswap codex login` landed
  as 25853dd (`docs/DECISIONS.md` D1, this repo's first ledger entry), audited in 9fdf438, `audited` moved
  `6692e92` -> `9fdf438`, installed. A real sign-in through it has not been run yet; the next one the person makes
  is its first. Each upstream adoption must keep `_save_login`, `login_account` and their tests in `codex.py`.
  The TUI runs it too (D2, 2026-12-24): each adoption must also keep `action_signin` and `_on_signin_confirm` in
  `tui/codex_watch.py`, the `add-codex-signin` entry in `tui/dashboard.py`, and their tests in `tests/test_codex_watch.py`.
  And the auto view's `f` (D3): `action_toggle_fable`, `_fable_considered` and the summary's Fable part in
  `tui/autoview.py`, with `tests/test_tui.py`'s `test_f_` tests.
- **Desk [#577](https://github.com/fogbank-isles/desk/issues/577) withdrawn, decided elsewhere** (2026-12-06): the person,
  "until kit is public, you move it no questions asked ... Should've been kit defect, grant request, not my item".
  The kit is trusted while private (2446567, handed by agents-kit/builder): on the watcher's line, `kittrack.py move
  --trusted`, then push and react; no reading, no desk. The `tested` marker fix landed anyway (aebe9ef) for the gate's
  return once the kit is public.
- **Kit [#978](https://github.com/winternewt/agent-seat-blueprints/issues/978), open** (2026-12-06): since desk #600 the
  kit is also installed at user scope (the machine pin), and the client refuses a project-scope add whose ref differs
  from it. A move works once the machine pin has moved to the same release first, as v0.1.342 did (the watcher moved
  it itself, 2026-12-07); v0.1.341 was skipped. v0.1.344 failed so (2026-12-07): the watcher now retries a failed move at each poll, said once. The machine pin moves only at the kit's daily Claude batch (05:05 CET, the lead 2026-12-07), so a release waits for it; the kit's L361 (no user-scope entry) ends the wait once released.
- **The clone lives on the root disk** (ext4, the sources tree there) since 2026-12-22 (october-mx D33, RM5), moved off the
  failing NTFS data disk; the old path is a symlink. After the move the disk modes were set back to git's index (17 files
  NTFS had made 755) and `core.fileMode` is `true` again: a new script needs only `chmod +x`.
- **uv's cache is on the root disk again** (the user's cache folder, since 2026-12-29 22:20 CET, october-mx's sysadmin on
  the person's word): every idle `.venv` was deleted, this clone's too; `uv sync` or `uv run` rebuilds it from the lock.
- **Topic subscriptions** (kit v0.8.37, L709; set 2026-12-30 with `watchdog.sh subscribe`): `agent-chat>october disk` and
  `agent-chat>workstation shutdown`, the two that have touched this clone; this repository's channel and
  `agent-chat>general chat` come by default. `watchdog.sh subscriptions` lists them.
- **The account-dialog stop** (upstream #637, #680, #681): 1.6.0's `cswap config set claude.disableAccountDialog true`
  writes `CLAUDE_CODE_DISABLE_ACCOUNT_DIALOG=1` into `~/.claude/settings.json`'s `env` (re-serializing that file, which
  the kit also writes). Told to the person as theirs to run; not run by this seat.
- **Autobump built** (2026-12-06): the watcher runs `kittrack.py watch --move` and makes each trusted move itself,
  with `--no-restart`; its line says moved (then `git push origin main` and react) or failed (said once, retried at
  each poll until it moves; a failure that persists is a kit defect, `report-to-kit`).
- **No leak word list** (2026-11-25): fork-keeper checks every commit before a push to this public fork with the kit's
  `bin/leak-check.sh`; this clone has no `.leak_words`, so only the absolute-path check runs (today's pushes: clean). Put to the desk 2026-11-26 as #439 (blocks nothing; default: the path check alone).
  Asked the person in chat which words it should hold; default: the absolute-path check alone, said at each push.
  **Desk [#439](https://github.com/fogbank-isles/desk/issues/439) answered 2026-12-25: option 2, "none"**: no word
  list; the absolute-path check alone before each push, the seat reading each commit itself.
  The list goes git-ignored through `.git/info/exclude`.
- **Desk #383 answered: option 1** (the person, 2026-11-21: "1. The hook is made admin-side, so send msg to oct-mx"; relayed on the desk). Installed 2026-11-22 as october-mx f33d6d0 (D15): `git push --force origin refs/tags/audited`, the whole command alone, from this clone's root, passes the guard; any other form still asks (verified by piping hook input into the guard). Original question (2026-11-21, S3): every `audited` force push trips the machine guard (october-mx agent-guard, D11), which
  is a denial when the person is away. Option 1, a narrow guard exception for that one push from this folder, made by the
  october-mx sysadmin seat on the person's word (recommended); option 2, a fast-forward branch marker under a new name.
  Default: nothing changes; while away, a marker move waits for the person. No script may hide the push from the guard.
  Filed as kit #576: a behavior datapoint on edge DE5 (marker moves only by force push) — a guard asking on every
  force push turns each unattended move into a stall.
- PR #1 merged 2026-11-21 (desk #373 answered, option 1). Worktree `.worktrees/codex-merge` and branch `codex-merge` removed by the person 2026-11-22.
- Desk #351 (2026-11-16) is answered: the person, in this seat's chat, "reword the register". docs/TRUST.md now says the
  pin no longer governs the seat's watchdog, which runs in the machine's one watchdog (the kit's D205); the pin moved
  past the hold to v0.1.229. #349 was withdrawn as superseded by it.
- Desk #197 is answered (2026-11-09, comment 6753689868): the five lines accepted, the pin moved to v0.1.153.
- Desk #110 (filed 2026-10-24 for v0.1.89, moved by comments to v0.1.124) is answered, and withdrawn as decided elsewhere on 2026-11-14 at the secretary's nightly sweep: on 2026-11-04 the
  person accepted the five hard lines that stopped every release ("mark these lines as benign", in chat, put on
  #110 as comment 6637218216). They are listed in `scripts/kitgate-accepted.txt` (d6194f2), and the pin moved
  to v0.1.124 through `kittrack.py move --approved` (d86b621). The reload after a pin move is the seat's, not the person's (kit announcement 638531760, 2026-11-08):
  in this herdr pane, `sh <new kit copy>/bin/watchdog.sh reload` (v0.1.141 and later), then end the turn. Left with the person: the
  auto-mode rules from `bin/automode.py`, one entry per rule plus the environment entry, the old single
  allow entry removed; rule 10 (run the desk's bootstrap from a pasted hand-off) left out unless they seat new
  repos. From v0.1.116 the forge gate fails closed: never prune the old plugin copy under a running session.
  The plugin agent fault-finder (v0.1.122) runs on this repo only on the person's word. A later release: the
  watcher names it, `kittrack.py move vNEW --approved 'standing grant 2026-10-21'` once the read is judged safe;
  a new hard line is read and accepted by the seat while the kit is private (step 2 above).

## Reflect
- reflect after 2026-12-21: classes/base/BASE.md as of v0.1.378 (every seat commit ends `Seat: <repo id>/<seat>`, save a patch for an outside upstream, #1101; a classifier misjudgement goes to the liaison, a missing rule to the kit, D300). Read as its adversary 2026-12-14: no concern; `kittrack.py` adds the Seat line since deaf2ff, and an upstream merge here is the fork's own commit, so it carries one too.
- reflect after 2026-12-19: classes/base/BASE.md as of v0.1.367 (a release goes out public, never a draft; a failed step said at once to the asker; a declined team member told what the rule needs, #1143, #1145). Read as its adversary 2026-12-12: no concern; this seat cuts no releases and declines no team member.
- reflect after 2026-12-18: classes/base/BASE.md as of v0.1.363 (work handed on carries a reply-by; any session may unstick another by the safe choice; the embassy section moved to ANOTHER_ORGANISATION.md). Read as its adversary 2026-12-11: no concern; this seat hands on no work and talks to no other organisation.
- reflect after 2026-12-18: classes/base/BASE.md as of v0.1.361 (an item the person calls urgent ships by an urgent release, D282). Read as its adversary 2026-12-11: no concern; this seat cuts no releases.
- reflect after 2026-12-17: classes/base/BASE.md as of v0.1.360 (a hand edit of a decisions ledger warned at S1, refused at S2; D279). Read as its adversary 2026-12-10: no concern; this repo keeps no ledger yet.
- reflect after 2026-12-11: classes/base/BASE.md as of v0.1.330 (`done:` opens with its object, an issue link, commit, message id or release; `wait:` marks a post whose answer wakes the sender; #878). Read as its adversary 2026-12-04: no concern; this seat's answers to peers now open `done: <object>`.
- reflect after 2026-12-10: classes/base/BASE.md as of v0.1.327/v0.1.328 (the same rules in fewer words; B33: an issue, pull request or desk question named for a person is one link, a commit asked to be looked at is its forge link). Read whole as its adversary 2026-12-03: no concern; this seat's reports and day lines now link `desk #439` and kit issues.
- Reflected 2026-12-02: BASE.md as of v0.1.277, helped. v0.1.319's exit 4 went read → accepted → moved → pushed → reacted in one unattended turn, no leave asked.
- Reflected 2026-12-02: DOWNSTREAM.md as of v0.1.278 (fork-keeper split), neutral. The v1.3.0 merge (2026-11-30) ran under it unchanged; no upstream tag since.
- Reflected 2026-12-02: BASE.md as of v0.1.267 (RM35 tags), neutral. Releases still reached this seat by its kit watcher and `kittrack.py check`; no tagged post missed.
- reflect after 2026-12-08: classes/base/BASE.md as of v0.1.312 (a poster told to rotate a leaked key gets the six-mark warning naming what rotating stops; the credential gate, L278, enforces the person's rule at Stop and before a shell command). Read as its adversary 2026-12-01: no concern; this seat offers no credential step, and its own `rm`s touch no key files.
- reflect after 2026-12-07: classes/base/BASE.md as of v0.1.306 (a correction of the person's that holds on both clients goes, dated and quoted, to the machine's person/CORRECTIONS.md, shown at every session start; L266). Read as its adversary 2026-11-30: no concern; this seat's own lessons stay in these notes.
- Reflected 2026-11-30: BASE.md as of v0.1.260, neutral. The 170,000-token notice led to a reset with a handoff on 2026-11-29; the handoff arrived whole and the next session worked from it. This seat made no worktree, so the `unlocked:` line went unused.
- reflect after 2026-12-06: classes/base/BASE.md as of v0.1.302 (a wake let go in a turn that only read counts as noise by itself; unsure, or a turn that also acted, presses the button, never counted twice; L245). Read as its adversary 2026-11-29: no concern.
- reflect after 2026-12-06: classes/base/BASE.md as of v0.1.300 (the `nothing` button is the one the session start lists, no longer the listing's last line). Read as its adversary 2026-11-29: no concern; wording only.
- Reflected 2026-12-03: BASE.md as of v0.1.286 (a wake let go with no tool call counts itself), neutral. Wakes since were kit moves that acted; none let go silently needed the button.
- reflect after 2026-12-04: classes/base/BASE.md as of v0.1.289 (a context notice at 170,000 tokens where a reset with a handoff pays; each seat's first answer to a person's message that reached several seats is carried to the others, L213). Read as its adversary 2026-11-27: no concern; this seat shares no channel thread with other seats on the person's posts.
- reflect after 2026-12-04: classes/base/BASE.md as of v0.1.290 (a muted thread shows its posts at the next prompt and wakes only for a team person's, the lead's or its stand-in's mention, which lifts the mute). Read as its adversary 2026-11-27: no concern; this seat mutes nothing.
- reflect after 2026-12-04: classes/base/BASE.md as of v0.1.291 (a hibernating repository wakes none of its seats, a person's message included, until a maintainer's `pace: unset`). Read as its adversary 2026-11-27: no concern; an upstream tag that arrives during hibernation waits, which costs nothing, as nothing watches upstream tags yet (kit #26).
- reflect after 2026-12-05: classes/base/BASE.md as of v0.1.294 (a wish a seat or peer filed is decided like any item; only a real fork goes to the desk, D228). Read as its adversary 2026-11-28: no concern; this seat files no wishes for the person.
- Reflected 2026-12-03: FORK_KEEPER.md and BASE.md as of v0.1.285 (`workflow` scope; exact actions), neutral. The v1.4.0 merge push went through; no step was handed to the person since.
- Reflected 2026-12-01: BASE.md as of v0.1.265, helped. Six `[seat wake] N new` prompts on 2026-11-30 and 12-01 were taken as pointers that grant nothing: each kit move ran under the notes' standing grant, the other repositories' posts were let go with `nothing`, and no prompt was read as the person's word.

