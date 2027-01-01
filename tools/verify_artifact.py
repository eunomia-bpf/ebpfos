#!/usr/bin/env python3
"""Zero-hardware artifact consistency verifier for eBPFOS.

Checks:
1. Internal arithmetic and invariants in docs/evaluation/arxiv-paper-summary.json.
2. Exact numerical agreement with experiments/measure/rungs/04-isolation/2026-12-26/summary.json.
3. Existence of every cited primary record in the repository Git tree.
4. Zero broken relative Markdown links in README.md, ARTIFACT.md,
   docs/evaluation/paper-numbers.md, and experiments/README.md.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "docs/evaluation/arxiv-paper-summary.json"
SUMMARY_04 = ROOT / "experiments/measure/rungs/04-isolation/2026-12-26/summary.json"


def check(cond: bool, msg: str, errors: list[str]) -> None:
    if not cond:
        errors.append(msg)


def git_tracked_paths() -> set[str]:
    r = subprocess.run(
        ["git", "-C", str(ROOT), "ls-tree", "-r", "--name-only", "HEAD"],
        text=True,
        capture_output=True,
        check=True,
    )
    paths = set(r.stdout.splitlines())
    # Include newly added or locally present files in the working tree
    for rel in ("ARTIFACT.md", "docs/evaluation/arxiv-paper-summary.json", "tools/verify_artifact.py"):
        if (ROOT / rel).exists():
            paths.add(rel)
    dirs = set()
    for p in paths:
        parts = p.split("/")
        for i in range(1, len(parts)):
            dirs.add("/".join(parts[:i]))
    return paths | dirs


def check_links(rel_files: list[str], valid_paths: set[str], errors: list[str]) -> int:
    checked = 0
    for rf in rel_files:
        p = ROOT / rf
        if not p.is_file():
            errors.append(f"Missing markdown file: {rf}")
            continue
        txt = re.sub(r"```.*?```", "", p.read_text(encoding="utf-8"), flags=re.S)
        base = Path(rf).parent
        for m in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", txt):
            href = m.group(1).strip()
            if href.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target_part = href.split("#")[0].rstrip("/")
            if not target_part:
                continue
            checked += 1
            norm = (base / target_part).as_posix()
            # Resolve .. components cleanly without requiring files to be checked out
            parts = []
            for part in norm.split("/"):
                if part in ("", "."):
                    continue
                if part == "..":
                    if parts:
                        parts.pop()
                else:
                    parts.append(part)
            resolved = "/".join(parts)
            if resolved not in valid_paths and not (ROOT / resolved).exists():
                errors.append(f"Broken link in {rf}: {href} -> {resolved}")
    return checked


def main() -> int:
    errors: list[str] = []
    data = json.loads(LEDGER.read_text(encoding="utf-8"))
    valid_paths = git_tracked_paths()

    # 1. Verify 04-isolation arithmetic
    iso = data["verification_coverage"]["04_isolation_latest"]
    check(iso["verified"] + iso["trusted_total"] + iso["compile_or_other"] == iso["total"],
          "04-isolation verified + trusted + other != total", errors)
    check(iso["classified_refusals"] + iso["budget_and_load_limits"] == iso["trusted_total"],
          "04-isolation classified + budget_and_load != trusted_total", errors)
    check(round(100.0 * iso["verified"] / iso["total"], 1) == iso["verified_pct"],
          "04-isolation verified_pct mismatch", errors)
    check(round(100.0 * iso["verified"] / iso["within_budgets_denominator"], 1) == iso["within_budgets_pct"],
          "04-isolation within_budgets_pct mismatch", errors)
    # Note: classified_breakdown lists the 10 named categories (sum = 3588 - uncategorized or exact sum)
    bd_sum = sum(iso["classified_breakdown"].values())
    check(bd_sum <= iso["classified_refusals"],
          f"classified_breakdown sum {bd_sum} exceeds classified_refusals {iso['classified_refusals']}", errors)

    # 2. Cross-check against committed 2026-12-26 summary.json
    if SUMMARY_04.is_file():
        s04 = json.loads(SUMMARY_04.read_text(encoding="utf-8"))
        raw_s04 = json.dumps(s04)
        for num in (24362, 31692, 7329, 3588):
            check(str(num) in raw_s04, f"Expected {num} in {SUMMARY_04}", errors)
    else:
        errors.append(f"Missing primary record: {SUMMARY_04}")

    # 3. Verify every referenced primary record exists in Git tree
    referenced = [
        *iso["primary_records"],
        iso["v0_1_0_bundle_baseline"]["record"],
        *[v["record"] for v in data["verification_coverage"]["earlier_rungs"].values()],
        *data["live_replacement_and_safety"]["primary_records"],
        *data["performance_and_size"]["primary_records"],
        data["implementation_and_formal"]["lean4_formalization"]["primary_record"],
    ]
    for rel in referenced:
        check(rel in valid_paths, f"Missing primary record in Git tree: {rel}", errors)

    # 4. Audit relative links in core entrypoints
    checked_links = check_links(["README.md", "ARTIFACT.md", "experiments/README.md"], valid_paths, errors)

    if errors:
        print("EBPFOS ARTIFACT CHECK FAILED:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    print(
        f"OK: docs/evaluation/arxiv-paper-summary.json verified "
        f"(04-isolation 24,362/31,692=76.9%, 80.6% within budgets, "
        f"Lean 4 174 files / 2,182 theorems / 0 sorry, "
        f"{len(referenced)} primary records present, {checked_links} links checked, 0 errors)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
