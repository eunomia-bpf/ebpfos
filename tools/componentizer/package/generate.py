#!/usr/bin/env python3
"""Plan an ops-table package from kernel BTF and lane P's typed slot contract."""

import argparse
import json
from pathlib import Path

from btf import BTF
from plan import resolve
from wrapper import file_wrapper, net_wrapper


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--btf", type=Path, required=True,
                        help="bpftool btf dump file vmlinux format raw")
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--table", action="append", required=True)
    parser.add_argument("--source", type=Path,
                        help="discover an initializer absent from the planner cut")
    parser.add_argument("--source-ir", type=Path,
                        help="resolve a macro-expanded initializer from compiled source IR")
    parser.add_argument("--route-header", type=Path, required=True)
    parser.add_argument("--handle-base", type=lambda value: int(value, 0),
                        help="first object handle for grouped file classes")
    parser.add_argument("--advanced-native", action="store_true",
                        help="net xmit uses the registered native handle in advanced receive mode")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    btf = BTF(args.btf.read_text())
    plans = [resolve(btf, args.contract, table, args.route_header,
                     args.source, args.source_ir)
             for table in args.table]
    if len({plan["ops_type"] for plan in plans}) != 1:
        parser.error("grouped tables must share one ops type")
    result = dict(plans[0])
    if len(plans) > 1:
        result["tables"] = [plan["table"] for plan in plans]
        result["table"] = "+".join(result["tables"])
        result["methods"] = [item for plan in plans for item in plan["methods"]]
        result["method_mask"] = 0
        for plan in plans:
            result["method_mask"] |= plan["method_mask"]
    if result["ops_type"] == "net_device_ops" and len(plans) == 1:
        wrapper = net_wrapper(plans[0], args.advanced_native)
    elif result["ops_type"] == "file_operations" and args.handle_base is not None:
        try:
            wrapper = file_wrapper(plans, args.handle_base)
        except ValueError as error:
            wrapper = None
            (args.out / "unsupported-wrapper.txt").write_text(str(error) + "\n")
        result["handle_base"] = args.handle_base
    elif result["ops_type"] in ("block_device_operations", "blk_mq_ops") and len(plans) == 1:
        wrapper = None
    else:
        wrapper = None
    (args.out / "package-plan.json").write_text(json.dumps(result, indent=2) + "\n")
    (args.out / "method-mask.txt").write_text(f"0x{result['method_mask']:x}\n")
    if wrapper is not None:
        (args.out / "wrapper.c").write_text(wrapper)
    print(f"PACKAGE_PLAN table={result['table']} methods={len(result['methods'])} "
          f"mask=0x{result['method_mask']:x}")


if __name__ == "__main__":
    main()
