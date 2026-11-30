import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import uuid
from datetime import datetime, timedelta
from pathlib import Path

WATCHDOG_ENV_KEYS = (
    "NOTES_WATCHDOG_AUTOCAL",
    "NOTES_WATCHDOG_PCT",
    "NOTES_WATCHDOG_TOKENS",
    "NOTES_WATCHDOG_REARM_PCT",
    "NOTES_WATCHDOG_REARM_TOKENS",
    "CLAUDE_CODE_AUTO_COMPACT_WINDOW",
)

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "hooks" / "continuity_watchdog.py"
spec = importlib.util.spec_from_file_location("continuity_watchdog", HOOK)
watchdog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(watchdog)


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row) + "\n")


@contextlib.contextmanager
def temp_dir():
    base = Path(os.environ.get("AI_CONTINUITY_TEST_TMP") or tempfile.gettempdir())
    base.mkdir(parents=True, exist_ok=True)
    path = base / ("ai-continuity-test-" + uuid.uuid4().hex)
    path.mkdir()
    try:
        yield str(path)
    finally:
        shutil.rmtree(path, ignore_errors=True)


class DualRuntimeBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.old_state_dir = watchdog.STATE_DIR
        self.old_watchdog_root = watchdog.WATCHDOG_ROOT
        self.old_env = {key: os.environ.get(key) for key in WATCHDOG_ENV_KEYS}
        for key in WATCHDOG_ENV_KEYS:
            os.environ.pop(key, None)

    def tearDown(self):
        watchdog.STATE_DIR = self.old_state_dir
        watchdog.WATCHDOG_ROOT = self.old_watchdog_root
        for key, value in self.old_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def test_codex_classifier_uses_codex_specific_signals_only(self):
        self.assertFalse(watchdog._is_codex_payload({"model": "gpt-5.5"}))
        self.assertFalse(watchdog._is_codex_payload({"transcript_path": "C:/tmp/claude.jsonl", "model": "gpt-5.5"}))
        self.assertTrue(watchdog._is_codex_payload({"transcript_path": "C:/Users/me/.codex/sessions/abc.jsonl"}))

        with temp_dir() as tmp:
            transcript = Path(tmp) / "not-in-codex.jsonl"
            write_jsonl(transcript, [
                {
                    "type": "event_msg",
                    "payload": {
                        "type": "token_count",
                        "info": {
                            "last_token_usage": {"input_tokens": 10, "output_tokens": 5},
                            "model_context_window": 258400,
                        },
                    },
                }
            ])
            self.assertTrue(watchdog._is_codex_payload({"transcript_path": str(transcript)}))

    def test_usage_summary_reads_codex_token_count_window(self):
        with temp_dir() as tmp:
            transcript = Path(tmp) / ".codex" / "sessions" / "session.jsonl"
            write_jsonl(transcript, [
                {
                    "type": "event_msg",
                    "payload": {
                        "type": "token_count",
                        "info": {
                            "last_token_usage": {
                                "input_tokens": 1000,
                                "output_tokens": 250,
                                "total_tokens": 1250,
                            },
                            "total_token_usage": {"total_tokens": 99000},
                            "model_context_window": 258400,
                        },
                    },
                }
            ])

            used, peak, model, window = watchdog._usage_summary(str(transcript), "gpt-5.5")

            self.assertEqual(used, 1250)
            self.assertEqual(peak, 1250)
            self.assertEqual(model, "gpt-5.5")
            self.assertEqual(window, 258400)
            with transcript.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({"payload": {"type": "token_count", "info": {
                    "total_token_usage": {"total_tokens": 9999999},
                }}}) + "\n")
            self.assertEqual(watchdog._usage_summary(str(transcript), "gpt-5.5"),
                             (None, None, "gpt-5.5", None))

    def test_codex_and_claude_ledgers_are_physically_separate(self):
        with temp_dir() as tmp:
            watchdog.STATE_DIR = tmp
            now = datetime.now().isoformat(timespec="seconds")
            for used in (220000, 230000, 240000):
                watchdog._log_compaction({
                    "ts": now,
                    "trigger": "auto",
                    "runtime": "codex",
                    "used_tokens": used,
                    "window": 258400,
                })
            watchdog._log_compaction({
                "ts": now,
                "trigger": "auto",
                "runtime": "claude",
                "used_tokens": 900000,
                "window": 1000000,
                "model": "opus",
            })

            codex_log = Path(watchdog._compaction_log_path("codex"))
            claude_log = Path(watchdog._compaction_log_path("claude"))

            self.assertEqual(codex_log.name, "compaction_log.codex.jsonl")
            self.assertEqual(claude_log.name, "compaction_log.jsonl")
            self.assertTrue(codex_log.exists())
            self.assertTrue(claude_log.exists())
            self.assertEqual(watchdog._recent_auto_points(258400, "codex"), [220000, 230000, 240000])
            self.assertEqual(watchdog._recent_auto_points(200000, "codex"), [])

    def test_codex_precompact_writes_snapshot_and_codex_ledger_only(self):
        with temp_dir() as tmp:
            project = Path(tmp) / "project"
            state = Path(tmp) / "state"
            watchdog.STATE_DIR = str(state)
            watchdog.WATCHDOG_ROOT = ""
            transcript = project / ".codex" / "sessions" / "session.jsonl"
            write_jsonl(transcript, [
                {
                    "timestamp": "2026-07-01T12:00:00",
                    "type": "event_msg",
                    "payload": {"type": "user_message", "message": "Please keep my notes safe."},
                },
                {
                    "timestamp": "2026-07-01T12:00:01",
                    "type": "event_msg",
                    "payload": {"type": "agent_message", "message": "I will write the snapshot."},
                },
                {
                    "timestamp": "2026-07-01T12:00:02",
                    "type": "event_msg",
                    "payload": {
                        "type": "token_count",
                        "info": {
                            "last_token_usage": {"input_tokens": 1000, "output_tokens": 250},
                            "model_context_window": 258400,
                        },
                    },
                },
            ])
            payload = {
                "hook_event_name": "PreCompact",
                "trigger": "auto",
                "session_id": "sess-1",
                "turn_id": "turn-2",
                "cwd": str(project),
                "model": "gpt-5.5",
                "transcript_path": str(transcript),
            }

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                watchdog.handle_precompact(payload)
                watchdog.handle_precompact({**payload, "trigger": "manual", "turn_id": "turn-3"})
            self.assertEqual(buf.getvalue(), "")

            latest = project / ".codex" / "continuity" / "latest.md"
            self.assertTrue(latest.exists())
            body = latest.read_text(encoding="utf-8")
            self.assertIn("# Codex Continuity Snapshot", body)
            self.assertIn("Please keep my notes safe.", body)
            self.assertNotIn("Resume Checklist", body)
            entries = (state / "compaction_log.codex.jsonl").read_text(encoding="utf-8").splitlines()
            self.assertEqual([json.loads(entry)["trigger"] for entry in entries], ["auto"])
            self.assertFalse((state / "compaction_log.jsonl").exists())
            self.assertFalse(Path(watchdog._pending_flag_path("sess-1")).exists())


    def test_codex_legacy_stop_and_session_start_do_not_emit_or_consume_state(self):
        with temp_dir() as tmp:
            project = Path(tmp) / "project"
            state = Path(tmp) / "state"
            watchdog.STATE_DIR = str(state)
            watchdog.WATCHDOG_ROOT = ""
            transcript = project / "custom-session.jsonl"
            write_jsonl(transcript, [
                {
                    "type": "event_msg",
                    "payload": {
                        "type": "token_count",
                        "info": {
                            "last_token_usage": {"input_tokens": 199000, "output_tokens": 1000},
                            "model_context_window": 258400,
                        },
                    },
                },
                {"type": "response_item", "payload": {"type": "message", "content": "a" * 300_000}},
            ])
            os.environ["NOTES_WATCHDOG_TOKENS"] = "150000"
            payload = {
                "hook_event_name": "Stop",
                "session_id": "stop-1",
                "cwd": str(project),
                "model": "gpt-5.5",
                "transcript_path": str(transcript),
            }

            buf = io.StringIO()
            state.mkdir()
            flag = Path(watchdog._pending_flag_path("stop-1"))
            flag.touch()
            with contextlib.redirect_stdout(buf):
                watchdog.handle_stop(payload)
                watchdog.handle_session_start({**payload, "source": "compact"})
            self.assertEqual(buf.getvalue(), "")
            self.assertEqual(list(state.iterdir()), [flag])

    def test_explicit_codex_cli_uses_passive_capture_without_transcript_signals(self):
        with temp_dir() as tmp:
            payload = {"hook_event_name": "PreCompact", "trigger": "manual",
                       "session_id": "custom", "cwd": tmp, "transcript_path": "missing.jsonl"}
            env = {**os.environ, "CONTINUITY_WATCHDOG_ROOT": ""}
            result = subprocess.run([sys.executable, str(HOOK), "--codex"], env=env,
                                    input=json.dumps(payload), capture_output=True, text=True, check=True)
            self.assertEqual(result.stdout, "")
            self.assertTrue((Path(tmp) / ".codex" / "continuity" / "latest.md").is_file())
            self.assertFalse((Path(tmp) / ".claude" / "state").exists())

    def test_codex_snapshot_prefers_recent_messages_and_omits_tool_arguments(self):
        with temp_dir() as tmp:
            transcript = Path(tmp) / "session.jsonl"
            messages = [{"type": "event_msg", "payload": {
                "type": "user_message", "message": f"message-{i:02d} " + "a" * 6000,
            }} for i in range(10)]
            write_jsonl(transcript, messages + [{"type": "response_item", "payload": {
                "type": "function_call", "name": "example_tool", "arguments": "omit-this",
            }}])
            path = watchdog._write_codex_precompact_snapshot({"cwd": tmp, "transcript_path": str(transcript)})
            body = Path(path).read_text(encoding="utf-8")
            self.assertLessEqual(len(body), watchdog.CODEX_SNAPSHOT_TEXT_LIMIT)
            self.assertNotIn("message-01", body)
            self.assertLess(body.index("message-09"), body.index("message-02"))
            self.assertIn("example_tool", body)
            self.assertNotIn("omit-this", body)

    def test_codex_snapshot_does_not_overwrite_link_target(self):
        with temp_dir() as tmp:
            target = Path(tmp) / "other-file"
            target.write_text("leave intact", encoding="utf-8")
            latest = Path(tmp) / ".codex" / "continuity" / "latest.md"
            latest.parent.mkdir(parents=True)
            try:
                os.link(target, latest)
            except OSError:
                self.skipTest("hard links unavailable on test volume")
            watchdog._write_codex_precompact_snapshot({"cwd": tmp})
            self.assertEqual(target.read_text(encoding="utf-8"), "leave intact")
            self.assertIn("Codex Continuity Snapshot", latest.read_text(encoding="utf-8"))

    def test_claude_manual_does_not_calibrate_and_recovery_is_one_shot(self):
        with temp_dir() as tmp:
            watchdog.STATE_DIR = tmp
            payload = {"cwd": tmp, "session_id": "claude", "trigger": "manual"}
            with contextlib.redirect_stdout(io.StringIO()) as buf:
                watchdog.handle_precompact(payload)
            self.assertIn("Manual compaction", json.loads(buf.getvalue())["systemMessage"])
            self.assertFalse(Path(watchdog._compaction_log_path()).exists())
            with contextlib.redirect_stdout(io.StringIO()) as buf:
                watchdog.handle_session_start({**payload, "source": "compact", "session_id": "other"})
                watchdog.handle_session_start({**payload, "source": "compact"})
                watchdog.handle_session_start({**payload, "source": "resume"})
            context = json.loads(buf.getvalue())["hookSpecificOutput"]["additionalContext"]
            self.assertIn("newest user instruction", context)
            self.assertIn("READ THIS FIRST", context)
            self.assertLess(len(context), 500)
            self.assertNotIn("CHANGELOG.md", context)

    def test_claude_calibration_stays_below_configured_budget_and_can_fire(self):
        with temp_dir() as tmp:
            watchdog.STATE_DIR = tmp
            self.assertEqual(watchdog.watchdog_tokens("opus"), 880000)
            for used in (740000, 920000):
                watchdog._log_compaction({"ts": (datetime.now() - timedelta(days=25)).isoformat(),
                                          "trigger": "auto", "runtime": "claude",
                                          "used_tokens": used, "window": 1000000})
            self.assertEqual(watchdog.watchdog_tokens("opus"), 690000)
            os.environ["CLAUDE_CODE_AUTO_COMPACT_WINDOW"] = "300000"
            self.assertEqual(watchdog.watchdog_tokens("opus"), 250000)
            os.environ["CLAUDE_CODE_AUTO_COMPACT_WINDOW"] = "300k"
            self.assertEqual(watchdog.watchdog_tokens("opus"), 250000)
            self.assertEqual(watchdog.watchdog_tokens("gpt", 258400, "codex"), 206720)
            transcript = Path(tmp) / "claude.jsonl"
            payload = {"cwd": tmp, "session_id": "claude", "transcript_path": str(transcript)}
            with contextlib.redirect_stdout(io.StringIO()) as buf:
                for used in (251000, 252000, 90000, 251000):
                    write_jsonl(transcript, [{"message": {"model": "opus", "usage": {"input_tokens": used}}}])
                    watchdog.handle_stop(payload)
            warnings = [json.loads(line) for line in buf.getvalue().splitlines()]
            self.assertEqual([warning["decision"] for warning in warnings], ["block", "block"])
            self.assertIn("configured auto-compaction budget", warnings[0]["reason"])
            with contextlib.redirect_stdout(io.StringIO()) as buf:
                watchdog.handle_precompact({**payload, "trigger": "auto"})
                watchdog.handle_session_start({**payload, "source": "compact"})
                # The first Stop after compaction may already exceed the threshold.
                watchdog.handle_stop(payload)
            self.assertEqual(json.loads(buf.getvalue().splitlines()[-1])["decision"], "block")

if __name__ == "__main__":
    unittest.main()
