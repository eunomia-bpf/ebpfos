#!/usr/bin/env python3
"""Create table-driven fail-closed MVP matrix mutants."""

import argparse
import copy
import json
import pathlib


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matrix", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    matrix = json.loads(pathlib.Path(args.matrix).read_text(encoding="utf-8"))
    mutations = {}

    value = copy.deepcopy(matrix)
    value["roles"].pop()
    mutations["missing-role"] = value
    value = copy.deepcopy(matrix)
    value["roles"][0]["artifact"]["format"] = "koperation-native-component"
    mutations["native-component-class"] = value
    value = copy.deepcopy(matrix)
    value["closure_complete"] = True
    mutations["false-closure"] = value
    value = copy.deepcopy(matrix)
    value["roles"][0]["status"] = "closed-canonical-ebpf"
    value["roles"][0]["artifact"]["status"] = "closed-canonical-ebpf"
    mutations["unproved-owner"] = value
    value = copy.deepcopy(matrix)
    value["roles"][0]["runtime_proof"]["oracles"][0] = "UNKNOWN"
    mutations["unknown-placeholder"] = value

    output = pathlib.Path(args.output)
    for name, mutant in mutations.items():
        (output / f"{name}.json").write_text(
            json.dumps(mutant, sort_keys=True, separators=(",", ":")) + "\n",
            encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
