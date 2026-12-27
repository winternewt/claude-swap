"""Live auto-switch screen: the real engine, visualized.

Runs :class:`AutoSwitchEngine` in a thread worker and renders its typed
events. Opens in **dry-run**, since opening a view must never start switching
accounts on its own: going live is an explicit, confirmed action, or the
``cswap tui --auto`` flag. The engine's own state file semantics (shared
cooldown, quarantine list, state lock) make it safe to run alongside an
external ``cswap auto``.

The active account's full card sits on top (same widget as the dashboard's
panel, with the threshold tick); this screen adds the engine badge, the
ranked switch candidates, and the decision log. While it is up, the app's
snapshot poller runs store-only: the engine is the only fetcher.

Where Codex accounts are saved, :class:`CodexAutoSwitchEngine` runs beside
it in the same view and the same mode, so Claude and Codex switch together
rather than one view at a time; ``c`` leaves Codex out for the session.
"""

from __future__ import annotations

import time
from dataclasses import replace
from typing import TYPE_CHECKING

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual import work
from textual.screen import Screen
from textual.widgets import Footer, RichLog, Static

from claude_swap import oauth
from claude_swap.autoswitch import (
    AutoSwitchEngine,
    AutoSwitchEvent,
    best_rank_key,
    pct_label,
)
from claude_swap.codex_autoswitch import CodexAutoSwitchEngine
from claude_swap.lines import binding_window, window_line
from claude_swap.models import AccountSnapshot, AccountsSnapshot
from claude_swap.settings import (
    SETTING_SPECS,
    load_settings,
    parse_model_names,
    set_setting,
    unset_setting,
)
from claude_swap.tui import data
from claude_swap.tui.modals import ConfirmModal
from claude_swap.tui.theme import Palette
from claude_swap.tui.widgets import AccountsPanel, fit_login, login_segment

if TYPE_CHECKING:
    from claude_swap.tui.app import CswapApp

_EVENT_ROLES = {
    "switch": "accent",
    "error": "sev_warn",
    "account-quarantined": "sev_warn",
    "all-exhausted": "sev_crit",
}
_QUIET_KINDS = {"poll", "no-switch", "sleep", "account-unquarantined"}


def _open_codex():
    """The Codex account store, opened read-only: watching makes no directory."""
    from claude_swap.codex import CodexAccountSwitcher

    return CodexAccountSwitcher(initialize_storage=False)


def event_text(
    event: AutoSwitchEvent, *, palette: Palette = Palette.DARK, source: str = ""
) -> Text:
    """Log line for one engine event, styled like the CLI's human renderer;
    ``source`` names the engine (``codex``) where two share the log."""
    role = _EVENT_ROLES.get(event.kind)
    if role is not None:
        style = getattr(palette, role)
    else:
        style = palette.muted if event.kind in _QUIET_KINDS else palette.foreground
    text = Text()
    text.append(f"{data.clock_stamp()}  ", style=palette.muted)
    if source:
        text.append(f"{source} · ", style=palette.muted)
    text.append(event.human(), style=style)
    return text


