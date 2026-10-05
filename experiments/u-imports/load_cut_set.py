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
    # A successful load is the verifier admission result. Console
    # printk can splice text into the runner's human-readable PROGRAM line.
    # The first complete PROGRAM result is printed after bpf_object__load()
    # returns. A completed LOAD_RESULT 0 is sufficient for admission when
    # printk tears both PROGRAM and the later case-return line.
    program = re.search(r"(?m)^PROGRAM f_probe_entry (PASS|FAIL) fd=-?\d+$", detail)
    if program:
        return program.group(1) == "PASS"
    return re.search(r"(?m)^LOAD_RESULT 0\r?$", detail) is not None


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
    parser.add_argument("--field-access", type=Path,
                        help="per-program M3 field declaration table for this exact image")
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
    field_files = {}
    if args.field_access:
        by_id = {}
        with args.field_access.open(newline="") as stream:
            for row in csv.DictReader(stream, delimiter="\t"):
                by_id.setdefault(row["id"], set()).add(
                    (int(row["type_btf_id"]), int(row["offset"]),
                     int(row["size"])))
        field_dir = args.out / "field-access"
        field_dir.mkdir(exist_ok=True)
        for ident, fields in by_id.items():
            path = field_dir / f"{ident}.tsv"
            path.write_text("".join(f"{btf_id}\t{offset}\t{size}\n"
                                    for btf_id, offset, size in sorted(fields)))
            field_files[ident] = str(path.resolve())
    staged = args.out / "map-exports"
    staged.mkdir(exist_ok=True)
    objects = {}
    with (args.out / "map-exports.tsv").open("w") as report:
        report.write("id\tsource\tloader_object\texported_maps\n")
        for row in compiled:
            source_obj = Path(bindings.get(row["id"]) or
                              args.cut / "objects" / (row["id"] + ".o")).resolve()
            loader_obj = (staged / (row["id"] + ".o")).resolve()
            exported = []
            if args.no_normalize_map_exports:
                shutil.copy2(source_obj, loader_obj)
            else:
                exported = normalize(source_obj, loader_obj)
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
            case = {"unit": row["id"], "function": "unit",
                    "mode": "closure", "object": objects[row["id"]]}
            if row["id"] in field_files:
                case["fields"] = field_files[row["id"]]
            cases.append(case)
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
