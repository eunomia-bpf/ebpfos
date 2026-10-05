#!/usr/bin/env python3
"""Load a committed census with one private libbpf archive for every batch."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DRIVER = ROOT / "tools/componentizer/whole_kernel/run.py"
sys.path.insert(0, str(DRIVER.parent))
sys.path.insert(0, str(ROOT / "experiments/u-imports"))
from normalize_map_exports import normalize  # noqa: E402
from load_cut_set import loaded  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--libbpf", type=Path, required=True)
    parser.add_argument("--batch", type=int, default=100)
    args = parser.parse_args()
    out = args.run.resolve()
    archive = out / "libbpf.a"
    if not archive.exists():
        shutil.copy2(args.libbpf, archive)
    (out / "libbpf.sha256").write_text(
        hashlib.sha256(archive.read_bytes()).hexdigest() + "\n")
    source = subprocess.check_output(
        ["git", "show", f"{args.revision}:tools/componentizer/whole_kernel/run.py"],
        cwd=ROOT)
    namespace = {"__name__": "frozen_census", "__file__": str(DRIVER)}
    exec(compile(source, str(DRIVER), "exec"), namespace)
    with (out / "coverage.tsv").open() as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    pending = [row for row in rows
               if row["bpf_codegen"] == "pass" and row["verified"] == "not_run"]
    # Map linkage is loader metadata. Preserve U's map identities and record
    # the exact exported symbols; source instructions and CFG are unchanged.
    with (out / "map-exports.tsv").open("a") as stream:
        for row in pending:
            obj = out / "objects" / (row["id"] + ".o")
            exported = normalize(obj, obj)
            if exported:
                stream.write(f"{row['id']}\t{','.join(exported)}\n")
    inputs = json.loads((out / "inputs.json").read_text())
    inputs["libbpf_sha256"] = hashlib.sha256(archive.read_bytes()).hexdigest()
    inputs["normalize_map_exports"] = True
    (out / "inputs.json").write_text(json.dumps(inputs, indent=2) + "\n")
    guests = out / "guests"
    number = 1 + max((int(path.name) for path in guests.glob("*")
                      if path.is_dir() and path.name.isdigit()), default=-1)
    for start in range(0, len(pending), args.batch):
        batch = pending[start:start + args.batch]
        namespace["load_batch"](batch, out, Path(inputs["image"]), number,
                                inputs.get("case_timeout", 60), archive,
                                inputs.get("entry_mode", "syscall"))
        folder = guests / str(number)
        raw = (folder / "guest.log").read_text(errors="replace")
        if "F_GUEST_END" not in raw:
            raise SystemExit(f"incomplete guest: {folder}")
        details = namespace["guest_results"](raw)
        for row in batch:
            detail = details.get(row["id"], "")
            if loaded(row["id"], detail):
                row.update(guest_load="pass", verified="pass", first_failure="")
                # Opening an ELF with no program can succeed. It is not a
                # function admission (observed for the selected alloc_vfsmnt).
                assembly = subprocess.check_output([
                    "llvm-objdump", "-d", str(out / "objects" / (row["id"] + ".o"))],
                    text=True)
                if "<f_probe_entry>:" not in assembly:
                    row.update(verified="fail", first_failure="no_loadable_program")
        namespace["save_coverage"](rows, out)
        shutil.rmtree(folder / "rootfs", ignore_errors=True)
        (folder / "initramfs.cpio.gz").unlink(missing_ok=True)
        print(f"guest={number} tested={start + len(batch)} "
              f"admitted={sum(row['verified'] == 'pass' for row in rows)}", flush=True)
        number += 1


if __name__ == "__main__":
    main()
