# AI Continuity Hooks

> **Stop Claude Code and Codex from losing your work to a context reset — and keep Claude Code from stamping the wrong date on your notes.**

![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)
&nbsp;![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Linux%20%7C%20Windows-blue)
&nbsp;![Python](https://img.shields.io/badge/python-3.x-blue)
&nbsp;![Dependencies](https://img.shields.io/badge/dependencies-none%20%28stdlib%29-brightgreen)

Small, fail-safe hooks that help preserve work across context resets. Claude Code can trigger a notes pass before auto-compaction. Codex saves a bounded local snapshot at compaction without interrupting the turn. You can refresh project notes on demand in either agent.

Built and battle-tested in a real Claude Code workflow. Every component is fail-safe: if anything goes wrong, the hook exits cleanly and your session is never broken.

---

## The problem it solves

Long Claude Code and Codex sessions hit **auto-compaction** — the conversation gets summarized to fit the context window, and the fine detail (decisions, gotchas, half-finished work) is gone. You often don't notice until the next session, when the agent has amnesia about what it was doing.

On top of that, Claude's sense of **"today's date"** drifts: the date is injected once at session start, so in a long/resumed session it goes stale, and in the evening it can be a full day off (UTC vs local). Result: notes and commits stamped with the wrong date.

The two runtimes handle continuity differently:

| Component | Type | What it does |
|---|---|---|
| **`continuity_watchdog.py`** | Claude Code: Stop / PreCompact / SessionStart | Requests a notes pass at the Stop threshold, warns on manual compaction, and provides a bounded recovery reminder after compaction. |
| **`continuity_watchdog.py`** | Codex: PreCompact only | Passively saves a bounded local snapshot and logs auto-compactions. No forced Stop, early notes nudge, or automatic reread after compaction. |
| **`inject_local_time.py`** | UserPromptSubmit hook | Injects the **real local date/time** into context — throttled (on session start, on a date rollover, else ~every 2h; **not** every message) — so Claude never guesses the date. |
| **`update-notes.md`** | Claude Code command (`/update-notes`) | Refresh project continuity notes on demand. |
| **`update-notes`** | Codex skill (`$update-notes`) | Refresh project continuity notes on demand, without hook registration. |

Install only the hooks and notes tools you need.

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
├── .agents/skills/
│   └── update-notes/          <- Codex $update-notes skill
├── settings.snippet.json      <- Claude Code hooks block to merge into settings.json
├── codex.hooks.snippet.json   <- Codex hooks block to merge into hooks.json
└── tests/                     <- runtime-boundary regression tests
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

### Codex: register PreCompact only

Codex-only installs can skip the Claude Code steps above. Merge **only** the `PreCompact` registration into the existing `hooks` object in `~/.codex/hooks.json`. Point its command at an absolute path to `hooks/continuity_watchdog.py` and append **`--codex`** after the script path:

```json
{
  "hooks": {
    "PreCompact": [
      {
        "matcher": "",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"/absolute/path/to/ai-continuity-hooks/hooks/continuity_watchdog.py\" --codex",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

On Windows, use `python` and JSON-escape the backslashes and quotes in the command. Keep `--codex` even if the usual transcript location works: it explicitly selects the Codex runtime, including with custom log locations. Legacy auto-detection depends on a recognizable Codex transcript path or telemetry; do not rely on it when either may be unavailable.

**Upgrading from v2.0.0:** Remove this watchdog's legacy `Stop` and `SessionStart` commands from your Codex hooks configuration. Replace its existing `PreCompact` command with the one above rather than registering it twice. Merging the new snippet does not remove old entries. Leave unrelated hooks and Claude Code's registrations alone, then start a fresh Codex session.

Review and trust the new or changed hook before testing it. See [Codex hook setup and trust](https://learn.chatgpt.com/docs/hooks#review-and-trust-hooks).

On manual and automatic compaction, Codex writes a project-local snapshot under `.codex/continuity/`, capped at 16,000 characters. Tool calls are represented by tool name only; arguments are not included as tool-call fields. Only automatic compactions are recorded in `.claude/state/compaction_log.codex.jsonl`. The parser uses current request usage (`last_token_usage`), never cumulative `total_token_usage` as a fallback. Codex does not automatically read the snapshot or project notes after compaction. Start with the compacted conversation summary and consult the snapshot manually only if you need to fill a specific gap.

### Codex: optional manual notes skill

Run `$update-notes` from this checkout, or copy the whole [`update-notes` skill folder](.agents/skills/update-notes/) to `$HOME/.agents/skills/update-notes/` for use across projects. The skill uses the current project's own notes and conventions. It does not require hooks or run on compaction.

### 4. Verify

- **Date hook** — run the script directly; it prints today's local date on the first run, then stays silent on an immediate re-run (that's the throttle working):
  - macOS/Linux: `echo '{}' | python3 ~/.claude/hooks/inject_local_time.py`
  - Windows (PowerShell): `'{}' | python "$env:USERPROFILE\.claude\hooks\inject_local_time.py"`

  In a live session the `[REAL LOCAL CLOCK ...]` line appears on the first prompt (and again after a midnight rollover / every ~2h — throttled, not every message).
- **Claude Code watchdog** — to test the first Stop in a disposable Claude Code session, lower the threshold for that session:
  - macOS/Linux: `NOTES_WATCHDOG_TOKENS=1 claude` — the first Stop with usage triggers the notes pass.
  - Windows (PowerShell): `$env:NOTES_WATCHDOG_TOKENS=1; claude` (later unset with `Remove-Item Env:NOTES_WATCHDOG_TOKENS`).
- **Codex watchdog:** With the updated hook and only its PreCompact registration installed, compact a disposable session. Check for a bounded local snapshot and no recovery prompt. A manual compaction should not add a ledger row; an automatic one should add a row to the Codex ledger only.
- **Manual notes:** Invoke `/update-notes` in Claude Code or `$update-notes` in Codex.

---

## Customize (the knobs)

All in the **TUNABLES** block at the top of `continuity_watchdog.py`:

- **Where it runs** — `WATCHDOG_ROOT`: empty = every project (default); set a path to confine it to one tree. (Env: `CONTINUITY_WATCHDOG_ROOT`.)
- **Claude Code Stop threshold** — the fixed fallback is 88% for a 1M window and 80% for a 200K window. The default threshold leaves room below a lower custom `CLAUDE_CODE_AUTO_COMPACT_WINDOW` budget. Calibration uses at least two matching automatic-compaction samples from the past 45 days in `.claude/state/compaction_log.jsonl`; it can lower the resulting threshold but cannot raise it. Explicit watchdog overrides are `NOTES_WATCHDOG_PCT` (fraction) and `NOTES_WATCHDOG_TOKENS` (absolute count). Disable calibration with `NOTES_WATCHDOG_AUTOCAL=0`.
- **Claude Code re-arm floor** — `REARM_PCT` defaults to 0.50. After a notes prompt, the watchdog re-arms when compaction finishes or context drops below both the floor and the fire threshold. Override the floor with `NOTES_WATCHDOG_REARM_PCT` or `NOTES_WATCHDOG_REARM_TOKENS`.
- **Claude Code model windows** — `window_for_model()`: edit the name list / sizes if your models differ.
- **What notes get written** — `build_notes_directive()`: this is just text. Rewrite it to match YOUR doc names and standards (it's the easiest thing to repurpose).

The date hook is throttled (session-start + date-change + every ~2h). Tune the interval with the `LOCAL_TIME_REFRESH_SECONDS` env var (e.g. `0` to inject every turn, `21600` for 6h). To restrict it to one project, gate on `os.getcwd()` at the top of `inject_local_time.py`.

### Claude Code compaction and recovery

A manual `/compact` warns that session detail may be lost but does not add a calibration sample. Run `/update-notes` before a manual compaction when you need to preserve details. After compaction, the SessionStart recovery reminder runs at most once for the pending compaction. It starts from the compacted conversation summary. If a detail is missing, it points to only the `READ THIS FIRST` handoff in `DEV_NOTES.md` (at most 40 lines or 4,000 characters), then a specific section only if still needed. It does not ask for full project history or another full notes pass.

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
- **Loop-safe.** Claude Code's watchdog won't re-block a stop it triggered (`stop_hook_active` guard) and fires once per fill-cycle. Codex does not block stops.
- **Local session data.** Snapshots include recent conversation text and can contain sensitive information. Add `.codex/continuity/` and `.claude/state/` to each project's ignore rules before enabling the hooks; this repo's ignore rules do not apply to other projects. Review snapshots before sharing.
- **Uninstall:** delete this kit's hook entries from `~/.claude/settings.json` and/or `~/.codex/hooks.json`. Remove any copies of the scripts, command, or skill you installed. Per-project watchdog state and snapshots in `.claude/state/` and `.codex/continuity/` are optional to retain.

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
