#!/usr/bin/env python3
"""Report same-block unlock/schedule/relock order and operand identity in LLVM IR."""

import argparse
from pathlib import Path
import re


DEFINE = re.compile(r"^define\b.*@([A-Za-z_][\w.]*)\(.*\)\s*(?:#[0-9]+\s*)?(?:align\s+\d+\s*)?(?:!dbg\s+!\d+\s*)?\{")
LABEL = re.compile(r"^([\w.]+):")
POINTER = re.compile(r"\bptr\s+(?:noundef\s+|nonnull\s+|align\s+\d+\s+)*(%[\w.]+)")


def body(lines, name):
    start = next((i for i, line in enumerate(lines)
                  if (match := DEFINE.match(line)) and match[1] == name), None)
    if start is None:
        raise ValueError(f"definition not found: {name}")
    end = next(i for i in range(start + 1, len(lines)) if lines[i] == "}")
    return lines[start + 1:end]


def audit(lines, unlock, schedule, relock):
    names = {unlock: "unlock", schedule: "schedule", relock: "relock"}
    calls = []
    block = "entry"
    returns = 0
    for index, line in enumerate(lines):
        if match := LABEL.match(line):
            block = match[1]
        if re.search(r"\bret\s+", line):
            returns += 1
        for symbol, kind in names.items():
            if re.search(r"\bcall\s+.*@" + re.escape(symbol) + r"\(", line):
                match = POINTER.search(line) if kind != "schedule" else None
                calls.append((kind, block, index, match[1] if match else ""))
    kinds = [call[0] for call in calls]
    same_block = len({call[1] for call in calls}) == 1
    same_operand = len(calls) == 3 and calls[0][3] and calls[0][3] == calls[2][3]
    ordered = kinds == ["unlock", "schedule", "relock"]
    status = "same_operand_ordered_block" if same_block and same_operand and ordered else "unresolved"
    return status, calls, returns


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ir", type=Path, required=True)
    parser.add_argument("--function", required=True)
    parser.add_argument("--unlock", required=True)
    parser.add_argument("--schedule", required=True)
    parser.add_argument("--relock", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    lines = args.ir.read_text().splitlines()
    status, calls, returns = audit(body(lines, args.function),
                                   args.unlock, args.schedule, args.relock)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("function\tstatus\tcall_sequence\tblocks\toperands\treturn_sites\n" +
                        f"{args.function}\t{status}\t" +
                        ",".join(call[0] for call in calls) + "\t" +
                        ",".join(call[1] for call in calls) + "\t" +
                        ",".join(call[3] for call in calls) + f"\t{returns}\n")
    print(args.out.read_text(), end="")


if __name__ == "__main__":
    main()
