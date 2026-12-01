# An operand footprint was not a complete call effect

Describing one memory operand of a lifted instruction does not describe all
outputs of its lowered call. A faulting load's status destination is a second
effect even when its primary memory operand is read-only. Treating the
operand annotation as a complete call summary would lose that write.

## What happened

On 2026-10-10, [b617b728](https://github.com/eunomia-bpf/ebpfos/commit/b617b728)
published the withheld source-effect candidate and diagnostics.
`describeKoperationMemory` describes one fixed-width operand, not every
addressable effect of a call. The fault-MOV producer in
[asm_function_lifter.h](../../tools/componentizer/plan/asm_function_lifter.h)
passes both the memory address and a separate four-byte status destination,
but annotates only argument 1. The status is initialized and read separately.
Ignoring it in a whole-call summary would omit an actual output; this is a
source-review inference, not an observed unsafe admission or execution.

The SC candidate tried an explicit complete-footprint mark, excluding calls
with additional pointer operands. It was withdrawn without a plugin build
or run because current WK applicability/gain was not established. Ten C++
BTF lookups and the existing preparation log are the only measured evidence.
[Short analysis, CSV and retained patch](../archive/experiments/sc-static-calls/operation-effects.md).

Canonical BTF contains atomic32/atomic64 descriptors but none of the eight
queried local AND/OR descriptors. WK `035509` lowered zero GS arithmetic,
local-bit or frame-address sites before target analysis. These scoped checks
do not establish applicability to every other operation. Raw
`results/sc-operation-effects-20261010.tar.gz` retains all four withdrawn
product edits, lookup source/data and the saved preparation log. No image
pass, plugin build, admission or KVM execution followed.
[Thirteen key facts](../archive/experiments/sc-static-calls/operation-effects-20261010.csv).

## Root cause

The annotation's subject was the machine operand; the target analysis needed
the entire lowered call's addressable effects. The extra status pointer was
outside the marked argument, so consuming that mark as complete would omit
an output. This is an explicitly inferred source gap, not an observed unsafe
dispatch, verifier verdict or Linux result. [Source-review scope](../archive/experiments/sc-static-calls/operation-effects.md).

## Options and trade-offs

Treating the operand mark as complete is cheap and can close apparent write
domains, but loses a source output. Conservatively retaining an unknown
whole-call effect costs target-closure progress without adding runtime cost;
it preserves the unresolved requirement. An explicit complete summary with
every operand/status write could support static closure at additional
compiler analysis and producer/consumer maintenance effort. The withdrawn
candidate used an explicit mark and excluded additional pointer operands,
but had no established current WK gain, so it was not built or admitted.
All faithful routes must preserve Linux status/ordering under
[Design P2/P4/P5](../../docs/design.md) and stock checking. No option supplies a
measured runtime-speed result or permission to delete error effects.

## Decision and rule location

[Design source write authority](../../docs/design.md) and the
[function-pointer idiom](../history/idioms/function-pointer-calls.md) retain complete
effect obligations. Individual operand metadata supplies neither an absence
of other writes nor a closed target set. Related:
[unavailable callee effects](unavailable-callee-effects-keep-bindings-open.md).

The candidate is withheld; product code is unchanged. The primary analysis
owns its narrow applicability evidence, and [CONTRIBUTING.md](../../CONTRIBUTING.md)
owns honest source/host/KVM scope. Complete target and field-write obligations
remain open rather than being waived by an operand annotation.

## Notice it early

The [October 12 void-boundary check/CSV](../archive/experiments/sc-static-calls/NATIVE-VOID-20261012.md)
finds an omitted destination in the other direction: the existing atomic32
descriptor's known four-byte write was absent from the authority table.
`play_dead_common` rejects for missing field authority; consuming that exact
destination admits the identical object, while an empty table still rejects.
This supplies destination authority only, with no stored-value, pointer
postcondition or complete-call summary. Seven malformed footprints grant
nothing. Raw: `results/sc-native-void-20261012/`.

Enumerate every pointer operand and result destination after lowering,
including fault status, before choosing a whole-call summary. Compare actual
WK reached stages and descriptors with the proposed rule; a lookup result
or retained preparation log cannot replace a candidate build or guest load.

## Related lessons

- [Unavailable callee effects](unavailable-callee-effects-keep-bindings-open.md).
- [Fault status versus store effects](fault-status-store-effects.md).
- [Immediate descriptor operands versus later CPU table reads](descriptor-operand-versus-later-cpu-reads.md).
- [Safe MSR callback effects](safe-msr-callback-effects.md).
- [Zero-gain probes](zero-gain-probes.md).

## Complete per-CPU footprint consumption, 2026-10-11

SC now consumes the existing per-CPU store/arithmetic footprint, which covers
these registered operations' sole destination. The register-store argument is
a value; arithmetic reads the old word and supplies no new stored-value fact.
Execution-image descriptor IDs select the operation, while canonical source
BTF selects the native field/span. These roles cannot share a BTF ID namespace.
Callback overlaps, erased code values, unsupported descriptors and missing
footprints retain unknown effects. This does not generalize the incomplete
fault-load operand annotation into a whole-call summary.

[Analysis/CSV](../archive/experiments/sc-static-calls/CPU-WRITE-EFFECTS-20261011.md)
records 42 false writers removed in four of five scoped CORE bodies; all five
retain identical printed instructions and pass LLVM verification. Existing
compiler controls pass; no KVM or closed clock/APIC set is claimed. Raw
`results/sc-cpu-write-effects-20261011.tar.gz` retains paired JSON, complete
source snapshots, commands and controls. The first control also exposed a
`map::at` diagnostic access after the new footprint path bypassed assembly
analysis. Reporting now excludes that path from assembly-cache reads; the
initial crash and passing retry are both retained. The compiler rule belongs
in `IndirectAnalysis::callEffects`, with unknown callback writes scoped to
the same destination rather than ignored.

## Original-area effect projection, 2026-10-11

An area's destination authority does not identify its original source field.
SC now validates the retained variable/local offset against both BTF domains
and the actual footprint; loading authority stays on the area root.
[Analysis/CSV](../archive/experiments/sc-static-calls/CPU-AREA-SOURCE-20261011.md)
records 43 scoped false writers removed, without KVM or admission credit.
The first control copied an earlier standalone DATASEC into its area image;
the reader correctly refused two per-CPU sections. Another control wrongly
required an initializer for a complete native record's data field; it now
checks the required source binding. Failed and corrected controls remain in
`results/sc-cpu-area-source-20261011.tar.gz`.

## Selected-area continuation, 2026-10-11

The [selected-area comparison and CSV](../archive/experiments/sc-static-calls/SELECTED-AREA-EFFECTS-20261011.md)
finds a second representation of those same source fields. Canonical IR
already classifies the inspected atomics as data writes; WK's prepared IR
replaces the original symbol with a `this_cpu_ptr` selection of the complete
area and a byte GEP. The whole-area result has no original native type, so
three locking/clock atomics become unknown callback writers. Recovering each
bounded variable projection from the existing execution layout, checking its
source VAR and every overlapping view, removes those three false effects.
The actual helper pointer remains untyped by this analysis; source callbacks,
wrong mappings and crossing spans retain their writes. Six actual CORE bodies
stay unchanged and LLVM-verified. Other image effects keep APIC/clock open;
WK admission and separate KVM differential remain pending. Raw:
`results/sc-core-atomic-effects-20261011.tar.gz`.

Inspect the reached representation before repairing an instruction summary:
the canonical six-body check had zero unknown writers, while the same six
saved WK bodies had three. Reusing only canonical operands would have missed
this producer/consumer boundary. The rule adds no source metadata, runtime
gate, pointer permission or verifier change.

The added overlay control initially put its declaration at the tested write
itself. LLVM 18's `DominatorTree::dominates(Value *, Instruction *)` checks
availability at the instruction's input uses: an instruction's result does
not dominate itself. The retained diagnostic reports `overlay applies 0`,
while direct inspection correctly rejects the callback span. Moving the
control declaration to the preceding selection makes the overlay applicable;
no product dominance rule changed. Evidence: `debug-object-types.log`,
`failed-overlay-control.cpp` and the corrected compiler controls in the same
raw archive. A stored function address in a scalar field is also retained as
code storage; a native integer type alone cannot classify it as data.
