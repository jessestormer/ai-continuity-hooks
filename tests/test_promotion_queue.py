"""Tests for the PROMOTION CANDIDATES pending-detection.

Why this file exists: the naive check is `bool(section_text.strip())`, which
treats a POLITELY CLEARED queue as a full one. Two shapes hit it for real: a
bullet list rewritten to say where each item had landed, under an italic "none
remain open"; and a section holding the literal text "— EMPTY (all cleared
<date>)". Both nagged at every session start with nothing left to do, which
trains the reader to ignore the notice.

The tests below pin both directions: a cleared queue must go quiet, and a queue
with live work must still nag.

Run: python tests/test_promotion_queue.py
"""

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "hooks" / "continuity_watchdog.py"
spec = importlib.util.spec_from_file_location("continuity_watchdog", HOOK)
watchdog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(watchdog)

_promotion_queue_is_pending = watchdog._promotion_queue_is_pending
_strip_html_comments = watchdog._strip_html_comments
_is_list_item = watchdog._is_list_item

FAILURES = []


def check(label, got, want):
    if got != want:
        FAILURES.append("%s: got %r, want %r" % (label, got, want))


# ---------------------------------------------------------------- quiet cases

check("truly empty", _promotion_queue_is_pending(""), False)
check("whitespace only", _promotion_queue_is_pending("\n\n   \n"), False)

# Bullets, but a done-marker line above them: a receipt, not a queue.
check("receipt: bullets under a 'none remain open' line", _promotion_queue_is_pending("""
_All four 2026-07-28 candidates PROMOTED (see below) — none remain open._

- entry-point reachability in a multi-file build -> folded into
  `docs/skills/extracting-modules-from-a-monolith.md`
- regex is not a sound free-variable detector -> `js-unbound-name-check-with-tsc.md`
"""), False)

check("receipt: EMPTY marker as prose",
      _promotion_queue_is_pending("\n— EMPTY (all cleared 2026-07-24)\n"), False)

check("keep-empty note lives in an HTML comment", _promotion_queue_is_pending("""
<!-- Leave this queue literally empty once a batch is promoted; log promotions
     in CHANGELOG.md instead. Last cleared: 2026-07-28. -->
"""), False)

check("unterminated HTML comment does not resurrect the queue",
      _promotion_queue_is_pending("<!-- oops never closed\n- a real looking item\n"), False)

check("all items checked off", _promotion_queue_is_pending("""
- [x] promoted the AO world-unit rule
- [x] promoted the tsc unbound-name gate
"""), False)

check("all items struck through",
      _promotion_queue_is_pending("- ~~promoted already~~\n* ~~and this one~~\n"), False)

check("prose receipt with no list at all",
      _promotion_queue_is_pending("\nAll candidates were promoted on 2026-07-28.\n"), False)

# --------------------------------------------------------------- nagging cases

check("one live bullet", _promotion_queue_is_pending("\n- a reusable Three.js gotcha\n"), True)

check("live bullet beside a checked one", _promotion_queue_is_pending("""
- [x] already promoted
- still needs promoting
"""), True)

check("ordered list items", _promotion_queue_is_pending("\n1. first candidate\n2) second candidate\n"), True)

check("indented bullet (<=3 spaces) still counts",
      _promotion_queue_is_pending("\n   - nested-ish but real\n"), True)

check("intro prose above live items does not silence them", _promotion_queue_is_pending("""
_Captured 2026-07-17 under compaction pressure. These generalize beyond this project:_

- the async-write ownership rule
- the OrbitControls camera-home rule
"""), True)

# A done-marker must only count as a STATUS line, never as an item's content —
# otherwise one candidate that happens to discuss clearing a cache goes silent.
check("done-word inside a live item does not silence the queue",
      _promotion_queue_is_pending("\n- how to tell when a build cache is cleared safely\n"), True)

check("done-word inside one of several live items",
      _promotion_queue_is_pending("- first real item\n- the empty-state UI pattern\n"), True)

# ------------------------------------------------------------------ unit bits

check("comment stripper keeps surrounding text",
      _strip_html_comments("a<!--x-->b"), "ab")
check("comment stripper handles multiline",
      _strip_html_comments("a<!--\nx\n-->b"), "ab")
check("list item: bullet", _is_list_item("- x"), True)
check("list item: ordered dot", _is_list_item("1. x"), True)
check("list item: ordered paren", _is_list_item("2) x"), True)
check("list item: over-indented is not an item", _is_list_item("     - x"), False)
check("list item: em-dash prose is not an item", _is_list_item("— EMPTY (all cleared)"), False)
check("list item: plain prose", _is_list_item("All promoted."), False)

# ----------------------------------------------------------------------- report

if FAILURES:
    print("FAILED (%d):" % len(FAILURES))
    for f in FAILURES:
        print("  -", f)
    sys.exit(1)
print("promotion-queue detection: all checks passed")
