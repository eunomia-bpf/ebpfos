#!/usr/bin/env python3
"""Rerun the four ownership cuts with scaled measured execution weights."""
import argparse
import collections
import csv
import pathlib

import plan
import yaml


def boundary(plan_row):
    """Sites and placements, excluding the scenario-dependent observed count."""
    combined = plan_row["combined_cut"]
    fields = collections.Counter(
        (row["source"], row["function"], row["struct"], row["field"],
         row["direction"], row["location"], row["scope_candidate"],
         row["memory_ssa"]) for row in combined["crossings"])
    imports = collections.Counter(
        (row["source"], row["caller"], row["callee"], row["location"])
        for row in combined["imports"])
    return set(combined["inside_functions"]), fields, imports


def changed_count(current, reference):
    if isinstance(current, set):
        return len(current ^ reference)
    return sum((current - reference).values()) + sum((reference - current).values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ir", type=pathlib.Path, required=True)
    parser.add_argument("--inventory", type=pathlib.Path, required=True)
    parser.add_argument("--dynamic", type=pathlib.Path, required=True)
    parser.add_argument("--solver", type=pathlib.Path, required=True)
    parser.add_argument("--reference-contract", type=pathlib.Path)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args()
    data = plan.read_ir(args.ir, args.inventory)
    measured = plan.dynamics(args.dynamic)
    providers = plan.exported_providers(data)
    definitions = plan.external_definitions(data)
    cases = {}
    for factor in (0, 1, 2, 10):
        dynamic = collections.Counter({key: count * factor
                                       for key, count in measured.items()})
        for name, (module, table) in plan.TARGET.items():
            local = plan.cut(module, table, data, plan.PRIVATE[name], dynamic,
                             args.solver, providers, name in {"brd", "dummy"},
                             definitions)
            local["combined_cut"] = plan.combined_cut(
                module, local, data, plan.PRIVATE[name], dynamic,
                args.solver, definitions, providers)
            cases[name, factor] = local
    if args.reference_contract:
        reference = yaml.safe_load(args.reference_contract.read_text())["objects"]
        for name in plan.TARGET:
            measured_case = cases[name, 1]
            if boundary(measured_case) != boundary(reference[name]) or any(
                measured_case["combined_cut"][field] !=
                    reference[name]["combined_cut"][field]
                for field in ("crossings_before", "crossings_after")
            ):
                raise ValueError(f"{name}: measured cut differs from reference contract")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("object", "dynamic_factor", "local_before", "local_after",
                         "combined_before", "combined_after", "weighted_cut_cost",
                         "matched_executions", "inside_functions",
                         "changed_inside", "changed_field_crossings", "changed_imports"))
        for name in plan.TARGET:
            reference = boundary(cases[name, 1])
            for factor in (0, 1, 2, 10):
                local = cases[name, factor]
                combined = local["combined_cut"]
                changed = [changed_count(left, right) for left, right in
                           zip(boundary(local), reference)]
                writer.writerow((name, factor, local["crossings_before"],
                                 local["crossings_after"],
                                 combined["crossings_before"],
                                 combined["crossings_after"],
                                 combined["weighted_cut_cost"],
                                 combined["matched_dynamic_executions"],
                                 len(combined["inside_functions"]),
                                 *changed))
    with args.out.with_name("changes.tsv").open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("object", "dynamic_factor", "kind", "change", "site",
                         "multiplicity"))
        for name in plan.TARGET:
            reference = boundary(cases[name, 1])
            for factor in (0, 2, 10):
                for kind, current, measured_case in zip(
                    ("inside_function", "field_crossing", "import"),
                    boundary(cases[name, factor]), reference
                ):
                    for change, sites in (("added", current - measured_case),
                                          ("removed", measured_case - current)):
                        counts = ({site: 1 for site in sites} if isinstance(sites, set)
                                  else sites)
                        for site in sorted(counts, key=str):
                            writer.writerow((name, factor, kind, change,
                                             " | ".join(site) if isinstance(site, tuple)
                                             else site, counts[site]))


if __name__ == "__main__":
    main()
