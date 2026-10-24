# Pointer canonicalization erased an explicit first-field path

An address at byte offset zero can still describe a specific nested member. Stripping all-zero GEPs together with pointer casts erases that source path and can attribute an inner access to the outer record or invent field evidence for a whole-object access.

## What happened

On 2026-10-05, 01006605 changed exact E2 matching to strip pointer casts only. Stored-pointer forwarding, escapes and instrumentation retained explicit first-member paths. Host controls reproduced old failures for direct, atomic, nested and cast/store/reload accesses; an unused member GEP could not justify another base access. The canonical optimized IR had no affected records, so reusable TSV, manifest, field table and scalar inputs were byte-identical; all six E2 and four discovery tests passed, with zero census or admission gain. Raw: results/m3-first-field-20261005/. [Whole M3 exact first-field record](../history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/01006605).

## Root cause

The [October 24 annotation/writer join](../../experiments/u-imports/annotated-field-writers-20261024/analysis.md)
found a related reporting error: eight RCU/per-CPU hint names selected a
zero-size padding, cacheline marker or empty record before the actual member
at the same offset. `pglist_data.per_cpu_nodestats` appeared as `_pad2_`.
Prefer the member with storage, retaining a flexible member's name when no
later member occupies that offset. The regression fails before the repair
and passes afterward; all field keys, properties, writer counts and read
permissions remain unchanged. Equal offsets still grant no pointer origin,
non-NULL, object instance or lifetime fact.

The whole M3 record states stripPointerCasts also removed all-zero GEPs. Inference: equal numerical addresses were treated as equal source member descriptions. [Whole M3 exact first-field record](../history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/01006605).

## Options and trade-offs

Keeping explicit GEP paths preserves field identity with small compiler analysis work. Canonicalizing every zero-offset address is convenient but loses nested type meaning; treating every base pointer as field zero invents authority. Byte-offset recovery can supplement paths only at actual member boundaries, with bounds and lifetime still separate. This fits today's source field ownership under stock checking, and has no measured runtime gain. [Whole M3 exact first-field record](../history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/01006605).

## Decision and rule location

Exact field analysis retained member paths and left a whole-object address without a path unresolved. [Design Types and layouts and Safety](../design.md) and [source census authority](source-census-authority.md) own source write descriptions separately from proof. The path erasure was fixed; full ownership analysis remains **open**. [Whole M3 exact first-field record](../history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/01006605).

## Notice it early

Use nested first-member accesses and unrelated base accesses at the same address. Test forwarding, atomics and unused GEPs; inspect the retained path rather than only the computed offset. [Whole M3 exact first-field record](../history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/01006605).
