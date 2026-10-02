#!/usr/bin/env python3
"""Report executable module assembly retained by U's linked C closures."""

import argparse
import base64
import csv
from collections import Counter
from pathlib import Path
import re
import subprocess


BRANCH = re.compile(
    r"\.byte\s+0xe9;\s*\.long\s+([A-Za-z_][\w.]*)\s*-\s*\(\.\s*\+\s*4\)"
)


def classify(row):
    assembly = base64.b64decode(row["assembly_b64"]).decode("utf-8", "replace")
    branch = BRANCH.search(assembly)
    if (row["section"] == ".static_call.text" and
            row["symbol"].startswith("__SCT__") and branch and
            ".byte 0x0f, 0xb9, 0xcc" in assembly):
        return "patchable_static_call", branch.group(1)
    return "unclassified", ""


def type_audit(classified, inventory, image, probe, out):
    patchable = [row for row in classified
                 if row["classification"] == "patchable_static_call"]
    symbols = {row["symbol"] for row in patchable}
    declarations = {symbol: set() for symbol in symbols}
    for path in inventory.glob("*.tsv"):
        with path.open(errors="replace") as stream:
            for line in stream:
                parts = line.rstrip("\n").split("\t")
                if (len(parts) >= 6 and parts[:2] == ["PPLAN", "signature"] and
                        parts[3] in declarations):
                    declarations[parts[3]].add(parts[4])
    targets = sorted({row["target"] for row in patchable})
    result = subprocess.run([str(probe), str(image), *targets], check=True,
                            capture_output=True, text=True)
    prototypes = {row["symbol"]: row for row in csv.DictReader(
        result.stdout.splitlines(), delimiter="\t")}
    if set(prototypes) != set(targets):
        raise ValueError("BTF probe did not return all static-call targets")
    counts = Counter(row["symbol"] for row in patchable)
    direct = Counter(row["symbol"] for row in patchable if row["ir_reference"] == "1")
    fields = ("symbol", "initial_target", "sites", "direct_ir_reference_sites",
              "llvm_signature", "btf_abi", "btf_func_id", "btf_proto_id", "status")
    statuses = Counter()
    with (out / "typed-symbols.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        for symbol in sorted(symbols):
            observed = {row["target"] for row in patchable if row["symbol"] == symbol}
            if len(observed) != 1:
                raise ValueError(f"conflicting initial targets for {symbol}")
            target = next(iter(observed))
            expected = "__traceiter_" + symbol.removeprefix("__SCT__tp_func_")
            info = prototypes[target]
            signatures = declarations[symbol]
            if target != expected:
                status = "initial_target_mismatch"
            elif not signatures:
                status = "missing_llvm_declaration"
            elif len(signatures) != 1:
                status = "conflicting_llvm_declarations"
            elif info["status"] != "abi_shape":
                status = info["status"]
            else:
                status = ("coarse_abi_match" if next(iter(signatures)) == info["abi_signature"]
                          else "coarse_abi_mismatch")
            statuses[status] += 1
            writer.writerow(dict(symbol=symbol, initial_target=target, sites=counts[symbol],
                                 direct_ir_reference_sites=direct[symbol],
                                 llvm_signature=next(iter(signatures)) if len(signatures) == 1 else "-",
                                 btf_abi=info["abi_signature"], btf_func_id=info["func_id"],
                                 btf_proto_id=info["proto_id"], status=status))
    lines = [f"symbols\t{len(symbols)}", f"sites\t{sum(counts[symbol] for symbol in symbols)}"]
    lines += [f"{status}\t{count}" for status, count in sorted(statuses.items())]
    (out / "typed-counts.tsv").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--inventory", type=Path)
    parser.add_argument("--btf-image", type=Path)
    parser.add_argument("--btf-function-probe", type=Path)
    args = parser.parse_args()
    if len([arg for arg in (args.inventory, args.btf_image, args.btf_function_probe)
            if arg]) not in (0, 3):
        parser.error("--inventory, --btf-image and --btf-function-probe go together")
    args.out.mkdir(parents=True, exist_ok=True)
    with args.input.open(newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))

    fields = ("unit", "section", "symbol", "target", "ir_reference",
              "classification", "form_id")
    classified = []
    with (args.out / "sites.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        for row in rows:
            kind, target = classify(row)
            item = {key: row[key] for key in
                    ("unit", "section", "symbol", "ir_reference", "form_id")}
            item.update(target=target, classification=kind)
            writer.writerow(item)
            classified.append(item)

    counts = Counter(item["classification"] for item in classified)
    direct = [item for item in classified if item["ir_reference"] == "1"]
    summary = [
        f"sites\t{len(classified)}",
        f"units\t{len(set(item['unit'] for item in classified))}",
        f"forms\t{len(set(item['form_id'] for item in classified))}",
        f"direct_ir_reference_sites\t{len(direct)}",
        f"direct_ir_reference_symbols\t{len(set(item['symbol'] for item in direct))}",
        f"patchable_static_call\t{counts['patchable_static_call']}",
        f"unclassified\t{counts['unclassified']}",
    ]
    (args.out / "counts.tsv").write_text("\n".join(summary) + "\n")
    print("\n".join(summary))
    if args.inventory:
        type_audit(classified, args.inventory, args.btf_image,
                   args.btf_function_probe, args.out)


if __name__ == "__main__":
    main()
