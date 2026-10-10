# Equal BTF layouts did not establish a native call convention

A size-and-offset type comparison is not always enough to establish a callable machine ABI. Layout-identical aggregates can carry alignment requirements missing from BTF and therefore use different argument or return placement.

## What happened

On 2026-10-06 [176cca97](https://github.com/eunomia-bpf/ebpfos/commit/176cca97) found that the old native-boundary model accepted BTF-identical layouts with different register/MEMORY, hidden-return or stack-padding conventions. The repair conservatively rejected ambiguous placements and added nested over-alignment/stack-padding controls. Its historical four-vCPU KVM run reported all twelve new cases and lifecycle regressions passing, with old-image diagnostic failures retained and no unsafe signature invoked. Raw: `results/s-record-alignment-20261006.tar.gz`; [the retained performance/runtime archive](../history/toolchain-before-end-state/s-composed-perf/README.md) describes that removed architecture.

Native lease/argument bridges are retired. This lane did not repeat the historical controls, and they establish no end-state component admission or speedup.

## Root cause

The boundary model treated BTF member layout as complete ABI information, although alignment affected native calling placement and was absent from that representation.

## Options and trade-offs

Trusting size/offset equality is cheap but can misbind a call. Refusing ambiguous native signatures preserves safety with lower historical coverage; retaining exact LLVM DataLayout/calling-convention facts costs compiler/linker effort and can resolve supported cases. Recreating native argument helpers is excluded. For the current compiled path, P2/P4/P5 require matching actual source/physical ABIs and type users, while the stock verifier checks the resulting BPF interface. No runtime performance improvement follows from the historical model repair.

## Decision and rule location

[Design Compilation and loading/linking](../design.md) own real type/ABI agreement; Not part of the design removes native bridges. [AGENTS.md](../../AGENTS.md) preserves the historical result without restoring its runtime.

## Notice it early

Include nested over-aligned aggregates and hidden-return cases when testing type compatibility; compare actual LLVM ABI placement, not only printed BTF fields.

## Related lessons

[bpf call abi](bpf-call-abi.md), [stale pointee layouts](stale-pointee-layouts.md), [native caller bridges](native-caller-bridges.md), [debug type recovery](debug-type-recovery.md).
