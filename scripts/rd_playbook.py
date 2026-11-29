#!/usr/bin/env python3
"""CLI tool for initializing R&D Playbook projects and enforcing deterministic Stage Gates."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = REPO_ROOT / "templates"
META_FILENAME = ".rd-playbook.json"

LITE_DOCS = [
    "AGENTS.md",
    "docs/PROJECT_ASSESSMENT.md",
    "docs/IMPLEMENTATION_STATUS.md",
    "planning/ROADMAP.md",
    "experiments/RESULTS.md",
]

FULL_PHASE_FILES: dict[int, list[str]] = {
    1: [
        "AGENTS.md",
        "docs/PROJECT_ASSESSMENT.md",
        "docs/PROJECT_OVERVIEW.md",
    ],
    2: [
        "planning/ROADMAP.md",
        "planning/DECISION_LOG.md",
    ],
    3: [
        "docs/KNOWN_ISSUES.md",
        "research/RESEARCH_QUESTIONS.md",
    ],
    4: [
        "research/deep_research/REPORT_TEMPLATE.md",
    ],
    5: [
        "planning/ARCHITECTURE_PLAN.md",
        "reviews/ARCHITECTURE_REVIEW.md",
    ],
    6: [
        "docs/IMPLEMENTATION_STATUS.md",
        "reviews/IMPLEMENTATION_REVIEW.md",
    ],
    7: [
        "experiments/EXPERIMENT_PLAN.md",
        "experiments/RESULTS.md",
        "experiments/EVALUATION.md",
        "reviews/EXPERIMENT_REVIEW.md",
    ],
    8: [
        "docs/ARCHITECTURE.md",
        "docs/IMPLEMENTATION_STATUS.md",
        "docs/KNOWN_ISSUES.md",
        "planning/ROADMAP.md",
        "planning/DECISION_LOG.md",
    ],
}

GENERIC_REPORT_NAMES = {
    "deepresearch.md",
    "deep_research.md",
    "deep-research.md",
    "report.md",
    "output.md",
    "export.md",
}

FORBIDDEN_LEGACY_NAMES = {
    "PROJECTASSESSMENT.md",
    "PROJECTOVERVIEW.md",
    "IMPLEMENTATIONSTATUS.md",
    "KNOWNISSUES.md",
    "INITIALROADMAP.md",
    "ARCHITECTUREPLAN.md",
    "IMPLEMENTATIONROADMAP.md",
    "DECISIONLOG.md",
    "RESEARCHQUESTIONS.md",
    "EXPERIMENTPLAN.md",
    "ARCHITECTUREREVIEW.md",
    "IMPLEMENTATIONREVIEW.md",
    "EXPERIMENTREVIEW.md",
}


def strip_code_spans(markdown_text: str) -> str:
    no_fenced = re.sub(r"```.*?```", "", markdown_text, flags=re.DOTALL)
    return re.sub(r"`[^`\n]+`", "", no_fenced)


def cmd_init(target: Path, mode: str, force: bool) -> int:
    if not TEMPLATES_DIR.is_dir():
        print(f"Error: templates directory not found at {TEMPLATES_DIR}", file=sys.stderr)
        return 2

    if mode == "lite":
        rel_files = list(LITE_DOCS) + [
            str(p.relative_to(TEMPLATES_DIR))
            for p in sorted((TEMPLATES_DIR / "prompts").glob("*.md"))
        ]
    else:
        rel_files = [
            str(p.relative_to(TEMPLATES_DIR))
            for p in sorted(TEMPLATES_DIR.rglob("*.md"))
        ]

    if not force:
        existing = [rel for rel in rel_files if (target / rel).exists()]
        if existing or (target / META_FILENAME).exists():
            print(
                f"Error: target '{target}' already contains Playbook files. Pass --force to overwrite.",
                file=sys.stderr,
            )
            return 2

    target.mkdir(parents=True, exist_ok=True)
    for rel in rel_files:
        src = TEMPLATES_DIR / rel
        dst = target / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

    meta = {"mode": mode, "version": "1.1"}
    (target / META_FILENAME).write_text(
        json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"[OK] Initialized R&D Playbook ({mode} mode, {len(rel_files)} files) in {target}")
    return 0


def detect_mode(project_dir: Path, requested_mode: str) -> str:
    if requested_mode in {"lite", "full"}:
        return requested_mode
    meta_file = project_dir / META_FILENAME
    if meta_file.is_file():
        try:
            data = json.loads(meta_file.read_text(encoding="utf-8"))
            if data.get("mode") in {"lite", "full"}:
                return str(data["mode"])
        except (OSError, json.JSONDecodeError):
            pass
    return "full" if (project_dir / "planning/DECISION_LOG.md").exists() else "lite"


def check_epistemic_tags(project_dir: Path) -> list[str]:
    errors: list[str] = []
    for md_path in sorted(project_dir.rglob("*.md")):
        rel = md_path.relative_to(project_dir)
        if rel.parts and rel.parts[0] == "prompts":
            continue
        if rel.name == "REPORT_TEMPLATE.md":
            continue
        raw = md_path.read_text(encoding="utf-8", errors="replace")
        for legacy in FORBIDDEN_LEGACY_NAMES:
            if legacy in raw:
                errors.append(f"{rel}: forbidden legacy filename '{legacy}' (use UPPER_SNAKE_CASE)")

        cleaned = strip_code_spans(raw)
        if re.search(r"\[ПЕРЕВІРЕНО\]", cleaned) or re.search(r"\[ПЕРЕВІРЕНО:\s*\]", cleaned):
            errors.append(
                f"{rel}: bare [ПЕРЕВІРЕНО] without provenance proof (expected [ПЕРЕВІРЕНО: <commit/test/DOI>])"
            )
    return errors


def check_phase4_reports(project_dir: Path, require_at_least_one: bool) -> list[str]:
    errors: list[str] = []
    dr_dir = project_dir / "research" / "deep_research"
    if not dr_dir.is_dir():
        if require_at_least_one:
            errors.append("Phase 4 Stage Gate: missing directory research/deep_research/")
        return errors

    reports = [
        p for p in sorted(dr_dir.glob("*.md")) if p.name != "REPORT_TEMPLATE.md"
    ]
    if require_at_least_one and not reports:
        errors.append(
            "Phase 4 Stage Gate: no thematic research reports found in research/deep_research/ (<TOPIC>.md)"
        )
    for rep in reports:
        if rep.name.lower() in GENERIC_REPORT_NAMES or re.match(r"^deep_?research[_-]?\d*\.md$", rep.name.lower()):
            errors.append(
                f"Phase 4 Stage Gate: generic export filename '{rep.name}' is forbidden; rename to <TOPIC_NAME>.md"
            )
        text = rep.read_text(encoding="utf-8", errors="replace")
        if "Anti-Hallucination" not in text and "Верифікація першоджерел" not in text:
            errors.append(
                f"Phase 4 Stage Gate: {rep.relative_to(project_dir)} is missing the Anti-Hallucination source verification section"
            )
    return errors


def check_review_rounds(project_dir: Path) -> list[str]:
    errors: list[str] = []
    reviews_dir = project_dir / "reviews"
    if not reviews_dir.is_dir():
        return errors

    decision_log = project_dir / "planning" / "DECISION_LOG.md"
    dlog_text = decision_log.read_text(encoding="utf-8", errors="replace") if decision_log.is_file() else ""

    round_patterns = [
        re.compile(r"Раунд\s+([3-9]|\d{2,})\b", re.IGNORECASE),
        re.compile(r"Round\s+([3-9]|\d{2,})\b", re.IGNORECASE),
        re.compile(r"\b([3-9]|\d{2,})\s*/\s*2\b"),
    ]
    for rev in sorted(reviews_dir.glob("*_REVIEW.md")):
        cleaned = strip_code_spans(rev.read_text(encoding="utf-8", errors="replace"))
        for pat in round_patterns:
            match = pat.search(cleaned)
            if match:
                has_arbiter_override = f"[ARBITER_OVERRIDE: {rev.stem}]" in dlog_text
                if not has_arbiter_override:
                    errors.append(
                        f"{rev.relative_to(project_dir)}: AI review round > 2 detected ('{match.group(0)}'); "
                        "max 2 rounds allowed before Human Arbiter decision in planning/DECISION_LOG.md"
                    )
                break
    return errors


def check_strict_git(project_dir: Path) -> list[str]:
    rev = subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD"],
        cwd=project_dir,
        capture_output=True,
        text=True,
    )
    if rev.returncode != 0:
        return ["Strict Git Gate: project directory has no committed Git HEAD"]

    status = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=project_dir,
        capture_output=True,
        text=True,
    )
    if status.returncode != 0 or status.stdout.strip():
        return [
            "Strict Git Gate: working tree is dirty; commit all changes before certifying experiments or reviews"
        ]
    return []


def cmd_check(project_dir: Path, requested_mode: str, phase: int | None, strict_git: bool) -> int:
    if not project_dir.is_dir():
        print(f"Error: directory not found: {project_dir}", file=sys.stderr)
        return 2

    mode = detect_mode(project_dir, requested_mode)
    errors: list[str] = []

    if mode == "lite":
        required = list(LITE_DOCS)
    else:
        max_phase = phase if phase is not None else 3
        required = []
        for p in range(1, max_phase + 1):
            for rel in FULL_PHASE_FILES.get(p, []):
                if rel not in required:
                    required.append(rel)

    for rel in required:
        fp = project_dir / rel
        if not fp.is_file():
            errors.append(f"Missing required {mode}-mode file: {rel}")
        elif len(fp.read_text(encoding="utf-8", errors="replace").strip()) < 50:
            errors.append(f"Required file is empty or truncated: {rel}")

    errors.extend(check_epistemic_tags(project_dir))
    errors.extend(check_phase4_reports(project_dir, require_at_least_one=(mode == "full" and phase == 4)))
    errors.extend(check_review_rounds(project_dir))

    if strict_git:
        errors.extend(check_strict_git(project_dir))

    if errors:
        print(f"STAGE GATE CHECK FAILED ({mode} mode):")
        for err in errors:
            print(f"  - {err}")
        return 1

    phase_label = f", up to Phase {phase}" if phase is not None else ""
    print(f"[OK] Stage Gate check passed ({mode} mode{phase_label}).")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rd_playbook.py",
        description="Initialize R&D Playbook templates and run deterministic Stage Gate checks.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize Playbook files in a target project directory")
    p_init.add_argument("target", type=Path, help="Target project directory")
    p_init.add_argument("--mode", choices=["lite", "full"], default="lite", help="Playbook mode (default: lite)")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing template files")

    p_chk = sub.add_parser("check", help="Run deterministic Stage Gate and epistemic hygiene checks")
    p_chk.add_argument("project_dir", type=Path, help="Project directory to validate")
    p_chk.add_argument("--mode", choices=["auto", "lite", "full"], default="auto", help="Override mode detection")
    p_chk.add_argument("--phase", type=int, choices=range(1, 9), help="Validate full-mode artifacts up to Phase N (1..8)")
    p_chk.add_argument("--strict-git", action="store_true", help="Require clean Git working tree and valid HEAD commit")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "init":
        return cmd_init(args.target.resolve(), args.mode, args.force)
    if args.command == "check":
        return cmd_check(args.project_dir.resolve(), args.mode, args.phase, args.strict_git)
    return 2


if __name__ == "__main__":
    sys.exit(main())
