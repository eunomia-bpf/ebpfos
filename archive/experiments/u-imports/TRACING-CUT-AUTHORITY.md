# Tracing cut authority reaches the native image

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The latest completed 5ed unified round has 216 first load failures in
`native_kfunc_permission`. I matched each diagnostic to a C++ authority report
generated from that round's 4,863 native candidates and exact image BTF:

| First denied callee classification | Roots |
| --- | ---: |
| Mutable pointer needs an effect contract | 143 |
| Pointer result needs a lifetime contract | 40 |
| Existing L1 effect, absent from the tracing set | 9 |
| Void result needs an effect contract | 7 |
| Foreign pointer | 6 |
| Not proved non-sleeping for tracing | 5 |
| Pointer needs size or type | 4 |
| Unsupported argument | 1 |
| Eligible typed import | 1 |

`bpf_ebpfos_effect_mb` now belongs to the existing non-sleeping L1 effect
set. That set is registered through the standard kfunc API for component
TRACING programs as well as syscall programs. Its existing flags remain in
force, including `KF_NORETURN` for the fatal BUG effect. A four-vCPU KVM
load of the `mb` probe denied the ordinary FENTRY program (`-EACCES`) and
admitted the same component program. No probe was attached or executed.

The native-round orchestrator now asks the C++ splitter and BTF authority
tool for the cut table before building the native image, passes the generated
include to Kbuild, and repeats authority resolution against the built image.
If the image changes the generated entries, it rebuilds with that table and
checks again. Bootstrap units are deleted after retaining the table and raw
logs. Python only orchestrates the C++ code generation.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-permission-5ed-20261005/`, `results/u-permission-4bce-20261005/`, `results/u-tracing-nonsleep-20261005/`, `results/u-tracing-generated-20261005/`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#tracing-cut-authority).
