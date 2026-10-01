#!/usr/bin/env python3
"""Try the native-BTF virtqueue owner binding on each inventoried callback."""

import argparse
import csv
import os
from pathlib import Path
import resource
import subprocess

from build_block_completion import ROOT
from build_route import field_offset, pahole


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, required=True,
                        help="directory written by inventory_vq.py")
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    inventory = args.inventory.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    native = args.build.resolve() / "vmlinux"
    queue_device = field_offset(pahole("virtqueue", native), "vdev")
    device_private = field_offset(pahole("virtio_device", native), "priv")
    llvm = subprocess.check_output(["llvm-config", "--cxxflags", "--ldflags",
                                    "--libs", "core", "passes"], text=True).split()
    plugin = out / "vq-owner-bind.so"
    with (out / "plugin.log").open("w") as log:
        subprocess.run(["clang++", "-fPIC", "-shared",
                        str(ROOT / "tools/componentizer/context/vq_owner_bind_pass.cpp"),
                        "-o", str(plugin), *llvm, "-Wl,-z,defs"],
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    rows = []
    with (inventory / "callbacks.tsv").open() as file:
        callbacks = list(csv.DictReader(file, delimiter="\t"))
    for item in callbacks:
        source, callback = item["source"], item["callback"]
        if not callback:
            continue
        closure = inventory / source.removesuffix(".c") / (callback + ".bc")
        if not closure.exists():
            rows.append((source, callback, "closure absent"))
            continue
        unit = out / source.removesuffix(".c")
        unit.mkdir(parents=True, exist_ok=True)
        rule = unit / (callback + ".tsv")
        rule.write_text(f"{callback}\t{queue_device}\t{device_private}\n")
        with (unit / (callback + ".log")).open("w") as log:
            process = subprocess.run(
                ["opt", "-load-pass-plugin=" + str(plugin),
                 "-passes=m3-vq-owner-bind,dce,verify", str(closure),
                 "-o", str(unit / (callback + ".bc"))],
                env={**os.environ, "EBPFOS_VQ_OWNER_BIND_CONFIG": str(rule)},
                stdout=log, stderr=subprocess.STDOUT)
        rows.append((source, callback,
                     "bound one owner path" if process.returncode == 0
                     else "no single owner path"))
    with (out / "owner-bindings.tsv").open("w") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(("source", "callback", "result"))
        writer.writerows(rows)
    print(f"callbacks={len(rows)} bound={sum(row[2] == 'bound one owner path' for row in rows)} "
          f"table={out / 'owner-bindings.tsv'}")


if __name__ == "__main__":
    main()
