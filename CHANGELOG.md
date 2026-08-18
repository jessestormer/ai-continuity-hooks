# Changelog

All notable changes to AI Continuity Hooks are documented here.
This project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- **`tools/watchdog_health.py`.** One command answers the two questions the ledgers already contain the evidence for: what threshold is live right now and *which branch produced it* (vendor budget / calibrated / fixed fallback), and whether each logged auto-compaction was CAUGHT by a preceding watchdog fire or MISSED. A fire is credited to a compaction only when it fired at or below the token count that compaction reached, so a later fire in a long-running session cannot falsely claim an earlier one. Run it from the project you want to inspect: `python tools/watchdog_health.py [days]` (default 30).
- **`CLAUDE_CODE_AUTO_COMPACT_WINDOW` support.** Claude Code auto-compaction is now a token budget rather than a percentage of the model window. When that variable is set, new `_vendor_compact_budget()` reads it and the watchdog aims below the budget instead of below a fraction of a window that no longer governs. Codex is unaffected — it has no such knob.
- **Claude Code self-calibration gates** `CLAUDE_AUTOCAL_LOOKBACK_DAYS` (45) and `CLAUDE_AUTOCAL_MIN_SAMPLES` (2), applied through new `_autocal_lookback_days()` / `_autocal_min_samples()`. Codex keeps 14 days / 3 samples.
- **PROMOTION CANDIDATES queue.** The notes directive now asks the agent to park learnings that generalize beyond the project under a `## PROMOTION CANDIDATES` heading in LESSONS.md (a queue, not a log) instead of promoting them under compaction pressure. At every SessionStart the hook nudges when that queue holds live items, so they get promoted to a shared/team knowledge base deliberately, then deleted from the queue with a CHANGELOG receipt. New helpers `_strip_html_comments`, `_is_list_item`, `_promotion_queue_is_pending`, `_pending_promotion_note`; new `tests/test_promotion_queue.py`.
- **HANDOFF SHAPE.** Both the watchdog directive and `/update-notes` now require the form a cold reader acts on: DEV_NOTES.md opens with a `READ THIS FIRST` block of named fields (branch + tip SHA, merged?, pushed/deployed?, test counts, the one blocker); then an `Only a human can do` section or the literal `none`; git evidence gathered now for merged/pushed/deployed claims (`git log`, `git merge-base --is-ancestor`, `git status -sb` for unpushed); name dirty files that are not this session's work; cold-readable, not maximal.
- **Codex `$update-notes` skill.** `codex/skills/update-notes/` (distributable — copy into `$HOME/.agents/skills/`), the same skill checked in at `.agents/skills/update-notes/` for in-repo discovery, and an optional custom-prompt shim `codex/prompts/update-notes.md`. Install guidance in the README.
- **Codex autocal runway.** New `_autocal_runway()` with `CODEX_AUTOCAL_RUNWAY_PCT` (0.05) / `CODEX_AUTOCAL_MIN_RUNWAY` (8,000): on Codex the runway below the calibrated compaction point scales to the window (capped at `AUTOCAL_RUNWAY`) instead of the flat 50k sized for a 1M Claude window.
- **Codex support in the watchdog.** The hook now detects Codex using Codex-specific signals (`.codex/sessions` transcript paths or `event_msg`/`token_count` telemetry), parses Codex token-count events, and writes Codex PreCompact snapshots to `.codex/continuity/`.
- **Runtime-separated calibration.** Claude Code keeps `compaction_log.jsonl`; Codex uses `compaction_log.codex.jsonl`, with exact observed-window matching for Codex context windows.
- `codex.hooks.snippet.json` and `tests/test_dual_runtime_boundary.py` for Codex registration and boundary regression coverage.

### Changed
- **A manual `/compact` is no longer silent.** `handle_precompact` used to gate its `systemMessage` behind `trigger == "auto"` alongside the ledger row, so a manual compaction printed nothing at all. Observed in real usage: 75% of manual compactions happened below the watchdog threshold, so the watchdog never fired either — for the most common way of losing context, the tool said nothing. Protective output is now unconditional, with a distinct manual-compaction warning that names the risk and points at `/update-notes`. **The ledger stays auto-only**: only the measurement is filtered, never the protection.
- **The calibrated estimate may only pull the Claude Code threshold DOWN, never up.** It is now clamped to the fixed fraction rather than to 95% of the window, so a cluster of stale-high observations can never re-strand the threshold above where compaction really fires. The error is asymmetric: firing early costs one redundant notes pass, firing late costs the session. The Codex branch is unchanged.
- **Compaction ledger is auto-only.** `handle_precompact` writes a ledger row and the PreCompact banner only when `trigger == "auto"`. A manual `/compact` reflects the user's choice of when to compact, not where the runtime really auto-compacts, so logging it polluted the self-calibration estimate. Manual compactions still set the per-session "verify your notes" flag (and, on Codex, still write the continuity snapshot).
- SessionStart output is now composed from parts (compaction reminder, Codex snapshot pointer, promotion-queue nudge), so the nudge can fire on a normal startup, not only after a compaction.
- Watchdog state remains per-project by default, but follows `CONTINUITY_WATCHDOG_ROOT` when a root gate is configured so a workspace can share calibration intentionally.

