"""End-to-end TDD tests for scripts/rd_playbook.py CLI (init and deterministic Stage Gates)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CLI_SCRIPT = REPO_ROOT / "scripts" / "rd_playbook.py"


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CLI_SCRIPT), *args],
        capture_output=True,
        text=True,
    )


class RdPlaybookCliTests(unittest.TestCase):
    def test_init_lite_creates_five_core_docs_prompts_and_passes_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "demo-lite"
            res = run_cli("init", str(target), "--mode", "lite")
            self.assertEqual(res.returncode, 0, msg=res.stderr + res.stdout)

            expected_files = [
                "AGENTS.md",
                "docs/PROJECT_ASSESSMENT.md",
                "docs/IMPLEMENTATION_STATUS.md",
                "planning/ROADMAP.md",
                "experiments/RESULTS.md",
                ".rd-playbook.json",
            ]
            for rel in expected_files:
                self.assertTrue((target / rel).is_file(), f"Missing {rel}")

            self.assertFalse((target / "planning/ARCHITECTURE_PLAN.md").exists())
            meta = json.loads((target / ".rd-playbook.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["mode"], "lite")

            chk = run_cli("check", str(target))
            self.assertEqual(chk.returncode, 0, msg=chk.stderr + chk.stdout)

    def test_init_full_creates_all_twenty_five_templates_and_passes_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "demo-full"
            res = run_cli("init", str(target), "--mode", "full")
            self.assertEqual(res.returncode, 0, msg=res.stderr + res.stdout)

            self.assertTrue((target / "reviews/EXPERIMENT_REVIEW.md").is_file())
            self.assertTrue((target / "prompts/07_CRITICAL_REVIEWER.md").is_file())

            chk = run_cli("check", str(target), "--phase", "3")
            self.assertEqual(chk.returncode, 0, msg=chk.stderr + chk.stdout)

    def test_init_refuses_overwrite_without_force(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "demo-overwrite"
            self.assertEqual(run_cli("init", str(target), "--mode", "lite").returncode, 0)
            second = run_cli("init", str(target), "--mode", "lite")
            self.assertNotEqual(second.returncode, 0)
            forced = run_cli("init", str(target), "--mode", "lite", "--force")
            self.assertEqual(forced.returncode, 0, msg=forced.stderr + forced.stdout)

    def test_check_rejects_bare_verified_tag_without_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "demo-bad-tag"
            self.assertEqual(run_cli("init", str(target), "--mode", "lite").returncode, 0)
            status_file = target / "docs/IMPLEMENTATION_STATUS.md"
            status_file.write_text(
                status_file.read_text(encoding="utf-8")
                + "\n- [ПЕРЕВІРЕНО] Модуль працює швидко без вказаного доказу.\n",
                encoding="utf-8",
            )
            chk = run_cli("check", str(target))
            self.assertNotEqual(chk.returncode, 0)
            self.assertIn("ПЕРЕВІРЕНО", chk.stdout + chk.stderr)

    def test_check_phase4_rejects_generic_deepresearch_filename(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "demo-phase4"
            self.assertEqual(run_cli("init", str(target), "--mode", "full").returncode, 0)
            bad_report = target / "research/deep_research/deepresearch.md"
            bad_report.write_text("# Report\nSome text without verification table.\n", encoding="utf-8")

            chk = run_cli("check", str(target), "--phase", "4")
            self.assertNotEqual(chk.returncode, 0)
            self.assertIn("deepresearch.md", chk.stdout + chk.stderr)

    def test_check_phase4_accepts_properly_named_verified_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "demo-phase4-ok"
            self.assertEqual(run_cli("init", str(target), "--mode", "full").returncode, 0)
            tpl = (target / "research/deep_research/REPORT_TEMPLATE.md").read_text(encoding="utf-8")
            good_report = target / "research/deep_research/STREAMING_DRIFT_METHODS.md"
            good_report.write_text(tpl, encoding="utf-8")

            chk = run_cli("check", str(target), "--phase", "4")
            self.assertEqual(chk.returncode, 0, msg=chk.stderr + chk.stdout)

    def test_check_rejects_more_than_two_review_rounds_without_arbiter_decision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "demo-review-cap"
            self.assertEqual(run_cli("init", str(target), "--mode", "full").returncode, 0)
            rev = target / "reviews/IMPLEMENTATION_REVIEW.md"
            rev.write_text(
                rev.read_text(encoding="utf-8") + "\n- **Поточний статус:** Раунд 3 із 2\n",
                encoding="utf-8",
            )

            chk = run_cli("check", str(target), "--phase", "6")
            self.assertNotEqual(chk.returncode, 0)
            self.assertIn("max 2 rounds", chk.stdout + chk.stderr)

            dlog = target / "planning/DECISION_LOG.md"
            dlog.write_text(
                dlog.read_text(encoding="utf-8") + "\n- [ARBITER_OVERRIDE: IMPLEMENTATION_REVIEW] Рішення власника.\n",
                encoding="utf-8",
            )
            chk_ok = run_cli("check", str(target), "--phase", "6")
            self.assertEqual(chk_ok.returncode, 0, msg=chk_ok.stderr + chk_ok.stdout)

    def test_strict_git_rejects_dirty_working_tree_and_passes_when_clean(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "demo-git"
            self.assertEqual(run_cli("init", str(target), "--mode", "lite").returncode, 0)
            subprocess.run(["git", "init", "-b", "main"], cwd=target, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=target, check=True)
            subprocess.run(["git", "config", "user.name", "Test User"], cwd=target, check=True)
            subprocess.run(["git", "add", "."], cwd=target, check=True)
            subprocess.run(["git", "commit", "-m", "init"], cwd=target, check=True, capture_output=True)

            clean_chk = run_cli("check", str(target), "--strict-git")
            self.assertEqual(clean_chk.returncode, 0, msg=clean_chk.stderr + clean_chk.stdout)

            (target / "experiments/RESULTS.md").write_text(
                (target / "experiments/RESULTS.md").read_text(encoding="utf-8") + "\nUncommitted edit\n",
                encoding="utf-8",
            )
            dirty_chk = run_cli("check", str(target), "--strict-git")
            self.assertNotEqual(dirty_chk.returncode, 0)


if __name__ == "__main__":
    unittest.main()
