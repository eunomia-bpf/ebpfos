#!/usr/bin/env python3
"""Inventory virtqueue callbacks from unchanged, Kbuild-compiled driver C."""

import argparse
import csv
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/componentizer/package"))
from x86_frontend import build_plugin, source_ir


DRIVER_ROOTS = ("drivers/char", "drivers/block", "drivers/net", "drivers/scsi")
FIND_VQ = re.compile(r"\bvirtio_find_(?:single_)?vqs?\s*\(")
STORE_CALLBACK = re.compile(r"\.callback\s*=\s*([A-Za-z_]\w*)\s*;")
SINGLE_CALLBACK = re.compile(
    r"\bvirtio_find_single_vq\s*\(\s*[^,]+,\s*([A-Za-z_]\w*)\s*,")
ARRAY_CALLBACK = re.compile(r'\{\s*"[^"]+"\s*,\s*([A-Za-z_]\w*)\s*\}')


def callbacks(text):
    """Return callback names and source registration forms, without a driver list."""
    found = {}
    for pattern, form in ((STORE_CALLBACK, "store"),
                          (SINGLE_CALLBACK, "direct"),
                          (ARRAY_CALLBACK, "initializer")):
        for match in pattern.finditer(text):
            found.setdefault(match.group(1), set()).add(form)
    return found


def imports_for(ir, name, out):
    closure = out / (name + ".bc")
    extract = subprocess.run(["llvm-extract", "-recursive", "-func=" + name,
                              str(ir), "-o", str(closure)],
                             capture_output=True, text=True)
    (out / (name + ".extract.log")).write_text(extract.stdout + extract.stderr)
    if extract.returncode:
        return None
    symbols = subprocess.run(["llvm-nm", "-u", str(closure)],
                             capture_output=True, text=True, check=True).stdout
    return sorted({line.split()[-1] for line in symbols.splitlines()
                   if line.split() and not line.split()[-1].startswith("llvm.")})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--source", action="append", help="limit scan to this kernel-relative C source")
    args = parser.parse_args()
    build = args.build.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    plugin = out / "x86-ir-pass.so"
    if not plugin.exists():
        build_plugin(plugin)

    rows = []
    for root in DRIVER_ROOTS:
        for path in sorted((ROOT / "kernel" / root).rglob("*.c")):
            source = path.relative_to(ROOT / "kernel").as_posix()
            if args.source and source not in args.source:
                continue
            text = path.read_text(errors="replace")
            if not FIND_VQ.search(text):
                continue
            selected = callbacks(text)
            if not selected:
                rows.append((source, "", "", "", "", "no callback registration found"))
                continue
            unit = out / source.removesuffix(".c")
            ir = source_ir(source, build, unit, plugin)
            for name, forms in sorted(selected.items()):
                form = ",".join(sorted(forms))
                if ir is None:
                    failure = "missing Kbuild command" if not (build / Path(source).parent /
                        ("." + Path(source).stem + ".o.cmd")).exists() else "x86 IR compile"
                    rows.append((source, name, form, "", "", failure))
                    continue
                body = ir.read_text()
                if not re.search(r"^define\b[^\n]*@" + re.escape(name) + r"\(", body, re.M):
                    rows.append((source, name, form, "", "", "callback definition absent in IR"))
                    continue
                sites = len(re.findall(r"\bstore ptr @" + re.escape(name) + r"\s*,", body))
                imports = imports_for(ir, name, unit)
                if imports is None:
                    failure = "closure extraction"
                    imports = []
                elif not sites:
                    failure = "no store route for registration form"
                elif imports:
                    failure = "raw closure imports need bindings"
                else:
                    failure = "route ready; live validation pending"
                rows.append((source, name, form, str(sites), ",".join(imports), failure))

    with (out / "callbacks.tsv").open("w") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(("source", "callback", "registration", "IR_store_sites",
                         "raw_closure_imports", "first_boundary"))
        writer.writerows(rows)
    print(f"sources={len({row[0] for row in rows})} callbacks={sum(bool(row[1]) for row in rows)} "
          f"table={out / 'callbacks.tsv'}")


if __name__ == "__main__":
    main()
