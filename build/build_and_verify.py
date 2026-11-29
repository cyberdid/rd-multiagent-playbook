#!/usr/bin/env python3
"""Build and verification pipeline for the R&D Multi-Agent Playbook."""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD_DIR = ROOT / "build"
PREVIEW_DIR = BUILD_DIR / "preview_pages"
TEX_FILE = BUILD_DIR / "playbook.tex"
OUT_PDF = ROOT / "PLAYBOOK.pdf"

EXPECTED_TEMPLATES = [
    "templates/AGENTS.md",
    "templates/docs/PROJECT_ASSESSMENT.md",
    "templates/docs/PROJECT_OVERVIEW.md",
    "templates/docs/ARCHITECTURE.md",
    "templates/docs/IMPLEMENTATION_STATUS.md",
    "templates/docs/KNOWN_ISSUES.md",
    "templates/planning/ROADMAP.md",
    "templates/planning/ARCHITECTURE_PLAN.md",
    "templates/planning/DECISION_LOG.md",
    "templates/planning/TASK_SPEC.md",
    "templates/research/RESEARCH_QUESTIONS.md",
    "templates/research/deep_research/REPORT_TEMPLATE.md",
    "templates/experiments/EXPERIMENT_PLAN.md",
    "templates/experiments/RESULTS.md",
    "templates/experiments/EVALUATION.md",
    "templates/reviews/ARCHITECTURE_REVIEW.md",
    "templates/reviews/IMPLEMENTATION_REVIEW.md",
    "templates/reviews/EXPERIMENT_REVIEW.md",
    "templates/prompts/01_INVENTORY_AUDITOR.md",
    "templates/prompts/02_STRATEGIC_PLANNER.md",
    "templates/prompts/03_INDEPENDENT_CHALLENGER.md",
    "templates/prompts/04_DEEP_RESEARCH_BRIEF.md",
    "templates/prompts/05_ARCHITECTURE_AUDITOR.md",
    "templates/prompts/06_IMPLEMENTATION_AGENT.md",
    "templates/prompts/07_CRITICAL_REVIEWER.md",
]

FORBIDDEN_LEGACY_NAMES = [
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
    "MODELARCHITECTURERESEARCH.md",
]


def check_templates_and_markdown() -> list[str]:
    errors: list[str] = []
    for rel in EXPECTED_TEMPLATES:
        p = ROOT / rel
        if not p.is_file():
            errors.append(f"Missing template file: {rel}")
        else:
            content = p.read_text(encoding="utf-8")
            if len(content.strip()) < 300:
                errors.append(f"Template too short (<300 chars): {rel} ({len(content.strip())} chars)")
            for legacy in FORBIDDEN_LEGACY_NAMES:
                if legacy in content:
                    errors.append(f"Forbidden unseparated filename '{legacy}' found in {rel}")

    for doc_name, min_len in [("README.md", 1200), ("PLAYBOOK.md", 25000)]:
        doc_path = ROOT / doc_name
        if not doc_path.is_file():
            errors.append(f"Missing root document: {doc_name}")
            continue
        text = doc_path.read_text(encoding="utf-8")
        if len(text.strip()) < min_len:
            errors.append(f"{doc_name} is shorter than expected ({len(text.strip())} < {min_len} chars)")
        for legacy in FORBIDDEN_LEGACY_NAMES:
            if legacy in text:
                errors.append(f"Forbidden unseparated filename '{legacy}' found in {doc_name}")

    playbook_md = ROOT / "PLAYBOOK.md"
    if playbook_md.is_file():
        pb_text = playbook_md.read_text(encoding="utf-8")
        for rel in EXPECTED_TEMPLATES:
            short_name = Path(rel).name
            if short_name not in pb_text:
                errors.append(f"Template '{short_name}' is not referenced in PLAYBOOK.md")

    for aux_file in ["LICENSE", ".github/workflows/ci.yml", "scripts/rd_playbook.py", "tests/test_rd_playbook_cli.py"]:
        if not (ROOT / aux_file).is_file():
            errors.append(f"Missing required repository file: {aux_file}")

    test_proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if test_proc.returncode != 0:
        errors.append(f"CLI unit tests failed:\n{test_proc.stdout}\n{test_proc.stderr}")

    return errors


