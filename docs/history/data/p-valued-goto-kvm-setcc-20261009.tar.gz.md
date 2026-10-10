# Valued assembly goto: saved KVM comparison

Raw: `results/p-valued-goto-kvm-setcc-20261009.tar.gz`. Key data: [p-valued-goto-kvm-setcc-20261009.tar.gz.001.csv](p-valued-goto-kvm-setcc-20261009.tar.gz.001.csv).
The original observations, saved summary/check fields and
previous analysis's technical details remain in CSV. This review ran no
compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved outcome |
| --- | --- | --- |
| Valued `asm goto` and explicit SETC byte results | Fixture driver admitted; no Linux-function/WK credit | Saved separate native/eBPF KVM boots: 1,024 pairs, zero differences. |

## Current result and open problems

The saved commands use clang-18, opt-18 `p-x86-lower,default<O2>,verify` and llc-18/BPF v3. Native/admission boots name canonical `20261006-2d3e88d9f`; BPF execution names the separate U image `.build/u-endstate-kernel/arch/x86/boot/bzImage`. The saved record does not supply image digests. Stock verification processes 920 instructions under its unchanged limit. Observed fields cover successors, tied RAX results, explicit SETC, memory clobbers and subsequent string transfers with clear direction flag. This is a sequential fixture comparison, with no fault recovery, whole-kernel execution or semantic proof.

The extracts preserve selected observations and source coordinates; identical
repetitions retain occurrence/first-last information without their full order.
Artifact/ELF classifications remain build diagnostics. No saved success token
extends the workload oracle or establishes concurrent behavior or BusyBox.

## Retention

The raw was removed after its earlier analysis and companion CSVs were
pushed, as recorded in [INDEX](INDEX.md). Historical raw paths identify the
original run; this condensation uses the published extract and claims no rerun.
