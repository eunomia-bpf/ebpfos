#!/usr/bin/env python3
"""Put generated packages and their existing kfunc bindings in one guest."""

import argparse
import json
from pathlib import Path
import re
import shutil
import struct


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("package", type=Path, nargs="+")
    args = parser.parse_args()
    guest = args.out / "rootfs/opt/m3"
    guest.mkdir(parents=True, exist_ok=True)
    declarations, entries = [], []
    for index, package in enumerate(args.package):
        names = re.findall(r'"(bpf_ebpfos_[^"]+)"',
                           (package / "effect-names.h").read_text())
        raw_ids = (package / "effect-ids.bin").read_bytes()
        if len(raw_ids) != 4 * len(names):
            raise ValueError(f"effect name/ID count differs in {package}")
        ids = struct.unpack(f"<{len(names)}I", raw_ids)
        label = f"{index}-{package.parent.name}"
        path = f"/opt/m3/{label}.bpf.o"
        shutil.copyfile(package / "provider.bpf.o", guest / f"{label}.bpf.o")
        rows = ", ".join(
            "{.symbol=" + json.dumps(name) + f", .btf_id={btf_id}}}"
            for name, btf_id in zip(names, ids)) or "{0}"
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
