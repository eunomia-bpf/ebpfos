#!/usr/bin/env python3
"""Report real-entry pipeline outcomes and one composed KVM BusyBox run."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
import subprocess

from canonical import LANE, selection
from guest_results import enabled_from_log

ROOT = LANE.parents[1]

STAGES = ("extract", "entry", "lower", "codegen", "link", "load",
          "substitute", "workload")
BUILD_STAGES = {"extract": "extract", "btf_signature": "entry",
                "real_entry": "entry", "lowering": "lower", "imports": "link",
                "abi_lowering": "lower", "bpf_codegen": "codegen"}


def build_outcomes(rows):
    """Adapt final compiler outcomes, retaining concrete error diagnostics."""
    result = []
    for row in rows:
        stage = row["stage"]
        if stage != "built" and stage not in BUILD_STAGES:
            raise ValueError(f"build has no final outcome at stage {stage}")
        result.append({"function": row["function"],
                       "first_failure_stage": BUILD_STAGES.get(stage, ""),
                       "first_failure": stage if stage != "built" else "",
                       "detail": row["reason"]})
    return result


def summarize(rows, names, log):
    required = {"function", "first_failure_stage", "first_failure"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError("need real-entry outcomes, not a legacy census table")
    if len(rows) != len(names) or {r["function"] for r in rows} != set(names):
        raise ValueError("outcomes must cover the canonical cohort exactly once")
    if "smp: Brought up 1 node, 4 CPUs" not in log:
        raise ValueError("missing four-vCPU guest evidence")
    result_lines = re.findall(r"(?m)^COMPOSED_RESULT [^\n]+", log)
    if not result_lines:
        raise ValueError("guest has no end-to-end workload result")
    result = dict(re.findall(r"(\w+)=([^\s]+)", result_lines[-1]))
    installed = enabled_from_log(log)
    enabled = installed & set(names)
    loaded = set(re.findall(r"(?m)^UNIFIED_STOCK_LOADED symbol=(\S+)", log))
    published = set(re.findall(r"(?m)^UNIFIED_PUBLISHED symbol=(\S+)", log))
    rejected = set(re.findall(r"(?m)^COMPOSED_REJECT symbol=(\S+)", log))
    fallback_counts = {name: int(count) for name, count in re.findall(
        r"(?m)^COMPOSED_PROVIDER symbol=(\S+)[^\n]*?\bfallback=(\d+)", log)
    }
    faults = {name for name, count in fallback_counts.items() if count}
    workload_ok = (bool(re.search(r"(?m)^COMPOSED_GUEST_EXIT 0\s*$", log)) and
                   result.get("first_divergence") == "-1")
    if int(result["fallbacks"]) != sum(fallback_counts.values()):
        raise ValueError("fallback calls have no per-function outcome")
    outcomes = []
    for row in rows:
        name = row["function"]
        stage, reason = row["first_failure_stage"], row["first_failure"]
        if stage and stage not in STAGES:
            raise ValueError(f"unknown first stage: {stage}")
        if bool(stage) != bool(reason):
            raise ValueError(f"{name}: first failure needs both stage and class")
        if stage and name in enabled:
            raise ValueError(f"{name}: guest enabled a failed pipeline object")
        if not stage:
            if name in rejected:
                stage, reason = "load", "verifier_or_loader_reject"
            elif name not in loaded:
                stage, reason = "load", "no_unified_load_outcome"
            elif name not in published:
                stage, reason = "substitute", "not_published"
            elif name not in enabled:
                stage, reason = "substitute", "not_installed"
            elif name in faults:
                stage, reason = "workload", "native_fallback"
            elif not workload_ok:
                stage, reason = "workload", "output_or_guest_failure"
        outcomes.append({"function": name, "first_failure_stage": stage,
                         "first_failure": reason, "detail": row.get("detail", "")})
    clusters = Counter((r["first_failure_stage"], r["first_failure"])
                       for r in outcomes if r["first_failure_stage"])
    return outcomes, {
        "running": sum(not r["first_failure_stage"] for r in outcomes),
        "cohort_size": len(names), "substituted": len(enabled),
        "guest_substituted": len(installed),
        "exercised": int(result["exercised"]),
        "compiled_calls": int(result["compiled_calls"]),
        "trace_calls": int(result["trace_calls"]),
        "native_imports": int(result["native_imports"]),
        "first_divergence": int(result["first_divergence"]),
        "workload_ok": workload_ok,
        "clusters": [{"stage": stage, "failure": reason, "functions": count}
                     for (stage, reason), count in sorted(
                         clusters.items(), key=lambda item: (-item[1], STAGES.index(item[0][0]), item[0][1]))],
    }


def render(summary, revision, raw):
    share = (f" ({100 * summary['compiled_calls'] / summary['trace_calls']:.4f}%)"
             if summary["trace_calls"] else "")
    lines = [f"**End-to-end running: {summary['running']}/{summary['cohort_size']}**",
             "", "| First end-to-end stage | Leading failure classes | Functions |",
             "| --- | --- | ---: |"]
    by_stage = {}
    for cluster in summary["clusters"]:
        by_stage.setdefault(cluster["stage"], []).append(cluster)
    for stage in sorted(by_stage, key=lambda s: (
            -sum(c["functions"] for c in by_stage[s]), STAGES.index(s))):
        group = by_stage[stage]
        reason = "; ".join(f"{c['failure']} ({c['functions']})" for c in group[:3])
        if len(group) > 3:
            reason += "; …"
        reason = reason.replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {stage} | {reason} | {sum(c['functions'] for c in group)} |")
    if not summary["clusters"]:
        lines.append("| — | No failures | 0 |")
    lines += ["", f"Round `{revision}`; raw `{raw}`. "
              f"Substituted {summary['substituted']}, exercised {summary['exercised']}, "
              f"compiled calls {summary['compiled_calls']}/{summary['trace_calls']}{share}; "
              f"first divergence {summary['first_divergence']}. "
              f"Workload oracle {'passed' if summary['workload_ok'] else 'failed'}.",
              f"Full classes and per-function outcomes: `{raw}/summary.json`, `{raw}/end-to-end.tsv`.",
              "Arena compat provides isolation, not verification."]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    tables = parser.add_mutually_exclusive_group(required=True)
    tables.add_argument("--outcomes", type=Path)
    tables.add_argument("--build", type=Path,
                        help="final compiler build.tsv (function, stage, reason)")
    parser.add_argument("--guest-log", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    _, names = selection()
    with (args.outcomes or args.build).open(newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    if args.build:
        rows = build_outcomes(rows)
    outcomes, summary = summarize(rows, names, args.guest_log.read_text(errors="replace"))
    revision = subprocess.check_output([
        "git", "rev-parse", args.revision + "^{commit}"], cwd=ROOT, text=True).strip()
    summary.update(revision=revision, guest_log=str(args.guest_log.resolve()))
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "end-to-end.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=outcomes[0], delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(outcomes)
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    text = render(summary, revision[:12], args.out)
    (args.out / "round.md").write_text(text)
    if args.publish:
        status = LANE / "STATUS.md"
        existing = status.read_text()
        before, rest = existing.split("<!-- UNIFIED_ROUND_BEGIN -->", 1)
        _, after = rest.split("<!-- UNIFIED_ROUND_END -->", 1)
        status.write_text(before + "<!-- UNIFIED_ROUND_BEGIN -->\n" + text +
                          "<!-- UNIFIED_ROUND_END -->" + after)
        history = ROOT / "docs/history/m2-busybox-unified-rounds.md"
        if not history.exists():
            history.write_text("# Unified BusyBox end-to-end rounds\n\n")
        with history.open("a") as stream:
            stream.write(f"## {revision[:12]}\n\n" + text + "\n")
    print(text, end="")


if __name__ == "__main__":
    main()
