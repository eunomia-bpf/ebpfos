# Repeated operand printing rebuilt the module's metadata slots

## What happened

The [source-field identity prototype](../../experiments/proto/archive/typed-memory/debug-list-tree-field-identity/analysis.md)
printed each examined address using `Value::printAsOperand` without a shared
LLVM slot tracker. An eager-reader attempt was explicitly stopped after
156.133 seconds with 103 complete rows of a 208-store query. After sharing
`ModuleSlotTracker` across the unchanged module, the same field query completed
all 208 stores in 16.868 seconds. Its 103 overlapping verdicts were unchanged.
[Host observations](../../experiments/proto/archive/typed-memory/debug-list-tree-field-identity/host.csv)
and [attempt states](../../experiments/proto/archive/typed-memory/debug-list-tree-field-identity/attempts.csv)
retain stopped and unknown-exit attempts separately from the completed result.
Raw: `results/proto-debug-list-tree-field-identity-20261010/`.

## Root cause and limits

The reporting calls constructed a fresh tracker for each operand, repeating
module metadata incorporation. LLVM 18's `ModuleSlotTracker.h` explicitly
provides shared ownership of that cost; the local API excerpt is retained as
`slot-tracker-api.gz`. Eager versus lazy reading did not by itself give a
completed query. The measured attempts are diagnostics with different stop
points, not a controlled speedup benchmark or kernel timings. An intervening
attempt has no exit record; its termination cause remains unknown.

## Options and trade-offs

Avoiding operand printing is cheapest when a report needs only counts. When
actual operands help diagnose an observed field mismatch, a shared tracker
keeps useful addresses without rebuilding the module's metadata numbering for
each row. Incorporate the current function before printing its local values.
LLVM warns that mutating IR beneath a tracker can produce stale or wrong slots;
the prototype reads an unchanged module. A compiler that changes IR must
manage the tracker's lifetime around those changes.

## Decision and rule location

Only the prototype analyzer and inspector share a tracker; no product rule or
verification check is added. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest execution
scope and raw retention. [The field-identity lesson](llvm-gep-layout-is-not-source-field-identity.md)
owns the independent restriction on turning record layouts into permissions.

## Notice it early

The [SC returned-buffer source query/CSV](../archive/experiments/sc-static-calls/RETURNED-BUFFER-SPANS-20261011.md)
initially tries `Function::print` with a shared tracker; LLVM 18.1.3 has no such
overload. Incorporating each current function and printing its instructions
with the shared `ModuleSlotTracker` corrects the query. Failed source/build
diagnostics and the completed unchanged-IR query remain in
`results/sc-printk-source-20261011.tar.gz`. This is a diagnostic API correction,
not a kernel timing or compiler admission result.

The [SC atomic-result diagnostic](../archive/experiments/sc-static-calls/CORE-ATOMIC-SOURCES-20261011.md)
initially failed to build because `Value.h` only forward-declares
`ModuleSlotTracker`. Including `llvm/IR/ModuleSlotTracker.h` explicitly and
incorporating each current function repaired the diagnostic before its
successful twelve-body query. The raw archive preserves the failed source,
compiler diagnostic and completed rebuild; this adds no product rule.

The [per-CPU read diagnostic/CSV](../archive/experiments/sc-static-calls/CPU-READ-STAGE-20261011.md)
also failed before its query: `IRReader.h` leaves `llvm::Module` incomplete,
so iteration and the parsed module's `unique_ptr` destruction require an
explicit `llvm/IR/Module.h` include. The retained first compiler diagnostic
and corrected snapshot query are in `results/sc-cpu-read-effects-20261011.tar.gz`;
no product rule or execution result follows from that rebuild.

When a small query over a large debug-rich module spends time reporting each
row, inspect the LLVM printing overload and reuse its documented metadata
storage before blaming source analysis or running a broader image batch.

The [U per-CPU producer query/CSV](../archive/experiments/u-imports/percpu-producer-writers-20261011.md)
repeats both traps: the initial build omits `Module.h`, then uncached
`Value::print` is stopped after 279.930 seconds with 8,192 partial bytes.
The explicit include and shared `ModuleSlotTracker`, incorporating each
printed instruction/argument's function in an unchanged module, complete
1,753 storage records in 43.499 seconds. The interrupted attempt remains
exit -15, not a completed census or controlled timing baseline. Commands,
sources and partial/full outputs remain in `results/u-cpu-producer-writers-20261011/`.


The [registry reference check/CSV](../archive/experiments/sc-static-calls/REGISTRY-REFERENCES-20261013.md) initially compares whole-function printouts around registry generation and both arms return 1: the pass adds unresolved-call diagnostics and named metadata changes printed slot numbers. The completed query instead checks the same instruction objects, operand values, function/call attributes and LLVM verification on five bodies. Native initializer counts change, while those executable properties remain identical. The failed printout check is not an instruction regression; raw attempts remain under `results/sc-registry-references-20261013/`.

The [addressability controls/CSV](../archive/experiments/sc-static-calls/DISCARDED-ADDRESSABILITY-20261013.md)
initially expect a printed call with no metadata, but the existing native-set
pass attaches its checked entry description. The corrected diagnostic ignores
only that metadata attachment; the separate C++ cleanup control checks actual
instruction and operand identities. The initial failure is retained in
`results/sc-discard-addressability-20261013/`.

The [static candidate-reference check/CSV](../archive/experiments/sc-static-calls/STATIC-TARGET-REFERENCES-20261013.md)
repeats the `IRReader.h` incomplete-Module build failure before its four-body
metadata inspection. The explicit `Module.h` include repairs that diagnostic;
its failed build and completed query remain compressed under
`results/sc-static-target-references-20261013/`. This is host preparation,
with no guest or admission result.

The [942-body SC index query/CSV](../archive/experiments/sc-static-calls/INDEX-RANGES-20261014.md)
repeats the uncached instruction-printer trap: attempts are explicitly stopped
at 304.179 and 251.118 seconds, each exit -15 and with no completed JSON.
Sharing ModuleSlotTracker and incorporating each selected function completes
the final 942 bodies / 1,398 sites in 49.804 seconds. These are diagnostic
completion records, not a controlled speedup or kernel timing. The initial
small census also required explicit Module/Dwarf headers. Interrupted recipes,
control failures and completed output remain compressed in
`results/sc-index-ranges-20261014/evidence.tar.gz`.

The [owning-unit ABI replay/CSVs](../../experiments/p-asm-files/native-owner-generation-20261015.md)
repeats printout drift: new function attribute groups shift existing call-site
#N slots. Initial full-function text checks report changes despite unchanged
attributes. The corrected diagnostic serializes each original function/call’s
actual AttributeList separately, removes only those indexed function attributes
in analysis copies, then compares complete debug-stripped IR and globals. All29
units match; instruction, allocation, function-attribute and call-attribute
mutations each refuse. Initial printouts and both audits remain compressed in
results/p-native-owner-generation-20261015/. No product attribute is removed.


The October16 [nine-interface ABI diagnostic](../experiments/p-asm-files/native-bitfield-results-20261016/analysis.md) repeats per-value slot rebuilding in Value::printAsOperand. The initial inspection is stopped incomplete after the first interface. Reporting argument indices, opcode names and type tags directly supplies all nine classifications without needing printed SSA slots. Both readbacks and the interrupted command remain in the cited raw run; this is diagnostic completion, not a kernel timing or admission result.
