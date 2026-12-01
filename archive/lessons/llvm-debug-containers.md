# Llvm debug containers

These related records were merged on 2026-10-27. Each section retains the original observations, dates, limits and evidence. Rules remain in [CONTRIBUTING.md](../../CONTRIBUTING.md). The [lesson index](../../docs/dev/lessons.md) links to individual records; the [merge record](../history/2026-10-27-lessons-by-topic.md) lists the source files.

<a id="llvm-debug-annotation-operand-shape"></a>
<a id="llvm-debug-annotation-operand-shape--an-annotation-iterator-assumed-the-wrong-llvm-metadata-operand-kind"></a>
# An annotation iterator assumed the wrong LLVM metadata operand kind

The [October26 E result-contract comparison/CSVs](../archive/experiments/u-imports/loop-results-20261026/analysis.md)
repeats this in the new function-tag classifier. Iterating DISubprogram's typed
annotation array asserts in the first host controls; no candidate reaches KVM.
The corrected classifier traverses raw MDOperand tuples, accepts only the known
function-only protocol tag and preserves unknown/mixed and result-type refusals.
The stopped build, assertion, bad initial header and corrected twelve controls
remain under `results/u-loop-results-20261026/`. This is a metadata traversal
repair, not a new verifier rule.

The October30 Native provider inference repeated the typed annotation-array assertion before KVM. It now preserves explicit function and parameter protocols without iterating annotation tuples as DINodes; new scopes and parameter annotations use the shared debug rebasing path. The failed compiler log and final unit/KVM controls remain in `results/verify2-native-contracts/`. No failed compiler run supplies execution evidence.

The October31 live-tail metadata reader repeated this assertion before guest preparation. Its reader now uses raw annotation operands and the shared scalar-tail decoder; `results/verifier-live-tail/unit-final.log` and `kvm-final/lower.log.gz` retain the failed host attempts. They provide no execution evidence. The corrected focused compiler tests retain live and no-va_start IR controls.

LLVM debug annotations must be traversed using their actual metadata representation. A typed iterator that assumes another node kind can assert before type recovery reaches BPF codegen.

The [October26 E source-contract emitter/CSVs](../archive/experiments/u-imports/loop-contracts-20261026/analysis.md) repeats the same assertion on DISubprogram function annotations, before its first inventory completes. Iterate raw MDOperand tuples for both inspection and copying, then rebase retained variables and instruction scopes through the shared debug helper. The final 18 source controls preserve an unrelated function annotation, an argument contract and repeated-pass behavior; the assertion and corrected builds remain under `results/u-loop-contracts-20261026/`. Five emitted fixture objects match the actual KVM-tested objects byte for byte after the final compiler repairs. No annotation supplies a pointer or termination proof.

The [October22 scalar-entry proof/CSV](../experiments/p-asm-files/scalar-entry-proof-20261022/analysis.md) repeats the typed-array assertion while removing compiler-inferred scalar tags. The corrected reader traverses raw `MDOperand` tuples and updates both retained variables and instruction debug records. Eleven controls preserve executable instructions, types, source facts and pointer annotations, and check idempotence. The original host assertion remains in `results/p-scalar-entry-proof-20261022/controls-old.log`; it supplies no KVM evidence.

<a id="llvm-debug-annotation-operand-shape--what-happened"></a>
## What happened

The 2026-10-05 a7184ead import-recovery report retains an initial annotation iterator hitting LLVM's typed-array assertion. Traversing raw metadata operands repaired the failure; the corrected tagged repeated-pass regression exercised it. Every final candidate object replayed identically, and the 100-object stock KVM comparison remained zero admissions. Raw failed compiler diagnostics, tests and source: results/v-btf-imports-20261005.tar.gz. [Whole native-import recovery record](https://github.com/eunomia-bpf/ebpfos/blob/a7184ead/experiments/v-verifier/BTF-IMPORT-PROTOTYPES.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/a7184ead).

<a id="llvm-debug-annotation-operand-shape--root-cause"></a>
## Root cause

