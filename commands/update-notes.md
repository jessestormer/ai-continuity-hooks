---
description: Bring this project's continuity notes (DEV_NOTES / CHANGELOG / LESSONS / TODO) fully up to date on demand — the same pass the continuity watchdog forces automatically.
---

You've been asked to bring this project's **session-continuity notes** fully up to date — the same pass the continuity watchdog forces automatically when context fills, run now on demand.

FIRST, get TODAY's real date: run `date +%Y-%m-%d` (macOS/Linux) or `Get-Date -Format yyyy-MM-dd` (Windows PowerShell) and use that exact value for every stamp below. Do NOT trust your own sense of the date — it drifts, especially after a compaction.

In the CURRENT project folder (project root AND any `memory/` subfolder — match where these files already live; create them if missing). These docs have DIFFERENT jobs; keeping them distinct is what stops OLD notes from bleeding into what reads as "current state":

- **DEV_NOTES.md = CURRENT STATE ONLY** — a LIVING doc you OVERWRITE in place. Put `_Last updated: <date>_` at the top. BEFORE adding anything, RE-READ what's there and DELETE or CORRECT every line that is no longer true — never leave a stale "current state" sitting beside the new one. This file is NOT an archive: if a superseded fact is worth keeping, move it to CHANGELOG. Cover architecture, what's in progress, key decisions + WHY, gotchas, the file/module map, and how to build/run/test. If you can't verify an existing line, mark it `[stale? unverified <date>]` rather than letting it read as fact.
- **CHANGELOG.md = DATED HISTORY** — append-only, newest on top. Add a `## <date>` entry for what actually changed this session (files, behavior, IDs, config). This is WHERE old state belongs, so it stops contaminating DEV_NOTES.
- **LESSONS.md = ACCUMULATED GOTCHAS** — append-only, NEVER pruned (a growing knowledge base, separate from CHANGELOG). If a non-trivial bug was resolved this session, add a dated entry: `## [<date>] <short title>`, then `Symptom:` / `Root cause:` / `Fix:` / `Prevent:`. This is what lets a future session avoid re-hitting the same bug and trace "X broke Y" causation.
- **TODO.md = OPEN ITEMS ONLY** — stamp new items `(<date>)`; check off or DELETE anything now done or obsolete; give the precise next step + blockers, actionable cold.
- Any other notes that drifted (README, relevant `memory/` files).

EVIDENCE DISCIPLINE: write only what you can stand behind. State facts, not guesses; if a claim is unverified, label it as such rather than letting it read as confirmed. Write so a brand-new person — or a fresh Claude with zero memory of this conversation — could resume tomorrow and know EXACTLY what is true NOW. Branch/deploy status claims (what's merged, shipped, or parked) require `git log` / `git merge-base --is-ancestor` evidence — notes and commit messages record intent at write-time and go stale as branches move.

**HANDOFF SHAPE (required — this is what a cold reader actually acts on; the standard above is the goal, this is the form).** Every pass is a cold handoff — write as if the context is about to wipe, because that is what this whole system is for.
- **`DEV_NOTES.md` opens with a `READ THIS FIRST` block of named fields:** branch + tip SHA · merged to main? · pushed/deployed? · test-suite counts · the ONE thing blocking progress. Fields, not prose — a fresh session gets the state in ten seconds.
- **Then an `Only a human can do` section:** live checks needing real logins, taste calls, open rulings awaiting a decision (name them, or the next session silently re-decides them) — or the literal word `none`. Completed work is history; THIS is the handoff.
- **Git evidence gathered NOW** for any merged / pushed / deployed claim, including `git status -sb` for unpushed commits — a fresh context cannot see local-only commits; an unpushed one simply vanishes from its view.
- **Name dirty files that are NOT this session's work** (another chat's or another agent's in-progress edits) so the next session doesn't "helpfully" commit them.
- **Cold-readable, NOT maximal:** on a quiet session the block is five short lines and `none`. If every pass grows verbose, this has overshot.

When the notes are complete and saved, give a one-line summary of what you updated.
