#!/usr/bin/env python3
"""Compare proposed L1 service ABIs and static kfunc-set membership in one image."""

import argparse
from collections import Counter
import csv
from pathlib import Path
import subprocess

from btf_set8_membership import membership


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--services", type=Path, required=True,
                        help="service-dwarf.tsv from the same planner build")
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--probe", type=Path, required=True,
                        help="btf_function_probe built for this audit")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with args.services.open(newline="") as file:
        services = list(csv.DictReader(file, delimiter="\t"))
    names = sorted({row["callee"] for row in services})
    result = subprocess.run([str(args.probe), str(args.image), *names],
                            check=True, capture_output=True, text=True)
    functions = {row["symbol"]: row for row in csv.DictReader(result.stdout.splitlines(),
                                                               delimiter="\t")}
    if set(functions) != set(names):
        raise ValueError("BTF probe omitted or added service names")
    sets, members = membership(args.image)
    fields = ("consumer", "callee", "effect_kind", "provider", "llvm_signature",
              "btf_status", "btf_func_id", "btf_proto_id", "btf_abi",
              "static_set8_status", "sets", "local_sites", "combined_sites")
    counts = Counter()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="") as file:
        writer = csv.DictWriter(file, fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for service in services:
            function = functions[service["callee"]]
            func_id = int(function["func_id"])
            if function["status"] != "abi_shape":
                btf_status = function["status"]
            elif function["abi_signature"] != service["llvm_signature"]:
                btf_status = "coarse_abi_mismatch"
            else:
                btf_status = "coarse_abi_match"
            found = members.get(func_id, ()) if func_id else ()
            if not func_id:
                set_status = "no_btf_func_id"
            elif found:
                set_status = "present_in_vmlinux_set8"
            else:
                set_status = "absent_from_vmlinux_set8"
            counts[(btf_status, set_status)] += 1
            writer.writerow({
                "consumer": service["consumer"], "callee": service["callee"],
                "effect_kind": service["effect_kind"], "provider": service["provider"],
                "llvm_signature": service["llvm_signature"], "btf_status": btf_status,
                "btf_func_id": func_id, "btf_proto_id": function["proto_id"],
                "btf_abi": function["abi_signature"], "static_set8_status": set_status,
                "sets": ",".join(sorted(found)), "local_sites": service["local_sites"],
                "combined_sites": service["combined_sites"]})
    print(f"set8_symbols={sets} service_names={len(names)} pairs={len(services)}")
    for (btf_status, set_status), count in sorted(counts.items()):
        print(f"{btf_status} {set_status}: pairs={count}")


if __name__ == "__main__":
    main()
