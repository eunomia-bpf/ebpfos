# LLVM debug arrays need an iterator copy into SmallVector

Copying LLVM's typed debug tuple into a metadata vector requires its iterator
interface. Guessing a container conversion can stop a compiler build before
the generated result ABI can be checked.

## What happened

The first 2026-10-10 integer-result pass build failed before execution:
LLVM 18.1.3 has no `SmallVector<Metadata *, 8>(DINodeArray)` constructor.
`DISubprogram::getRetainedNodes()` returns a typed tuple wrapper, not an
ArrayRef accepted by that constructor. Copying `nodes.begin(), nodes.end()`
preserves the existing parameter metadata while appending the generated
result parameter. Removing retained nodes would discard real argument facts.

The [integer-result report and CSV](../../experiments/v-verifier/INTEGER-RESULT-ABI-20261010.md)
retain the failed `build-abi.log` and successful final build under
`results/v-integer-results-20261010.tar.gz`. The corrected pass's host and KVM
checks are separate evidence; a successful constructor repair alone supplies
no admission or execution claim. The implementation is
`tools/componentizer/idioms/integer_result_abi.h`, published in
[ee9658b](https://github.com/eunomia-bpf/ebpfos/commit/ee9658b).

The SRet follow-up's distinct [iterator-arithmetic failure](llvm-debug-tuple-iterator-not-random-access.md) has its own evidence and trade-offs: accepting a range does not make its iterators random-access.

## Root cause

The constructor assumed a conversion from a typed metadata tuple wrapper to
the vector's accepted input range. The retained build diagnostic establishes
the API mismatch; it does not indicate invalid source record layout or a
stock-verifier rejection.

## Options and trade-offs

Using the tuple's iterators is a small C++ repair that retains Linux parameter
facts and lets the pass append its generated output parameter. Rebuilding the
entire debug description increases effort and risks losing qualifiers or
layout information; removing retained nodes makes construction easier but
discards the argument facts needed by the typed interface. Neither workaround
is required by the stock verifier. Iterator copying adds only compiler-side
work and no BPF instructions, fitting [Design's compiler and type safety
units](../design.md). The latter alternatives are inferred trade-offs, not
executed variants in the report.

## Decision and rule location

The integer-result pass copies `nodes.begin(), nodes.end()` into its metadata
vector and appends the result parameter while retaining the old nodes. The
C++ implementation and report above own the repair. Generated ABI layout,
linking and admission still need their independent checks; constructor success
does not establish them.

## Notice it early

Build against the project's actual LLVM headers when introducing a metadata
container conversion. Read the returned wrapper's API and retain a fixture
whose original parameter metadata must survive the appended result argument.
The recorded failed build and later host/KVM controls show those distinct
stages without turning this host repair into an execution claim.

## Related lessons

[Metadata operands require replacement APIs](llvm-metadata-operands-are-not-mutable-range.md),
[BPF call ABI](bpf-call-abi.md),
[result parameter facts belong to the generated signature](return-abi-versus-parameter-type-facts.md).

The distinct [large-element inline-capacity failure](smallvector-large-record-needs-explicit-capacity.md) has its own build evidence and storage trade-offs; accepting a tuple range does not choose the vector's host storage.


The [October 5 parameter-debug build](../history/data/lk-parameter-debug-20261005.tar.gz.md) retained another typed-tuple API mismatch: LLVM 18.1.3 `DITypeRefArray` has no `empty()` member. The historical correction uses its supported `size()` query; the failed-attempt extract preserves the literal compiler diagnostic. That small host repair is separate from the later actual BTF/parameter consistency, guest admission and fixture execution observations.

The [live-formal contract replay/CSVs](../../experiments/p-asm-files/native-live-formal-map-20261015.md)
finds a different typed-wrapper limit: iterating DISubprogram::getAnnotations()
casts each entry to DINode, but Clang’s BTF annotation entries are MDTuple
pairs of strings. The first positive context control asserts before any guest.
Inspect getRawAnnotations() through MDNode operands and validate those pairs;
passing the unchanged annotation tuple to DIBuilder preserves it without a
DINode element cast. Both exporters then pass62 host checks and the full13-entry
class replay. Initial assertion and corrected sources remain compressed under
results/p-native-live-formal-map-20261015/. This repairs metadata handling,
not verifier semantics.


The [October17 configured source-scope repair/CSVs](../../experiments/p-asm-files/configured-source-scopes-20261017/analysis.md) repeats the DISubprogram annotation trap above:range iteration through DINodeArray asserts when Clang emits BTF declaration tags as MDTuple string pairs. Inspect the underlying tuple operands and validate the key/value strings instead. Raw host-explicit/different-config and build-annotation-consumer records retain the assertion and correction;final source controls and KVM receipts use the repaired consumer.

The [RT source-protocol reader/CSV](../../experiments/rt-linking/source-protocols-20261024/analysis.md) repeats this assertion when consuming spin-lock declaration tags. Iterate `getRawAnnotations()` as `MDNode` operands and check tuple strings; the corrected actual-header positive and malformed-annotation negative controls retain this case. The initial host assertion is recorded under `results/rt-source-protocols-20261024-01/initial-annotation-assertion.json.gz`.
