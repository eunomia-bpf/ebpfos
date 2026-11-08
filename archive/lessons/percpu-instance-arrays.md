# Per-variable CPU arrays changed Linux addresses

Replacing Linux’s per-CPU section with separate arrays for each variable changes the address relationships used by section offsets, explicit CPU selection and escaped pointers.

## What happened

The 2026-10-09 [U archive](../history/2026-10-10-u-imports-rounds.md) and [per-CPU design](../history/idioms/per-cpu-pointers.md) record retirement of 93 objects and 277 sites in [a6bd9913](https://github.com/eunomia-bpf/ebpfos/commit/a6bd9913). The original lesson identifies the contradiction with “data stays where it is.” Raw `results/u-percpu-base-20261009.tar.gz` records the subsequent stock section-base controls, not an admitted replacement representation.

## Root cause

Inference: allocating convenient bounded instances answered the verifier’s local bounds question while changing the source storage model. CPU selection, template origin and dynamic allocation were separate obligations.

The 2026-10-10 WK compilation audit exposes the cost of retiring that representation: 58 GS-related compilation losses, eight previously admitted and five previously closure-complete bodies. A scoped replay on those eight bodies recreates `__ebpfos_percpu_*` arrays with the old preparation and emits BPF; current preparation retains GS and fails compilation. The old arrays were not executed in this check. Replaying preparation on a selected unit also changes global eligibility, so it is a diagnostic rather than a reconstruction of the earlier whole-image run. Evidence: `results/p-regression-routing-20261010.tar.gz` (`summary.json`, `comparison.json`, source units and assembly IR).

The MC diagnostic identified the segmented opcode correctly, but WK assigned the missing typed-storage contract to P merely because it was reported as assembly. [WK routing](../../tools/eval/whole_image/report.py) now assigns that contract to U, its owner in the implementation plan. This repairs ownership reporting; it restores no admission and does not justify reinstating the arrays.

The [October16 SCH product replay](../archive/experiments/sch-file-link/percpu-array-20261016/analysis.md)
keeps the original area and CPU selection instead: a checked scalar array
index selects an existing instruction displacement with the unchanged template.
The actual counter update now verifies and links, with ten source-derived
write rows; identical ELF bytes reject when those rows are omitted. This
recovers one original, not a general array/lifetime or performance proof.
NULL checks and bounded indices remain separate from template provenance and
current-CPU identity; no private instance storage is introduced.

## Options and trade-offs

Per-variable arrays offer straightforward extents and low prototype effort, but lose Linux address arithmetic and need copies/migration with runtime cost. Keeping original areas and a typed section-base producer preserves semantic fidelity and avoids relocation overhead; obtaining a sound stock capability is harder and remains open. Design P4/P6 requires the latter, without verifier changes.

## Decision and rule location

[Design Data stays where it is](../../docs/design.md) and [per-CPU idiom](../history/idioms/per-cpu-pointers.md) keep Linux areas unchanged. [Implementation](../../docs/implementation.md) requires a brief end-state rule and stock control before design-level implementation.

## Notice it early

Compare actual source addresses and section offsets before writing the lowering. A private instance pilot does not prove the live Linux section.

## Related lessons

[btf datasec pointer](btf-datasec-pointer.md), [percpu delta](percpu-delta.md), [split idiom ownership](split-idiom-ownership.md).
