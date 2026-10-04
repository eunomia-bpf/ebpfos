#!/usr/bin/env python3
"""Summarize real bundle-runner output; unmeasured call costs stay null."""
import argparse
import csv
import json
from pathlib import Path
import re


def fields(line):
    values = {}
    for key, value in re.findall(r"(\w+)=([^\s]+)", line):
        values[key] = int(value) if re.fullmatch(r"-?\d+", value) else value
    return values


def summarize(console, coverage):
    text = console.read_text()
    lines = text.splitlines()
    loads, phases, current, done = [], [], None, None
    entry_hits, subprogram_hits, observers = {}, {}, 0
    entry = None
    for line in lines:
        if line.startswith("LK_BUNDLE_LOAD "):
            current = {**fields(line), "verification_us": {}, "members": [], "functions": []}
            loads.append(current)
        elif line.startswith("LK_VERIFIER_BEGIN "):
            entry = fields(line)["entry"]
        elif line.startswith("LK_VERIFIER_END"):
            entry = None
        elif entry and line.startswith("verification time "):
            current["verification_us"][entry] = int(line.split()[2])
        elif line.startswith("LK_MEMBER "):
            current["members"].append(fields(line))
        elif line.startswith("LK_FUNCTION "):
            current["functions"].append(fields(line))
        elif line.startswith("LK_COMPOSED "):
            row = fields(line)
            if row["calls"]:
                entry_hits.setdefault(row["phase"], set()).add(row["symbol"])
        elif line.startswith("LK_SUBPROGRAM "):
            row = fields(line)
            if row["calls"]:
                subprogram_hits.setdefault(row["phase"], set()).add(row["member"])
        elif line.startswith("LK_TIMED_MEMBER "):
            row = fields(line)
            if row["calls"]:
                subprogram_hits.setdefault(row["phase"], set()).add(row["target"])
        elif line.startswith("LK_PHASE "):
            phases.append(fields(line))
        elif line.startswith("LK_DONE "):
            done = fields(line)
        elif line.startswith("LK_OBSERVERS "):
            observers = fields(line)["programs_loaded"]
    if not done or "LK_GUEST_RC=0" not in text:
        raise ValueError("bundle run did not complete successfully; preserve raw rejection")
    initial = {}
    for load in loads:
        initial.setdefault(load.get("component", "single"), load)
    members = [member for load in initial.values() for member in load["members"]]
    with coverage.open() as table:
        rows = list(csv.DictReader(table, delimiter="\t"))
    # Paired census column names are part of the published coverage format.
    selected = {item["symbol"] for item in members}
    paired = [row for row in rows if row["function"] in selected]
    if {row["function"] for row in paired} != selected:
        raise ValueError("selected functions missing from paired cohort")
    for phase in phases:
        entries = entry_hits.get(phase["phase"], set())
        subprograms = subprogram_hits.get(phase["phase"], set())
        phase["observed_linked_members"] = len(entries | subprograms)
        phase["additional_observed_subprograms"] = sorted(subprograms - entries)
        phase["confirmed_source_functions"] = phase["exercised"] + len(subprograms - entries)
    source_copies = [function for load in initial.values() for function in load["functions"]
                     if function["member"] in selected]
    return {
        "raw_console": str(console), "cpus": int(re.search(r"^LK_CPUS (\d+)$", text, re.M)[1]),
        "programs_loaded": done["programs_loaded"],
        "observer_programs_loaded": observers,
        "component_and_observer_programs_loaded": done["programs_loaded"] + observers,
        "linked_component_objects": len(initial),
        "active_component_programs": phases[0]["programs"],
        "linked_members": len(members),
        "global_members": sum(item["policy"] == "global" for item in members),
        "static_members": sum(item["policy"] == "static" for item in members),
        "linked_body_copies": sum(item["loaded_copies"] for item in members),
        "source_member_copies": members,
        "source_body_jit_bytes": sum(item.get("jited_bytes", 0) for item in source_copies),
        "source_jit_copies": source_copies,
        "linked_duplication_factor": sum(item["loaded_copies"] for item in members) / len(members),
        "paired_per_function_admitted": sum(row["guest_load"] == "pass" for row in paired),
        "paired_cohort_functions": len(rows),
        "full_linked_cohort_measured": False,
        "bundle_loads": loads, "phases": phases,
        "epoch_pass": "LK_EPOCH_PASS" in text,
        "call_cost_ns": {"intra_component": None, "cross_component_l1": None},
        "reference_cost_ns": {"s_in_program": [13.4, 14.1], "s_native_boundary": [141, 149]},
        "reference_costs_same_image": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("console", type=Path)
    parser.add_argument("--coverage", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = summarize(args.console, args.coverage)
    args.out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: result[k] for k in ("programs_loaded", "linked_members",
          "global_members", "static_members", "paired_per_function_admitted", "phases")}))


if __name__ == "__main__":
    main()
