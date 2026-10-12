#!/usr/bin/env python3
"""Read native symbol identities from the actual no-KASLR guest image.

This is a linker-input diagnostic, not a BPF execution/admission experiment.
Suppress unrelated console printk only while printing the symbol inventory:
observed clock watchdog output otherwise split five symbol records.
"""

import argparse
from collections import defaultdict
import hashlib
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'tools'))
from kvm_guest import GuestProcess
import shutil
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    root = out / "rootfs"
    for directory in ("bin", "dev", "proc"):
        (root / directory).mkdir(parents=True, exist_ok=True)
    shutil.copy2("/usr/bin/busybox", root / "bin/busybox")
    (root / "init").write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
echo 1 > /proc/sys/kernel/printk
echo I_NATIVE_ADDRESSES_BEGIN
/bin/busybox cat /proc/kallsyms
echo I_NATIVE_ADDRESSES_END
/bin/busybox poweroff -f
''')
    (root / "init").chmod(0o755)
    if not (root / "dev/console").exists():
        subprocess.run(["mknod", str(root / "dev/console"), "c", "5", "1"], check=True)
    archive = out / "initramfs.gz"
    with archive.open("wb") as stream:
        cpio = subprocess.Popen(["sh", "-c", "find . -print0 | cpio --null -o --format=newc --quiet"],
                                cwd=root, stdout=subprocess.PIPE)
        subprocess.run(["gzip", "-1"], stdin=cpio.stdout, stdout=stream, check=True)
        if cpio.wait():
            raise RuntimeError("initramfs generation failed")
    with (out / "guest.log").open("w") as stream:
        result = GuestProcess(["qemu-system-x86_64", "-enable-kvm",
                                 "-cpu", "host", "-smp", "4", "-m", "1024",
                                 "-kernel", str(args.image.resolve()), "-initrd", str(archive),
                                 "-append", "console=ttyS0 init=/init nokaslr panic=-1",
                                 "-nographic", "-no-reboot"], timeout=120, stdout=stream, stderr=stream)
        try:
            result.wait()
        finally:
            result.shutdown()
    (out / "qemu-status.txt").write_text(str(result.returncode) + "\n")
    (out / "image.sha256").write_text(hashlib.sha256(args.image.read_bytes()).hexdigest() + "\n")
    raw = (out / "guest.log").read_text(errors="replace")
    if "I_NATIVE_ADDRESSES_BEGIN" not in raw or "I_NATIVE_ADDRESSES_END" not in raw:
        raise RuntimeError("guest did not finish its symbol inventory")
    inventory = raw.split("I_NATIVE_ADDRESSES_BEGIN", 1)[1].split("I_NATIVE_ADDRESSES_END", 1)[0]
    symbols = defaultdict(set)
    for line in inventory.splitlines():
        fields = line.split()
        if len(fields) != 3 or len(fields[0]) != 16:
            continue
        try:
            address = int(fields[0], 16)
        except ValueError:
            continue
        if address:
            symbols[fields[2]].add(fields[0])
    (out / "native-addresses.tsv").write_text("".join(
        name + " " + next(iter(values)) + "\n" for name, values in sorted(symbols.items())
        if len(values) == 1))
    shutil.rmtree(root)
    archive.unlink()
    print(f"native_addresses={sum(len(v) == 1 for v in symbols.values())} "
          f"ambiguous_names={sum(len(v) > 1 for v in symbols.values())}")


if __name__ == "__main__":
    main()
