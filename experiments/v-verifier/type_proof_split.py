#!/usr/bin/env python3
"""Triage cut-mode first failures without treating loader errors as verifier proof.

Input is the raw per-case TSV extracted from the matching-image KVM logs.
The output is a conservative first-failure audit, not a claim that a type
candidate will be admitted after one source-type recovery.
"""

import argparse
import csv
from collections import Counter
from pathlib import Path
import re


TYPE_LOSS = re.compile(
    r"invalid mem access 'scalar'|type=scalar expected=percpu|pointer type UNKNOWN"
)
NON_TYPE = (
    "calling kernel function ",
    "not registered as a KOperation",
    "map is exclusively owned",
    "R11 is invalid",
    "last insn is not an exit",
    "variable args is unsupported",
    "return type STRUCT is unsupported",
)
OUTSIDE_TYPE_SPLIT = {
    "libbpf_open_failed", "libbpf_load_failed", "unresolved_external_btf",
    "verifier_unknown_opcode",
}


def classify(row):
    failure = row["first_failure"]
    error = row["raw_error"]
    if failure in OUTSIDE_TYPE_SPLIT:
        return "outside", failure
    if any(fragment in error for fragment in NON_TYPE):
        return "outside", "import_or_program_form"
    if TYPE_LOSS.search(error):
        return "a_candidate", "scalar_or_unknown_pointer"
    if not error or "from 15 to 71: safe" in error:
        return "outside", "interleaved_or_missing_diagnostic"
    if failure in {"verifier_pointer_type", "verifier_invalid_access",
                   "verifier_reject"}:
        return "b_observed", "full_type_alone_cannot_clear_first_failure"
    return "outside", "other"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("fentry", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.raw.open(newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    with args.fentry.open(newline="") as stream:
        typed = {row["function"]: row for row in csv.DictReader(stream, delimiter="\t")}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    with args.output.open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("id", "function", "source", "first_failure", "split",
                         "reason", "raw_error", "typed_entry_error"))
        for row in rows:
            split, reason = classify(row)
            counts[split] += 1
            typed_error = typed.get(row["function"], {}).get("fentry_error", "") or "-"
            writer.writerow((row["id"], row["function"], row["source"],
                             row["first_failure"], split, reason,
                             row["raw_error"], typed_error))
    print(" ".join(f"{key}={counts[key]}" for key in
                   ("a_candidate", "b_observed", "outside")))


if __name__ == "__main__":
    main()
