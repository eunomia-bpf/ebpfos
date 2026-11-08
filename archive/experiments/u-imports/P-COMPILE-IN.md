# P x86-IR transitive compile-in trial, 2026-10-01

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Input: P round-9's 37 BPF codegen objects and the exact Clang x86 Kbuild
under `results/p-planner-20261001/build/` (Clang 18.1.3; vmlinux SHA-256
`da6a3d3c7df3150d6ed1c069f3ea39fc3c57480d93435175883a01679bc4b100`).
Inventory removes module-level asm metadata only from an analysis copy of IR
and excludes already-bound `.ksyms` declarations. The codegen IR is unchanged.

| Measure | Result |
| --- | ---: |
| Live starting imports | 346 occurrences, 175 names |
| Unique same-build C definitions | 164 names in 60 compiled provider units |
| Original imports defined after linking | 324 occurrences, 164 names |
| Original imports removed by global DCE | 6 occurrences |
| Original imports still external | 16 occurrences, 8 names |
| Compiled component exports bound | 0 |
| Native donor wrappers added | 0 |

Of the 16 remaining original occurrences, 12 are generated operations or
aggregate ABI imports, two are C state, and two call `snprintf`, whose build
has ambiguous definitions. The first expansion exposes 10,294 reachable
inline-asm call-site occurrences across 32 component copies. Two distinct
assembly-provided symbols also appear at the frontier. A second expansion of
ramfs compiled `arch_get_unmapped_area` and its top-down variant from
`arch/x86/kernel/sys_x86_64.c`; it exposed eight more inline-asm sites and a
six-argument local ABI failure. Thus 33/37 closures end at a KOperation or
ABI codegen frontier. These call-site totals include repeated C copied into
different components, not 10,302 distinct machine operations. The remaining
inline asm has 294 distinct text/constraint forms (292 with nonempty asm),
recorded in `P-KOPERATIONS.tsv` with site and component counts. Raw per-call
IR and containing function are under `results/u-imports-auto-20261001/` for P.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/p-planner-20261001/build/`, `results/u-imports-auto-20261001/`, `results/u-imports-p-live-20261001/`, `results/u-imports-live-providers-20261001/`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#p-compile-in).
