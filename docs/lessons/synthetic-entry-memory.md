# Synthetic memory arguments measured a different entry contract

Calling an unchanged function with NULL or a private bounded map object measures that synthetic entry. Neither rejection of the NULL input nor admission of the map input establishes whether the actual Linux caller's object and lifetime can be compiled faithfully.

## What happened

The [2026-10-02 pointer graph](../history/toolchain-before-end-state/orphaned-bindings/p-entry-root/pointer-graph.md) found `hrtimer_active`'s first load inside an 80-byte map object, but its loaded pointer was still a verifier scalar and the next dereference rejected. The [entry-root diagnostic](../history/toolchain-before-end-state/component-entry-root/README.md) explicitly limits its bounded map roots: they do not establish Linux object identity, aliases, lifetime, synchronization or state equality. Raw: `results/p-root-pointer-20261002/` and `results/p-root-merge-20261002/`.

The [wide-multiply round](../history/toolchain-before-end-state/m3-busybox-set/wide-mul-round.md) emitted `vruntime_eligible` after repairing arithmetic, then rejected its synthetic NULL `cfs_rq`; 101→102 emitted objects remained 12 admitted. On 2026-10-03 [50b2c3d5](https://github.com/eunomia-bpf/ebpfos/commit/50b2c3d5), the [self-pointer record](../history/toolchain-before-end-state/m3-busybox-set/entry-root-self-pointer.md), permitted source stores within the same independently bounded root, moving synthetic admissions 31→34 with 130 objects. [2bcaf8a6](https://github.com/eunomia-bpf/ebpfos/commit/2bcaf8a6), the [cross-argument record](../history/toolchain-before-end-state/m3-busybox-set/entry-root-cross-store.md), required an independently checked destination before selecting an escaping input pointer, moving 34→35 admissions. Matching four-vCPU KVM loader batches executed these tests, not compiled BusyBox source calls. Raw: `results/m3-entry-root-self-pointer-20261003/full/` and `results/m3-entry-cross-root-20261003/full/`.

## Root cause

The source body and its input authority are separate parts of the checked program. A fake entry can hide source-valid memory facts or supply private storage that the real caller does not use. An outer allocation also cannot establish the authority of a loaded nested pointer.

## Options and trade-offs

NULL entry probes are cheap and expose arithmetic or loader progress but reject valid dereferences trivially. Bounded map objects isolate a compiler/verifier memory question at modest fixture cost; they change sharing and identity and cannot be a production substitute. Compiling the actual callers, pointer producers and lifetime/context closure costs more work but preserves Linux storage and enables stock checking of the real contract. Blanket trust, private copies or suppressed dereferences would misrepresent source behavior. Today's [design](../design.md) requires the actual typed memory and compiled closure; these historical admissions prove no general runtime or performance gain.

## Decision and rule location

[AGENTS.md](../../AGENTS.md) requires real KVM claims with explicit scope. [Design Compilation and Verification](../design.md) own actual source interfaces, authority and closure. Synthetic roots remain diagnostic evidence; native entry handoffs and arena compatibility are retired.

## Notice it early

Record which inputs reach the checked root and which source caller would supply them. Distinguish scalar NULL, bounded fixture memory and live source objects; inspect every loaded pointer edge. Report emission, synthetic admission and source execution separately.
