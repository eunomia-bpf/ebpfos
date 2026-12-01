# A metadata lookup changed read-only discovery output

`Function::getMetadata(StringRef)` interns a missing metadata-kind name in
LLVMContext. Calling it during source prototype lookup changed serialized
bitcode even though printed IR and source instructions were identical.

The [assembly-pipeline cleanup](../experiments/p-compiler/direct-native-emission/analysis.md)
repeats this with `ebpfos.asm.mc-refusal`: the old optional lifting diagnostic
registered an unused kind while leaving printed IR and the emitted ELF
unchanged. The default pipeline omits that redundant diagnostic roundtrip.
The explicit diagnostic now also reuses the existing const instruction-tag
lookup, preserving bitcode bytes with absent, unrelated and present refusal
metadata. Existing records keep their diagnostic meaning. Rebuilt-fixture
bitcode/ELF equality and actual matching native/JIT KVM execution pass. Frozen
producers and old input hashes remain distinct; no whole-rung timing or
recovery is established.

## What happened

On 2026-10-10 [e04638c33](https://github.com/eunomia-bpf/ebpfos/commit/e04638c33)
published the SC repair and host controls in LS's mixed staged-file commit;
that publication is not LS execution of those tests. The producing lane's
[analysis and CSV](../archive/experiments/sc-static-calls/BINDING-VALUES-20261010.md)
retain the original discovery failure and subsequent successful controls.

The static-call control first failed its byte-identical discovery assertion.
`llvm-bcanalyzer` shows a new `ebpfos.binding` kind (41), enlarging the metadata
kind block from 198 to 204 words. `llvm-dis --preserve-ll-uselistorder` shows
only the input filename difference. Enumerating existing kind names with
`getMDKindNames` before the numeric lookup preserves discovery bytes; the
existing static-call controls and a scoped canonical lookup pass.

Evidence: [analysis/CSV](../archive/experiments/sc-static-calls/BINDING-VALUES-20261010.md),
`results/sc-binding-values-20261010.tar.gz`: `static-tests-first.log`,
`static-controls/{before,after}-bcanalyzer.log`, `{before,after}-order.ll`,
`static-tests-final.log`, `reference-query-final.json`. Product rule:
[binding.h](../../tools/componentizer/static_calls/binding.h). This is a host
serialization fact, not a verifier or execution result.

The [frame-snapshot continuation](../archive/experiments/sc-static-calls/FRAME-EFFECTS-20261011.md)
repeats this trap on `CallBase`: looking up an absent read-only KOperation
tag failed both suites' byte-identical discovery assertions. Printed IR
differed only in its input filename. The reader now enumerates existing
instruction tags and kind names before inspecting the marker, including
its existing function-ID tag. Raw `results/sc-frame-effects-20261011.tar.gz`
retains both initial failures, bitcode/text comparisons and final controls;
the report's adjacent CSV records the distinct compiler and admission scopes.

The [instruction-effect reader follow-up](../archive/experiments/sc-static-calls/EFFECT-LOOKUP-20261011.md)
finds the same mutation in the shared function-ID and fixed-memory readers.
An ordinary assembly call carrying an unrelated source tag adds the absent
function-ID kind; a described operation without a footprint adds the memory
kind. Both baseline compiler controls change bitcode despite returning no
fact. An instruction with no attached tags already returns without adding a
kind; the unrelated-tag case is needed to reproduce this path. The shared
readers now inspect existing tags only; eight controls
include absent, unrelated, malformed and valid facts. This repairs discovery
serialization, not an open target set or an admission barrier.

## Root cause

The string overload asks LLVMContext for a kind ID, creating it when absent;
that changes the serialized module's kind table without changing executable
IR. The C++ lookup was therefore not observationally read-only. The numeric
lookup after enumeration avoids creation. [Actual repair](https://github.com/eunomia-bpf/ebpfos/commit/e04638c33).

## Options and trade-offs

The following alternatives are inferred from the observed patch. Ignoring
byte changes when printed IR matches would preserve Linux instructions but
conceal this observed mutation and make compiler-input reuse harder to assess.
Pre-registering every possible kind would make the mutation intentional but
add preparation conventions and bytes to all modules. Enumerating existing
kinds before lookup costs a small host scan and preserves absent-metadata
behavior without changing source instructions or the module. Caching the
numeric kind could reduce repeated scans, but must respect each LLVMContext
and requires more implementation work. No runtime cost was measured.

These options change compiler discovery, not stock verifier permissions.
Preserving the module fits [Design Compilation and Measurement](../../docs/design.md):
generic C++ analysis and honest reuse of unchanged compiler inputs, with no
per-function exceptions or product identity gate.

## Decision and rule location

The lookup in [binding.h](../../tools/componentizer/static_calls/binding.h)
enumerates existing kind names and uses the numeric overload only when found.
The [static-call controls](../../tools/componentizer/static_calls/test.py)
retain byte-identical discovery and later target-selection behavior. The
scoped eight-body canonical lookup is host evidence; it neither closes a
mutable target set nor admits or executes a Linux closure. Product compilation
requirements remain in [the design](../../docs/design.md).

## Notice it early

For an analysis advertised as read-only, compare serialized input/output as
well as executable IR, then inspect a small kind-table difference before
calling it a source transformation. Test the lookup with the kind absent
and present. Retain the original failure beside the successful control.
[Retained diagnostics](../archive/experiments/sc-static-calls/BINDING-VALUES-20261010.md).

## Related lessons

[Binding contract loss](delete-body-clears-binding-metadata.md),
[unchanged instruction counts do not establish unchanged IR](noop-bitcode-roundtrip.md),
[shared publication](../../docs/dev/lessons/shared-checkout-commits.md).

## Area source-effect metadata recurrence, 2026-10-11

The new area producer registers a source-effect kind. Removing its attachment
does not make independently serialized bitcode identical: kind-table ordering
persists. LLVM-printed modules with a common module identifier are identical
after removing only that attachment. Discovery uses the existing-kind reader
so missing source metadata registers nothing. [Analysis/CSV](../archive/experiments/sc-static-calls/CPU-AREA-SOURCE-20261011.md)
cites both comparisons in `results/sc-cpu-area-source-20261011.tar.gz`.

## Selected-area reader recurrence, 2026-10-11

The [selected-area source check and CSV](../archive/experiments/sc-static-calls/SELECTED-AREA-EFFECTS-20261011.md)
again exposed absent-kind registration, this time on a `GlobalVariable`.
The existing CPU-selection control fails `before==after` at line 533 after
the new reader asks for an absent `ebpfos.percpu.area.root` marker. Its
source instructions remain identical, so a printed-IR-only comparison missed
the mutation. The reader now enumerates attached tags and existing kind names
before reading the area marker or its mapping. Evidence: the failed
`passing-indirect-controls.log`, `pre-metadata-repair-indirect_calls.h` and
corrected suites in `results/sc-core-atomic-effects-20261011.tar.gz`. No new
metadata, runtime check or pointer type is introduced.

## Analysis-map lookup recurrence, 2026-10-15

The [boundary readback/CSVs](../../experiments/p-asm-files/native-checked-extension-20261015.md) first reports3001 false description losses because its analysis-only `storageDeclTags[id]` lookup inserts empty tag sets. Later comparisons distinguish absent and present-empty entries. Non-inserting `find`/`at` lookups give0 lost old descriptions,5895 exact graphs and3 completed forwards; loaded BTF and product compatibility rules never change. Both audit attempts remain in `results/p-checked-class-20261015/description-refinement{,-initial}.log.gz`. The separate legacy native-text audit's allocation aggregate also excludes two identical metadata arrays on only one side; its actual function/global change list is empty. Keep diagnostic counters distinct from observed source changes.

## PP source discovery, 2026-10-17

The [factory-source discovery/CSVs](../archive/experiments/pp-process-versions/owner-analysis.md)
finds another way to mutate the output context: parsing an analysis-only
allocation module interns `heapallocsite`. Explicit and discovered projections
print the same instructions, but the latter serializes 42 metadata kinds
instead of 41. Parse the analysis-only module in a separate LLVMContext;
no cross-module IR linking is needed for this source association. Final host
controls retain both structural IR equality and byte-identical bitcode.
`results/pp-owner-controls-20261016-01/` retains the first byte-check failure,
original test, both outputs and bcanalyzer dumps. Attempt02 checks source
behavior but omits the byte assertion; final03 restores it with the context
repair. The repaired real Linux projection also matches the preceding explicit
projection. These host facts supply no extra verifier or runtime credit.
