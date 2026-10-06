#!/usr/bin/env python3
"""Report real-entry pipeline outcomes and one composed KVM BusyBox run."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys

from canonical import LANE, selection
from guest_results import decode_console, enabled_from_log, stock_cases

ROOT = LANE.parents[1]

STAGES = ("extract", "entry", "slot", "lower", "entry_abi", "codegen", "link", "open", "resolve", "load",
          "substitute", "workload")


def stock_verdicts(build, log):
    """Join stock C loader identities to emitted roots; missing evidence stays pending."""
    decision = runpy.run_path(str(ROOT / "experiments/v-verifier/cut_decision_table.py"))
    cases = stock_cases(log)
    loads, pending = [], []
    for row in build:
        if row["stage"] != "built":
            continue
        case = cases.get(row["id"], "")
        codes = re.findall(r"(?m)^LOAD_RESULT (-?\d+)$", case)
        open_errors = re.findall(r"(?m)^OPEN_FAIL (-?\d+)$", case)
        open_failed = not codes and len(open_errors) == 1 and int(open_errors[0]) < 0
        if len(codes) != 1 and not open_failed:
            pending.append({"function": row["function"], "id": row["id"],
                            "reason": "missing_or_multiple_load_results"})
            continue
        accepted = not open_failed and codes[0] == "0"
        if accepted and not re.search(r"(?m)^PROGRAM \S+ PASS fd=\d+$", case):
            pending.append({"function": row["function"], "id": row["id"],
                            "reason": "missing_loaded_program"})
            continue
        kind, detail = decision["terminal"](case)
        missing_btf = "libbpf: BTF is required, but is missing or corrupted."
        if open_failed and missing_btf in case.splitlines():
            detail = missing_btf
        loads.append({"function": row["function"], "accepted": "1" if accepted else "0",
                      "failure": "" if accepted else decision["classify"](kind, detail, "")[1],
                      "diagnostic_kind": kind,
                      "detail": "" if accepted else detail})
    return loads, pending


def python_snapshot(out):
    """Attach a reporting snapshot; its failure never blocks measurement."""
    try:
        result = subprocess.run(
            [sys.executable, str(LANE / "report-python-restoration.py"),
             "--out", str(out / "python")], capture_output=True, text=True)
        if result.returncode:
            return {"error": result.stderr.strip() or f"exit {result.returncode}"}
        return json.loads(result.stdout)
    except (OSError, ValueError) as error:
        return {"error": str(error)}


def build_outcomes(rows):
    """Adapt final compiler outcomes, retaining concrete error diagnostics."""
    result = []
    for row in rows:
        stage = row["stage"]
        if stage != "built" and stage not in STAGES:
            raise ValueError(f"build has no final outcome at stage {stage}")
        result.append({"function": row["function"],
                       "first_failure_stage": stage if stage != "built" else "",
                       "first_failure": row["reason"] if stage != "built" else "",
                       "detail": row["reason"],
                       "compiler_emitted": "1" if stage == "built" else "0"})
    return result


def project_build(rows, names):
    """Join a retained compiler table to this cohort, recording both scopes."""
    canonical = set(names)
    present = {row["function"] for row in rows}
    selected = [row for row in rows if row["function"] in canonical]
    return selected, {"input_rows": len(rows), "selected_rows": len(selected),
                      "input_stages": dict(Counter(row["stage"] for row in rows)),
                      "excluded_functions": sorted(present - canonical),
                      "missing_functions": sorted(canonical - present)}


def failure_class(stage, reason):
    """Group observed compiler diagnostics, leaving raw per-function text intact."""
    if stage in ("slot", "entry", "entry_abi") and reason.startswith((
            "LLVM ERROR: scalar slot lowering: ", "LLVM ERROR: scalar slot validation: ")):
        code = reason.rsplit(": ", 1)[-1]
        if code.startswith("slot_"):
            return code
    if stage == "lower" and "error: Invalid no_cfi record (Producer:" in reason:
        return "invalid_no_cfi_record"
    if stage != "codegen":
        return reason
    if re.fullmatch(r"#\d+ 0x[0-9a-fA-F]+ .*", reason):
        return "llvm_stack_trace_tail"
    if reason.endswith("unsupported dynamic stack allocation"):
        return "dynamic_stack_allocation"
    constraint = re.fullmatch(
        r"error: couldn't allocate (output register|input reg) for constraint '([^']+)' at line \d+",
        reason)
    if constraint:
        return f"register_constraint_{constraint[1].split()[0]}:{constraint[2]}"
    if "Looks like the BPF stack limit is exceeded." in reason:
        return "bpf_stack_limit"
    if reason.endswith(" too many arguments"):
        return "call_argument_limit"
    if reason.endswith(" only small returns supported"):
        return "return_size_limit"
    if reason.endswith(" stack arguments are not supported"):
        return "native_entry_stack_arguments"
    if reason.endswith(" aggregate returns are not supported"):
        return "native_entry_aggregate_return"
    builtin = re.search(r"A call to built-in function '([^']+)' is not supported\.$", reason)
    if builtin:
        return "unsupported_builtin:" + builtin[1]
    return reason


def failure_clusters(outcomes):
    clusters = Counter((r["first_failure_stage"],
                        failure_class(r["first_failure_stage"], r["first_failure"]))
                       for r in outcomes if r["first_failure_stage"])
    return [{"stage": stage, "failure": reason, "functions": count}
            for (stage, reason), count in sorted(
                clusters.items(), key=lambda item: (
                    -item[1], STAGES.index(item[0][0]), item[0][1]))]


def import_hubs(outcomes, inventory, bindings):
    """Join unavailable cut imports to failed canonical roots, not call sites."""
    failed = {row["function"] for row in outcomes
              if row["first_failure_stage"] == "extract" and
              row["first_failure"] == "unavailable_native_import"}
    roots = {row["id"]: row["function"] for row in inventory
             if row["function"] in failed}
    callees = {}
    for row in bindings:
        if row["binding"] == "unavailable_native_import" and row["id"] in roots:
            callees.setdefault(row["callee"], set()).add(roots[row["id"]])
    return [{"callee": callee, "functions": len(names),
             "failure": "unavailable_native_import"}
            for callee, names in sorted(callees.items(),
                                        key=lambda item: (-len(item[1]), item[0]))]


def load_failure(failure, detail):
    """Split kernel-BTF resolution from verifier failures using loader diagnostics."""
    if detail == "libbpf: BTF is required, but is missing or corrupted.":
        return "open", "missing_object_btf"
    missing = re.search(r"libbpf: extern \((func|var) ksym\) '[^']+': not found", detail)
    if missing:
        return "resolve", "missing_extern_" + ("function" if missing[1] == "func" else "variable") + "_btf"
    if detail.startswith("libbpf: extern ") and "incompatible" in detail:
        return "resolve", "extern_btf_type_mismatch"
    if "failed to find kernel BTF type ID" in detail:
        return "resolve", "missing_entry_btf"
    if "failed to relocate calls:" in detail:
        return "link", "libbpf_call_relocation"
    if failure == "other_verifier_or_interleaved":
        if re.fullmatch(r"kernel btf_id \d+ is not a function", detail):
            return "load", "kernel_btf_id_not_function"
        if re.fullmatch(r"recursive call from .* to .*", detail):
            return "load", "recursive_bpf_call"
        if detail == "too many different kernel function calls":
            return "load", "kernel_call_limit"
        instruction = re.match(r"\d+: \(([0-9a-f]{2})\) ", detail)
        if instruction:
            # This is the last *logged* instruction, not the program's last
            # instruction. In particular, the L1 field-access callback can
            # deny a write without logging its cause. Keep that uncertainty;
            # a store/atomic endpoint is not a missing-exit diagnostic.
            opcode = int(instruction[1], 16)
            if (opcode & 7) == 3 and (opcode & 0xe0) == 0xc0:
                return "load", "atomic_at_verifier_log_end"
            if (opcode & 7) in (2, 3):
                return "load", "store_at_verifier_log_end"
            return "load", "instruction_at_verifier_log_end"
        if re.match(r"arg#\d+ reference type\(", detail) and "size cannot be determined" in detail:
            return "load", "btf_argument_type_incomplete"
        if detail.startswith("Global function ") and "return value not void or scalar" in detail:
            return "load", "global_result_type_unsupported"
        if re.match(r"Arg#\d+ type \w+ in ", detail) and "not supported yet" in detail:
            return "load", "global_argument_type_unsupported"
        if re.match(r"R\d+ type=scalar expected=fp", detail):
            return "load", "scalar_for_pointer_argument"
        if re.match(r"R\d+ invalid mem access 'mem_or_null'", detail):
            return "load", "nullable_pointer_access"
    return "load", failure


def load_import_hubs(outcomes):
    """Rank failed import targets from actual kernel-BTF/permission diagnostics."""
    roots = {}
    for row in outcomes:
        if row["first_failure_stage"] not in ("resolve", "load"):
            continue
        target = re.search(r"libbpf: extern \((?:func|var) ksym\) '([^']+)': "
                           r"(?:not found|[^\n]*incompatible)|"
                           r"calling kernel function (\w+) is not allowed", row["detail"])
        if target:
            key = (target[1] or target[2], row["first_failure"])
            roots.setdefault(key, set()).add(row["function"])
    return [{"callee": callee, "functions": len(names), "failure": failure}
            for (callee, failure), names in sorted(roots.items(),
                                                   key=lambda item: (-len(item[1]), item[0]))]


def compare_rounds(outcomes, summary, previous, previous_summary):
    """Compare the same roots; unknown build or execution counts stay unknown."""
    before = {row["function"]: row for row in previous}
    if (len(before) != len(previous) or len(outcomes) != len(before) or
            {row["function"] for row in outcomes} != before.keys()):
        raise ValueError("round comparison requires the same canonical cohort")
    def position(item):
        stage = item["first_failure_stage"]
        pending = item.get("pending_stage", "")
        return (stage or ("pending_" + pending if pending else "running"),
                failure_class(stage, item["first_failure"]))
    changes = []
    compared = 0
    for row in outcomes:
        old = before[row["function"]]
        if row.get("pending_stage") == "build" or old.get("pending_stage") == "build":
            continue
        compared += 1
        old_position, new_position = position(old), position(row)
        if old_position != new_position:
            changes.append({"function": row["function"],
                            "before_stage": old_position[0], "before_failure": old_position[1],
                            "after_stage": new_position[0], "after_failure": new_position[1]})
    def candidates(rows):
        if any(row.get("pending_stage") == "build" for row in rows):
            return None
        return {row["function"] for row in rows if row.get("compiler_emitted") == "1" or
                (row.get("compiler_emitted", "") == "" and
                 (not row["first_failure_stage"] or
                  row["first_failure_stage"] in ("open", "resolve", "load", "substitute", "workload") or
                  row["first_failure_stage"] == "link" and
                  row["first_failure"] == "libbpf_call_relocation"))}
    old_candidates, new_candidates = candidates(previous), candidates(outcomes)
    comparable = old_candidates is not None and new_candidates is not None
    movement = {"changed_functions": len(changes),
                "compared_functions": compared,
                "pending_comparison": len(outcomes) - compared,
                "compiler_candidates_before": len(old_candidates) if old_candidates is not None else None,
                "compiler_candidates_after": len(new_candidates) if new_candidates is not None else None,
                "compiler_gained": sorted(new_candidates - old_candidates) if comparable else None,
                "compiler_lost": sorted(old_candidates - new_candidates) if comparable else None,
                "running_before": previous_summary["running"],
                "running_after": summary["running"]}
    movement["running_delta"] = (summary["running"] - previous_summary["running"]
                                 if summary["running"] is not None and
                                 previous_summary["running"] is not None else None)
    def complete_stock_count(item):
        if item.get("pending_build") or item.get("pending_guest"):
            return None
        return item.get("stock_loaded")
    old_stock, new_stock = complete_stock_count(previous_summary), complete_stock_count(summary)
    movement.update(stock_loaded_before=old_stock, stock_loaded_after=new_stock,
                    stock_loaded_delta=new_stock - old_stock
                    if old_stock is not None and new_stock is not None else None)
    def complete_open_count(item):
        if item.get("pending_build") or item.get("pending_open"):
            return None
        return item.get("host_opened")
    old_open, new_open = complete_open_count(previous_summary), complete_open_count(summary)
    movement.update(host_opened_before=old_open, host_opened_after=new_open,
                    host_opened_delta=new_open - old_open
                    if old_open is not None and new_open is not None else None)
    return changes, movement


def checkpoint(rows, names):
    """Report known compiler failures without assigning execution counts."""
    by_name = {row["function"]: row for row in rows}
    if len(by_name) != len(rows) or by_name.keys() - set(names):
        raise ValueError("checkpoint has duplicate or noncanonical functions")
    outcomes = []
    has_emission = any("compiler_emitted" in source for source in rows)
    for name in names:
        source = by_name.get(name, {})
        row = {"function": name,
               "first_failure_stage": source.get("first_failure_stage", ""),
               "first_failure": source.get("first_failure", ""),
               "detail": source.get("detail", "")}
        if has_emission:
            row["compiler_emitted"] = source.get("compiler_emitted", "")
        stage = row["first_failure_stage"]
        if stage and stage not in STAGES:
            raise ValueError(f"unknown first stage: {stage}")
        if bool(stage) != bool(row["first_failure"]):
            raise ValueError(f"{name}: first failure needs both stage and class")
        row["pending_stage"] = ("build" if name not in by_name else
                                "load" if not stage else "")
        outcomes.append(row)
    summary = {"running": None, "cohort_size": len(names),
                      "pending_build": len(names) - len(rows),
                      "pending_guest": sum(r["pending_stage"] == "load" for r in outcomes),
                      "clusters": failure_clusters(outcomes)}
    if has_emission:
        summary["compiler_emitted"] = sum(r["compiler_emitted"] == "1" for r in outcomes)
    return outcomes, summary


def open_checkpoint(rows, names, opens):
    """Record libbpf host diagnostics; an opened object still needs stock load."""
    outcomes, summary = checkpoint(rows, names)
    candidates = {row["function"]: row for row in outcomes
                  if row["pending_stage"] == "load"}
    for row in candidates.values():
        row["pending_stage"] = "open"
    seen = set()
    for opened in opens:
        name = opened["function"]
        if name in seen or name not in candidates:
            raise ValueError("host open has duplicate or noncandidate function: " + name)
        seen.add(name)
        row = candidates[name]
        if opened["opened"] == "1":
            row["pending_stage"] = "load"
        elif opened["opened"] == "0" and opened["failure"]:
            row.update(first_failure_stage="open", first_failure=opened["failure"],
                       detail=opened.get("detail", ""), pending_stage="")
        else:
            raise ValueError("host open needs a verdict and rejection class: " + name)
    summary.update(host_opened=sum(r["pending_stage"] == "load" for r in outcomes),
                   pending_open=sum(r["pending_stage"] == "open" for r in outcomes),
                   pending_guest=sum(r["pending_stage"] == "load" for r in outcomes),
                   clusters=failure_clusters(outcomes))
    return outcomes, summary


def stock_checkpoint(rows, names, loads, log):
    """Advance measured loads to pending substitution, never to running."""
    if "smp: Brought up 1 node, 4 CPUs" not in log or "F_GUEST_END" not in log:
        raise ValueError("stock checkpoint needs completed four-vCPU guest evidence")
    outcomes, summary = checkpoint(rows, names)
    candidates = {row["function"]: row for row in outcomes
                  if row["pending_stage"] == "load"}
    seen = set()
    for load in loads:
        name = load["function"]
        if name in seen or name not in candidates:
            raise ValueError("stock load has duplicate or noncandidate function: " + name)
        seen.add(name)
        row = candidates[name]
        if load["accepted"] == "1":
            row["pending_stage"] = "substitute"
        elif load["accepted"] == "0" and load["failure"]:
            detail = load.get("detail", "")
            stage, failure = load_failure(load["failure"], detail)
            if load.get("diagnostic_kind") == "libbpf_open":
                stage = "open"
            row.update(first_failure_stage=stage, first_failure=failure,
                       detail=detail, pending_stage="")
        else:
            raise ValueError("stock load needs a verdict and rejection class: " + name)
    summary.update(stock_loaded=sum(r["pending_stage"] == "substitute" for r in outcomes),
                   pending_guest=sum(r["pending_stage"] == "load" for r in outcomes),
                   pending_substitution=sum(r["pending_stage"] == "substitute" for r in outcomes),
                   import_rejections=sum("calling kernel function " in r["detail"] and
                                         "is not allowed" in r["detail"] for r in outcomes
                                         if r["first_failure_stage"] == "load"),
                   import_hubs=load_import_hubs(outcomes),
                   clusters=failure_clusters(outcomes))
    # The load runner prints cmp's exit status, not an equality boolean.
    # Retain this native output check without assigning compiled execution.
    controls = re.findall(
        r"(?m)^UNIFIED_NATIVE_CONTROL before=(-?\d+) after=(-?\d+) "
        r"equality=(-?\d+) bound=(\d+)\s*$", log)
    if controls:
        summary["native_controls"] = [
            dict(zip(("before_exit", "after_exit", "compare_exit", "bound"),
                     map(int, control))) for control in controls]
    return outcomes, summary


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
    compiled_counts = {name: int(count) for name, count in re.findall(
        r"(?m)^COMPOSED_PROVIDER symbol=(\S+)[^\n]*?\bcompiled(?:_calls)?=(\d+)", log)
    }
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
            if name not in loaded:
                stage = "load"
                reason = ("verifier_or_loader_reject" if name in rejected
                          else "no_unified_load_outcome")
            elif name not in published:
                stage = "substitute"
                reason = "publication_reject" if name in rejected else "not_published"
            elif name in rejected:
                stage, reason = "substitute", "installation_reject"
            elif name not in enabled:
                stage, reason = "substitute", "not_installed"
            elif name in faults:
                stage, reason = "workload", "native_fallback"
            elif not workload_ok:
                stage, reason = "workload", "output_or_guest_failure"
            elif not compiled_counts.get(name, 0):
                stage, reason = "workload", "not_exercised"
        outcome = {"function": name, "first_failure_stage": stage,
                   "first_failure": reason, "detail": row.get("detail", "")}
        if "compiler_emitted" in row:
            outcome["compiler_emitted"] = row["compiler_emitted"]
        outcomes.append(outcome)
    clusters = failure_clusters(outcomes)
    return outcomes, {
        "running": sum(not r["first_failure_stage"] for r in outcomes),
        "cohort_size": len(names), "substituted": len(enabled),
        "guest_substituted": len(installed),
        "exercised": int(result["exercised"]),
        "compiled_calls": int(result["compiled_calls"]),
        "fallbacks": int(result["fallbacks"]),
        "trace_calls": int(result["trace_calls"]) if "trace_calls" in result else None,
        "native_imports": int(result["native_imports"]) if "native_imports" in result else None,
        "first_divergence": int(result["first_divergence"]),
        "workload_ok": workload_ok,
        "clusters": clusters,
        "import_hubs": load_import_hubs(outcomes),
        "import_rejections": sum(c["functions"] for c in clusters
                                 if c["stage"] == "load" and
                                 c["failure"] == "native_kfunc_permission"),
    }


def render(summary, revision, raw):
    checkpoint_label = ("Stock-load checkpoint only." if "stock_loaded" in summary
                        else "Host-open checkpoint only." if "host_opened" in summary
                        else "Compiler checkpoint only.")
    headline = ("**End-to-end running: not yet measured.** " + checkpoint_label
                if summary["running"] is None else
                f"**End-to-end running: {summary['running']}/{summary['cohort_size']}**")
    lines = [headline,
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
    if not summary["clusters"] and summary["running"] is not None:
        lines.append("| — | No failures | 0 |")
    if summary["running"] is None:
        for key, label, reason in (
                ("pending_build", "Pending build", "No compiler outcome yet"),
                ("pending_open", "Pending host open", "Compiler candidate; no libbpf open outcome"),
                ("pending_guest", "Pending guest", "Compiler candidate; no guest outcome"),
                ("pending_substitution", "Pending substitution", "Stock loaded; not yet substituted")):
            if summary.get(key):
                lines.append(f"| {label} | {reason} | {summary[key]} |")
    hubs = summary.get("import_hubs", [])
    if hubs:
        lines += ["", "| Blocking callee | Roots affected | Form class |",
                  "| --- | ---: | --- |"]
        for hub in hubs[:5]:
            lines.append(f"| {hub['callee']} | {hub['functions']} | {hub['failure']} |")
        lines += ["", "Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; "
                  f"full table `{raw}/import-hubs.tsv`."]
    if "import_rejections" in summary:
        lines += ["", f"Native kfunc permission rejections: {summary['import_rejections']} load cases."]
    projection = summary.get("build_projection")
    if projection:
        lines += ["", f"Retained compiler table: {projection['selected_rows']} of "
                  f"{projection['input_rows']} rows join this cohort; "
                  f"{len(projection['excluded_functions'])} outside it, "
                  f"{len(projection['missing_functions'])} missing. "
                  "This projection does not establish a fresh matching-image build."]
    failure = summary.get("pipeline_failure")
    if failure:
        lines += ["", f"Pipeline blocker in `{failure['scope']}`: "
                  f"`{failure['stage']}/{failure['failure']}`; raw `{failure['evidence']}`. "
                  "No function cause or composed execution count is inferred from this failure."]
    for control in summary.get("native_controls", []):
        equal = "matched" if control["compare_exit"] == 0 else "did not match"
        lines += ["", f"Native BusyBox control: command exits {control['before_exit']}/"
                  f"{control['after_exit']}; cmp exit {control['compare_exit']} "
                  f"(outputs {equal}); bindings {control['bound']}. "
                  "This control supplies no compiled execution count."]
    if summary["running"] is None:
        evidence = ("Stock loads measured; substitution and execution are unmeasured."
                    if "stock_loaded" in summary else
                    "Host open is not stock-verifier admission or execution."
                    if "host_opened" in summary else
                    "Admission and execution are unmeasured.")
        label = ("Stock-load checkpoint" if "stock_loaded" in summary else
                 "Host-open checkpoint" if "host_opened" in summary else "Compiler checkpoint")
        lines += ["", f"{label} `{revision}`; raw `{raw}`. "
                  "No completed KVM BusyBox oracle. " + evidence]
    else:
        calls = (f"compiled calls {summary['compiled_calls']}/{summary['trace_calls']} "
                 f"({100 * summary['compiled_calls'] / summary['trace_calls']:.4f}%)"
                 if summary["trace_calls"] else
                 f"compiled calls {summary['compiled_calls']}; executed-call share unmeasured "
                 "(no trace denominator)")
        lines += ["", f"Round `{revision}`; raw `{raw}`. "
                  f"Substituted {summary['substituted']}, exercised {summary['exercised']}, "
                  f"{calls}; fallbacks {summary['fallbacks']}; "
                  f"first divergence {summary['first_divergence']}. "
                  f"Workload oracle {'passed' if summary['workload_ok'] else 'failed'}."]
        if "stock_loaded" in summary:
            lines[-1] += f" Admission-to-running gap {summary['stock_loaded'] - summary['running']}."
    movement = summary.get("movement")
    if movement is not None:
        compiler = (f"{movement['compiler_candidates_before']} → {movement['compiler_candidates_after']} "
                    f"(gained {len(movement['compiler_gained'])}, lost {len(movement['compiler_lost'])})"
                    if movement["compiler_candidates_before"] is not None and
                    movement["compiler_candidates_after"] is not None else "incomplete")
        running = (f"{movement['running_before']} → {movement['running_after']} "
                   f"({movement['running_delta']:+d})" if movement["running_delta"] is not None
                   else "not comparable; execution unmeasured in at least one report")
        stock = (f"stock loads {movement['stock_loaded_before']} → {movement['stock_loaded_after']} "
                 f"({movement['stock_loaded_delta']:+d}); "
                 if movement.get("stock_loaded_delta") is not None else "")
        opened = (f"host opens {movement['host_opened_before']} → {movement['host_opened_after']} "
                  f"({movement['host_opened_delta']:+d}); "
                  if movement.get("host_opened_delta") is not None else "")
        lines += ["", f"Compared with `{summary['previous_report']}`: compiler candidates {compiler}; "
                  f"{opened}{stock}running {running}. Changed known first outcomes {movement['changed_functions']}; "
                  f"roots pending comparison {movement.get('pending_comparison', 0)}; "
                  f"raw `{raw}/changes.tsv`."]
    snapshot = summary.get("python_restoration")
    if snapshot is not None:
        if "error" in snapshot:
            lines += ["", f"Python restoration snapshot unavailable; see `{raw}/summary.json`. Measurement retained."]
        else:
            flag = "**Python restoration flag:**" if snapshot["present"] else "Python restoration snapshot:"
            lines += ["", f"{flag} {snapshot['present']}/{snapshot['removed_python_paths']} "
                      "deleted paths present. Presence does not establish product use; "
                      f"raw `{raw}/python/restored.tsv`."]
    lines += [f"Full classes and per-function outcomes: `{raw}/summary.json`, `{raw}/end-to-end.tsv`.",
              "Arena compat provides isolation, not verification."]
    return "\n".join(lines) + "\n"


def status_text(summary, revision, raw, existing):
    """Keep the completed execution headline and a compact latest-stage table."""
    before = existing.split("<!-- UNIFIED_ROUND_BEGIN -->", 1)[0]
    if summary["running"] is None:
        headline = next((line for line in existing.splitlines()
                         if line.startswith(("**End-to-end running:",
                                             "**Latest completed end-to-end running:")) and
                         "not yet measured" not in line),
                        "**End-to-end running: not yet measured.**")
        scope = "Checkpoint; execution unmeasured. Latest completed details are in history."
    else:
        headline = f"**End-to-end running: {summary['running']}/{summary['cohort_size']}**"
        scope = (f"Substituted {summary['substituted']}; exercised {summary['exercised']}; "
                 f"compiled calls {summary['compiled_calls']}; fallbacks {summary['fallbacks']}; "
                 f"divergence {summary['first_divergence']}. "
                 "Call share unmeasured." if not summary.get("trace_calls") else
                 f"Substituted {summary['substituted']}; exercised {summary['exercised']}; "
                 f"compiled calls {summary['compiled_calls']}/{summary['trace_calls']}; "
                 f"fallbacks {summary['fallbacks']}; "
                 f"divergence {summary['first_divergence']}.")
        scope += f" Workload oracle {'passed' if summary['workload_ok'] else 'failed'}."
    lines = [headline, "", f"Latest table: `{summary['canonical_cohort']}`, `{revision}`. {scope}", "",
             "| First stage | Functions | Leading failure classes |",
             "| --- | ---: | --- |"]
    counts = summary["first_stage_counts"]
    for stage, count in sorted(counts.items(), key=lambda item: -item[1]):
        if stage == "running":
            continue
        if stage.startswith("pending_"):
            continue
        classes = [c for c in summary["clusters"] if c["stage"] == stage]
        reason = "; ".join(f"{c['failure']} {c['functions']}" for c in classes[:2]) or "Unmeasured"
        lines.append(f"| {stage} | {count} | {reason.replace('|', '/').replace(chr(10), ' ')} |")
    pending = {stage: count for stage, count in counts.items() if stage.startswith("pending_")}
    if pending:
        reason = "; ".join(f"{stage.removeprefix('pending_')} {count}" for stage, count in pending.items())
        lines.append(f"| pending | {sum(pending.values())} | {reason} |")
    lines += ["", f"Emitted {summary.get('compiler_emitted', 'unknown')}; stock admitted "
              f"{summary.get('stock_loaded', 'unknown')}; BTF resolution failures "
              f"{counts.get('resolve', 0) if 'stock_loaded' in summary else 'unmeasured'}; "
              "native permission rejections "
              f"{summary.get('import_rejections', 'unknown')}. Full diagnostics: `{raw}/summary.json`."]
    if summary["running"] is not None and "stock_loaded" in summary:
        lines[-1] += f" Admission-to-running gap {summary['stock_loaded'] - summary['running']}."
    projection = summary.get("build_projection")
    if projection:
        lines += ["", f"Retained producer projection: {projection['selected_rows']}/{projection['input_rows']} "
                  f"rows; {len(projection['excluded_functions'])} excluded, "
                  f"{len(projection['missing_functions'])} missing. No matching-source rebuild."]
    hubs = summary.get("import_hubs", [])
    if hubs:
        lines += ["", "| Blocking callee | Roots affected | Form class |", "| --- | ---: | --- |"]
        # The raw table retains every hub; STATUS only needs the largest ones.
        for hub in hubs[:3]:
            lines.append(f"| {hub['callee']} | {hub['functions']} | {hub['failure']} |")
    snapshot = summary.get("python_restoration", {})
    if "present" in snapshot:
        flag = "**Python restoration flag:**" if snapshot["present"] else "Removed Python paths present:"
        lines += ["", f"{flag} {snapshot['present']}/{snapshot['removed_python_paths']} "
                  f"(filesystem snapshot, not a use claim); `{raw}/python/restored.tsv`."]
    lines += ["", "Arena compat isolates, not verifies. [Inputs/handoff](REPIN.md); "
              "[round history](../../docs/history/m2-busybox-unified-rounds.md)."]
    return before + "<!-- UNIFIED_ROUND_BEGIN -->\n" + "\n".join(lines) + "\n<!-- UNIFIED_ROUND_END -->\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    tables = parser.add_mutually_exclusive_group(required=True)
    tables.add_argument("--outcomes", type=Path)
    tables.add_argument("--build", type=Path,
                        help="final compiler build.tsv (function, stage, reason)")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--guest-log", type=Path)
    mode.add_argument("--checkpoint", action="store_true",
                      help="report compiler progress with execution unmeasured")
    parser.add_argument("--revision", required=True)
    parser.add_argument("--canonical-manifest", type=Path,
                        help="frozen matching-image cohort manifest; defaults to the published set")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--previous", type=Path,
                        help="previous report directory for canonical outcome movement")
    parser.add_argument("--cut-functions", type=Path,
                        help="C++ cut inventory functions.tsv for unavailable-import hubs")
    parser.add_argument("--cut-bindings", type=Path,
                        help="C++ cut bindings.tsv for unavailable-import hubs")
    parser.add_argument("--stock-loads", type=Path,
                        help="checkpoint TSV: function, accepted (0/1), failure, detail")
    parser.add_argument("--stock-log", type=Path,
                        help="completed four-vCPU stock-load guest log; raw gzip console supported")
    parser.add_argument("--host-opens", type=Path,
                        help="host diagnostic TSV: function, opened (0/1), failure, detail")
    parser.add_argument("--pipeline-failure", type=Path,
                        help="scoped pipeline failure report (scope, stage, failure); no execution credit")
    parser.add_argument("--project-build", action="store_true",
                        help="join a retained build table to the current cohort; report excluded/missing roots")
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    if bool(args.cut_functions) != bool(args.cut_bindings):
        parser.error("--cut-functions and --cut-bindings are used together")
    if args.stock_loads and not args.stock_log:
        parser.error("--stock-loads requires --stock-log")
    if args.stock_log and (not (args.checkpoint or args.guest_log) or
                           (not args.stock_loads and not args.build)):
        parser.error("--stock-log requires --checkpoint or --guest-log and --stock-loads or --build")
    if args.host_opens and (not args.checkpoint or args.stock_log):
        parser.error("--host-opens requires --checkpoint without --stock-log")
    if args.project_build and (not args.build or not args.checkpoint or
                               args.stock_loads or args.host_opens):
        parser.error("--project-build requires --build --checkpoint; stock verdicts come from --stock-log")
    canonical, names = selection(args.canonical_manifest)
    with (args.outcomes or args.build).open(newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    projection = None
    if args.project_build:
        rows, projection = project_build(rows, names)
    build = rows
    if args.build:
        rows = build_outcomes(rows)
    if args.host_opens:
        with args.host_opens.open(newline="") as stream:
            outcomes, summary = open_checkpoint(rows, names, csv.DictReader(stream, delimiter="\t"))
        summary["host_open_table"] = str(args.host_opens.resolve())
    elif args.stock_log:
        log, recovery = decode_console(args.stock_log.read_text(errors="replace"))
        if args.stock_loads:
            with args.stock_loads.open(newline="") as stream:
                loads = list(csv.DictReader(stream, delimiter="\t"))
            pending = []
        else:
            loads, pending = stock_verdicts(build, log)
        outcomes, summary = stock_checkpoint(rows, names, loads, log)
        if args.guest_log:
            stock_loaded = summary["stock_loaded"]
            outcomes, summary = summarize(outcomes, names, args.guest_log.read_text(errors="replace"))
            summary["stock_loaded"] = stock_loaded
        summary.update(console_recovery=recovery, unparsed_stock_cases=pending)
        summary["stock_guest_log"] = str(args.stock_log.resolve())
    elif args.checkpoint:
        outcomes, summary = checkpoint(rows, names)
    else:
        outcomes, summary = summarize(rows, names, args.guest_log.read_text(errors="replace"))
    revision = subprocess.check_output([
        "git", "rev-parse", args.revision + "^{commit}"], cwd=ROOT, text=True).strip()
    summary.update(revision=revision,
                   guest_log=str(args.guest_log.resolve()) if args.guest_log else None,
                   canonical_cohort=canonical["cohort"])
    if projection is not None:
        summary["build_projection"] = projection
    if args.pipeline_failure:
        summary["pipeline_failure"] = {
            **json.loads(args.pipeline_failure.read_text()),
            "evidence": str(args.pipeline_failure.resolve())}
    args.out.mkdir(parents=True, exist_ok=True)
    if args.cut_functions:
        with args.cut_functions.open(newline="") as stream:
            inventory = list(csv.DictReader(stream, delimiter="\t"))
        with args.cut_bindings.open(newline="") as stream:
            summary["import_hubs"] = sorted(summary.get("import_hubs", []) + import_hubs(
                outcomes, inventory, csv.DictReader(stream, delimiter="\t")),
                key=lambda item: (-item["functions"], item["callee"]))
    if "import_hubs" in summary:
        with (args.out / "import-hubs.tsv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=("callee", "functions", "failure"),
                                    delimiter="\t", lineterminator="\n")
            writer.writeheader()
            writer.writerows(summary["import_hubs"])
    if args.previous:
        with (args.previous / "end-to-end.tsv").open(newline="") as stream:
            previous = list(csv.DictReader(stream, delimiter="\t"))
        changes, summary["movement"] = compare_rounds(
            outcomes, summary, previous,
            json.loads((args.previous / "summary.json").read_text()))
        summary["previous_report"] = str(args.previous)
        with (args.out / "changes.tsv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=("function", "before_stage", "before_failure",
                                                       "after_stage", "after_failure"),
                                    delimiter="\t", lineterminator="\n")
            writer.writeheader()
            writer.writerows(changes)
    summary["python_restoration"] = python_snapshot(args.out)
    stages = Counter(row["first_failure_stage"] or
                     ("pending_" + row["pending_stage"] if row.get("pending_stage") else "running")
                     for row in outcomes)
    summary["first_stage_counts"] = dict(stages)
    if any("compiler_emitted" in row for row in outcomes):
        summary["compiler_emitted"] = sum(row.get("compiler_emitted") == "1" for row in outcomes)
    (args.out / "first-stage-counts.json").write_text(json.dumps(dict(stages), indent=2) + "\n")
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
        status.write_text(status_text(summary, revision[:12], args.out, existing))
        history = ROOT / "docs/history/m2-busybox-unified-rounds.md"
        if not history.exists():
            history.write_text("# Unified BusyBox rounds and compiler checkpoints\n\n")
        with history.open("a") as stream:
            stream.write(f"## {revision[:12]}\n\n" + text + "\n")
    print(text, end="")


if __name__ == "__main__":
    main()
