#!/usr/bin/env python3
"""Propagate x86 operations that require lowering through direct calls."""

import argparse
import csv
from collections import deque
from pathlib import Path


def blocked_functions(functions, forms, table, classify=None, ready_forms=None):
    rules = {(row["kind"], row["asm_or_intrinsic_b64"],
              row["constraints_b64"], row["signature_b64"],
              row["side_effect"], row["call_kind"]): row["lowering"]
             for row in csv.DictReader(table, delimiter="\t")}
    names = {row["function"]: int(row["id"]) for row in functions}
    parents = [[] for _ in functions]
    # P replaces direct calls to these time readers with one L1 effect. Their
    # x86 clocksource bodies are therefore absent from the emitted closure.
    replaced_time_readers = {"ktime_get_real_ts64", "ktime_get_real_ts64_mg",
                             "ktime_get_coarse_real_ts64_mg"}
    for row in functions:
        for callee in filter(None, row["internal_callees"].split(",")):
            if functions[int(callee)]["function"] in replaced_time_readers:
                continue
            parents[int(callee)].append(int(row["id"]))
    direct = {}
    ready = (set((int(row[0]), tuple(row[1:])) for row in
                 csv.reader(ready_forms, delimiter="\t"))
             if ready_forms is not None else set())
    for index, row in enumerate(csv.reader(forms, delimiter="\t")):
        kind, form, constraints, signature, name, effect, call = row
        if (index, tuple(row)) in ready:
            continue
        if kind == "module_asm" or name not in names:
            continue
        # An empty asm template emits no x86 instruction. LLVM's BPF backend
        # handles its operand constraints and compiler clobbers directly; the
        # table's "unmapped" entry only means P has no rewrite for it.
        if kind == "asm" and not form:
            continue
        key = (kind, form, constraints, signature, effect, call)
        if rules.get(key, "unmapped") != "unmapped":
            continue
        ident = names[name]
        if ident not in direct:
            operation = ""
            if classify:
                semantic, status = classify({
                    "kind": kind, "asm_or_intrinsic_b64": form,
                    "constraints_b64": constraints,
                    "signature_b64": signature, "family": "others",
                    "lowering": "unmapped"})
                if semantic != "outside":
                    operation = semantic + ":" + status
            direct[ident] = (ident, operation)
    blocked = dict(direct)
    queue = deque(direct)
    while queue:
        child = queue.popleft()
        for caller in parents[child]:
            if caller not in blocked:
                blocked[caller] = blocked[child]
                queue.append(caller)
    return blocked, len(direct)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--functions", type=Path, required=True)
    parser.add_argument("--forms", type=Path, required=True)
    parser.add_argument("--table", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with args.functions.open() as stream:
        functions = list(csv.DictReader(stream, delimiter="\t"))
    with args.forms.open() as forms, args.table.open() as table:
        blocked, direct = blocked_functions(functions, forms, table)
    with args.out.open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("id", "reason_id", "reason_function", "koperation_class"))
        for ident, (reason, operation) in sorted(blocked.items()):
            writer.writerow((ident, reason, functions[reason]["function"],
                             operation))
    print(f"functions={len(functions)} direct_unmapped={direct} "
          f"closure_unmapped={len(blocked)}")


if __name__ == "__main__":
    main()
