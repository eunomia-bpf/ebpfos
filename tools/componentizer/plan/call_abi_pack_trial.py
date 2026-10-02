#!/usr/bin/env python3
"""Try the optional direct-call frame pass on saved call ABI failures."""

import argparse
import csv
import gzip
from pathlib import Path
import re
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--round", type=Path, required=True)
    parser.add_argument("--plugin", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    units = args.round / "components"
    rows = []
    for log in sorted(units.rglob("codegen.log")):
        if "too many arguments" not in log.read_text(errors="replace"):
            continue
        component = log.parent.relative_to(units)
        folder = args.out / component
        folder.mkdir(parents=True, exist_ok=True)
        source = folder / "bound.ll"
        source.write_bytes(gzip.decompress((log.parent / "bound.ll.gz").read_bytes()))
        packed = folder / "packed.ll"
        opt = subprocess.run(["opt", "-load-pass-plugin=" + str(args.plugin.resolve()),
                              "-passes=p-call-abi-pack,verify", "-S", str(source),
                              "-o", str(packed)], capture_output=True, text=True)
        (folder / "pack.log").write_text(opt.stdout + opt.stderr)
        source.unlink()
        count = re.search(r"P_CALL_ABI_PACK functions=(\d+) calls=(\d+)", opt.stderr)
        codegen = "not_run"
        remaining = "-"
        if opt.returncode == 0:
            result = subprocess.run(["llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
                                     str(packed), "-o", str(folder / "packed.o")],
                                    capture_output=True, text=True)
            (folder / "codegen.log").write_text(result.stdout + result.stderr)
            codegen = "bpf_elf" if result.returncode == 0 else "failed"
            remaining = "yes" if "too many arguments" in result.stderr else "no"
            (folder / "packed.ll.gz").write_bytes(gzip.compress(packed.read_bytes()))
            packed.unlink()
        rows.append((str(component), opt.returncode, count[1] if count else "-",
                     count[2] if count else "-", codegen, remaining))
    with (args.out / "trial.tsv").open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("component", "pack_rc", "packed_functions", "packed_calls",
                         "codegen", "remaining_abi_error"))
        writer.writerows(rows)
    print(f"components={len(rows)} packed_calls={sum(int(row[3]) for row in rows if row[3] != '-')} "
          f"bpf_elf={sum(row[4] == 'bpf_elf' for row in rows)} "
          f"remaining_abi={sum(row[5] == 'yes' for row in rows)}")


if __name__ == "__main__":
    main()
