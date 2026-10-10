# Per-variable CPU arrays changed Linux addresses

Replacing Linux’s per-CPU section with separate arrays for each variable changes the address relationships used by section offsets, explicit CPU selection and escaped pointers.

## What happened

The 2026-10-09 [U archive](../history/2026-10-10-u-imports-rounds.md) and [per-CPU design](../idioms/per-cpu-pointers.md) record retirement of 93 objects and 277 sites in [a6bd9913](https://github.com/eunomia-bpf/ebpfos/commit/a6bd9913). The original lesson identifies the contradiction with “data stays where it is.” Raw `results/u-percpu-base-20261009.tar.gz` records the subsequent stock section-base controls, not an admitted replacement representation.

## Root cause

Inference: allocating convenient bounded instances answered the verifier’s local bounds question while changing the source storage model. CPU selection, template origin and dynamic allocation were separate obligations.

## Options and trade-offs

Per-variable arrays offer straightforward extents and low prototype effort, but lose Linux address arithmetic and need copies/migration with runtime cost. Keeping original areas and a typed section-base producer preserves semantic fidelity and avoids relocation overhead; obtaining a sound stock capability is harder and remains open. Design P4/P6 requires the latter, without verifier changes.

## Decision and rule location

[Design Data stays where it is](../design.md) and [per-CPU idiom](../idioms/per-cpu-pointers.md) keep Linux areas unchanged. [Implementation](../implementation.md) requires a brief end-state rule and stock control before design-level implementation.

## Notice it early

Compare actual source addresses and section offsets before writing the lowering. A private instance pilot does not prove the live Linux section.

## Related lessons

[btf datasec pointer](btf-datasec-pointer.md), [percpu delta](percpu-delta.md), [split idiom ownership](split-idiom-ownership.md).
