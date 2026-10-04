#!/usr/bin/env python3
"""Load an existing cut cohort in one kernel image with real KVM batches."""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/componentizer/whole_kernel"))
from run import guest_results  # noqa: E402


def loaded(ident, detail):
    # A successful load and completed case are the admission result. Console
    # printk can splice text into the runner's human-readable PROGRAM line.
    return ("LOAD_RESULT 0" in detail and
            f"F_CASE_RC {ident}__unit__closure 0" in detail)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cut", type=Path, required=True)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--batch", type=int, default=100)
    args = parser.parse_args()
    source = list(csv.DictReader((args.cut / "coverage.tsv").open(), delimiter="\t"))
    compiled = [row for row in source if row["bpf_codegen"] == "pass"]
    bindings = {}
    if (args.cut / "bindings.tsv").exists():
        with (args.cut / "bindings.tsv").open() as stream:
            bindings = {row["function"]: row["object"] for row in
                        csv.DictReader(stream, delimiter="\t")}
    args.out.mkdir(parents=True, exist_ok=True)
    output = []
    for number, start in enumerate(range(0, len(compiled), args.batch)):
        batch = compiled[start:start + args.batch]
        folder = (args.out / f"guest-{number}").resolve()
        folder.mkdir(exist_ok=True)
        cases = []
        for row in batch:
            obj = bindings.get(row["function"]) or str(
                (args.cut / "objects" / (row["id"] + ".o")).resolve())
            cases.append({"unit": row["id"], "function": "unit",
                          "mode": "closure", "object": obj})
        (folder / "cases.json").write_text(json.dumps(cases) + "\n")
        env = {**os.environ, "F_USE_L1": "1", "F_CASE_TIMEOUT": "60",
               "F_LIBBPF_STATIC": str((ROOT / ".build/libbpf-syscall-probe/build/libbpf.a"))}
        with (folder / "driver.log").open("w") as log:
            subprocess.run(["sh", str(ROOT / "experiments/f-per-function/run-kvm.sh"),
                            str(folder), str(args.image.resolve())], cwd=ROOT,
                           env=env, stdout=log, stderr=subprocess.STDOUT)
        raw = (folder / "guest.log").read_text(errors="replace")
        if "F_GUEST_BEGIN" not in raw or "F_GUEST_END" not in raw:
            raise RuntimeError(f"guest {number} did not complete its cases")
        parsed = guest_results(raw)
        for row in batch:
            ident = row["id"]
            if ident not in parsed:
                raise RuntimeError(f"guest {number} omitted {ident}")
            output.append({"id": ident, "function": row["function"],
                           "verified": "pass" if loaded(ident, parsed[ident])
                           else "fail", "guest": number})
        print(f"guest={number} loaded={len(batch)} "
              f"verified={sum(row['verified'] == 'pass' for row in output)}", flush=True)
    with (args.out / "coverage.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, ("id", "function", "verified", "guest"),
                                delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(output)
    print(f"compiled={len(compiled)} verified="
          f"{sum(row['verified'] == 'pass' for row in output)}")


if __name__ == "__main__":
    main()
