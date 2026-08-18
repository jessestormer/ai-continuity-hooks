# AI Continuity Hooks

> **Stop Claude Code and Codex from losing your work to a context reset — and keep Claude Code from stamping the wrong date on your notes.**

![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)
&nbsp;![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Linux%20%7C%20Windows-blue)
&nbsp;![Python](https://img.shields.io/badge/python-3.x-blue)
&nbsp;![Dependencies](https://img.shields.io/badge/dependencies-none%20%28stdlib%29-brightgreen)

Small, fail-safe hooks that stop AI coding agents from **losing your work to a context reset**. The watchdog supports both Claude Code and Codex; the local-time injector is a Claude Code extra, and the on-demand notes pass ships as both a Claude Code `/update-notes` command and a Codex `$update-notes` skill. Register the hook in the agent config you use, then let it force a notes pass before compaction eats the details.

Built and battle-tested in a real Claude Code workflow. Every component is fail-safe: if anything goes wrong, the hook exits cleanly and your session is never broken.

---

## The problem it solves

Long Claude Code and Codex sessions hit **auto-compaction** — the conversation gets summarized to fit the context window, and the fine detail (decisions, gotchas, half-finished work) is gone. You often don't notice until the next session, when the agent has amnesia about what it was doing.

On top of that, Claude's sense of **"today's date"** drifts: the date is injected once at session start, so in a long/resumed session it goes stale, and in the evening it can be a full day off (UTC vs local). Result: notes and commits stamped with the wrong date.

The watchdog fixes compaction loss for both agents; the Claude Code extras also fix date drift:

| Component | Type | What it does |
|---|---|---|
| **`continuity_watchdog.py`** | Stop / PreCompact / SessionStart hook | Right before the window fills, **blocks the turn** and forces the agent to update your project notes while the detail still exists. Supports Claude Code and Codex with separate runtime detection, calibration ledgers, and Codex snapshots. |
| **`inject_local_time.py`** | UserPromptSubmit hook | Injects the **real local date/time** into context — throttled (on session start, on a date rollover, else ~every 2h; **not** every message) — so Claude never guesses the date. |
| **`update-notes.md`** | Slash command (`/update-notes`) | Run the same thorough notes pass **on demand**, any time. A Codex skill twin (`$update-notes`) ships under `codex/skills/`. |

Use all three, or just the one you want — they're independent.

---

## What's in the box

```
AI Continuity Hooks/
├── README.md                  <- you are here
├── hooks/
│   ├── continuity_watchdog.py <- the watchdog (Claude Code + Codex)
│   └── inject_local_time.py   <- Claude Code live-date injector
├── commands/
│   └── update-notes.md        <- Claude Code /update-notes slash command
├── codex/
│   ├── skills/update-notes/   <- Codex $update-notes skill (copy into ~/.agents/skills/)
│   └── prompts/update-notes.md<- optional Codex custom-prompt shim (/prompts:update-notes)
├── .agents/skills/update-notes/ <- same skill, discoverable by Codex when working inside this repo
├── settings.snippet.json      <- Claude Code hooks block to merge into settings.json
├── codex.hooks.snippet.json   <- Codex hooks block to merge into hooks.json
├── tools/
│   └── watchdog_health.py     <- is the watchdog actually catching compactions?
└── tests/                     <- runtime-boundary + promotion-queue regression tests
```

---

## Install (5 minutes)

**Requirements:** Claude Code and/or Codex, and Python 3 on your PATH (check `python3 --version` — on Windows, use `python --version`; `python3` there is often a non-working Microsoft Store stub).

### 1. Copy the files into `~/.claude/`

```bash
# macOS / Linux — run these from INSIDE the unzipped kit folder
cd "/path/to/AI Continuity Hooks"
mkdir -p ~/.claude/hooks ~/.claude/commands
cp hooks/*.py        ~/.claude/hooks/
cp commands/*.md     ~/.claude/commands/
```

```powershell
# Windows (PowerShell) — run these from INSIDE the unzipped kit folder
cd "C:\path\to\AI Continuity Hooks"
mkdir "$env:USERPROFILE\.claude\hooks" -Force
mkdir "$env:USERPROFILE\.claude\commands" -Force
copy hooks\*.py     "$env:USERPROFILE\.claude\hooks\"
copy commands\*.md  "$env:USERPROFILE\.claude\commands\"
```

### 2. Register the hooks in `~/.claude/settings.json`

Open `~/.claude/settings.json` and merge in the `hooks` block from `settings.snippet.json`.
If you already have a `"hooks"` key, add these four event arrays **into** it — don't replace the whole object. **Do not copy the `_comment` line** from the snippet into your real `settings.json` — it's documentation only.

**macOS / Linux** — use the snippet as-is (`python3 ~/.claude/hooks/...`).

**Windows** — use full paths and `python`:

```json
{
  "hooks": {
    "UserPromptSubmit": [
      { "hooks": [ { "type": "command", "command": "python \"C:\\Users\\YOU\\.claude\\hooks\\inject_local_time.py\"", "timeout": 5 } ] }
    ],
    "Stop": [
      { "hooks": [ { "type": "command", "command": "python \"C:\\Users\\YOU\\.claude\\hooks\\continuity_watchdog.py\"", "timeout": 10 } ] }
    ],
    "PreCompact": [
      { "matcher": "", "hooks": [ { "type": "command", "command": "python \"C:\\Users\\YOU\\.claude\\hooks\\continuity_watchdog.py\"", "timeout": 10 } ] }
    ],
    "SessionStart": [
      { "hooks": [ { "type": "command", "command": "python \"C:\\Users\\YOU\\.claude\\hooks\\continuity_watchdog.py\"", "timeout": 5 } ] }
    ]
  }
}
```

> Replace `YOU` with your Windows username — but **keep the double backslashes** (`\\`); a single `\` is an invalid JSON escape and will break the file. On Windows use `python` (not `python3`); on macOS/Linux use `python3`. Check with `python --version` / `python3 --version`.

### 3. Start a NEW Claude Code session

You **must** start a fresh session after editing `settings.json` — a session that's already open will **not** reload hook config, so testing in it will look like the install failed.

### Optional: register the watchdog in Codex

Codex has its own hooks file, `~/.codex/hooks.json`. Merge in the `Stop`, `PreCompact`, and `SessionStart` entries from `codex.hooks.snippet.json`, and point each command at your installed `hooks/continuity_watchdog.py`.

Codex-specific behavior is intentionally isolated: Codex calibration writes to `.claude/state/compaction_log.codex.jsonl`, while Claude Code keeps `.claude/state/compaction_log.jsonl`. On Codex `PreCompact`, the hook also writes a project-local snapshot under `.codex/continuity/` because that event cannot rely on visible stdout.

### Optional: install the Codex `$update-notes` skill

Codex custom prompts are deprecated in favor of skills. When you work inside this repo, Codex discovers the checked-in skill directly from `.agents/skills/`. For use in every project:

1. Copy `codex/skills/update-notes` into `$HOME/.agents/skills/` (so you end up with `$HOME/.agents/skills/update-notes/SKILL.md`).
2. Optionally copy `codex/prompts/update-notes.md` into `$HOME/.codex/prompts/` for a CLI/IDE prompt shim where custom prompts are still supported.
3. Restart Codex or open a new chat so the skill is loaded.

Invoke it as `$update-notes` — the Codex counterpart of the Claude Code `/update-notes` command. Where custom prompts are available, the shim appears as `/prompts:update-notes`.

### 4. Verify

- **Date hook** — run the script directly; it prints today's local date on the first run, then stays silent on an immediate re-run (that's the throttle working):
  - macOS/Linux: `echo '{}' | python3 ~/.claude/hooks/inject_local_time.py`
  - Windows (PowerShell): `'{}' | python "$env:USERPROFILE\.claude\hooks\inject_local_time.py"`

  In a live session the `[REAL LOCAL CLOCK ...]` line appears on the first prompt (and again after a midnight rollover / every ~2h — throttled, not every message).
- **Watchdog** — it only fires once a session is **already past ~50% of the model's window** (the re-arm floor), so you can't demo it on a brand-new chat by lowering the fire threshold alone. To force a fire cold, drop BOTH the fire threshold and the re-arm floor for one session:
  - macOS/Linux: `NOTES_WATCHDOG_TOKENS=1 NOTES_WATCHDOG_REARM_TOKENS=0 claude` — the next Stop triggers the notes pass.
  - Windows (PowerShell): `$env:NOTES_WATCHDOG_TOKENS=1; $env:NOTES_WATCHDOG_REARM_TOKENS=0; claude` (later unset with `Remove-Item Env:NOTES_WATCHDOG_TOKENS,Env:NOTES_WATCHDOG_REARM_TOKENS`).
- **Command:** type `/update-notes` in any project (Codex: `$update-notes` once the skill is installed).
- **Tests:** `python tests/test_dual_runtime_boundary.py` and `python tests/test_promotion_queue.py` from the repo root.
- **Health check:** `python tools/watchdog_health.py` — run it from the project you want to inspect (or with `CONTINUITY_WATCHDOG_ROOT` set). It prints the live threshold *and which branch produced it* — a vendor budget, self-calibration, or the fixed fallback — then pairs every logged auto-compaction with the watchdog fire that preceded it and reports CAUGHT or MISSED. Pass a number of days to narrow the window (default 30). This is the fastest way to tell whether the watchdog is really doing its job: a system quietly running its fallback forever looks identical to one that is working.

---

## Customize (the knobs)

All in the **TUNABLES** block at the top of `continuity_watchdog.py`:

- **Where it runs** — `WATCHDOG_ROOT`: empty = every project (default); set a path to confine it to one tree. (Env: `CONTINUITY_WATCHDOG_ROOT`.)
- **When it fires (self-calibrating, default)** — the watchdog reads its own runtime-specific compaction log (`compaction_log.jsonl` for Claude Code, `compaction_log.codex.jsonl` for Codex) and fires just below where auto-compaction is *actually* happening lately (auto-trigger events only, recent history, matched by window), so it tracks drift instead of going stale. Only **auto** compactions are logged — a manual `/compact` reflects your choice of when to compact, not the runtime's real cap, so it never enters the ledger (it still sets the "verify your notes" flag for the next start). Tunables: `AUTOCAL_LOOKBACK_DAYS` / `AUTOCAL_MIN_SAMPLES` / `AUTOCAL_ANCHOR_PCT` / `AUTOCAL_RUNWAY` (Codex) and `CLAUDE_AUTOCAL_LOOKBACK_DAYS` / `CLAUDE_AUTOCAL_MIN_SAMPLES` (Claude Code — 45 days / 2 samples, because ordinary usage spread across projects does not produce 3 auto-compactions a fortnight and the tighter gate left calibration permanently asleep); on Codex the runway scales to the (smaller) window via `CODEX_AUTOCAL_RUNWAY_PCT` / `CODEX_AUTOCAL_MIN_RUNWAY`. On Claude Code the calibrated estimate may only pull the threshold **down** from the fixed fraction, never up, so stale-high observations cannot strand it above where compaction really fires. Until a project has logged enough auto-compactions it falls back to the fixed fractions `WATCHDOG_PCT_1M` / `WATCHDOG_PCT_200K`. Force a fixed threshold with env `NOTES_WATCHDOG_PCT` (a fraction) or `NOTES_WATCHDOG_TOKENS` (an absolute count); turn calibration off entirely with `NOTES_WATCHDOG_AUTOCAL=0`.
- **The fixed fractions themselves are a fact about vendor behavior, so they drift.** `WATCHDOG_PCT_1M` was recalibrated from 0.95 to **0.88** after auto-compactions were observed firing at 92.0% / 93.2% / 92.5% of a 1M window — a 95% threshold sat above all of them, so the watchdog could never run first. `WATCHDOG_PCT_200K` stays 0.80. Re-check with `tools/watchdog_health.py` rather than assuming.
- **Explicit auto-compact budget** — if `CLAUDE_CODE_AUTO_COMPACT_WINDOW` is set, Claude Code auto-compacts at that token count rather than at a percentage of the model window, so the watchdog reads it and aims below the budget instead. Nothing to configure; unset it and percentage behavior returns. Codex ignores this.
- **Manual `/compact`** — it still never enters the calibration ledger (your chosen moment says nothing about the runtime's real cap), but it does now print a warning, because a manual compaction discards session detail just as thoroughly as an automatic one. Only the *numbers* are auto-only; the protection is unconditional.
- **Re-arm floor** — `REARM_PCT` (0.50): after firing, the watchdog stays silent — and won't fire at all — until context drops below this fraction of the window. This is why a fresh, low-token chat can't trigger it even with `NOTES_WATCHDOG_TOKENS=1`. Override with env `NOTES_WATCHDOG_REARM_PCT`, or `NOTES_WATCHDOG_REARM_TOKENS` (set to `0` to allow an immediate test fire).
- **Model windows** — `window_for_model()`: edit the name list / sizes if your models differ.
- **What notes get written** — `build_notes_directive()`: this is just text. Rewrite it to match YOUR doc names and standards (it's the easiest thing to repurpose). Out of the box it asks for the four docs above plus two habits: a required **HANDOFF SHAPE** (DEV_NOTES.md opens with a `READ THIS FIRST` block of named fields — branch + tip SHA, merged?, pushed/deployed?, test counts, the one blocker — then an `Only a human can do` section or `none`, with git evidence gathered now for any merged/pushed claim), and a **PROMOTION CANDIDATES** queue in LESSONS.md for learnings that generalize beyond the project. The queue is checked at every SessionStart: while it holds live items the hook nudges you to promote them to your shared/team knowledge base and clear the queue; a cleared queue (checked-off items, an "all promoted" line, or an HTML comment) stays quiet.

The date hook is throttled (session-start + date-change + every ~2h). Tune the interval with the `LOCAL_TIME_REFRESH_SECONDS` env var (e.g. `0` to inject every turn, `21600` for 6h). To restrict it to one project, gate on `os.getcwd()` at the top of `inject_local_time.py`.

---

## Repurpose ideas

The `build_notes_directive()` function is plain text Claude is forced to act on — swap it for anything you want done before a context reset:

- **Different docs** — point it at `ARCHITECTURE.md`, `DECISIONS.md`, a daily journal, etc.
- **Commit instead** — force a `git add -A && git commit` checkpoint before compaction.
- **Export state** — write a machine-readable `state.json` snapshot for tooling.
- **Team handoff** — generate a standup-style summary into a shared file.

The watchdog's real trick is the **Stop-hook block**: any "do X before the turn ends, no matter what" behavior can be built the same way (`{"decision":"block","reason":"...do X..."}`). The `inject_local_time.py` pattern (UserPromptSubmit stdout -> context) is the template for **injecting any fresh fact every turn** — git branch, current sprint, an API status, on-call rotation, etc.

---

## Safety & uninstall

- **Never breaks a session.** Every hook is wrapped to exit 0 on any error. Worst case, it does nothing.
- **No network, no external deps.** Pure Python standard library. Reads only your local transcript; writes runtime state to `.claude/state/` and, for Codex PreCompact snapshots, `.codex/continuity/`.
- **Loop-safe.** The watchdog won't re-block a stop it triggered (`stop_hook_active` guard) and fires once per fill-cycle.
- **Uninstall:** delete the hook entries from `~/.claude/settings.json` and/or `~/.codex/hooks.json` (and optionally the copied files from `~/.claude/hooks` and `~/.claude/commands`). Per-project `.claude/state/` and `.codex/continuity/` folders can be removed any time.

---

## Contributing

Improvements, bug reports, and rough ideas are all welcome — this is meant to be shared and made better by the people who use it. Open an issue for anything you hit, or send a PR. See **[CONTRIBUTING.md](CONTRIBUTING.md)**.

The only hard rule: **a hook must never break a session** — every path exits 0, all I/O is wrapped, and it stays pure-stdlib with no network calls. Keep it that way and almost anything goes.

## Credits

Researched, designed, and battle-tested by **[Jesse Stormer](https://github.com/jessestormer)** (Stormer Creative), built with **Claude Code** (Anthropic). Every piece came out of real long-session debugging — diagnosing a wrong-date bug and stress-testing what actually survives a context reset — not a weekend hack.

Using it, forking it, or building on it? A credit and a link back to this repo is genuinely appreciated. The [`NOTICE`](NOTICE) file carries the attribution the Apache License asks redistributors to keep.

## License

**[Apache License 2.0](LICENSE)** © 2026 Jesse Stormer. Use it, fork it, ship it commercially — just keep the [`NOTICE`](NOTICE) file and the attribution it carries. That's the Apache 2.0 ask, and it's how credit travels with the code.

---

*Pure-stdlib Python, cross-platform, fail-safe. No warranty — but it's hard for it to do harm, since it can only ever add context or ask the agent to write notes.*