### Fixed
- **Recalibrated `WATCHDOG_PCT_1M` from 0.95 to 0.88 — the watchdog was silently missing compactions.** 0.95 was measured when 1M models auto-compacted at ~1,000k. Auto-compactions observed in real usage since then fire at 920,309 (92.0%), 932,349 (93.2%) and 925,452 (92.5%), so a 950k threshold sat *above* every one of them and the watchdog could never run first. 0.88 (~880k) sits below the lowest observed point with ~40k of margin. `WATCHDOG_PCT_200K` is unchanged.
- **Self-calibration was inert on the Claude Code side and nothing revealed it.** It required 3 auto-compactions inside 14 days; usage spread across projects yields 1-2, so `compaction_estimate()` returned `None` essentially always and the code silently ran the very fixed fallback calibration exists to replace. Claude Code now uses 45 days / 2 samples; Codex keeps 3/14. A minimum-sample gate has to be checked against the real event *rate*, not only tested for correctness when fed data.
- **A cleared PROMOTION CANDIDATES queue stays quiet.** Detection ignores HTML comments, treats a done-marker ("all promoted", "none remain", "EMPTY (cleared ...)", ...) on a non-item line as clearing the section, skips `- [x]` and `~~struck~~` items, and treats prose with no list items as a receipt rather than a queue — so a politely annotated empty queue no longer nags at every session start.

## [1.2.0] - 2026-06-25

### Added
- **Self-calibrating watchdog threshold.** The watchdog now reads its own `compaction_log.jsonl` and fires just below where auto-compaction is *actually* occurring lately (auto-trigger events only, recent history, matched by window class), instead of a fixed fraction of the window. This tracks drift in Claude Code's compaction point — which was observed to move ~70k tokens in two weeks — so the threshold no longer silently goes stale and gets preempted. Falls back to the fixed `WATCHDOG_PCT_*` fraction until a project has logged enough auto-compactions; disable with `NOTES_WATCHDOG_AUTOCAL=0`. New tunables: `AUTOCAL_LOOKBACK_DAYS`, `AUTOCAL_MIN_SAMPLES`, `AUTOCAL_ANCHOR_PCT`, `AUTOCAL_RUNWAY`.

### Changed
- The watchdog fire banner now reports the calibrated compaction estimate (and whether it's calibrated from history or falling back to the window cap).

## [1.1.0] - 2026-06-25

### Changed
- **Relicensed from MIT to the Apache License 2.0.** Same permissive, commercial-friendly terms, now with an explicit attribution channel: a `NOTICE` file that redistributors must retain (Apache 2.0 §4(d)), so credit travels with the code.

### Added
- `NOTICE` file carrying project attribution (Jesse Stormer / Stormer Creative; built with Claude Code).
- **Credits** section in the README.

## [1.0.0] - 2026-06-22

Initial release.

### Added
- **Continuity watchdog** (`hooks/continuity_watchdog.py`) — a Stop / PreCompact / SessionStart hook that forces a full notes update before Claude Code auto-compacts a long session. Includes per-model context-window detection (empirical + name heuristic), a fire/re-arm cycle, per-project state, and a loop guard.
- **Local-time injector** (`hooks/inject_local_time.py`) — a UserPromptSubmit hook that injects the real **local** date/time into context so Claude never relies on its drift-prone date sense. Throttled: fires on session start, on a date rollover, else at most every ~2h.
- **`/update-notes` command** (`commands/update-notes.md`) — run the same thorough notes pass on demand.
- `settings.snippet.json` — copy-paste hook registration for `settings.json`.
- README (install for macOS/Linux/Windows, customization, repurpose ideas), MIT license, contributing guide.

### Configuration (environment overrides)
- `CONTINUITY_WATCHDOG_ROOT` — confine the watchdog to one project tree (default: active everywhere).
- `NOTES_WATCHDOG_PCT` / `NOTES_WATCHDOG_TOKENS` — override the fire threshold.
- `NOTES_WATCHDOG_REARM_PCT` / `NOTES_WATCHDOG_REARM_TOKENS` — override the re-arm floor (set tokens to `0` to allow an immediate test fire).
- `LOCAL_TIME_REFRESH_SECONDS` — how often the date hook re-injects (default 7200).