def compile_and_check_pdf(max_overfull_pt: float = 2.0) -> list[str]:
    errors: list[str] = []
    if not TEX_FILE.is_file():
        return [f"Missing LaTeX source: {TEX_FILE.relative_to(ROOT)}"]

    tex_text = TEX_FILE.read_text(encoding="utf-8")
    for legacy in FORBIDDEN_LEGACY_NAMES:
        if legacy in tex_text:
            errors.append(f"Forbidden unseparated filename '{legacy}' found in playbook.tex")

    tectonic_bin = shutil.which("tectonic") or str(Path.home() / ".local" / "bin" / "tectonic")
    cmd = [
        tectonic_bin,
        "-X",
        "compile",
        str(TEX_FILE),
        "--keep-logs",
        "--outdir",
        str(BUILD_DIR),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        errors.append(
            f"Tectonic compilation failed (exit {proc.returncode}):\nSTDOUT:\n{proc.stdout[-2500:]}\nSTDERR:\n{proc.stderr[-2500:]}"
        )
        return errors

    built_pdf = BUILD_DIR / "playbook.pdf"
    log_file = BUILD_DIR / "playbook.log"
    if not built_pdf.is_file():
        errors.append("Compiled build/playbook.pdf not found after tectonic run")
        return errors

    shutil.copy2(built_pdf, OUT_PDF)

    if log_file.is_file():
        log_text = log_file.read_text(encoding="utf-8", errors="replace")
        undef_refs = re.findall(r"LaTeX Warning: Reference `([^']+)' on page \d+ undefined", log_text)
        if undef_refs:
            errors.append(f"Undefined LaTeX references: {sorted(set(undef_refs))}")
        if "There were undefined references" in log_text:
            errors.append("LaTeX reported undefined references")
        overfulls = [
            (float(m.group(1)), m.group(2))
            for m in re.finditer(r"Overfull \\hbox \(([0-9.]+)pt too wide\) in paragraph at lines ([0-9\-]+)", log_text)
            if float(m.group(1)) > max_overfull_pt
        ]
        if overfulls:
            formatted = ", ".join(f"{pt:.2f}pt (lines {ln})" for pt, ln in overfulls)
            errors.append(f"Overfull \\hbox exceeding {max_overfull_pt}pt: {formatted}")

    if PREVIEW_DIR.exists():
        shutil.rmtree(PREVIEW_DIR)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    ppm_cmd = ["pdftoppm", "-png", "-r", "105", str(OUT_PDF), str(PREVIEW_DIR / "page")]
    ppm_proc = subprocess.run(ppm_cmd, capture_output=True, text=True)
    if ppm_proc.returncode != 0:
        errors.append(f"pdftoppm failed: {ppm_proc.stderr}")
    else:
        pages = sorted(PREVIEW_DIR.glob("page-*.png"))
        if len(pages) < 12:
            errors.append(f"PDF has unexpectedly few pages ({len(pages)} pages)")
        else:
            print(f"[OK] Rendered {len(pages)} PNG preview pages in {PREVIEW_DIR.relative_to(ROOT)}/")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify R&D Multi-Agent Playbook package")
    parser.add_argument("--templates-only", action="store_true", help="Check only templates/")
    parser.add_argument("--docs-only", action="store_true", help="Check templates + Markdown docs without PDF")
    args = parser.parse_args()

    errors: list[str] = []
    if args.templates_only:
        for rel in EXPECTED_TEMPLATES:
            p = ROOT / rel
            if not p.is_file():
                errors.append(f"Missing template file: {rel}")
            elif len(p.read_text(encoding="utf-8").strip()) < 300:
                errors.append(f"Template too short: {rel}")
    elif args.docs_only:
        errors.extend(check_templates_and_markdown())
    else:
        errors.extend(check_templates_and_markdown())
        errors.extend(compile_and_check_pdf())

    if errors:
        print("VERIFICATION FAILED:")
        for err in errors:
            print(f"  - {err}")
        return 1

    print("ALL CHECKS PASSED SUCCESSFULLY.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
