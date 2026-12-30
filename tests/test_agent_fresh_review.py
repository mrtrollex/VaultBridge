"""One real Git handoff plus isolated review decisions. No live Codex, services or network."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import Mock, patch
from uuid import uuid4

from scripts import agent_check, agent_finish, agent_fresh_review, agent_review


class FreshReviewTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(redirect_stdout(StringIO()))
        self.errors = self.enterContext(redirect_stderr(StringIO()))
        self.output = self.root / ".agent"
        self.output.mkdir()
        self.args = ["--task", "Update the documentation."]

    def launch(self, reviewer, *args):
        return agent_fresh_review.main([*self.args, *args], root=self.root, reviewer=reviewer)

    def finish_fixture(self, filename, content, check_runner):
        def runner(command, root):
            if Path(command[1]).name == "agent_check.py":
                return agent_check.main(command[2:], runner=check_runner)
            return agent_review.main(command[2:], root=root)

        self.enterContext(patch.object(agent_check, "REPOSITORY_ROOT", self.root))
        (self.root / ".gitignore").write_text(".agent/\n", encoding="utf-8")
        for args in [
            ["init", "-b", "main"], ["add", "."],
            ["-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-m", "base"],
        ]:
            subprocess.run(["git", *args], cwd=self.root, capture_output=True, check=True)
        doc = self.root / filename
        doc.write_text(content, encoding="utf-8")
        self.assertEqual(agent_finish.main(self.args, root=self.root, runner=runner), 0)
        self.runner = runner
        return doc

    def test_equivalent_task_whitespace_does_not_restart_review(self):
        self.finish_fixture("README.md", "Example.\n", lambda check: self.fail(check.key))
        reviewer = Mock(side_effect=["Finding\nFIXES REQUIRED", "APPROVE"])
        self.assertEqual(self.launch(reviewer), 1)
        self.args[1] += " \t\n"
        self.assertEqual(self.launch(reviewer), 2)
        reviewer.assert_called_once()

    def test_recheck_requires_changed_source_not_just_a_new_run(self):
        doc = self.finish_fixture("README.md", "Example.\n", lambda check: self.fail(check.key))
        reviewer = Mock(side_effect=["Finding\nFIXES REQUIRED", "APPROVE"])
        self.assertEqual(self.launch(reviewer), 1)
        previous = next(self.output.glob("review-*.md")).relative_to(self.root).as_posix()
        self.assertEqual(agent_finish.main(self.args, root=self.root, runner=self.runner), 0)
        self.assertEqual(self.launch(reviewer, "--re-review", previous), 2)
        reviewer.assert_called_once()
        doc.write_text("Corrected.\n", encoding="utf-8")
        self.assertEqual(agent_finish.main(self.args, root=self.root, runner=self.runner), 0)
        self.assertEqual(self.launch(reviewer, "--re-review", previous), 0)
        self.assertIn(previous, reviewer.call_args.args[1])

    def test_real_handoff_requires_execution_of_selected_checks(self):
        self.finish_fixture("new.py", "value = 1\n", lambda check: 0)
        reviewer = Mock()
        self.assertEqual(self.launch(reviewer, "--preview"), 0)
        self.assertIn(b"+value = 1", (self.output / "review_packet.md").read_bytes())
        validation = self.output / "validation-results.json"
        report = json.loads(validation.read_bytes())
        report["checks"][0]["launch_attempted"] = False
        validation.write_text(json.dumps(report), encoding="utf-8")
        self.assertEqual(self.launch(reviewer, "--preview"), 2)
        reviewer.assert_not_called()

    def test_real_handoff_rejects_changes_to_packet_task_or_untracked_files(self):
        doc = self.finish_fixture("README.md", "New text.\n", lambda check: self.fail(check.key))
        reviewer = Mock()
        self.assertEqual(self.launch(reviewer, "--preview"), 0)
        packet = self.output / "review_packet.md"
        original = packet.read_bytes()
        packet.write_bytes(b"Stale")
        self.assertEqual(self.launch(reviewer), 2)
        packet.write_bytes(original)
        self.args[1] = "Different task."
        self.assertEqual(self.launch(reviewer), 2)
        self.args[1] = "Update the documentation."
        doc.write_text("Changed.\n", encoding="utf-8")
        self.assertEqual(self.launch(reviewer), 2)
        reviewer.assert_not_called()

    def handoff(self, revision=0, key="abc"):
        run = str(uuid4())
        source = {"head": "a" * 40, "git_visible_delta_sha256": f"{revision:064x}", "raw_tracked_sha256": "b" * 64}
        report = {"run_id": run, "overall_outcome": "PASS", "source_before": source, "source_after": source}
        return key, run, json.dumps(report).encode(), b"packet"

    def mocked_handoff(self):
        mock = self.enterContext(patch.object(agent_fresh_review, "snapshot"))
        mock.return_value = self.handoff()
        return mock

    def test_approval_and_no_duplicate(self):
        self.mocked_handoff()
        reviewer = Mock(return_value="OK\nAPPROVE\n")
        self.assertEqual(self.launch(reviewer), 0)
        self.assertEqual(self.launch(reviewer), 2)
        reviewer.assert_called_once()
        self.assertIn(".agent/review_packet.md", reviewer.call_args.args[1])
        self.assertEqual(next(self.output.glob("review-*.md")).read_text(encoding="utf-8"), "OK\nAPPROVE\n")

    def test_malformed_or_failed_review_is_incomplete(self):
        self.mocked_handoff()
        for result in ["", "APPROVE\nFIXES REQUIRED", "looks fine", "APPROVE\nmore"]:
            self.assertEqual(self.launch(Mock(return_value=result)), 2)
        self.assertEqual(self.launch(Mock(side_effect=subprocess.CalledProcessError(1, ["codex"]))), 2)
        self.assertFalse(list(self.output.glob("review-*.md")))

    def test_incomplete_review_explains_the_blocker_without_a_verdict(self):
        self.mocked_handoff()
        reason = "The checkout was not readable."
        self.assertEqual(self.launch(Mock(return_value=reason)), 2)
        self.assertIn(reason, self.errors.getvalue())
        self.assertFalse(list(self.output.glob("review-*.md")))

    def test_broken_output_preserves_process_exit_status(self):
        # Exercise real pipes and interpreter shutdown, including buffered writes.
        child = """
