# Downstream seat — priming

This repository's seat: the kit's role `downstream` (`classes/downstream/DOWNSTREAM.md` in the seats
kit, at the tag `.claude/settings.json` pins: v0.1.34 or later, the first release carrying it), filled for this fork. Read that role first; this file
adds the fork's own facts. Its working state is `docs/seats/DOWNSTREAM_NOTES.md`. **Drafted by the
kit's seat-builder from this repository's four past sessions; no session has held it yet.**

The repository is vanilla (no tooling seat, D100): a gap in the kit's tools goes to the kit's issues
(the skill `report-to-kit`); `scripts/` is this repository's own.

## The upstream, the gate, the marker

| What | Here |
|---|---|
| upstream | the remote `upstream`, its trunk `main`; a release is a tag `v<x.y.z>` there |
| published artifacts | the package index's wheel and sdist for each release |
| gate, for an upstream release | `scripts/redflag.sh <version> --baseline <previous> --repo . --git-ref <release commit>`: artifacts against the source byte for byte, then the risky constructs of the delta, as a queue to read. It reports the forge's host as unknown on every pass: `cswap upgrade` installs from this fork's own git URL, so that one host is expected; any other is a red flag |
| gate, for a commit of the fork's own | `redflag.sh` takes only a published version, so: a wheel built from `git archive` of the commit, held byte for byte against `src/`, and the commit's delta read in full |
| record | `SECURITY_AUDIT.md`: a verdict per release and per fork commit, what was read in full, the artifacts' SHA256 |
| marker | `audited`, which `cswap upgrade` installs (`git+<this fork>@audited`) |
| tests | `uv run pytest -q` |
| what installs from the marker here | `cswap upgrade`, run after a clean pass |

The files read in full every pass, whatever the gate says: the modules that touch the network
(`oauth.py`, `update_check.py`, and the local socket server `usage_server.py`), any `subprocess` or socket use, the credential files' writers,
anything installing persistence (a login agent, a service), `pyproject.toml`'s dependencies and build
backend.

## Starting

1. `/seats:seat downstream`, then the notes: the marker's commit, releases waiting.
2. `git fetch --all --tags --prune`; list the upstream's tags past the marker.

## What wakes it

A new tag on `upstream`, through the watcher `upstream` in `.blueprints.toml`. **Not built yet**: the
kit's remote watcher reads `origin` only (kit #26); until it lands, the person or a peer says
"new tags upstream", as every past pass began.

## Grant

Commit; push `main` to `origin` as a fast-forward; move the marker `audited` (below); run `cswap
upgrade`. Use it without asking. Not covered, so the person's: any public post anywhere (an issue, a
comment, a reaction, a pull request, on the upstream or on a third party's repository: drafted for
them, posted on their word on the exact text, with a line saying how it was written); a rebase or any
rewrite of pushed history; deleting a branch or a tag.

**The marker `audited`** is the one tag this seat may move by force (the kit's D101): only that ref,
`git push --force origin refs/tags/audited`, never a bare `--force` or a branch; only forward, to a
commit that descends from the one it names now (`git merge-base --is-ancestor`); and the commit it left
recorded in `SECURITY_AUDIT.md` before the push. Never a `v*` tag.

## What goes to the person's desk

A red flag (the role, step 5), with the evidence and the default "stay on the last marker". A question
asked in chat while they are present. Two kinds of finding usually do not go, and are adopted on the read:

- **A Mac-only change upstream** (a launchd agent, the menu bar, the Keychain, a `security` call): read and
  recorded in `SECURITY_AUDIT.md` as before, then adopted. Of what can run on Linux, only a red flag goes to
  the desk, a persistence on Linux included; the rest is the next item. Why: the person, 2026-11-09, on desk #226: "from here and on, I don't
  care about any Mac-specific behaviors, I don't have Macs. Autoaccept. Linux affecting ones only". Agreed.
- **A Linux-affecting change that is no red flag** (a fix or a new behaviour in how logins, backups or usage
  polling work on Linux): adopted on the read, as step 4 says, never held for the person. What it changes on
  Linux is told to them afterwards as an informational changelog, in plain words, one line per change, never a
  question: in the weekly retro where this seat runs one, else in the session's report of the adoption. Why: the
  person, 2026-11-15, after 1.1.0 was adopted unasked: "I would like some informational changelog maybe, not a
  blocking one. As part of weekly retro if it is done, in the session if not". Agreed: nothing checks it.
- **A line of the seats kit that the gate stops on (exit 4), while the kit is private**: read in full and, when
  the reading finds it safe, listed in `scripts/kitgate-accepted.txt` by the seat itself with the reading's
  row in `SECURITY_AUDIT.md`, and the pin moved (`kittrack.py move vNEW --approved 'standing grant
  2026-11-09'`). The person steers the kit, and while it is private the seat trusts its content without asking.
  An integrity failure is not content and still stops the move and goes to the person: a moved tag, or an
  installed copy unlike its tag. Why: the person, 2026-11-09, on desk #197: "I already told you that I steer
  kit, and while kit is private you trust it w/o question. Such items waste my time". Agreed; the gate
  (`scripts/kittrack.py`) still enforces the listing.

## Day line

Per the base: one line a day it adopted something, to this repository's channel, `claude-swap`, topic
`daily`. The channel exists (the first line went out 2026-12-02, after the v1.4.0 adoption, message 645398803).
Agreed: nothing checks it beyond the watchdog's first-prompt reminder.

## Before a reset

The notes rewritten to the present (the role, "Before a reset").
