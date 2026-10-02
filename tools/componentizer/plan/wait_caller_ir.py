#!/usr/bin/env python3
"""Screen whether an LLVM IR wait call is reached with its exact lock operand held.

This is a bounded same-SSA control-flow audit, not an alias or lock proof.
The wait callee is assumed to return holding the lock, as separately audited.
"""

import argparse
from collections import deque
from pathlib import Path
import re

from wait_handoff_ir import body


LABEL = re.compile(r"^([\w.]+):")
TARGET = re.compile(r"\blabel %([\w.]+)")
CALL = re.compile(r"\b(?:tail )?call\s+.*@([\w.]+)\(")
POINTER = re.compile(r"\bptr\s+(?:noundef\s+|nonnull\s+|align\s+\d+\s+)*(%[\w.]+)")


def blocks(lines):
    result = {"entry": []}
    current = "entry"
    for line in lines:
        if match := LABEL.match(line):
            current = match[1]
            if current in result:
                raise ValueError(f"duplicate block {current}")
            result[current] = []
        else:
            result[current].append(line)
    return result


def successors(lines):
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("br "):
            return TARGET.findall(line)
        if stripped.startswith("callbr "):
            return TARGET.findall(" ".join(lines[index:]))
        if stripped.startswith("switch "):
            return TARGET.findall(" ".join(lines[index:]))
        if stripped.startswith(("ret ", "unreachable", "resume ")):
            return []
        if stripped.startswith(("invoke ", "indirectbr ", "catchswitch ")):
            raise ValueError(f"unsupported terminator: {stripped.split()[0]}")
    raise ValueError("block has no recognized terminator")


def audit(ir_blocks, wait, lock, unlock):
    sites = []
    for block, lines in ir_blocks.items():
        for index, line in enumerate(lines):
            match = CALL.search(line)
            if match and match[1] == wait:
                pointer = POINTER.search(line)
                if pointer is None:
                    raise ValueError(f"wait without SSA pointer in {block}")
                sites.append((block, index, pointer[1]))
    if not sites:
        raise ValueError(f"no calls to {wait}")

    rows = []
    for site_block, site_index, pointer in sites:
        outcomes = set()
        seen = set()
        queue = deque([("entry", False)])
        while queue:
            block, held = queue.popleft()
            if (block, held) in seen:
                continue
            seen.add((block, held))
            lines = ir_blocks[block]
            for index, line in enumerate(lines):
                match = CALL.search(line)
                if match:
                    operand = POINTER.search(line)
                    if operand and operand[1] == pointer:
                        if match[1] == lock:
                            held = True
                        elif match[1] == unlock:
                            held = False
                    if (block, index) == (site_block, site_index):
                        outcomes.add(held)
            for target in successors(lines):
                if target not in ir_blocks:
                    raise ValueError(f"missing successor block {target}")
                queue.append((target, held))
        status = "held_on_all_reachable_paths" if outcomes == {True} else "unresolved"
        rows.append((site_block, pointer, status, ",".join(map(str, sorted(outcomes)))))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ir", type=Path, required=True)
    parser.add_argument("--function", action="append", required=True)
    parser.add_argument("--wait", default="do_wait_intr_irq")
    parser.add_argument("--lock", default="_raw_spin_lock_irq")
    parser.add_argument("--unlock", default="_raw_spin_unlock_irq")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    lines = args.ir.read_text().splitlines()
    rows = []
    for function in args.function:
        for block, pointer, status, outcomes in audit(
                blocks(body(lines, function)), args.wait, args.lock, args.unlock):
            rows.append((function, block, pointer, status, outcomes))
    output = "function\tblock\toperand\tstatus\treaching_lock_states\n"
    output += "".join("\t".join(row) + "\n" for row in rows)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(output)
    print(output, end="")


if __name__ == "__main__":
    main()
