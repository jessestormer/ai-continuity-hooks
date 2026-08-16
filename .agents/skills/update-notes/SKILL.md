---
name: update-notes
description: Bring project continuity notes up to date on demand. Use when the user invokes $update-notes, /update-notes, asks to update notes, or needs DEV_NOTES, CHANGELOG, LESSONS, TODO, or memory notes refreshed after substantial work.
---

# Update Notes

Run the same continuity-notes pass that the watchdog forces near compaction, but on demand.

## Workflow

1. Get the real local date before writing. On Windows, run `Get-Date -Format yyyy-MM-dd`; on macOS/Linux, run `date +%Y-%m-%d`. Use that exact value for every new stamp.
2. Work in the current project folder. Also check `memory/` when the project already keeps continuity notes there.
3. Re-read existing notes before editing. Delete, correct, or mark stale current-state claims instead of letting old state sit beside new state.
4. Update or create the standard docs where they belong:
   - `DEV_NOTES.md`: current state only. Put `_Last updated: <date>_` at the top. Cover architecture, active work, key decisions and why, gotchas, file/module map, and build/run/test steps. If a line cannot be verified, mark it `[stale? unverified <date>]`.
   - `CHANGELOG.md`: dated history, newest on top. Add `## <date>` for what changed this session: files, behavior, IDs, config, and verification.
   - `LESSONS.md`: accumulated gotchas, append-only. For non-trivial resolved bugs, add `## [<date>] <short title>` with `Symptom:`, `Root cause:`, `Fix:`, and `Prevent:`.
   - `TODO.md`: open items only. Stamp new items `(<date>)`; check off or remove done/obsolete items; make the next step and blocker cold-actionable.
   - Other notes that drifted, such as `README.md` or relevant `memory/` files.
5. Keep evidence discipline. State facts only. Label important uncertainty instead of writing it as confirmed. For load-bearing claims, prefer concrete evidence such as command output, file paths, line numbers, or a primary source.
6. If something learned clearly generalizes beyond this project, add it under `## PROMOTION CANDIDATES` in `LESSONS.md` instead of promoting it to a shared knowledge base under compaction pressure. That section is a queue, not a log: when items are promoted later, delete them from it and record where each landed in `CHANGELOG.md`.
7. Finish with a one-line summary of what notes were updated.

Write for a brand-new person or fresh Codex thread with no memory of the conversation.

## Handoff shape (required)

The writing standard above is the goal; this is the form a cold reader actually acts on.

- `DEV_NOTES.md` opens with a `READ THIS FIRST` block of named fields: branch + tip SHA, merged to main?, pushed/deployed?, test-suite counts, and the one thing blocking progress. Fields, not prose.
- Then an `Only a human can do` section: live checks needing real logins, taste calls, open rulings awaiting a decision (name them, or the next thread silently re-decides them) — or the literal word `none`. Completed work is history; this section is the handoff.
- Any merged / pushed / deployed claim needs git evidence gathered now (`git log`, `git merge-base --is-ancestor`, `git status -sb` for unpushed commits) — never memory or commit messages. A fresh context cannot see local-only commits; an unpushed one simply vanishes from its view.
- Name any dirty files that are not this thread's work (another agent's in-progress edits) so the next thread does not commit them by mistake.
- Cold-readable, not maximal: on a quiet session the block is five short lines and `none`. If every pass grows verbose, this has overshot.
