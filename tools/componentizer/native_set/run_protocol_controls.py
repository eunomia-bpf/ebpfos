#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Build native-set load-only protocol callers; optionally run the loader in a guest."""
import argparse
import json
import os
from pathlib import Path
import shlex
import subprocess

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
CASES = [
    (1, "user_exact", "accept", ""),
    (2, "user_empty_null", "accept", ""),
    (3, "user_short_destination", "reject", "invalid"),
    (4, "user_nonempty_null", "reject", "nonzero byte count requires a non-NULL buffer"),
    (5, "user_kernel_address", "reject", "address has incompatible address space"),
    (6, "kernel_exact", "accept", ""),
    (7, "kernel_empty_null", "accept", ""),
    (8, "kernel_short_destination", "reject", "invalid"),
    (9, "kernel_nonempty_null", "reject", "nonzero byte count requires a non-NULL buffer"),
    (10, "apic_read_aligned", "accept", ""),
    (11, "apic_write_aligned", "accept", ""),
    (12, "apic_read_outside_page", "reject", "scalar exceeds declared maximum"),
    (13, "apic_write_misaligned", "reject", "scalar is not aligned"),
    (14, "zone_null", "reject", "Possibly NULL pointer passed"),
    (16, "ringbuffer_null", "reject", "Possibly NULL pointer passed"),
    (10, "ordinary_import_filtered", "reject", "calling kernel function"),
    (18, "strncpy_exact", "accept", ""),
    (19, "strncpy_short_destination", "reject", "invalid"),
    (20, "strncpy_negative_count", "reject", "min value is negative"),
    (21, "strncpy_kernel_address", "reject", "address has incompatible address space"),
    (22, "strnlen_user_address", "accept", ""),
    (23, "strnlen_kernel_address", "reject", "address has incompatible address space"),
    (24, "check_zeroed_user_address", "accept", ""),
    (25, "check_zeroed_kernel_address", "reject", "address has incompatible address space"),
    (18, "strncpy_ordinary_import_filtered", "reject", "calling kernel function"),
    (26, "strncpy_unknown_signed_count", "reject", "min value is negative"),
    (27, "strncpy_bounded_signed_count", "accept", ""),
    (28, "ktime_offset_real", "accept", ""),
    (29, "ktime_offset_boot", "accept", ""),
    (30, "ktime_offset_tai", "accept", ""),
    (31, "ktime_offset_negative", "reject", "scalar exceeds declared maximum"),
    (32, "ktime_offset_sentinel", "reject", "scalar exceeds declared maximum"),
    (33, "ktime_offset_unknown", "reject", "scalar exceeds declared maximum"),
    (34, "ktime_offset_bounded", "accept", ""),
    (28, "ktime_offset_ordinary_import_filtered", "reject", "calling kernel function"),
    (35, "cr4_read", "accept", ""),
    (36, "cr4_write", "accept", ""),
    (36, "cr4_write_no_boot", "reject", "destructive kfunc calls require CAP_SYS_BOOT"),
    (35, "cr4_read_ordinary_import_filtered", "reject", "calling kernel function"),
    (37, "irq_disable", "accept", ""),
    (37, "irq_disable_no_boot", "reject", "destructive kfunc calls require CAP_SYS_BOOT"),
    (37, "irq_disable_ordinary_import_filtered", "reject", "calling kernel function"),
    (38, "ktime_regular", "accept", ""),
    (38, "ktime_regular_ordinary_import_filtered", "reject", "calling kernel function"),
    (39, "ktime_ts64_exact", "accept", ""),
    (40, "ktime_ts64_short", "reject", "invalid"),
    (41, "ktime_ts64_null", "reject", "Possibly NULL pointer passed"),
    (42, "ktime_ts64_readonly", "reject", "write into map forbidden"),
    (39, "ktime_ts64_ordinary_import_filtered", "reject", "calling kernel function"),
    (43, "ktime_real_ts64_exact", "accept", ""),
    (44, "ktime_real_ts64_short", "reject", "invalid"),
    (45, "ktime_real_ts64_null", "reject", "Possibly NULL pointer passed"),
    (46, "ktime_real_ts64_readonly", "reject", "write into map forbidden"),
    (43, "ktime_real_ts64_ordinary_import_filtered", "reject", "calling kernel function"),
    (47, "apic_eoi", "accept", ""),
    (47, "apic_eoi_no_boot", "reject", "destructive kfunc calls require CAP_SYS_BOOT"),
    (47, "apic_eoi_ordinary_import_filtered", "reject", "calling kernel function"),
    (48, "apic_native_eoi", "accept", ""),
    (48, "apic_native_eoi_no_boot", "reject", "destructive kfunc calls require CAP_SYS_BOOT"),
    (48, "apic_native_eoi_ordinary_import_filtered", "reject", "calling kernel function"),
    (49, "apic_icr_read", "accept", ""),
    (49, "apic_icr_read_ordinary_import_filtered", "reject", "calling kernel function"),
    (50, "apic_icr_write", "accept", ""),
    (50, "apic_icr_write_no_boot", "reject", "destructive kfunc calls require CAP_SYS_BOOT"),
    (50, "apic_icr_write_ordinary_import_filtered", "reject", "calling kernel function"),
    (51, "apic_wait_icr_idle", "accept", ""),
    (51, "apic_wait_icr_idle_ordinary_import_filtered", "reject", "calling kernel function"),
    (52, "apic_ipi_self", "accept", ""),
    (52, "apic_ipi_self_no_boot", "reject", "destructive kfunc calls require CAP_SYS_BOOT"),
    (52, "apic_ipi_self_ordinary_import_filtered", "reject", "calling kernel function"),
    (53, "apic_ipi_self_outside_vector", "reject", "scalar exceeds declared maximum"),
    (54, "apic_ipi_all", "accept", ""),
    (54, "apic_ipi_all_no_boot", "reject", "destructive kfunc calls require CAP_SYS_BOOT"),
    (54, "apic_ipi_all_ordinary_import_filtered", "reject", "calling kernel function"),
    (55, "apic_ipi_all_outside_vector", "reject", "scalar exceeds declared maximum"),
    (56, "apic_ipi_allbutself", "accept", ""),
    (56, "apic_ipi_allbutself_no_boot", "reject", "destructive kfunc calls require CAP_SYS_BOOT"),
    (56, "apic_ipi_allbutself_ordinary_import_filtered", "reject", "calling kernel function"),
    (57, "apic_ipi_allbutself_outside_vector", "reject", "scalar exceeds declared maximum"),
    (58, "apic_ipi_self_negative_vector", "reject", "scalar exceeds declared maximum"),
    (59, "apic_ipi_self_unknown_vector", "reject", "scalar exceeds declared maximum"),
    (60, "apic_ipi_self_bounded_vector", "accept", ""),
    (61, "apic_ipi_mask_buffer", "accept", ""),
    (61, "apic_ipi_mask_no_boot", "reject", "destructive kfunc calls require CAP_SYS_BOOT"),
    (61, "apic_ipi_mask_ordinary_import_filtered", "reject", "calling kernel function"),
    (62, "apic_ipi_mask_short", "reject", "invalid"),
    (63, "apic_ipi_mask_null", "reject", "Possibly NULL pointer passed"),
    (64, "apic_ipi_mask_scalar", "reject", "type=scalar"),
    (65, "apic_ipi_mask_acquired", "accept", ""),
    (66, "apic_ipi_mask_expired", "reject", "type=scalar"),
    (67, "apic_ipi_mask_allbutself_buffer", "accept", ""),
    (67, "apic_ipi_mask_allbutself_no_boot", "reject", "destructive kfunc calls require CAP_SYS_BOOT"),
    (67, "apic_ipi_mask_allbutself_ordinary_import_filtered", "reject", "calling kernel function"),
    (68, "apic_ipi_mask_allbutself_short", "reject", "invalid"),
    (69, "apic_ipi_mask_allbutself_null", "reject", "Possibly NULL pointer passed"),
    (70, "apic_ipi_mask_allbutself_scalar", "reject", "type=scalar"),
    (71, "apic_ipi_mask_allbutself_acquired", "accept", ""),
    (72, "apic_ipi_mask_allbutself_expired", "reject", "type=scalar"),
    (73, "apic_ipi_mask_outside_vector", "reject", "scalar exceeds declared maximum"),
    (74, "apic_ipi_mask_allbutself_outside_vector", "reject", "scalar exceeds declared maximum"),
    (75, "apic_ipi_mask_unreleased", "reject", "Unreleased reference"),
    (76, "apic_ipi_mask_allbutself_unreleased", "reject", "Unreleased reference"),
    (77, "global_scalar_zero", "accept", ""),
    (78, "global_scalar_last", "accept", ""),
    (79, "global_scalar_outside", "reject", "scalar exceeds declared global maximum"),
    (80, "global_scalar_negative", "reject", "scalar exceeds declared global maximum"),
    (81, "global_scalar_unknown", "reject", "scalar exceeds declared global maximum"),
    (82, "global_scalar_guarded", "accept", ""),
    (83, "global_scalar_upper_bits", "reject", "scalar exceeds declared global maximum"),
    (84, "global_scalar_pointer_bits", "reject", "not a scalar"),
    (85, "global_scalar_guard_off_by_one", "reject", "scalar exceeds declared global maximum"),
    (86, "global_scalar_guard_exact", "accept", ""),
    (87, "global_scalar_pointer_tag", "reject", "scalar maximum requires an integer"),
    (88, "global_scalar_negative_tag", "reject", "invalid scalar maximum"),
    (89, "global_scalar_overflow_tag", "reject", "invalid scalar maximum"),
    (90, "global_scalar_duplicate_tag", "reject", "invalid scalar maximum"),
    (91, "global_scalar_callback", "reject", "callback function not static"),
    (92, "global_scalar_exception_callback", "reject", "scalar maximum contracts are unsupported for callbacks"),
    (93, "apic_ipi_cpu_zero", "accept", ""),
    (94, "apic_ipi_cpu_last", "accept", ""),
    (95, "apic_ipi_cpu_outside", "reject", "scalar exceeds declared maximum"),
    (96, "apic_ipi_cpu_negative", "reject", "scalar exceeds declared maximum"),
    (97, "apic_ipi_cpu_bad_vector", "reject", "scalar exceeds declared maximum"),
    (98, "apic_ipi_cpu_unknown", "reject", "scalar exceeds declared maximum"),
    (99, "apic_ipi_cpu_guarded", "accept", ""),
    (100, "apic_ipi_cpu_unknown_vector", "reject", "scalar exceeds declared maximum"),
    (101, "apic_ipi_cpu_guarded_vector", "accept", ""),
    (102, "user_copy_to_sized_source", "accept", ""),
    (103, "user_copy_to_empty_null", "accept", ""),
    (104, "user_copy_to_short_source", "reject", "invalid"),
    (105, "user_copy_to_null_source", "reject", "NULL"),
    (106, "user_copy_to_kernel_destination", "reject", "incompatible address space"),
    (107, "user_copy_to_readonly_source", "accept", ""),
    (93, "apic_ipi_cpu_no_boot", "reject", "destructive kfunc calls require CAP_SYS_BOOT"),
    (93, "apic_ipi_cpu_ordinary_import_filtered", "reject", "calling kernel function"),
]