The 2026-10-10 [6f97305a](https://github.com/eunomia-bpf/ebpfos/commit/6f97305a) unused-argument ABI extension reproduced this assertion in LLVM 18.1.3
on an actual tagged tracepoint prototype. Its tag filter now traverses
`getAnnotations().get()->operands()`, validating the raw two-string tuple.
The [analysis/CSV](../../experiments/v-verifier/UNUSED-PROTOTYPES-20261010.md)
cites `results/v-unused-prototype-20261010.tar.gz`, including
`annotation-iterator-failure.log` and the final tagged/exclusion/repeat tests.

The report identifies a typed-array iterator assertion and the raw-operand repair. It does not establish a general LLVM iterator defect; attributing it to upstream would exceed that evidence. Inference: the pass assumed an operand contract its input did not satisfy. [Whole native-import recovery record](https://github.com/eunomia-bpf/ebpfos/blob/a7184ead/experiments/v-verifier/BTF-IMPORT-PROTOTYPES.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/a7184ead).

<a id="llvm-debug-annotation-operand-shape--options-and-trade-offs"></a>
## Options and trade-offs

Reading actual operand kinds preserves annotations with modest LLVM API effort. Removing annotations avoids the crash but loses source access contracts. Guessing an expected node kind risks another assertion or misdescription; unsupported annotations should remain unknown. This fits today's accurate types and ordinary compiler emission under unchanged stock verification, with no measured runtime gain. [Whole native-import recovery record](https://github.com/eunomia-bpf/ebpfos/blob/a7184ead/experiments/v-verifier/BTF-IMPORT-PROTOTYPES.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/a7184ead).

<a id="llvm-debug-annotation-operand-shape--decision-and-rule-location"></a>
## Decision and rule location

The C++ pass used raw metadata traversal and retained the tagged repeat test. [Design Compilation](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) own real LLVM failures and preserved source contracts. The observed traversal failure was fixed. [Whole native-import recovery record](https://github.com/eunomia-bpf/ebpfos/blob/a7184ead/experiments/v-verifier/BTF-IMPORT-PROTOTYPES.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/a7184ead).

<a id="llvm-debug-annotation-operand-shape--notice-it-early"></a>
## Notice it early

Exercise real compiler-produced annotations and repeat the pass on its own output. Verify the module before codegen and retain malformed/unsupported metadata diagnostics separately from stock-load failures. [Whole native-import recovery record](https://github.com/eunomia-bpf/ebpfos/blob/a7184ead/experiments/v-verifier/BTF-IMPORT-PROTOTYPES.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/a7184ead).

<a id="llvm-debug-annotation-operand-shape--related-lessons"></a>
## Related lessons

[Unused pointer prototypes](unused-pointer-prototype-checks.md), [complete debug graphs](recursive-debug-graph-construction.md), [retained scope ownership](cloned-retained-debug-scopes.md), [physical result prototypes](physical-void-result-btf.md).

The October 12 [buffer suffix control/CSV](../../experiments/v-verifier/BUFFER-SUFFIX-20261012.md) repeats the typed-array assertion while reading compiler-produced `arg:sz` tuples. Its corrected reader validates raw `MDOperand` nodes and both strings; positive, excluded, descriptor-absent and repeat controls pass. The failed `host/bound.log` is retained under `results/v-buffer-stos-20261012/`.

The October15 [NULL-use scope/CSVs](../../experiments/v-verifier/CHECKED-NULL-USES-20261015.md) repeats the typed-array assertion when reading actual trusted/nullable argument tags. The corrected pass validates raw two-string MDOperand tuples. Its real-program repeat controls also require one zero-offset pointer identity for emitting/reusing checks and skip constant-false checks and impossible continuations. Failed sources/IR survive in the frozen checks archive under results/v-null-use-poc-20261015/.

RT's [scheduler publication follow-up](../../experiments/rt-live/publication-analysis.md)
repeats the same assertion when indexing `getAnnotations()[0]`: the typed
`DINodeArray` accessor casts a raw annotation tuple to `DINode`. Reading
`getAnnotations()->getOperand(0)` and checking the two-string tuple repairs
the host failure. The original assertion and corrected ordinary/explicit tag
and repeat controls are retained under
`results/rt-scheduler-publication-20261015-02/`. This is a metadata traversal
repair, with no verifier or source execution claim.

The IMAGE [rung startup PoC](../../experiments/aot/a3d/rung1/startup-source/analysis.md)
repeats this assertion while repackaging an ABI-restored PIC module. Its source
code-model reader iterated BTF annotation tuples through `DINodeArray`.
Reading raw annotation operands preserves the existing `aot:pic` tag through
repeat packaging. The before unit fails and GDB identifies the typed iterator;
fixed PIC and non-PIC units, linked native/JIT call and address KVM checks,
and complete-input preparation pass. Full rung boot remains pending.

The [compiled-provider regression/CSVs](../../experiments/p-asm-files/compiled-dependencies-20261015.md)
finds another representation distinction: regenerated pointer DI has an explicit
empty annotation tuple, while its original compiled provider has no tuple.
Comparing those metadata pointers rejected calc_wheel_index despite identical
source types. Only the two empty representations now compare equally; actual
nonempty contract arrays still must match. Seven controls retain trusted versus
untrusted and absent versus tagged refusals. The real two-body LLVM comparisons
pass, and focused KVM restores internal_add_timer admission without executing
timer code. Raw: results/p-compiled-dependencies-20261015/.

The October18 [P entry-pointee class/CSVs](../experiments/p-asm-files/entry-pointee-20261018/analysis.md) repeats the assertion by ranging DINodeArray over Clang annotation tuples. Inspect raw MDOperand two-string tuples instead;preserve exact arg:untrusted and reject additional tags. Four rejected first-candidate emissions and failed host controls remain compressed under results/p-entry-pointee-20261018/. The final19 host controls pass;the shared RT pipeline links two additional bodies with unchanged installed instructions. No verifier relaxation.

The October18 [unused native suffix class/CSVs](../experiments/p-asm-files/unused-tail-20261018/analysis.md) repeats the DINodeArray assertion while inspecting surviving size contracts. Traverse raw MDOperand tuples;the retained failed host receipt identifies LLVM mode9. The final controls preserve nonnull and refuse a size relation to an erased formal. Raw: `results/p-unused-tail-20261018/host-controls-annotation-iteration.json.gz`.

The October26 [verifier-scope argument scan/CSV](../experiments/compiler/p-verifier-scope-20261026/analysis.md) repeats the typed annotation-array assertion across the first eight shards. Reading raw MDOperand tuples repairs the scanner; both A and B scans then retain all 16,540 compiled originals. Explicit nullable and repeated-pass controls preserve annotations and unchanged LLVM instructions. The failed bytes remain under `results/p-verifier-scope-20261026/first-attempt/`; this is host compiler evidence, with no new KVM verdict or admission gain.


<a id="llvm-debug-arrays-need-iterator-copy"></a>
<a id="llvm-debug-arrays-need-iterator-copy--llvm-debug-arrays-need-an-iterator-copy-into-smallvector"></a>
# LLVM debug arrays need an iterator copy into SmallVector

Copying LLVM's typed debug tuple into a metadata vector requires its iterator
interface. Guessing a container conversion can stop a compiler build before
the generated result ABI can be checked.

<a id="llvm-debug-arrays-need-iterator-copy--what-happened"></a>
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

The SRet follow-up's distinct [iterator-arithmetic failure](llvm-debug-containers.md#llvm-debug-tuple-iterator-not-random-access) has its own evidence and trade-offs: accepting a range does not make its iterators random-access.

<a id="llvm-debug-arrays-need-iterator-copy--root-cause"></a>
## Root cause

The constructor assumed a conversion from a typed metadata tuple wrapper to
the vector's accepted input range. The retained build diagnostic establishes
the API mismatch; it does not indicate invalid source record layout or a
stock-verifier rejection.

<a id="llvm-debug-arrays-need-iterator-copy--options-and-trade-offs"></a>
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

<a id="llvm-debug-arrays-need-iterator-copy--decision-and-rule-location"></a>
## Decision and rule location

The integer-result pass copies `nodes.begin(), nodes.end()` into its metadata
vector and appends the result parameter while retaining the old nodes. The
C++ implementation and report above own the repair. Generated ABI layout,
linking and admission still need their independent checks; constructor success
does not establish them.

<a id="llvm-debug-arrays-need-iterator-copy--notice-it-early"></a>
## Notice it early

Build against the project's actual LLVM headers when introducing a metadata
container conversion. Read the returned wrapper's API and retain a fixture
whose original parameter metadata must survive the appended result argument.
The recorded failed build and later host/KVM controls show those distinct
stages without turning this host repair into an execution claim.

<a id="llvm-debug-arrays-need-iterator-copy--related-lessons"></a>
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
Inspect getRawAnnotations() through MDNode operands and validate those pairs; a missing annotation list is valid, so check the node before traversing its operands. U's qualified-reader producer initially dereferenced that absent list; its retained initial compiler failure and corrected positive/refusal controls are in [the configuration](../experiments/u-verifier/x4-qualified-readers/config.json).
Passing the unchanged annotation tuple to DIBuilder preserves it without a
DINode element cast. Both exporters then pass62 host checks and the full13-entry
class replay. Initial assertion and corrected sources remain compressed under
results/p-native-live-formal-map-20261015/. This repairs metadata handling,
not verifier semantics.


The [October17 configured source-scope repair/CSVs](../experiments/p-asm-files/configured-source-scopes-20261017/analysis.md) repeats the DISubprogram annotation trap above:range iteration through DINodeArray asserts when Clang emits BTF declaration tags as MDTuple string pairs. Inspect the underlying tuple operands and validate the key/value strings instead. Raw host-explicit/different-config and build-annotation-consumer records retain the assertion and correction;final source controls and KVM receipts use the repaired consumer.

The [RT source-protocol reader/CSV](../archive/experiments/rt-linking/source-protocols-20261024/analysis.md) repeats this assertion when consuming spin-lock declaration tags. Iterate `getRawAnnotations()` as `MDNode` operands and check tuple strings; the corrected actual-header positive and malformed-annotation negative controls retain this case. The initial host assertion is recorded under `results/rt-source-protocols-20261024-01/initial-annotation-assertion.json.gz`.


<a id="llvm-debug-tuple-iterator-not-random-access"></a>
<a id="llvm-debug-tuple-iterator-not-random-access--a-debug-tuple-iterator-did-not-support-random-access-addition"></a>
# A debug tuple iterator did not support random-access addition

LLVM's debug type tuple exposes iteration and indexed wrapper access without promising random-access iterators. Using `begin() + 1` can stop the compiler build before any ABI output or verifier result exists.

<a id="llvm-debug-tuple-iterator-not-random-access--what-happened"></a>
## What happened

The 2026-10-10 [SRet repair](https://github.com/eunomia-bpf/ebpfos/commit/fce8ab11660a56b01dbf0fac0f4120ebd45f2535) retains an LLVM 18.1.3 build failure for tuple-wrapper iterator addition. The [report and CSV](../../experiments/v-verifier/INTEGER-SRET-ABI-20261010.md) cite failed `build-abi.log`, the corrected build and host ABI controls in `results/v-sret-results-20261010.tar.gz`. The [corrected C++ code](../../tools/componentizer/idioms/integer_result_abi.h) copies `signature[index]` for indices 1 through the tuple size, preserving the remaining source types after introducing the explicit result parameter. This host repair alone supplies no stock admission or execution.

<a id="llvm-debug-tuple-iterator-not-random-access--root-cause"></a>
## Root cause

The code assumed an iterator arithmetic operation absent from the supported API. It is distinct from the earlier [SmallVector constructor mismatch](llvm-debug-containers.md#llvm-debug-arrays-need-iterator-copy): a valid iterator range does not imply that its iterators support addition. The retained diagnostic and corrected indexed loop are the evidence, rather than a malformed Linux record or verifier rejection.

<a id="llvm-debug-tuple-iterator-not-random-access--options-and-trade-offs"></a>
## Options and trade-offs

Indexed tuple access expresses this skipped-first-element copy with little effort and preserves all source parameter types. Advancing a supported iterator could also express it; copying to another vector first would add allocation and conversion work. Dropping remaining parameter descriptions would lose real call contracts. These are compiler-side choices with no BPF instruction, Linux behavior or measured runtime cost. Using the supported LLVM API fits [Design Compilation](../../docs/design.md); the later ABI repair still needs its separate stock and differential checks.

<a id="llvm-debug-tuple-iterator-not-random-access--decision-and-rule-location"></a>
## Decision and rule location

The indexed copy lives in [the C++ integer-result pass](../../tools/componentizer/idioms/integer_result_abi.h). [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest host-versus-guest evidence; no additional gate or product rule is added.

<a id="llvm-debug-tuple-iterator-not-random-access--notice-it-early"></a>
## Notice it early

Check the actual iterator category and wrapper operations before skipping elements. Build against the project's LLVM headers, retain the first error and verify that every original parameter type survives the corrected copy.

<a id="llvm-debug-tuple-iterator-not-random-access--related-lessons"></a>
## Related lessons

[Debug tuple to SmallVector](llvm-debug-containers.md#llvm-debug-arrays-need-iterator-copy), [metadata pointer values](named-metadata-iterator-yields-pointer-values.md), [native SRet convention](native-sret-is-still-an-aggregate-result.md).


<!-- End of merged records. -->
