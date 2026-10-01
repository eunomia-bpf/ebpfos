#!/usr/bin/env python3
"""Plan an ops-table package from kernel BTF and lane P's typed slot contract."""

import argparse
import json
from pathlib import Path

from btf import BTF
from plan import resolve


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--btf", type=Path, required=True,
                        help="bpftool btf dump file vmlinux format raw")
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--table", required=True)
    parser.add_argument("--route-header", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    result = resolve(BTF(args.btf.read_text()), args.contract,
                     args.table, args.route_header)
    (args.out / "package-plan.json").write_text(json.dumps(result, indent=2) + "\n")
    (args.out / "method-mask.txt").write_text(f"0x{result['method_mask']:x}\n")
    print(f"PACKAGE_PLAN table={args.table} methods={len(result['methods'])} "
          f"mask=0x{result['method_mask']:x}")


if __name__ == "__main__":
    main()