def command(argv, **kwargs):
    subprocess.run(list(map(str, argv)), check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--vmlinux", type=Path, default=ROOT / ".build/sc-native-set/image/vmlinux")
    parser.add_argument("--plugin", type=Path, default=Path("/tmp/native-set-compiler/btf-types.so"))
    parser.add_argument("--native-list", type=Path, default=ROOT / "kernel/include/linux/ebpfos_native_set.def")
    parser.add_argument("--kernel-types", type=Path, help="Configured C types from this descriptor; otherwise dump them with the kernel's bpftool")
    parser.add_argument("--case", action="append", help="Build only this named scoped control; repeat to select several")
    parser.add_argument("--libbpf-build", type=Path, default=ROOT / ".build/sc-fixed-memory/image/tools/bpf/resolve_btfids/libbpf")
    parser.add_argument("--run", action="store_true", help="Load all objects here; only use inside the coordinated KVM guest")
    args = parser.parse_args()
    selected = set(args.case or ())
    unknown = selected - {case[1] for case in CASES}
    if unknown:
        parser.error("unknown control: " + ", ".join(sorted(unknown)))
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    if not args.run:
        kernel_types = args.kernel_types.resolve() if args.kernel_types else work / "vmlinux.h"
        if not args.kernel_types:
            # Stock kfunc return types need complete matching declarations too.
            # NativeSet supplies declared imports; bpftool supplies these stock
            # control types without inventing a fixture record layout.
            with kernel_types.open("w") as header:
                command([ROOT / "kernel/tools/bpf/bpftool/bpftool", "btf", "dump",
                         "file", args.vmlinux.resolve(), "format", "c"], stdout=header)
        env = {**os.environ, "EBPFOS_NATIVE_SET": str(args.native_list.resolve()),
               "EBPFOS_TYPE_BTF": str(args.vmlinux.resolve())}
        command(["gcc", "-O2", "-Wall", "-Wextra", "-static",
                 "-I" + str(args.libbpf_build / "include"),
                 "-I" + str(ROOT / "kernel/tools/include/uapi"),
                 HERE / "protocol_load.c", HERE.parent / "idioms/field_authority.c",
                 HERE.parent / "idioms/field_authority_load.c", args.libbpf_build / "libbpf.a",
                 "-lelf", "-lz", "-lzstd", "-o", work / "protocol_load"])
        manifest = []
        for ident, name, expected, diagnostic in CASES:
            if selected and name not in selected:
                continue
            raw = work / (name + ".raw.bc")
            imported = work / (name + ".bc")
            with (work / (name + ".frontend.log")).open("w") as log:
                command(["clang", "-target", "bpf", "-O2", "-g", "-emit-llvm", "-c", "-DCONTROL_CASE=" + str(ident),
                         '-DNATIVE_KERNEL_TYPES="' + str(kernel_types) + '"',
                         HERE / "protocol_controls.c", "-o", raw],
                        stdout=log, stderr=subprocess.STDOUT)
            with (work / (name + ".compiler.log")).open("w") as log:
                command(["opt", "-load-pass-plugin=" + str(args.plugin.resolve()),
                         "-passes=ebpfos-native-set,verify", raw, "-o", imported],
                        env=env, stdout=log, stderr=subprocess.STDOUT)
            command(["llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj", imported,
                     "-o", work / (name + ".o")])
            with (work / (name + ".relocations")).open("w") as log:
                command(["llvm-readelf", "-r", work / (name + ".o")], stdout=log)
            mode = ("ordinary" if name.endswith("ordinary_import_filtered") else
                    "component-no-boot" if name.endswith("no_boot") else "component")
            manifest.append(dict(name=name, expected=expected, diagnostic=diagnostic, mode=mode))
        (work / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        shell = ["#!/bin/sh", 'work=${1:?controls directory required}',
                 'output=${2:-$work}', 'mkdir -p "$output"', "failed=0"]
        for case in manifest:
            name = case["name"]
            shell.append('"$work/protocol_load" "$work/' + name + '.o" "$output/' + name + '" ' +
                         " ".join(shlex.quote(case[key]) for key in ("expected", "diagnostic", "mode")) +
                         " || failed=$((failed + 1))")
        shell += ['echo "NATIVE_PROTOCOL_FAILED=$failed"', 'test "$failed" -eq 0']
        (work / "guest_load.sh").write_text("\n".join(shell) + "\n")
        print(f"Prepared {len(manifest)} load-only protocol controls; no BPF load or execution performed.")
    else:
        failed = 0
        for case in json.loads((work / "manifest.json").read_text()):
            name = case["name"]
            result = subprocess.run([str(work / "protocol_load"), str(work / (name + ".o")),
                                     str(work / name), case["expected"], case["diagnostic"], case["mode"]])
            failed += result.returncode != 0
        raise SystemExit(bool(failed))


if __name__ == "__main__":
    main()
