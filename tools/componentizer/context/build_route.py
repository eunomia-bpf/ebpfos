#!/usr/bin/env python3
"""Generate restricted block route offsets from native BTF."""
import argparse
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]


def pahole(structure, binary):
    return subprocess.check_output(["pahole", "-C", structure, str(binary)], text=True)


def field_offset(text, field):
    pattern = re.compile(r"^\s*.*\b" + re.escape(field) +
                         r"\b.*?/\*\s*(\d+)\s+\d+\s*\*/", re.M)
    match = pattern.search(text)
    if not match:
        raise ValueError(f"field {field} missing from native BTF")
    return int(match.group(1))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("contract", type=Path)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    spec = json.loads(args.contract.read_text())
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    build = args.build.resolve()
    request = pahole("request", build / "vmlinux")
    modules = list(build.rglob(f"{spec['module']}.ko"))
    if len(modules) != 1:
        raise ValueError(f"expected one native {spec['module']}.ko, found {len(modules)}")
    command = pahole(spec["command_type"], modules[0])
    sizes = re.findall(r"^\t/\* size: (\d+),", request, re.M)
    if len(sizes) != 1:
        raise ValueError("top-level request size missing from native BTF")
    timer = spec.get("timer_callback")
    (out / "route.tsv").write_text("\t".join((
        timer or "none", sizes[0],
        str(field_offset(command, spec["timer_member"])) if timer else "0",
        str(field_offset(command, spec["status_member"])))) + "\n")
    subprocess.run(["python3", str(ROOT / "experiments/modules/null_blk/generate-mqops-route.py"),
                    "--bpftool", str(ROOT / "kernel/tools/bpf/bpftool/bpftool"),
                    "--vmlinux", str(build / "vmlinux"), "--method", "complete",
                    "--output", str(out / "restricted-block-route-generated.h")],
                   check=True)
    if timer:
        llvm = subprocess.check_output(["llvm-config", "--cxxflags", "--ldflags",
                                        "--libs", "core", "passes"], text=True).split()
        subprocess.run(["clang++", "-fPIC", "-shared", str(Path(__file__).with_name("route_pass.cpp")),
                        "-o", str(out / "route-pass.so"), *llvm, "-Wl,-z,defs"], check=True)
    print(out / "route.tsv")


if __name__ == "__main__":
    main()
