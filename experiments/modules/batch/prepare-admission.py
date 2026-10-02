#!/usr/bin/env python3
"""Put generated packages and target-kernel kfunc bindings in one guest."""

import argparse
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from runtime.package_descriptor import btf_function_ids, effect_imports


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--btf", type=Path, required=True)
    parser.add_argument("package", type=Path, nargs="+")
    args = parser.parse_args()
    kernel_ids = btf_function_ids(args.btf.read_text())
    guest = args.out / "rootfs/opt/m3"
    guest.mkdir(parents=True, exist_ok=True)
    declarations, entries = [], []
    for index, package in enumerate(args.package):
        object_path = package / "provider.bpf.o"
        names = effect_imports(object_path)
        missing = [name for name in names if name not in kernel_ids]
        if missing:
            raise ValueError(f"kernel BTF has no kfuncs: {missing}")
        label = f"{index}-{package.parent.name}"
        path = f"/opt/m3/{label}.bpf.o"
        shutil.copyfile(object_path, guest / f"{label}.bpf.o")
        rows = ", ".join(
            "{.symbol=" + json.dumps(name) + f", .btf_id={kernel_ids[name]}}}"
            for name in names) or "{0}"
        declarations.append(
            f"static struct ebpfos_kfunc_relocation effects_{index}[] = {{{rows}}};")
        entries.append("{" + ", ".join((json.dumps(label), json.dumps(path),
                                         f"effects_{index}", str(len(names)))) + "}")
    (args.out / "admission-manifest.h").write_text(
        "/* Generated from package effect names and BTF IDs. */\n" +
        "\n".join(declarations) + "\n" +
        "static const struct admission_case cases[] = {\n    " +
        ",\n    ".join(entries) + "\n};\n")


if __name__ == "__main__":
    main()
