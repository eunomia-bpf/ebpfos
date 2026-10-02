#!/usr/bin/env python3
"""Compare same-build C declarations for proposed L1 service imports."""

import argparse
from collections import Counter, defaultdict
import csv
from pathlib import Path

import yaml

from import_dwarf_compare import prototypes, render
from plan import external_definitions, read_ir


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--ir", type=Path, required=True)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--dwarfdump", default="llvm-dwarfdump-18")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    contract = yaml.safe_load(args.contract.read_text())
    data = read_ir(args.ir, args.inventory)
    definitions = external_definitions(data)
    imports = defaultdict(Counter)
    for object_name, plan in contract["objects"].items():
        for cut_name, cut in (("local", plan), ("combined", plan["combined_cut"])):
            for imp in cut["imports"]:
                if imp["classification"] == "L1_service":
                    key = (imp.get("source", plan["source"]), imp["callee"], imp["effect_kind"])
                    imports[key][(object_name, cut_name)] += 1

    args.out.parent.mkdir(parents=True, exist_ok=True)
    fields = ("consumer", "callee", "effect_kind", "provider", "llvm_signature",
              "consumer_c", "provider_c", "status", "local_sites", "combined_sites")
    status_counts = Counter()
    site_counts = Counter()
    with args.out.open("w", newline="") as file:
        writer = csv.DictWriter(file, fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for (consumer, callee, kind), counts in sorted(imports.items()):
            signature = data[consumer]["signatures"].get(callee)
            providers = [(source, sig) for source, sig in definitions.get(callee, ())
                         if signature and sig == signature]
            provider = providers[0][0] if len(providers) == 1 else "-"
            consumer_types = provider_types = set()
            if len(providers) != 1:
                status = "missing_or_ambiguous_provider"
            else:
                consumer_obj = args.build / (consumer.removesuffix(".c") + ".o")
                provider_obj = args.build / (provider.removesuffix(".c") + ".o")
                consumer_types = prototypes(consumer_obj, callee, args.dwarfdump)
                provider_types = prototypes(provider_obj, callee, args.dwarfdump,
                                            require_definition=True)
                if len(consumer_types) != 1 or len(provider_types) != 1:
                    status = "missing_or_ambiguous_dwarf"
                elif consumer_types != provider_types:
                    status = "c_prototype_mismatch"
                else:
                    status = "c_prototype_match"
            local = sum(count for (_, cut), count in counts.items() if cut == "local")
            combined = sum(count for (_, cut), count in counts.items() if cut == "combined")
            status_counts[status] += 1
            site_counts[(status, "local")] += local
            site_counts[(status, "combined")] += combined
            writer.writerow(dict(consumer=consumer, callee=callee, effect_kind=kind,
                                 provider=provider, llvm_signature=signature or "-",
                                 consumer_c=" | ".join(map(render, sorted(consumer_types))) or "-",
                                 provider_c=" | ".join(map(render, sorted(provider_types))) or "-",
                                 status=status, local_sites=local, combined_sites=combined))
    print(f"pairs={len(imports)} local_sites={sum(v for (s, c), v in site_counts.items() if c == 'local')} "
          f"combined_sites={sum(v for (s, c), v in site_counts.items() if c == 'combined')}")
    for status, count in sorted(status_counts.items()):
        print(f"{status}: pairs={count} local={site_counts[(status, 'local')]} "
              f"combined={site_counts[(status, 'combined')]}")


if __name__ == "__main__":
    main()