import sys
from pathlib import Path
from unittest.mock import patch
from scripts import agent_fresh_review as review

root, stream, result = sys.argv[1:]
review.snapshot = lambda *_: ("key", "run", b"{}", b"packet")
if result == "write failure":
    patch.object(Path, "hardlink_to", side_effect=OSError("cannot publish")).start()
    result = "APPROVE"

def reviewer(root, prompt):
    if stream == "stderr":
        (root / ".agent/fresh-review.lock/busy").touch()  # Force a cleanup warning.
    return result

raise SystemExit(review.main(["--task", "test"], root=Path(root), reviewer=reviewer))
"""
        cases = [
            ("stdout", "APPROVE", 0), ("stdout", "FIXES REQUIRED", 1),
            ("stderr", "APPROVE", 0), ("stderr", "FIXES REQUIRED", 1),
            ("stderr", "incomplete", 2), ("stderr", "write failure", 2),
        ]
        for flags in ([], ["-u"]):
            for stream, result, expected in cases:
                with self.subTest(stream=stream, result=result, flags=flags):
                    root = Path(tempfile.mkdtemp(dir=self.root))
                    (root / ".agent").mkdir()
                    reader, writer = os.pipe()
                    os.close(reader)
                    with os.fdopen(writer, "wb") as broken:
                        outputs = {"stdout": subprocess.PIPE, "stderr": subprocess.PIPE, stream: broken}
                        proc = subprocess.run(
                            [sys.executable, "-E", "-B", *flags, "-c", child, str(root), stream, result],
                            cwd=agent_fresh_review.ROOT, **outputs,
                        )
                    reports = [p.read_bytes() for p in (root / ".agent").glob("review-*.md")]
                    self.assertEqual(reports, [] if expected == 2 else [result.encode() + b"\n"])
                    self.assertEqual(proc.returncode, expected, proc.stderr)
                    if stream == "stderr" and expected != 2:
                        self.assertIn(result.encode(), proc.stdout)

    def test_failed_write_leaves_no_report_and_can_be_retried(self):
        self.mocked_handoff()
        reviewer = Mock(return_value="APPROVE")
        original_open = Path.open

        def partial_write(path, mode="r", *args, **kwargs):
            stream = original_open(path, mode, *args, **kwargs)
            if "x" in mode or "w" in mode:
                with stream:
                    stream.write(b"A" if "b" in mode else "A")
                raise OSError("disk full")
            return stream

        with patch.object(Path, "open", partial_write):
            self.assertEqual(self.launch(reviewer), 2)
        self.assertFalse(list(self.output.glob("review-*.md")))
        self.assertEqual(self.launch(reviewer), 0)

    def test_interrupted_publication_preserves_validation_for_retry(self):
        mock = self.mocked_handoff()
        reviewer = Mock(return_value="Finding\nFIXES REQUIRED")
        link = Path.hardlink_to

        def fail_final_link(path, target):
            if path.suffix == ".md":
                raise OSError("publication interrupted")
            return link(path, target)

        with patch.object(Path, "hardlink_to", fail_final_link):
            self.assertEqual(self.launch(reviewer), 2)
        self.assertFalse(list(self.output.glob("review-*.md")))
        validation = next(self.output.glob("review-*.json"))
        self.assertEqual(validation.read_bytes(), mock.return_value[2])
        self.assertEqual(self.launch(reviewer), 1)
        previous = validation.with_suffix(".md").relative_to(self.root).as_posix()
        validation.write_bytes(self.handoff()[2])
        mock.return_value = self.handoff(1)
        self.assertEqual(self.launch(reviewer, "--re-review", previous), 2)
        self.assertEqual(reviewer.call_count, 2)

    def test_cleanup_error_after_publication_keeps_both_verdicts(self):
        mock = self.mocked_handoff()
        reviewer = Mock(side_effect=["Finding\nFIXES REQUIRED", "APPROVE"])
        cleanup = tempfile.TemporaryDirectory.cleanup

        def cleanup_error(directory):
            cleanup(directory)
            raise PermissionError("staging cleanup failed")

        with patch.object(tempfile.TemporaryDirectory, "cleanup", cleanup_error):
            self.assertEqual(self.launch(reviewer), 1)
            first = next(self.output.glob("review-*-0-*.md"))
            self.assertEqual(first.read_text(encoding="utf-8"), "Finding\nFIXES REQUIRED\n")
            mock.return_value = self.handoff(1)
            previous = first.relative_to(self.root).as_posix()
            self.assertEqual(self.launch(reviewer, "--re-review", previous), 0)
        final = next(self.output.glob("review-*-1-*.md"))
        self.assertEqual(final.read_text(encoding="utf-8"), "APPROVE\n")
        self.assertEqual(self.errors.getvalue().count("staging cleanup failed"), 2)
        self.assertEqual(self.launch(reviewer, "--re-review", previous), 2)
        self.assertEqual(reviewer.call_count, 2)

    def test_lock_cleanup_error_does_not_invalidate_published_report(self):
        self.mocked_handoff()
        original = Path.rmdir

        def cleanup_error(path):
            if path.name == "fresh-review.lock":
                raise PermissionError("lock cleanup failed")
            original(path)

        with patch.object(Path, "rmdir", cleanup_error):
            self.assertEqual(self.launch(Mock(return_value="APPROVE")), 0)
        self.assertIn("lock cleanup failed", self.errors.getvalue())
        self.assertTrue((self.output / "fresh-review.lock").is_dir())
        self.assertEqual(next(self.output.glob("review-*.md")).read_text(encoding="utf-8"), "APPROVE\n")

    def test_reviewer_cannot_launch_a_nested_review(self):
        self.mocked_handoff()
        nested = Mock(return_value="APPROVE")

        def reviewer(root, prompt):
            self.assertEqual(self.launch(nested), 2)
            return "APPROVE"

        self.assertEqual(self.launch(reviewer), 0)
        nested.assert_not_called()

    def test_changed_inputs_during_review_drop_verdict(self):
        mock = self.mocked_handoff()
        mock.side_effect = [mock.return_value, (*mock.return_value[:3], b"different")]
        self.assertEqual(self.launch(Mock(return_value="APPROVE")), 2)
        self.assertFalse(list(self.output.glob("review-*.md")))

    def test_targeted_rechecks_are_bounded(self):
        mock = self.mocked_handoff()
        previous = []
        reviewer = Mock(return_value="LOW finding in README.md\nFIXES REQUIRED")
        for depth in range(3):
            self.assertEqual(self.launch(reviewer, *previous), 1)
            if previous:
                self.assertIn(previous[1], reviewer.call_args.args[1])
            report = next(self.output.glob(f"review-*-{depth}-*.md"))
            if depth == 0:
                first = report
            previous = ["--re-review", ".agent/" + report.name]
            mock.return_value = self.handoff(depth + 1)
        self.assertEqual(self.launch(reviewer, *previous), 2)
        self.assertEqual(self.launch(reviewer), 2)
        self.assertEqual(self.launch(reviewer, "--re-review", ".agent/" + first.name), 2)
        self.assertEqual(reviewer.call_count, 3)

    def test_mismatched_review_is_rejected(self):
        mock = self.mocked_handoff()
        reviewer = Mock(return_value="Finding\nFIXES REQUIRED")
        self.assertEqual(self.launch(reviewer), 1)
        previous = ".agent/" + next(self.output.glob("review-*.md")).name
        mock.return_value = self.handoff(1, key="other")
        self.assertEqual(self.launch(reviewer, "--re-review", previous), 2)
        reviewer.assert_called_once()

    def test_read_only_in_both_cli_variants(self):
        flags = "--sandbox --ephemeral --output-last-message "
        for extra in ["--no-subagents --no-read-memories", "--config"]:
            cmd = agent_fresh_review.command("codex", flags + extra)
            self.assertEqual(cmd[:5], ["codex", "exec", "--sandbox", "read-only", "--ephemeral"])
            self.assertTrue("--no-read-memories" in cmd or "memories.use_memories=false" in cmd)
            self.assertTrue("--no-subagents" in cmd or "features.multi_agent=false" in cmd)
        with self.assertRaises(ValueError):
            agent_fresh_review.command("codex", "--ephemeral")

    def test_review_uses_stdin_and_only_keeps_last_message(self):
        def fake(cmd, **kwargs):
            if cmd[-1] == "--help":
                options = b"--sandbox --ephemeral --output-last-message --config"
                return subprocess.CompletedProcess(cmd, 0, stdout=options)
            self.assertEqual(cmd[-1], "-")
            self.assertEqual(kwargs["input"], b"the prompt")
            self.assertIs(kwargs["stdout"], subprocess.DEVNULL)
            (kwargs["cwd"] / cmd[-2]).write_text("APPROVE", encoding="utf-8")

        with patch("shutil.which", return_value="codex"), patch("subprocess.run", side_effect=fake):
            self.assertEqual(agent_fresh_review.run_reviewer(self.root, "the prompt"), "APPROVE")
        self.assertFalse(list(self.output.iterdir()))
