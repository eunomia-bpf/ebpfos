# Prune unreachable copied native data by default, 2026-10-03

The whole-kernel census now runs the existing `prune_unit.cpp` pass by
default after P lowering. It follows the generated entry, direct calls,
live initializers, and required license/map roots; unreachable definitions
are internalized and removed by LLVM `globaldce`. A control can request
`--no-prune-dead-data`. No reachable instruction or verifier rule changes.

The paired complete 1,021-function BusyBox selection uses Clang/LLVM
18.1.3 and the matching Linux 7.1.8 image (SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`).
Two real four-vCPU KVM guest batches in each arm reached `F_GUEST_END`
and QEMU exited 0. Compiler source snapshots, generated form table,
selection, and run options match the saved control; only pruning changes.

| Same-image arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Saved control | 149 | 21 |
| Default pruning | 149 | 22 |
| Change | 0 | +1 |

`count` is the sole new admission. Pruning removes a copied, unused
`init_task` initializer and its four unavailable native-data imports;
the guest reports `PROGRAM f_probe_entry PASS` and `LOAD_RESULT 0`.
Eleven other roots advance beyond missing-BTF errors but fail later stock
verifier checks. No compiled object or admission is lost. The pipe-write
slice remains 3/16 compiled and 1/16 admitted on this saved pass stack.
These are synthetic-entry loads, not composed BusyBox-path execution.
Arena compat isolation is not verification.

Raw coverage, source snapshots, BPF objects, and guest logs:
`results/u-busybox-prune-20261003/full/`; saved control:
`results/u-busybox-getuser-20261003/full/`. A separate newer P-workstream
pass stack reached 163 compiled and 23 admitted; that is not this paired
control.
