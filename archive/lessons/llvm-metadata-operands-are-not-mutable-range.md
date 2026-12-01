# LLVM metadata operands needed the explicit mutation API

LLVM's metadata inspection range is not a writable collection. Assigning
through `MDNode::operands()` stopped a host comparison helper before it could
validate a compiler publication change.

## What happened

On 2026-10-10, [4fd78d20](https://github.com/eunomia-bpf/ebpfos/commit/4fd78d20bf7d03a15f287bb3f110cdf3ac58f3d1)
retained `build-compare-failure.log`: LLVM 18 exposes const operands, rejecting
assignment through iteration. `replaceOperandWith` repairs the helper.
Separate LLVM contexts then compare old/new output, normalizing only generated
dispatcher membership order. [Source finding](field-binding-write-site-publication.md),
[report](../archive/experiments/sc-static-calls/PRODUCER-SITES-20261010.md) and
[CSV](../archive/experiments/sc-static-calls/producer-sites-20261010.csv) cite
`results/sc-producer-sites-20261010.tar.gz`. Final three reporting controls
pass; these are host diagnostics, not stock admissions or KVM execution.

## Root cause

The helper assumed inspection iterators exposed mutable metadata slots. The
explicit API owns replacement. Its build failure established no defect in an
executed BPF program.

## Options and trade-offs

Using the declared replacement API costs a small edit and retains LLVM's
metadata bookkeeping. Rebuilding nodes needs preservation of every unaffected
relationship. Casting away constness bypasses that contract; deleting metadata
would hide real output differences. No Linux runtime or verifier cost was
measured. Precise host comparison fits [design's C++ LLVM compiler](../../docs/design.md).

The alias recurrence has the same API choice: public per-node erasure with an
early-increment iterator keeps traversal valid; clearing the inspection range
is unavailable, and reaching into a private list couples the diagnostic to
LLVM internals. Refusing a retained use preserves the native extraction's
real dependencies. Replacing a used alias with an empty declaration would
change Linux behavior merely to make the host object link. These inferred
alternatives cost host analysis, not a measured kernel hot-path operation;
none supplies stock pointer authority or admission. The source-preserving
C++ compiler in [Design Compilation](../../docs/design.md#architecture) remains the
fit. [Failed attempts and corrected extraction](../history/data/proto-list-tree-writer-phases-20261010.md).

## Decision and rule location

The retained comparison source uses `replaceOperandWith` and separate contexts.
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest failure retention; no new product rule
or verifier extension is needed.

## Notice it early

Read the actual LLVM declaration before mutating a range. Keep the failed build
and state which metadata the repaired helper changes for comparison.

For collection removal, check both the public mutation API and retained users
before erasing the current node; use a traversal that remains valid after
erasure. This follows the observed alias failures, not a need for another
compiler gate. [Alias diagnostics](../history/data/proto-list-tree-writer-phases-20261010.host-failures.csv).

## Related lessons

[Debug-array iterator copy](llvm-debug-containers.md#llvm-debug-arrays-need-iterator-copy),
[dispatcher ordering](dispatcher-publication-order-used-host-addresses.md),
[producer reports](field-binding-write-site-publication.md).


## Alias collection recurrence

The [native list/tree extraction](../history/data/proto-list-tree-writer-phases-20261010.md) retained two LLVM 18 host failures: `Module::aliases()` exposes an inspection range without `clear`, and `getAliasList()` is private. The corrected source iterates `make_early_inc_range(selected->aliases())`, refuses an alias with retained uses and calls `eraseFromParent()` on unused aliases. [Original diagnostics and corrected build](../history/data/proto-list-tree-writer-phases-20261010.host-failures.csv), [commands](../history/data/proto-list-tree-writer-phases-20261010.commands.csv). This is the same inspection-versus-mutation API mistake; it adds no verifier rule. Preserving uses is necessary before erasing unrelated declarations from this native diagnostic, and the later guest success does not erase the failed host attempts.

## Instruction-list insertion recurrence, 2026-10-11

The [GCD scalar-slice diagnostic](../../experiments/proto/archive/loops/gcd-source-bound/analysis.md)
initially appended cloned instructions through `BasicBlock::getInstList()`.
LLVM 18.1.3 makes that list private. The same host attempt omitted `Local.h`,
which declares `ConstantFoldTerminator` and `removeUnreachableBlocks`; compilation
failed before any guest. Public `Instruction::insertInto` and the actual utility
header repair those uses without bypassing LLVM bookkeeping. Raw
`results/proto-gcd-source-bound-20261011/attempt-1/shape-build.log.gz` and the
adjacent attempts CSV retain the diagnostic. This extends the existing
inspection-versus-mutation API lesson, not a verifier or kernel failure.


The [October16 pointer-contract audit](../archive/experiments/sc-static-calls/SCHEDULER-POINTER-TRANSPORT-20261016.md)
encounters DILocalVariable annotations as MDTuple operands rather than DINodes.
Iterating their DINodeArray facade asserts on the tuple cast; null-check the
underlying tuple and iterate its metadata operands instead. The final reader
checks all49 actual input pairs; the failed diagnostic establishes no verdict.
