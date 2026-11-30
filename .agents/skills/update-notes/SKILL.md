---
name: update-notes
description: Refresh project continuity notes when asked or when the user invokes $update-notes. This is a manual notes pass, not a compaction or startup workflow.
---

# Update Notes

Work in the current project. Read its instructions and existing notes before editing. Use its existing locations and formats, including `memory/` if it keeps notes there. Use the names below as defaults when no equivalents exist; only create a file if there is something useful to record.

Get the local date before writing: `Get-Date -Format yyyy-MM-dd` in PowerShell or `date +%Y-%m-%d` on macOS/Linux. Use that date for new stamps.

## Notes

- **DEV_NOTES.md:** Current state only. Add or refresh `_Last updated: <date>_`. Correct or remove superseded claims; label material facts you cannot verify. Record architecture, active work, decisions and why, gotchas, key files, and build/run/test commands as relevant.
- **CHANGELOG.md:** Record what actually changed and how it was verified, using the existing release format or a dated entry at the top. Preserve earlier entries.
- **LESSONS.md:** Keep durable gotchas. For a non-trivial resolved issue, add a dated entry with symptom, root cause, fix, and prevention. Queue genuinely reusable lessons under `PROMOTION CANDIDATES`; do not publish them to shared memory as part of this pass. After a later, authorized promotion, remove the candidate and record where it landed in the changelog.
- **TODO.md:** Keep open work actionable. Update or retire completed and obsolete items according to project convention. Give new items a date, concrete next step, and any blocker.

Update adjacent docs only when they contain a verified in-scope claim that changed. Do not record secrets, transcript dumps, or personal details. Distinguish verified facts from unverified claims and prescriptive next steps.

## Handoff

At the top of the current-state notes, keep a short `READ THIS FIRST` block: branch and tip, integration status, push/deploy status, tests actually run and their results, and the next step or blocker. Mark fields unknown or not applicable rather than guessing. Use current Git evidence for branch, tip, and integration claims; local Git alone cannot prove remote or deployment status. Identify unrelated dirty files so the next session leaves them alone. Add an `Only a human can do` section with pending decisions or checks requiring a person, or `none`.

Make the handoff usable without this conversation. Do not commit, push, deploy, or change hook configuration as part of a notes-only request. Finish with a brief summary of what you updated and any important gaps.
