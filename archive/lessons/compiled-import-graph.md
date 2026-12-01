# The manifest graph was mistaken for the compiled collection's calls

A prospective component manifest can contain imports absent from a compiled subset, while a locally defined member may share a symbol with another component's export. Scheduling those descriptions as actual cross-component calls invents dependencies and cycles; omitting a genuinely represented refused import accepts an invalid collection.

## What happened

On 2026-10-05 [9b7c3141](https://github.com/eunomia-bpf/ebpfos/commit/9b7c3141) reproduced a false missing-third-component refusal and an SCC created solely by a manifest reverse edge. The corrected collection graph used checked actual object imports; adding an actual reverse ELF import still produced the two-component cycle. Raw: `results/lk-represented-imports-20261005.tar.gz`.

[eb031d95](https://github.com/eunomia-bpf/ebpfos/commit/eb031d95) then distinguished extern FUNC BTF imports from defined global/static members. A real caller-local `foo` body no longer required a second exporter. Absent refused manifest contracts remained diagnostics; represented refused imports failed both standalone and collection checks, closing the old standalone false acceptance. The complete [LK status](../history/toolchain-before-end-state/lk-native-routes/STATUS.md) records actual Clang/BTF host controls and no new guest execution or admission. Raw: `results/lk-extern-imports-20261005.tar.gz`.

Later on October 5, [c31cd247](https://github.com/eunomia-bpf/ebpfos/commit/c31cd247) separated prospective exporters from supplied available component IDs. Its [complete status](https://github.com/eunomia-bpf/ebpfos/blob/c31cd247/experiments/lk-component-linker/STATUS.md#available-providers-are-selected-in-c-2026-10-05) records six host source comparisons and 12 counted native transitions with no providers selected. Selecting one provider preserved its pending component edge; two available export owners refused. Actual Clang ELF/BTF collection controls required the represented provider object and its compatible binary contract. Empty selection changed the 992-function manifest diagnostic from 5,221 bindings and 13 cyclic SCCs to zero bindings/cycles and 30,112 native candidates, with unchanged membership. These were planning counts, not installed bindings or admission gains. The cached 6dff `struct:prev_cputime` component still stock-rejected in four-vCPU KVM with `R3 type=scalar expected=fp`: zero loaded programs, admitted functions or linked composed functions. Raw: `results/lk-provider-availability-20261005.tar.gz`.

## Root cause

The reports identify manifest-wide edges and name matching applied without inspecting actual definition/import linkage. Inference: planning possibilities were conflated with the emitted collection's dependency graph.

The [availability record](https://github.com/eunomia-bpf/ebpfos/blob/c31cd247/experiments/lk-component-linker/STATUS.md#available-providers-are-selected-in-c-2026-10-05) identifies prospective manifest boundaries as distinct from providers in a compiled collection. The [C++ change](https://github.com/eunomia-bpf/ebpfos/commit/c31cd247) filters export owners by supplied component IDs before contract resolution. Inference: even a correct prospective ownership graph cannot describe the dependencies of a collection whose providers have not been supplied.

## Options and trade-offs

Requiring every prospective dependency is easy but overconstrains compiled subsets and invents cycles. Ignoring manifest refusals wholesale would admit an actually incompatible imported boundary. Deriving edges from checked emitted calls/contracts takes binary and compiler graph work, preserves real Linux calls, and retains genuine dependencies. An SCC schedule is a loading plan, not proof of recursion, runtime binding or epoch-safe publication. Later lowering must preserve actual contracts rather than trust a vanished source extern. Today's direct compiled binding still needs these distinctions; no host schedule establishes stock admission or call cost.

The historical full-manifest diagnostic was useful for candidate planning but could demand unavailable implementations. Supplying available IDs reduced false dependencies without selecting different source members; it still required actual ELF contracts and stock admission. In that transitional experiment, an unavailable export remained a counted native candidate, while an available but incompatible contract refused rather than falling back. [The record](https://github.com/eunomia-bpf/ebpfos/blob/c31cd247/experiments/lk-component-linker/STATUS.md#available-providers-are-selected-in-c-2026-10-05) supplies host behavior controls and one rejected guest object, with no call-cost measurement. Today's [compiled linking](../../docs/design.md) must supply every actual compiled dependency and admit it; restoring native candidate execution would violate the end state. Explicit compiler availability and binary resolution cost more effort than trusting manifest names, but preserve actual calls without inventing provider existence.

## Decision and rule location

The C++ collection planner separated its checked compiled graph from full-manifest diagnostics. [Design Loading and linking](../../docs/design.md) owns actual compiled bindings; [CONTRIBUTING.md](../../CONTRIBUTING.md) forbids turning planning counts into execution claims. Historical native stub-first transport is retired.

The [C++ planner](https://github.com/eunomia-bpf/ebpfos/commit/c31cd247) accepted explicit provider availability while retaining full-manifest diagnostics and refusing bad available contracts. This was planning, not installed L1 bindings. [Design Loading and linking](../../docs/design.md) now requires real verified compiled targets; the historical native alternative is retired.

## Notice it early

Keep an unused third import and a manifest-only reverse edge in a two-object test. Inspect actual local definitions and extern imports. Then emit the reverse call and a refused real import: the graph and refusal must change with the emitted collection.

Use the same source collection with zero, one and two prospective providers selected. Compare emitted imports and actual provider objects, not only manifest ownership or SCC totals. A bad available contract must still refuse. Keep the cached component's stock rejection separate from successful host availability controls. [Controls and verdict](https://github.com/eunomia-bpf/ebpfos/blob/c31cd247/experiments/lk-component-linker/STATUS.md#available-providers-are-selected-in-c-2026-10-05).
