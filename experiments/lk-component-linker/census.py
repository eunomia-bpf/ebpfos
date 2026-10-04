#!/usr/bin/env python3
"""Compile an explicit cohort component subset before U import lowering.

The scalar carrier is an admission diagnostic. It does not substitute kernel
functions during BusyBox, or prove ownership of an M3 candidate.
"""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/componentizer/whole_kernel"))
from run import canonicalize_bpf_assembly  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ir", type=Path, required=True)
    parser.add_argument("--cut", type=Path, required=True)
    parser.add_argument("--members", type=Path, required=True)
    parser.add_argument("--native-addresses", type=Path, required=True)
    parser.add_argument("--feature-bits", type=Path, required=True)
    parser.add_argument("--kop-ids", type=Path, required=True)
    parser.add_argument("--bound-pairs", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--selector", action="store_true",
                        help="use one selector diagnostic instead of one entry per member")
    args = parser.parse_args()
    build = ROOT / ".build/lk-component-linker/census"
    build.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    selected = set(args.members.read_text().split())
    with (args.cut / "coverage.tsv").open() as stream:
        baseline = [r for r in csv.DictReader(stream, delimiter="\t") if r["function"] in selected]
    if {r["function"] for r in baseline} != selected:
        raise RuntimeError("requested members are not all in the cohort")
    summary = {"scope": "explicit scalar subset, not a complete M3 component",
               "members": sorted(selected), "per_function_compiled": sum(r["bpf_codegen"] == "pass" for r in baseline),
               "per_function_admitted": sum(r["verified"] == "pass" for r in baseline),
               "linked_codegen": "not_run", "linked_admission": "not_run", "composed": "not_run"}
    summary["entry_mode"] = "selector_diagnostic" if args.selector else "one_entry_per_member"
    env = {**os.environ, "P_X86_TABLE": str((args.cut / "machine-table.tsv").resolve()),
           "U_BOUND_PAIRS": str(args.bound_pairs.resolve()),
           "EBPFOS_NATIVE_ADDRESSES": str(args.native_addresses.resolve()),
           "U_SECTION_FEATURES": str(args.feature_bits.resolve())}
    for line in args.kop_ids.read_text().splitlines():
        key, value = line.split()
        env[f"P_X86_KOP_{key.upper()}_BTF_ID"] = value

    def execute(name, argv):
        with (args.out / (name + ".log")).open("w") as log:
            result = subprocess.run(list(map(str, argv)), env=env, cwd=ROOT,
                                    stdout=log, stderr=subprocess.STDOUT)
        print(name, result.returncode, flush=True)
        return result.returncode

    def opt(name, source, target, plugin, passes):
        return (name, ["opt", "-load-pass-plugin=" + str((args.cut / plugin).resolve()),
                       "-passes=" + passes + ",verify", build / source, "-o", build / target])

    stages = [("extract", [ROOT / ".build/lk-component-linker/link", "--input", args.ir.resolve(),
                "--members", args.members.resolve(),
                "--scalar-diagnostic" if args.selector else "--scalar-entries", "--native-addresses",
                args.native_addresses.resolve(), "--native-btf-functions",
                (args.cut / "native-btf-functions.txt").resolve(), "--out", build / "source.bc",
                "--graph", args.out.resolve() / "calls.tsv",
                "--layout", args.out.resolve() / "entry-layout.tsv"]),
              opt("sections", "source.bc", "sections.bc", "sections.so", "u-section-conventions"),
              opt("lower", "sections.bc", "lower.bc", "p.so", "p-x86-lower,p-x86-aggregate-imports,globaldce"),
              opt("bound", "lower.bc", "bound.bc", "u.so", "u-bound-imports"),
              ("arena-link", ["llvm-link", build / "bound.bc", (args.cut / "arena.ll").resolve(),
                               "-o", build / "linked.bc"]),
              ("abi", ["opt", "-load-pass-plugin=" + str((args.cut / "indirect.so").resolve()),
                       "-load-pass-plugin=" + str((args.cut / "abi.so").resolve()),
                       "-passes=ebpfos-indirect-dispatch,ebpfos-pack-defined-return,ebpfos-pack-defined-abi,ebpfos-lower-const-tables,ebpfos-arena-abi,verify",
                       build / "linked.bc", "-o", build / "abi.bc"]),
              ("codegen", ["llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj", build / "abi.bc",
                           "-o", build / "component.o"])]
    for name, command in stages:
        rc = execute(name, command)
        if rc and name == "codegen" and "Not supported instr: <MCInst 26>" in (args.out / "codegen.log").read_text():
            # Existing U/LLVM-18 assembler spelling workaround, preserving the
            # canonical ALU32 zero-extension opcode, not verifier structure.
            rc = execute("assembly", ["llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=asm",
                                      build / "abi.bc", "-o", build / "component.s"])
            if not rc:
                summary["canonicalized_mov32"] = canonicalize_bpf_assembly(build / "component.s")
                rc = execute("assemble", ["llvm-mc", "-triple=bpf", "-mcpu=v3", "-filetype=obj",
                                           build / "component.s", "-o", build / "component.o"])
        if rc:
            summary["linked_codegen"] = "fail"
            summary["first_failure_stage"] = name
            break
        if name == "codegen":
            summary["linked_codegen"] = "pass"
            summary["object"] = str(build / "component.o")
    if summary["linked_codegen"] == "pass":
        normalized = build / "normalized.o"
        rc = execute("btf-lines", ["python3", ROOT / "tools/componentizer/whole_kernel/normalize_btf_ext.py",
                                    build / "component.o", normalized])
        if rc:
            summary["linked_codegen"] = "btf_line_normalize_failed"
        else:
            normalized.replace(build / "component.o")
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    # Keep one final lowered module/object for diagnostics; discard large IR
    # intermediates after every variant, including failed variants.
    for path in build.glob("*.bc"):
        if path.name != "abi.bc":
            path.unlink()
    assembly = build / "component.s"
    if assembly.exists():
        assembly.unlink()
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