class AutoScreen(Screen):
    BINDINGS = [
        Binding("l", "toggle_live", "Go live / dry-run"),
        Binding("t", "adjust_threshold", "Threshold"),
        Binding("f", "toggle_fable", "Consider Fable"),
        Binding("c", "toggle_codex", "Codex on/off"),
        Binding("left", "threshold_step(-1)", "-1%"),
        Binding("right", "threshold_step(1)", "+1%"),
        Binding("enter", "adjust_done", "Done"),
        Binding("escape,q", "back", "Back"),
    ]

    app: "CswapApp"

    def __init__(self, codex_switcher=None, *, start_live: bool = False) -> None:
        super().__init__()
        self._engine: AutoSwitchEngine | None = None
        # Codex runs beside Claude once saved Codex accounts are found
        # (``_codex_emails`` set); ``c`` leaves it out for this session only.
        self._codex = codex_switcher
        self._codex_engine: CodexAutoSwitchEngine | None = None
        self._codex_emails: dict[str, str] | None = None
        self._codex_wanted = True
        self._settings = None
        self._start_live = start_live
        # Session-only threshold adjustment (t, then arrows). Never written
        # to settings.json — same memory-only precedent as the dry-run
        # toggle. ``_configured_threshold`` is the mount-time file value the
        # screen reverts to on exit; ``_entry_threshold`` is the value when
        # adjust mode was entered (wake/log only on a net change).
        self._adjusting = False
        self._configured_threshold: float | None = None
        self._entry_threshold: float | None = None

    def compose(self) -> ComposeResult:
        yield AccountsPanel(show_minis=False, id="auto-active-panel")
        with Vertical(id="auto-top"):
            with Horizontal(id="auto-title-row"):
                yield Static(" DRY-RUN ", id="mode-badge", classes="dry")
                yield Static("", id="auto-summary")
            yield Static("", id="candidates")
            yield Static("", id="codex-status")
        yield RichLog(id="event-log", highlight=False, markup=False, wrap=True)
        yield Footer()

    # -- lifecycle ----------------------------------------------------------

    def on_mount(self) -> None:
        self.app.set_store_only(True)
        self._settings = load_settings(self.app.switcher.backup_dir)
        # The bar tick reads app.threshold_pct unless the account has its own.
        # It is loaded once at app startup: sync it so bars and engine agree,
        # and remember that value: unmount restores it (only the session
        # adjustment reverts, not this correction).
        self._configured_threshold = self._settings.threshold
        self.app.threshold_pct = self._settings.threshold
        # The weekly line is not session-adjustable, so this is only the same
        # sync-to-the-file correction; nothing to restore on unmount.
        self.app.weekly_threshold_pct = self._settings.weekly_threshold
        self._update_summary()
        self.watch(self.app, "snapshot", self._on_snapshot)
        self.watch(self.app, "refresh_status", self._on_refresh_status)
        self.watch(self.app, "theme", self._on_theme_change)
        self.query_one("#codex-status", Static).display = False
        # LIVE only for `cswap tui --auto`: the flag is the consent, for that
        # launch alone. No saved setting does this, since one confirmed "Go
        # live" would then make every later menu visit switch accounts unasked.
        # Codex, once found, follows this engine's mode.
        self._start_engine(dry_run=not self._start_live)
        self._find_codex()

    def on_unmount(self) -> None:
        if self._engine is not None:
            self._engine.stop()
        if self._codex_engine is not None:
            self._codex_engine.stop()
        # A session threshold must not outlive the engine it steered: unpin
        # the poll planner and put the bar tick back on the file value.
        self.app.switcher.clear_poll_policy_inputs()
        if self._configured_threshold is not None:
            self.app.threshold_pct = self._configured_threshold
        self.app.set_store_only(False)

    def _on_theme_change(self, _theme: str) -> None:
        self._update_summary()
        self._update_badge()
        snap = self.app.snapshot
        if snap is not None:
            self._on_snapshot(snap)

    def _on_refresh_status(self, _status: str) -> None:
        self._update_summary()

    def action_back(self) -> None:
        if self._adjusting:
            self._end_adjust()
            return
        self.app.pop_screen()

    # -- threshold adjust mode ------------------------------------------------

    def check_action(self, action: str, parameters: tuple) -> bool | None:
        if action in ("threshold_step", "adjust_done") and not self._adjusting:
            return False  # hidden and inert until adjust mode is armed
        if action == "toggle_codex" and self._codex_emails is None:
            return False  # no Codex account saved: nothing to turn on
        return True

    def action_adjust_threshold(self) -> None:
        if self._adjusting:
            self._end_adjust()
            return
        self._adjusting = True
        self._entry_threshold = self._settings.threshold
        self._update_summary()
        self.refresh_bindings()

    def action_adjust_done(self) -> None:
        if self._adjusting:
            self._end_adjust()

    def action_threshold_step(self, delta: float) -> None:
        if not self._adjusting:
            return
        spec = SETTING_SPECS["autoswitch.threshold"]
        value = min(spec.hi, max(spec.lo, self._settings.threshold + delta))
        self._set_threshold(value)

    def _end_adjust(self) -> None:
        self._adjusting = False
        self._update_summary()
        self.refresh_bindings()
        if self._settings.threshold == self._entry_threshold:
            return  # no net change: nothing to announce, no tick to force
        if self._engine is not None:
            self._engine.wake()  # show a decision at the new value now
        self.query_one("#event-log", RichLog).write(
            Text(
                f"— threshold set to {pct_label(self._settings.threshold)}% "
                "for this session —",
                style=Palette.from_theme(self.app.current_theme).muted,
            )
        )

    # -- per-model (Fable) switching -------------------------------------------

    def _fable_considered(self) -> bool:
        """Whether ``autoswitch.model`` folds Fable's weekly limit into the
        binding window: named, or covered by ``all``."""
        names = {n.lower() for n in parse_model_names(self._settings.model)}
        return "fable" in names or "all" in names

    def action_toggle_fable(self) -> None:
        """Consider Fable's weekly limit, or stop considering it.

        Written to ``autoswitch.model``, unlike the session threshold: it is
        the same switch ``cswap config set autoswitch.model Fable`` sets, so
        ``cswap auto`` and the menu bar follow it from their next start. Other
        models named there are kept. With Fable considered, the engine leaves
        an account whose Fable limit is spent and never switches to one: an
        account whose Fable headroom is unknown is no target either.
        """
        names = list(parse_model_names(self._settings.model))
        if self._fable_considered():
            names = [n for n in names if n.lower() not in ("fable", "all")]
        else:
            names.append("Fable")
        value = ",".join(names) or None
        backup_dir = self.app.switcher.backup_dir
        try:
            if value is None:
                unset_setting(backup_dir, "autoswitch.model")
            else:
                set_setting(backup_dir, "autoswitch.model", value)
        except Exception as exc:
            self.notify(f"Could not save autoswitch.model: {exc}", severity="error")
            return
        self._settings = replace(self._settings, model=value)
        self._update_summary()
        self._on_snapshot(self.app.snapshot)
        self.query_one("#event-log", RichLog).write(
            Text(
                "— Fable's weekly limit "
                + ("now counts for switching" if value and self._fable_considered()
                   else "no longer counts for switching")
                + f" (autoswitch.model = {value or 'unset'}) —",
                style=Palette.from_theme(self.app.current_theme).muted,
            )
        )
        if self._engine is not None:
            # The engine reads the model list once, at construction.
            self._restart_engine(dry_run=self._engine.dry_run)

    def _set_threshold(self, value: float) -> None:
        if value == self._settings.threshold:
            return
        self._settings = replace(self._settings, threshold=value)
        if self._engine is not None:
            self._engine.apply_threshold(value)
        if self._codex_engine is not None:
            # The Codex engine reads its settings at each tick.
            self._codex_engine.settings = replace(
                self._codex_engine.settings, threshold=value
            )
        self.app.threshold_pct = value
        self.query_one("#auto-active-panel", AccountsPanel).refresh()
        self._update_summary()
        # The Next best list ranks by the lines in force, so it must follow
        # the session value now rather than at the next snapshot: under a
        # weekly line the order and the 5h rows' "(line N%)" both move.
        self._on_snapshot(self.app.snapshot)

    def _update_summary(self) -> None:
        palette = Palette.from_theme(self.app.current_theme)
        text = Text()
        # Leading: #auto-title-row is one line and clips the end of the text.
        if self.app.refresh_status:
            text.append(f"{self.app.refresh_status} · ", style=palette.sev_warn)
        text.append("auto-switch · ")
        text.append(
            f"threshold {pct_label(self._settings.threshold)}%",
            style=palette.accent if self._adjusting else "",
        )
        if self._settings.threshold != self._configured_threshold:
            text.append(" (session)", style=palette.muted)
        if self._settings.weekly_threshold is not None:
            text.append(
                f" · weekly {pct_label(self._settings.weekly_threshold)}%"
            )
        text.append(
            " · Fable considered" if self._fable_considered() else " · Fable ignored"
        )
        text.append(f" · poll every {self._settings.interval_seconds:.0f}s")
        if self._adjusting:
            text.append("   ← → adjust · enter done", style=palette.muted)
        self.query_one("#auto-summary", Static).update(text)

    # -- engine -------------------------------------------------------------

    def _start_engine(self, *, dry_run: bool) -> None:
        engine = AutoSwitchEngine(
            self.app.switcher,
            self._settings,
            self._emit_from_thread,
            dry_run=dry_run,
        )
        self._engine = engine
        self.run_worker(
            engine.run_loop,
            thread=True,
            group="engine",
            exit_on_error=False,
            name=f"auto-engine-{'dry' if dry_run else 'live'}",
        )
        self._update_badge()
        log = self.query_one("#event-log", RichLog)
        mode = "DRY-RUN (watching only)" if dry_run else "LIVE (will switch accounts)"
        log.write(
            Text(
                f"— engine started: {mode} —",
                style=Palette.from_theme(self.app.current_theme).muted,
            )
        )

    def _emit_from_thread(self, event: AutoSwitchEvent) -> None:
        """Engine ``on_event`` callback — runs on the worker thread."""
        try:
            self.app.call_from_thread(self._on_engine_event, event)
        except Exception:
            # App/screen tearing down mid-tick; the event has nowhere to go.
            pass

    def _on_engine_event(self, event: AutoSwitchEvent) -> None:
        if not self.is_attached:
            return
        palette = Palette.from_theme(self.app.current_theme)
        self.query_one("#event-log", RichLog).write(event_text(event, palette=palette))
        if event.kind == "switch":
            self.app.request_refresh()

    def action_toggle_live(self) -> None:
        if self._engine is None:
            return
        if self._engine.dry_run:
            if self._codex_engine is not None:
                prompt = (
                    "Go live? claude-swap will switch your active Claude account "
                    "and your Codex account automatically when the threshold is "
                    "reached; a running Codex session picks up the new account "
                    "when it restarts.\n\n"
                    "(Same behavior as running `cswap auto` and "
                    "`cswap codex auto` in a terminal.)"
                )
            else:
                prompt = (
                    "Go live? claude-swap will switch your active account "
                    "automatically when the threshold is reached.\n\n"
                    "(Same behavior as running `cswap auto` in a terminal.)"
                )
            self.app.push_screen(
                ConfirmModal(
                    prompt,
                    title="Go live",
                    yes_label="Go live",
                ),
                self._on_live_confirm,
            )
        else:
            self._restart_engine(dry_run=True)
            self._restart_codex(dry_run=True)

    def _on_live_confirm(self, confirmed: bool | None) -> None:
        if confirmed:
            self._restart_engine(dry_run=False)
            self._restart_codex(dry_run=False)

    def _restart_engine(self, *, dry_run: bool) -> None:
        if self._engine is not None:
            self._engine.stop()
        self._start_engine(dry_run=dry_run)

    # -- Codex, beside Claude ------------------------------------------------------

    @work(thread=True, group="codex-find", exit_on_error=False)
    def _find_codex(self) -> None:
        """Look for saved Codex accounts off the UI thread, offline: the
        listing reads the store and its cached usage, never the network."""
        try:
            switcher = self._codex if self._codex is not None else _open_codex()
            accounts = switcher.list_payload()["accounts"]
        except Exception:
            return  # no readable Codex store: the view stays Claude-only
        if not accounts:
            return
        emails = {str(a["number"]): a.get("email", "") for a in accounts}
        try:
            self.app.call_from_thread(self._codex_found, switcher, emails)
        except Exception:
            pass  # screen torn down meanwhile

    def _codex_found(self, switcher, emails: dict[str, str]) -> None:
        if not self.is_attached:
            return
        self._codex = switcher
        self._codex_emails = emails
        self.refresh_bindings()
        if self._codex_wanted and self._engine is not None:
            self._start_codex(dry_run=self._engine.dry_run)

    def _start_codex(self, *, dry_run: bool) -> None:
        engine = CodexAutoSwitchEngine(
            self._codex,
            self._settings,
            self._emit_codex_from_thread,
            dry_run=dry_run,
        )
        self._codex_engine = engine
        self.run_worker(
            engine.run_loop,
            thread=True,
            group="codex-engine",
            exit_on_error=False,
            name=f"codex-engine-{'dry' if dry_run else 'live'}",
        )
        status = self.query_one("#codex-status", Static)
        status.display = True
        status.update(Text("Codex · waiting for the first reading",
                           style=Palette.from_theme(self.app.current_theme).muted))
        mode = "DRY-RUN (watching only)" if dry_run else "LIVE (will switch accounts)"
        self.query_one("#event-log", RichLog).write(
            Text(f"— codex engine started: {mode} —",
                 style=Palette.from_theme(self.app.current_theme).muted)
        )

    def _stop_codex(self) -> None:
        if self._codex_engine is not None:
            self._codex_engine.stop()
            self._codex_engine = None

    def _restart_codex(self, *, dry_run: bool) -> None:
        if self._codex_engine is None:
            return  # left out (c) or no Codex account: stays as it is
        self._stop_codex()
        self._start_codex(dry_run=dry_run)

    def action_toggle_codex(self) -> None:
        """Leave Codex out of auto-switching for this session, or take it back
        in, in the mode Claude's engine runs in. Never saved."""
        if self._codex_emails is None:
            return
        palette = Palette.from_theme(self.app.current_theme)
        log = self.query_one("#event-log", RichLog)
        if self._codex_engine is not None:
            self._codex_wanted = False
            self._stop_codex()
            status = self.query_one("#codex-status", Static)
            status.update(Text("Codex · left out for this session (c to take it back)",
                               style=palette.muted))
            log.write(Text("— codex engine stopped for this session —", style=palette.muted))
            return
        self._codex_wanted = True
        if self._engine is not None:
            self._start_codex(dry_run=self._engine.dry_run)

    def _emit_codex_from_thread(self, event: AutoSwitchEvent) -> None:
        """Codex engine ``on_event`` callback — runs on its worker thread."""
        try:
            self.app.call_from_thread(self._on_codex_event, event)
        except Exception:
            pass

    def _on_codex_event(self, event: AutoSwitchEvent) -> None:
        if not self.is_attached:
            return
        palette = Palette.from_theme(self.app.current_theme)
        if event.kind == "poll":
            self.query_one("#codex-status", Static).update(
                self._codex_status_text(event, palette)
            )
        self.query_one("#event-log", RichLog).write(
            event_text(event, palette=palette, source="codex")
        )

    def _codex_status_text(self, event, palette: Palette) -> Text:
        """One line: the active Codex account and every account's used share
        of its binding window, as the engine just read them."""
        text = Text()
        text.append("Codex", style=palette.muted)
        active = event.active
        active_number = str(active["number"]) if active else None
        if active is None:
            text.append("  no active Codex account", style=palette.muted)
        for number, headroom in sorted(event.headroom.items(), key=lambda kv: int(kv[0])):
            is_active = number == active_number
            text.append("  ▸ " if is_active else "  ", style=palette.accent)
            text.append(f"{number} ", style=palette.foreground)
            if is_active:
                email = active.get("email") or (self._codex_emails or {}).get(number, "")
                if email:
                    text.append(f"{email} ", style=palette.foreground)
            if headroom is None:
                text.append("unknown", style=palette.muted)
            else:
                used = 100.0 - headroom
                text.append(f"{used:.0f}%", style=palette.severity(used))
        return text

    def _update_badge(self) -> None:
        badge = self.query_one("#mode-badge", Static)
        if self._engine is not None and not self._engine.dry_run:
            badge.update(" LIVE ")
            badge.set_classes("live")
        else:
            badge.update(" DRY-RUN ")
            badge.set_classes("dry")

    # -- candidates -----------------------------------------------------------

    def _on_snapshot(self, snap: AccountsSnapshot | None) -> None:
        if snap is None:
            return
        self.query_one("#candidates", Static).update(
            self._candidates_text(snap, active_number=snap.active_number)
        )

    def _candidates_text(
        self, snap: AccountsSnapshot, active_number: str | None
    ) -> Text:
        """Switch targets in the engine's own order, best first: under
        ``best``, weekly quota left per hour to its reset (the fork's D5,
        :func:`best_rank_key`); under the other strategies, headroom
        against each account's own switch lines."""
        # Same window set AND the same lines as the engine: autoswitch.model,
        # each account's own line (its policy threshold, else the session
        # threshold — `_settings` is what `_set_threshold` replaces), the
        # weekly line, and the session threshold as the ruler every account is
        # scored on, so the displayed ranking can never disagree with the
        # account it picks.
        palette = Palette.from_theme(self.app.current_theme)
        settings = self._settings
        models = parse_model_names(settings.model) if settings else ()
        threshold = settings.threshold if settings else 90.0
        weekly = settings.weekly_threshold if settings else None
        by_pace = (settings.strategy if settings else "best") == "best"
        now = time.time()
        candidates = [
            acc for acc in snap.accounts
            if acc.number != active_number and acc.switchable
        ]
        ranked: list[tuple[tuple, str]] = []  # (sort key, number)
        lines: dict[str, tuple[AccountSnapshot, Text, Text]] = {}  # (acc, name, the rest)
        for acc in candidates:
            line = (
                acc.policy.threshold if acc.policy.threshold is not None else threshold
            )
            binding = binding_window(
                oauth.relevant_windows(acc.usage.last_good, models),
                line,
                weekly,
                scale=threshold,
            )
            head, entry = Text(), Text()
            head.append(f"\n  {acc.number:>2}  ", style=palette.foreground)
            head.append(acc.email, style=palette.foreground)
            if acc.usage.sentinel is not None:
                entry.append(
                    f"  {data.sentinel_label(acc.usage.sentinel, acc.number)}",
                    style=palette.muted,
                )
                ranked.append(((2, 998.0), acc.number))
            elif binding is None:
                entry.append("  usage unknown", style=palette.muted)
                ranked.append(((2, 999.0), acc.number))
            else:
                # The raw pct of the window that binds, and — only once the
                # lines differ, globally or for this account — the line it is
                # judged against.
                entry.append(
                    f"  {binding.label} {binding.pct:3.0f}% used",
                    style=palette.severity(binding.pct),
                )
                if weekly is not None or acc.policy.threshold is not None:
                    entry.append(
                        f" (line {pct_label(binding.line)}%)", style=palette.muted
                    )
                if by_pace:
                    key = best_rank_key(
                        acc.usage.last_good, binding.line_headroom, now,
                        weekly_line=window_line("7d", line, weekly),
                        min_room=settings.hysteresis_pct if settings else 10.0,
                    )
                else:
                    key = (0, -binding.line_headroom)
                ranked.append((key, acc.number))
            lines[acc.number] = (acc, head, entry)

        text = Text()
        text.append("Next best", style=palette.muted)
        if by_pace:
            # The rule, once, rather than a figure on each row: the rows keep
            # upstream's width budget for the login note.
            text.append(" · weekly quota left per hour to its reset", style=palette.muted)
        if not ranked:
            text.append("\n  no other switchable accounts", style=palette.muted)
            return text
        order = [lines[number] for _pct, number in sorted(ranked)]
        # The box has no width before its first layout; its CSS padding is 2 a side.
        budget = self.query_one("#candidates", Static).size.width or self.app.size.width - 4
        for row in fit_login(
            lambda login: [
                Text.assemble(head, tail, Text(login_segment(acc, login), style=palette.muted))
                for acc, head, tail in order
            ],
            budget,
        ):
            text.append(row)
        return text
