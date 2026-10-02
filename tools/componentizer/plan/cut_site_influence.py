#!/usr/bin/env python3
"""Vary one matched dynamic field key at a time in a combined cut."""
import argparse
import collections
import csv
import pathlib

import plan
import yaml
from cut_sensitivity import boundary, changed_count


def solve(name, data, dynamic, solver, providers, definitions):
    module, table = plan.TARGET[name]
    local = plan.cut(module, table, data, plan.PRIVATE[name], dynamic, solver,
                     providers, name in {"brd", "dummy"}, definitions)
    local["combined_cut"] = plan.combined_cut(
        module, local, data, plan.PRIVATE[name], dynamic, solver,
        definitions, providers)
    return local


def matched_keys(name, local, data, dynamic):
    module, _ = plan.TARGET[name]
    functions = {(module, fn) for fn in
                 local["inside_functions"] + local["outside_functions"]}
    for entry in local["external_entry_slots"]:
        functions.update((entry["source"], fn)
                         for fn in entry["source_unit_closure"])
    keys = set()
    for source, fn in functions:
        for site_fn, cls, field, mode, location, *_ in data[source]["sites"]:
            if site_fn != fn:
                continue
            key = (pathlib.Path(source).name, fn, cls, field, mode,
                   location.rsplit(":", 1)[-1])
            if dynamic[key]:
                keys.add(key)
    return sorted(keys)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ir", type=pathlib.Path, required=True)
    parser.add_argument("--inventory", type=pathlib.Path, required=True)
    parser.add_argument("--dynamic", type=pathlib.Path, required=True)
    parser.add_argument("--solver", type=pathlib.Path, required=True)
    parser.add_argument("--reference-contract", type=pathlib.Path, required=True)
    parser.add_argument("--object", choices=plan.TARGET, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args()
    data = plan.read_ir(args.ir, args.inventory)
    measured = plan.dynamics(args.dynamic)
    providers = plan.exported_providers(data)
    definitions = plan.external_definitions(data)
    baseline = solve(args.object, data, measured, args.solver, providers, definitions)
    reference = yaml.safe_load(args.reference_contract.read_text())["objects"][args.object]
    if boundary(baseline) != boundary(reference):
        raise ValueError("measured cut differs from reference contract")
    original = boundary(baseline)
    keys = matched_keys(args.object, baseline, data, measured)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("object", "module", "function", "struct", "field",
                         "direction", "source_line", "measured_executions",
                         "single_key_factor", "combined_after", "weighted_cut_cost",
                         "changed_inside", "changed_field_crossings",
                         "changed_imports"))
        for key in keys:
            for factor in (0, 2, 3, 10):
                dynamic = collections.Counter(measured)
                dynamic[key] = measured[key] * factor
                candidate = solve(args.object, data, dynamic, args.solver,
                                  providers, definitions)["combined_cut"]
                row = {"combined_cut": candidate}
                changes = [changed_count(current, previous) for current, previous
                           in zip(boundary(row), original)]
                writer.writerow((args.object, *key, measured[key], factor,
                                 candidate["crossings_after"],
                                 candidate["weighted_cut_cost"], *changes))


if __name__ == "__main__":
    main()
