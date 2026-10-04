#!/usr/bin/env python3
"""Load an existing cut cohort in one kernel image with real KVM batches."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/componentizer/whole_kernel"))
from run import guest_results  # noqa: E402
from normalize_map_exports import normalize  # noqa: E402


def loaded(ident, detail):
    # A successful load and completed case are the admission result. Console
    # printk can splice text into the runner's human-readable PROGRAM line.
    # It can also splice the LOAD_RESULT and case-return lines. The first
    # complete PROGRAM result is printed after bpf_object__load() returns.
    program = re.search(r"(?m)^PROGRAM f_probe_entry (PASS|FAIL) fd=-?\d+$", detail)
    if program:
        return program.group(1) == "PASS"
    return ("LOAD_RESULT 0" in detail and
            f"F_CASE_RC {ident}__unit__closure 0" in detail)


def interrupted_failed_case(ident, raw):
    """Recover a failed verdict when printk tears its case-begin marker."""
    suffix = re.escape(f"{ident}__unit__closure")
    return (re.search(rf"(?m)^F_CASE_RC {suffix} [1-9]\d*\r?$", raw) is not None
            and re.search(rf"(?m)^F_CASE_END {suffix}\r?$", raw) is not None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cut", type=Path, required=True)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--batch", type=int, default=100)
    parser.add_argument("--reuse-logs", action="store_true",
                        help="reuse completed matching guest batches and run missing ones")
    parser.add_argument("--no-normalize-map-exports", action="store_true",
                        help="load original objects as a control")
    args = parser.parse_args()
    image_hash = hashlib.sha256(args.image.read_bytes()).hexdigest()
    source = list(csv.DictReader((args.cut / "coverage.tsv").open(), delimiter="\t"))
    compiled = [row for row in source if row["bpf_codegen"] == "pass"]
    bindings = {}
    if (args.cut / "bindings.tsv").exists():
        with (args.cut / "bindings.tsv").open() as stream:
            bindings = {row["id"]: row["object"] for row in
                        csv.DictReader(stream, delimiter="\t")}
    args.out.mkdir(parents=True, exist_ok=True)
    staged = args.out / "map-exports"
    if not args.no_normalize_map_exports:
        staged.mkdir(exist_ok=True)
    objects = {}
    with (args.out / "map-exports.tsv").open("w") as report:
        report.write("id\tsource\tloader_object\texported_maps\n")
        for row in compiled:
            source_obj = Path(bindings.get(row["id"]) or
                              args.cut / "objects" / (row["id"] + ".o")).resolve()
            loader_obj = source_obj
            exported = []
            if not args.no_normalize_map_exports:
                candidate = (staged / (row["id"] + ".o")).resolve()
                exported = normalize(source_obj, candidate)
                if exported:
                    loader_obj = candidate
                else:
                    candidate.unlink()
            objects[row["id"]] = str(loader_obj)
            report.write(f"{row['id']}\t{source_obj}\t{loader_obj}\t"
                         f"{','.join(exported)}\n")
    # Other lanes rebuild the shared archive during long censuses. Keep one
    # loader implementation for every batch in this paired measurement.
    frozen_libbpf = args.out.resolve() / "libbpf.a"
    if not args.reuse_logs:
        loader = Path(os.environ.get("F_LIBBPF_STATIC", str(
            ROOT / ".build/libbpf-syscall-probe/build/libbpf.a")))
        shutil.copy2(loader, frozen_libbpf)
        (args.out / "libbpf.sha256").write_text(
            hashlib.sha256(frozen_libbpf.read_bytes()).hexdigest() + "\n")
    output = []
    for number, start in enumerate(range(0, len(compiled), args.batch)):
        batch = compiled[start:start + args.batch]
        folder = (args.out / f"guest-{number}").resolve()
        folder.mkdir(exist_ok=True)
        cases = []
        for row in batch:
            cases.append({"unit": row["id"], "function": "unit",
                          "mode": "closure", "object": objects[row["id"]]})
        if args.reuse_logs and (folder / "guest.log").exists():
            if json.loads((folder / "cases.json").read_text()) != cases:
                raise RuntimeError(f"guest {number} cases differ from selected objects")
            if (folder / "kernel-image.sha256").read_text().split()[0] != image_hash:
                raise RuntimeError(f"guest {number} used a different kernel image")
        else:
            (folder / "cases.json").write_text(json.dumps(cases) + "\n")
            env = {**os.environ, "F_USE_L1": "1", "F_CASE_TIMEOUT": "60"}
            env["F_LIBBPF_STATIC"] = str(frozen_libbpf)
            with (folder / "driver.log").open("w") as log:
                subprocess.run(["sh", str(ROOT / "experiments/f-per-function/run-kvm.sh"),
                                str(folder), str(args.image.resolve())], cwd=ROOT,
                               env=env, stdout=log, stderr=subprocess.STDOUT)
        raw = (folder / "guest.log").read_text(errors="replace")
        if "F_GUEST_BEGIN" not in raw or "F_GUEST_END" not in raw:
            raise RuntimeError(f"guest {number} did not complete its cases")
        shutil.rmtree(folder / "rootfs", ignore_errors=True)
        (folder / "initramfs.cpio.gz").unlink(missing_ok=True)
        parsed = guest_results(raw)
        for row in batch:
            ident = row["id"]
            if ident not in parsed and interrupted_failed_case(ident, raw):
                parsed[ident] = "PROGRAM f_probe_entry FAIL fd=-1"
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
