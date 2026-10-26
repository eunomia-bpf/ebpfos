# An annotation iterator assumed the wrong LLVM metadata operand kind

The [October26 E result-contract comparison/CSVs](../../experiments/u-imports/loop-results-20261026/analysis.md)
repeats this in the new function-tag classifier. Iterating DISubprogram's typed
annotation array asserts in the first host controls; no candidate reaches KVM.
The corrected classifier traverses raw MDOperand tuples, accepts only the known
function-only protocol tag and preserves unknown/mixed and result-type refusals.
The stopped build, assertion, bad initial header and corrected twelve controls
remain under `results/u-loop-results-20261026/`. This is a metadata traversal
repair, not a new verifier rule.

LLVM debug annotations must be traversed using their actual metadata representation. A typed iterator that assumes another node kind can assert before type recovery reaches BPF codegen.

The [October26 E source-contract emitter/CSVs](../../experiments/u-imports/loop-contracts-20261026/analysis.md) repeats the same assertion on DISubprogram function annotations, before its first inventory completes. Iterate raw MDOperand tuples for both inspection and copying, then rebase retained variables and instruction scopes through the shared debug helper. The final 18 source controls preserve an unrelated function annotation, an argument contract and repeated-pass behavior; the assertion and corrected builds remain under `results/u-loop-contracts-20261026/`. Five emitted fixture objects match the actual KVM-tested objects byte for byte after the final compiler repairs. No annotation supplies a pointer or termination proof.

The [October22 scalar-entry proof/CSV](../../experiments/p-asm-files/scalar-entry-proof-20261022/analysis.md) repeats the typed-array assertion while removing compiler-inferred scalar tags. The corrected reader traverses raw `MDOperand` tuples and updates both retained variables and instruction debug records. Eleven controls preserve executable instructions, types, source facts and pointer annotations, and check idempotence. The original host assertion remains in `results/p-scalar-entry-proof-20261022/controls-old.log`; it supplies no KVM evidence.

## What happened

The 2026-10-05 a7184ead import-recovery report retains an initial annotation iterator hitting LLVM's typed-array assertion. Traversing raw metadata operands repaired the failure; the corrected tagged repeated-pass regression exercised it. Every final candidate object replayed identically, and the 100-object stock KVM comparison remained zero admissions. Raw failed compiler diagnostics, tests and source: results/v-btf-imports-20261005.tar.gz. [Whole native-import recovery record](https://github.com/eunomia-bpf/ebpfos/blob/a7184ead/experiments/v-verifier/BTF-IMPORT-PROTOTYPES.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/a7184ead).

## Root cause

The 2026-10-10 [6f97305a](https://github.com/eunomia-bpf/ebpfos/commit/6f97305a) unused-argument ABI extension reproduced this assertion in LLVM 18.1.3
on an actual tagged tracepoint prototype. Its tag filter now traverses
`getAnnotations().get()->operands()`, validating the raw two-string tuple.
The [analysis/CSV](../../experiments/v-verifier/UNUSED-PROTOTYPES-20261010.md)
cites `results/v-unused-prototype-20261010.tar.gz`, including
`annotation-iterator-failure.log` and the final tagged/exclusion/repeat tests.

The report identifies a typed-array iterator assertion and the raw-operand repair. It does not establish a general LLVM iterator defect; attributing it to upstream would exceed that evidence. Inference: the pass assumed an operand contract its input did not satisfy. [Whole native-import recovery record](https://github.com/eunomia-bpf/ebpfos/blob/a7184ead/experiments/v-verifier/BTF-IMPORT-PROTOTYPES.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/a7184ead).

## Options and trade-offs

Reading actual operand kinds preserves annotations with modest LLVM API effort. Removing annotations avoids the crash but loses source access contracts. Guessing an expected node kind risks another assertion or misdescription; unsupported annotations should remain unknown. This fits today's accurate types and ordinary compiler emission under unchanged stock verification, with no measured runtime gain. [Whole native-import recovery record](https://github.com/eunomia-bpf/ebpfos/blob/a7184ead/experiments/v-verifier/BTF-IMPORT-PROTOTYPES.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/a7184ead).

## Decision and rule location

The C++ pass used raw metadata traversal and retained the tagged repeat test. [Design Compilation](../design.md) and [AGENTS.md](../../AGENTS.md) own real LLVM failures and preserved source contracts. The observed traversal failure was fixed. [Whole native-import recovery record](https://github.com/eunomia-bpf/ebpfos/blob/a7184ead/experiments/v-verifier/BTF-IMPORT-PROTOTYPES.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/a7184ead).

## Notice it early

Exercise real compiler-produced annotations and repeat the pass on its own output. Verify the module before codegen and retain malformed/unsupported metadata diagnostics separately from stock-load failures. [Whole native-import recovery record](https://github.com/eunomia-bpf/ebpfos/blob/a7184ead/experiments/v-verifier/BTF-IMPORT-PROTOTYPES.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/a7184ead).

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

The [compiled-provider regression/CSVs](../../experiments/p-asm-files/compiled-dependencies-20261015.md)
finds another representation distinction: regenerated pointer DI has an explicit
empty annotation tuple, while its original compiled provider has no tuple.
Comparing those metadata pointers rejected calc_wheel_index despite identical
source types. Only the two empty representations now compare equally; actual
nonempty contract arrays still must match. Seven controls retain trusted versus
untrusted and absent versus tagged refusals. The real two-body LLVM comparisons
pass, and focused KVM restores internal_add_timer admission without executing
timer code. Raw: results/p-compiled-dependencies-20261015/.

The October18 [P entry-pointee class/CSVs](../../experiments/p-asm-files/entry-pointee-20261018/analysis.md) repeats the assertion by ranging DINodeArray over Clang annotation tuples. Inspect raw MDOperand two-string tuples instead;preserve exact arg:untrusted and reject additional tags. Four rejected first-candidate emissions and failed host controls remain compressed under results/p-entry-pointee-20261018/. The final19 host controls pass;the shared RT pipeline links two additional bodies with unchanged installed instructions. No verifier relaxation.

The October18 [unused native suffix class/CSVs](../../experiments/p-asm-files/unused-tail-20261018/analysis.md) repeats the DINodeArray assertion while inspecting surviving size contracts. Traverse raw MDOperand tuples;the retained failed host receipt identifies LLVM mode9. The final controls preserve nonnull and refuse a size relation to an erased formal. Raw: `results/p-unused-tail-20261018/host-controls-annotation-iteration.json.gz`.

The October26 [verifier-scope argument scan/CSV](../../experiments/p-verifier-scope-20261026/analysis.md) repeats the typed annotation-array assertion across the first eight shards. Reading raw MDOperand tuples repairs the scanner; both A and B scans then retain all 16,540 compiled originals. Explicit nullable and repeated-pass controls preserve annotations and unchanged LLVM instructions. The failed bytes remain under `results/p-verifier-scope-20261026/first-attempt/`; this is host compiler evidence, with no new KVM verdict or admission gain.
