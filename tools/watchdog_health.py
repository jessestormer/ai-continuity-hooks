#!/usr/bin/env python3
"""Did the watchdog actually fire BEFORE each compaction? Answer it from the ledgers.

Run:  python tools/watchdog_health.py            (last 30 days)
      python tools/watchdog_health.py 7          (last 7 days)

Run it from the project whose state you want to inspect: state is per-project
(`<cwd>/.claude/state`) unless CONTINUITY_WATCHDOG_ROOT points the watchdog at a
shared root, in which case this reads the same shared state the hook writes.

Two questions, one command:

  1. What threshold is live right now, and WHICH branch produced it -- a vendor
     token budget, self-calibration, or the fixed fallback? A system quietly
     running its fallback forever looks identical to one that is working, so the
     branch is the part worth printing.
  2. Was each auto-compaction CAUGHT (a watchdog fire preceded it) or MISSED
     (context filled and no notes pass was ever forced)? MISSED is the exact
     failure this project exists to prevent, and the evidence for it already sits
     in the ledgers -- this just surfaces it instead of leaving it to an
     investigation.
"""
import datetime
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "hooks"))
import continuity_watchdog as h  # noqa: E402

# The hook resolves STATE_DIR inside main() from the session payload; standalone
# we resolve it the same way: the configured root if there is one, else the
# current project.
_BASE = os.path.abspath(h.WATCHDOG_ROOT) if h.WATCHDOG_ROOT else os.path.abspath(os.getcwd())
h.STATE_DIR = os.path.join(_BASE, ".claude", "state")


def _rows(path):
    out = []
    if not os.path.exists(path):
        return out
    with io.open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except Exception:
                continue
    return out


def _when(rec):
    try:
        return datetime.datetime.fromisoformat(rec.get("ts", ""))
    except Exception:
        return None


def main():
    days = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 30
    cutoff = datetime.datetime.now() - datetime.timedelta(days=days)

    print("STATE_DIR: %s" % h.STATE_DIR)
    print("window:    last %d days\n" % days)

    # --- live thresholds, and WHICH branch produced them -------------------
    print("LIVE THRESHOLDS")
    budget = h._vendor_compact_budget()
    for window, label in ((1_000_000, "1M"), (200_000, "200k")):
        pts = h._recent_auto_points(window, "claude")
        need = h._autocal_min_samples("claude")
        est = h.compaction_estimate(window, "claude")
        thresh = h.watchdog_tokens("", window, "claude")
        fixed = int(window * h.watchdog_pct(window))
        if budget and budget < window:
            src = "vendor budget (CLAUDE_CODE_AUTO_COMPACT_WINDOW=%s)" % budget
        elif est is not None:
            src = "CALIBRATED from %d observations" % len(pts)
        else:
            src = ("FIXED FALLBACK -- only %d/%d observations, calibration is asleep"
                   % (len(pts), need))
        print("  %-5s %s tokens (%.1f%% of window)   fixed would be %s" %
              (label, format(thresh, ","), 100.0 * thresh / window, format(fixed, ",")))
        print("        source: %s" % src)
    print()

    # --- did each compaction get caught? ----------------------------------
    fires = [r for r in _rows(os.path.join(h.STATE_DIR, "watchdog_fires.log")) if _when(r)]
    caught = missed = 0
    print("COMPACTIONS (auto only -- a manual /compact is deliberately not logged)")
    for runtime in ("claude", "codex"):
        comps = [r for r in _rows(h._compaction_log_path(runtime))
                 if r.get("trigger") == "auto" and _when(r)]
        comps.sort(key=_when)
        shown = 0
        for c in comps:
            ct = _when(c)
            sid = c.get("session_id")
            cu = c.get("used_tokens", 0)
            if ct < cutoff:
                continue
            shown += 1
            # A fire counts only if it fired at or BELOW the level this compaction
            # reached. Anything higher belonged to an earlier fill cycle -- long
            # sessions compact many times, and manual compactions are deliberately
            # unlogged, so cycles cannot be bounded by ledger rows alone. The token
            # comparison is the one signal that stays true regardless. An earlier
            # naive version matched any prior fire in the same session and produced
            # impossible negative runway.
            window = [f for f in fires
                      if f.get("session_id") == sid
                      and _when(f) <= ct
                      and f.get("used_tokens", 0) <= cu]
            if window:
                f = window[-1]
                caught += 1
                verdict = "CAUGHT  (fired at %s, %s runway)" % (
                    format(f.get("used_tokens", 0), ","),
                    format(cu - f.get("used_tokens", 0), ","))
            else:
                missed += 1
                verdict = "MISSED  <-- no notes pass was forced"
            print("  %-7s %s  compacted at %-10s  %s" %
                  (runtime, c.get("ts", "")[:16], format(cu, ","), verdict))
        if not shown:
            print("  %-7s none in window" % runtime)
    total = caught + missed
    print()
    if total:
        print("VERDICT: %d/%d caught (%.0f%%)%s" % (
            caught, total, 100.0 * caught / total,
            "" if not missed else "  -- %d MISSED" % missed))
    else:
        print("VERDICT: no auto-compactions in this window yet -- nothing to judge.")


if __name__ == "__main__":
    main()
