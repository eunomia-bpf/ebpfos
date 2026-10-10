# The manifest graph was mistaken for the compiled collection's calls

A prospective component manifest can contain imports absent from a compiled subset, while a locally defined member may share a symbol with another component's export. Scheduling those descriptions as actual cross-component calls invents dependencies and cycles; omitting a genuinely represented refused import accepts an invalid collection.

## What happened

On 2026-10-05 [9b7c3141](https://github.com/eunomia-bpf/ebpfos/commit/9b7c3141) reproduced a false missing-third-component refusal and an SCC created solely by a manifest reverse edge. The corrected collection graph used checked actual object imports; adding an actual reverse ELF import still produced the two-component cycle. Raw: `results/lk-represented-imports-20261005.tar.gz`.

[eb031d95](https://github.com/eunomia-bpf/ebpfos/commit/eb031d95) then distinguished extern FUNC BTF imports from defined global/static members. A real caller-local `foo` body no longer required a second exporter. Absent refused manifest contracts remained diagnostics; represented refused imports failed both standalone and collection checks, closing the old standalone false acceptance. The complete [LK status](../history/toolchain-before-end-state/lk-native-routes/STATUS.md) records actual Clang/BTF host controls and no new guest execution or admission. Raw: `results/lk-extern-imports-20261005.tar.gz`.

## Root cause

The reports identify manifest-wide edges and name matching applied without inspecting actual definition/import linkage. Inference: planning possibilities were conflated with the emitted collection's dependency graph.

## Options and trade-offs

Requiring every prospective dependency is easy but overconstrains compiled subsets and invents cycles. Ignoring manifest refusals wholesale would admit an actually incompatible imported boundary. Deriving edges from checked emitted calls/contracts takes binary and compiler graph work, preserves real Linux calls, and retains genuine dependencies. An SCC schedule is a loading plan, not proof of recursion, runtime binding or epoch-safe publication. Later lowering must preserve actual contracts rather than trust a vanished source extern. Today's direct compiled binding still needs these distinctions; no host schedule establishes stock admission or call cost.

## Decision and rule location

The C++ collection planner separated its checked compiled graph from full-manifest diagnostics. [Design Loading and linking](../design.md) owns actual compiled bindings; [AGENTS.md](../../AGENTS.md) forbids turning planning counts into execution claims. Historical native stub-first transport is retired.

## Notice it early

Keep an unused third import and a manifest-only reverse edge in a two-object test. Inspect actual local definitions and extern imports. Then emit the reverse call and a refused real import: the graph and refusal must change with the emitted collection.
