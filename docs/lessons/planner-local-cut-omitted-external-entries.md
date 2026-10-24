# A source-unit cut omitted methods implemented in other source units

An operations table can register functions defined outside its own translation unit. Planning a component from its local functions alone omits part of the registered implementation, even when the local call and field counts reconcile. [October 2 boundary reports](https://github.com/eunomia-bpf/ebpfos/blob/d3a87733/experiments/p-planner/boundary-summary.md).

## What happened

On October 2 at 00:21 UTC, [d3a87733](https://github.com/eunomia-bpf/ebpfos/commit/d3a87733) resolved four external slots by unique definitions and matching LLVM signatures: eventfd's noop_llseek, pipe's iter_file_splice_write, and dummy's eth_mac_addr/eth_validate_addr. Their source-unit closures contained 1, 45, 18 and 4 functions. They were listed in the contract but not yet included in the owning class's weighted cut; coverage called them cross_unit_entry_uncut. All four local crossing counts stayed unchanged. Raw: `results/p-planner-cross-tu-20261002/plan/`. [Whole intermediate report](https://github.com/eunomia-bpf/ebpfos/blob/d3a87733/experiments/p-planner/boundary-summary.md).

At 00:27, [f0b7b86f](https://github.com/eunomia-bpf/ebpfos/commit/f0b7b86f) included those source-unit closures, cross-unit calls already within the combined graph, and private-state sites outside the closure. Combined crossings were eventfd 34→34, pipe 275→273, brd 7→4 and dummy 5→5; the local-only counts still did not change. Remaining imports stayed explicit, including 24 for pipe. This was planning on saved IR and earlier E2 trace weights, not new KVM execution, typed binding or component admission. Raw: `results/p-planner-cross-tu-20261002/combined-plan/`. [Whole combined report](https://github.com/eunomia-bpf/ebpfos/blob/f0b7b86f/experiments/p-planner/boundary-summary.md).

## Root cause

The initial graph closed local direct calls and known local callbacks, while table slots could name external definitions. Inference: a source-file boundary was narrower than the operations table's implementation boundary. Joining the four external closures repaired that omission but did not transitively compile every remaining import; equal opaque-pointer LLVM signatures also did not establish source pointee compatibility. [Before](https://github.com/eunomia-bpf/ebpfos/blob/d3a87733/experiments/p-planner/boundary-summary.md), [after and remaining limits](https://github.com/eunomia-bpf/ebpfos/blob/f0b7b86f/experiments/p-planner/boundary-summary.md).

## Options and trade-offs

Local cuts are cheap and useful for diagnosing a unit, but must retain missing registered methods as obligations. Joining actual unique external definitions increases graph and compiler work and includes more Linux implementation; ambiguous or dynamic targets still need separate analysis. Native handles could keep the original method working in the old prototype, adding call overhead and leaving the component dependent on native Linux. Today's complete compiled closure requires actual typed definitions and all further callees under stock admission, with grouping/inlining available for performance. Neither fewer static crossings nor a valid LLVM signature measures runtime speed or grants pointer, lock or lifetime authority. [Combined-cut limits](https://github.com/eunomia-bpf/ebpfos/blob/f0b7b86f/experiments/p-planner/boundary-summary.md), [design](../design.md).

## Decision and rule location

The historical planner retained local and combined counts separately and explicitly withheld verified-replacement claims. Its native transport was [retired on October 6](../history/2026-10-06-transitional-removal.md). Today's [design Compilation, Components and Measurement](../design.md) owns actual compiled dependencies and closure-complete accounting; [implementation](../implementation.md) requires their stock admission. The four-slot graph omission was repaired; complete callback/import closure remains **open**. [Historical decision](https://github.com/eunomia-bpf/ebpfos/blob/f0b7b86f/experiments/p-planner/boundary-summary.md).

## Notice it early

Resolve every registered slot to its actual definition, including one deliberately placed in another source unit. Separate local graph counts, combined graph counts and unresolved dependencies; test an ambiguous definition and a remaining call from an external method. Counting a slot or finding its prototype is not compiling or admitting its body. [Concrete external-method controls](https://github.com/eunomia-bpf/ebpfos/blob/d3a87733/experiments/p-planner/boundary-summary.md).

October24 [source-inline owner accounting/CSV](../../experiments/v-linking/inline-owner-accounting-20261024/analysis.md): removing one caller ELF symbol while retaining its inline DWARF let a helper change prepare with only the other caller. The reader now retains unresolved ranges per source declaration, including nested and optimized-away helpers; source selection refuses the entire transaction before native compilation or loading. Old saved plans without these counts must be regenerated. The fixed canonical34,065 source units keep their exact symbol sets and refusals; this repair adds no relinked Linux functions.
