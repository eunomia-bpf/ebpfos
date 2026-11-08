# A call-only graph missed function values in used data

A source body can need a compiled function through a referenced initializer,
alias or instruction operand even when it never directly calls that function.
A call-only unit inventory can consequently report an unavailable import for a
callback that the image already compiled, and misdescribe its closure.

## What happened

On 2026-10-10 [84135ee8a](https://github.com/eunomia-bpf/ebpfos/commit/84135ee8a7722adab7e2e531281de163876fd6db)
published the shared C++ collector and [SC report with CSV](../archive/experiments/sc-static-calls/CODE-DEPENDENCIES-20261010.md).
WK `132432` had reported missing callback imports in RCU, ftrace and firmware
paths. A host query over 34 selected roots recovered the reported import in
31 roots, adding 222 edges and removing none. The 24 distinct added functions
include `rcu_sr_normal_gp_cleanup_work`, `ftrace_stub` and
`acpi_fwnode_device_is_available`. Three remaining firmware roots reach the
import through callees and require the existing transitive closure walk.
Indirect-call and assembly counts remain unchanged. Raw:
`results/sc-code-dependencies-20261010.tar.gz`.

C++ controls pass for initializer cycles, aliases, function values,
declarations and exclusion of unused retention/debug references. They query
both cycle entries after caching the first entry. Existing extraction controls
also pass; initial build commands missing `bpf/btf.h` remain in the archive.
This is host dependency accounting, with no new image compilation round,
KVM load, executed callback or per-rule admission gain. Neither the RCU nor
ACPI provider has a checked own-body verdict in that saved run.
[Producer scope](../archive/experiments/sc-static-calls/CODE-DEPENDENCIES-20261010.md),
[saved preparation assessment](../history/data/sc-code-dependencies-20261010.md).

## Root cause

The inventory followed calls without following function values in the data
actually used by a body. A second potential trap appears in cyclic initializer
walks: caching a recursive prefix can omit targets when another cycle entry
is queried. The [collector](../../tools/componentizer/component_link/code_dependencies.h)
caches only completed walks; the [cycle control](../../tools/componentizer/whole_kernel/test_code_dependencies.cpp)
checks repeated entries. This describes an observed missing-edge repair and
a source-backed preventive control, not a newly observed executed cycle bug.

## Follow-up: bound function values have candidate dependencies

The static-call reference translation exposed another dead end: the collector
retained a bound entry's name, but only direct call-site metadata supplied its
candidate bodies to the whole-image inventory. On 2026-10-10 the
[eight-body comparison and CSV](../archive/experiments/sc-static-calls/BINDING-DEPENDENCIES-20261010.md)
retain 13 additional APIC dependencies in the updater and 650 tracepoint
dependencies each in two scheduler bodies. No edges disappear; unresolved
call and assembly counts remain unchanged. C++ controls cover indirect
binding references, candidate cycles, unselected targets and missing bodies.
The collector now visits function binding metadata as well as used constant
initializers. Open entries stay open; the broad tracepoint candidates still
need source-effect refinement. This is a graph repair with zero predicted
immediate admissions and no KVM execution. Raw:
`results/sc-binding-dependencies-20261010.tar.gz`.

The published correction is
[3243dfbea](https://github.com/eunomia-bpf/ebpfos/commit/3243dfbeade2abc73ccecf989c19a281b26a6dda),
2026-10-10. The actual eight-body WK `162136` inventory adds 1,313 edges
across those three bodies and none in the other five. Direct collector
candidate totals are a separate measurement: some candidates were already
present in the unit inventory. The
[completed saved archive and named CSVs](../history/data/sc-binding-dependencies-20261010.tar.gz.md)
retain the prepared module's IDs, all unchanged unresolved-call/assembly
counts and the initial missing `WK_UNITS` host-selection failure. That
failure is neither a Linux-body refusal nor a guest result.

## Options and trade-offs

Following calls alone is cheap but omits actual Linux code dependencies.
Including every module function, retention list and debug reference avoids
some omissions but expands units with unrelated bodies and obscures the
source denominator. Following instruction constants and referenced
initializers preserves actual function values, with traversal, cycle handling
and completed-cache effort. Sharing that collector between inventory and
splitter prevents two dependency definitions. Function bodies are still
visited by the transitive closure walk; merely recording a value does not
close a mutable callback set or supply pointer authority. Every required
body must compile and pass the stock verifier with its actual prototype and
dependencies. Traversal reuse can save compiler work; no runtime or full-batch
speed was measured. These are design trade-offs inferred from the implementation
and controls, consistent with P3/P4/P9's real source closure and cached work.

Following only a binding's currently selected body is cheaper but drops
unselected runtime candidates. Traversing its existing candidate metadata
keeps those source obligations visible and can enlarge units substantially;
650 tracepoint targets per body remain a broad, open analysis, not proof
that every target can be stored. Treating that conservative graph as a closed
dispatch would hide unknown writes and fabricate admission. Refinement must
come from the actual source effects rather than trimming candidates to pass.
These additional trade-offs are inferred from the
[paired inventory and controls](../archive/experiments/sc-static-calls/BINDING-DEPENDENCIES-20261010.md);
there is no measured runtime cost and immediate WK gain is predicted zero.

## Decision and rule location

The shared [C++ collector](../../tools/componentizer/component_link/code_dependencies.h)
feeds the [whole-image inventory and source splitter](../../tools/componentizer/whole_kernel/README.md).
[Design Compilation and Measurement](../../docs/design.md) require actual dependencies
and closure-complete stock admission. The source fix changes graph accounting;
the next WK run owns any resulting compilation/admission delta.

## Notice it early

For an unavailable import whose symbol already exists, inspect the body-used
data and constant operands before assuming a missing compiler body. Compare
inventory and splitter edges; query every entry of a cyclic initializer after
the first cached query. Keep unused module/debug references excluded and
missing transitive callees explicit. [Named deltas and controls](../archive/experiments/sc-static-calls/code-dependencies-20261010.csv).

## Related lessons

[Resolved names and incomplete target graphs](barrier-dependency-closure.md),
[static-call bindings](static-call-bindings.md),
[indirect callx](indirect-callx.md),
[separate extractions and shared state](separate-extractions-duplicate-state.md).

## Non-emitting source evidence at extraction, 2026-10-14

The [SC six-body initializer replay/CSV](../archive/experiments/sc-static-calls/UNIT-INITIALIZER-WITNESSES-20261014.md) finds that metadata materialization can resurrect an unused global as an emitted definition. `perf_event_namespaces` then falsely requires a native function address in `mntns_operations`. Marking the unused initializer as a source witness recovers compilation; the five live cases keep identical inputs and failures. Eight controls retain live/assembly/weak/unmarked obligations and restore linkage after a new use; 194 existing assertions pass. A real KVM load still stops before verification on its generated callback, so this is no admission gain. Raw: `results/sc-unit-initializer-witnesses-20261014/`.

## Recheck final liveness and the whole witness graph, October 14

The [24-body SC pair/CSV](../archive/experiments/sc-static-calls/FINAL-INITIALIZER-LIVENESS-20261014.md) finds a descriptor whose last executable user disappears before type recovery, without a new global read import. Recomputing the existing liveness rule alone retires that descriptor but still refuses its referenced key: a constant user in another non-emitting witness is not an executable data obligation. Following every user through the witness graph recovers one compilation; executable users, emitted owners, aliases, retention requests and unmarked cycles remain open. Rooted witness chains/cycles and their loaded/retained variants pass 122 native controls and 194 existing assertions. The original-body KVM load stops before verification on `disable_freq_invariance_workfn`; no new admission or entry execution. Both preliminary checks and final evidence remain compressed in `results/sc-global-read-regressions-20261014b/`.
