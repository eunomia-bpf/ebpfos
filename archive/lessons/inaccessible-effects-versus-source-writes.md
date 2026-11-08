# Inaccessible effects were counted as callback-storage writes

SC used `mayWriteToMemory()` to classify unavailable and indirect calls. LLVM
includes inaccessible memory in that answer. The active WK report consequently
listed 18 `llvm.prefetch` calls as unknown writers of source callback storage.

## What happened

On 2026-10-10, [71bd6151](https://github.com/eunomia-bpf/ebpfos/commit/71bd6151)
published the generic C++ effect-analysis change, scoped controls and the
[seven-function extract](../archive/experiments/sc-static-calls/addressable-effects-20261010.csv).

The scoped C++ comparison found another distinction: `getMemoryEffects()` reports
prefetch argument memory as readwrite, while the pointer parameter is readonly.
Ignoring that parameter contract retains the false writes. LLVM documents both
[memory domains](https://releases.llvm.org/18.1.7/docs/LangRef.html#memory) and
[readonly parameters](https://releases.llvm.org/18.1.7/docs/LangRef.html#parameter-attributes).

The compiler now considers argument and other memory separately, narrowing
argument writes only when every scalar pointer parameter is readonly. Other
writes remain possible: readonly protects accesses through that parameter,
not its contents from an aliased writable argument or a global. Composite
carriers and operand bundles retain conservative effects. Calls and their
LLVM attributes remain intact; no pointer or allocation authority follows.

[Analysis and CSV](../archive/experiments/sc-static-calls/addressable-effects.md);
raw `results/sc-addressable-effects-20261010.tar.gz` retains paired canonical
reports, source checks and compiler controls. Eighteen false writers removed;
3,496 other summaries unchanged. No KVM or admission gain established.
The rule lives in `IndirectAnalysis::callEffects` and is shared by direct and
indirect call-effect discovery. APIC/clock producer closure remains open.

## Root cause

A may-write answer covers more than source-addressable storage. In this LLVM
version, the call-level argument summary also stays conservative even when its
scalar pointer parameter is readonly. Excluding only inaccessible writes would
therefore leave the observed false callback writers. The source analysis must
combine domains and parameter contracts without deleting effects through
writable aliases or globals. [Actual change and negative controls](https://github.com/eunomia-bpf/ebpfos/commit/71bd6151).

## Options and trade-offs

- Keep the broad may-write answer. It costs little analysis effort and remains
  conservative, but these false writers keep callback and static target sets
  open. No standalone admission gain was expected from removing only eighteen.
- Ignore every cache-hint or readonly call. That is easy but can discard writes
  through another argument, other memory, a composite carrier or an operand
  bundle; readonly does not make the pointed-to object immutable.
- Use the actual LLVM memory domains and scalar parameter contracts. This
  needs modest C++ analysis and alias-negative controls, preserves the original
  calls, attributes and ordering, and fits [P2/P4/P5](../../docs/design.md). It changes
  discovery summaries, not emitted Linux behavior or stock pointer authority.
  No KVM differential or runtime speed measurement was made.

## Decision and rule location

[IndirectAnalysis::callEffects](../../tools/componentizer/static_calls/indirect_calls.h)
owns the shared direct/indirect effect query; [the source controls](../../tools/componentizer/static_calls/test_object_types.cpp)
retain writable-alias, argument, global and bundled writes. [Design P3/P5](../../docs/design.md)
still requires complete target sets and actual stock admission. The
[scoped analysis](../archive/experiments/sc-static-calls/addressable-effects.md)
records LLVM 18.1.3 host diagnostics and zero execution credit.

## Notice it early

Trace an unknown writer to its argument, other and inaccessible domains before
using it to open every callback binding. Compare read and write-prefetch intents,
then add an aliased writable argument and a global-effect control. Preserve
the call itself and check the whole writer inventory, rather than only the
count removed.

## Related lessons

[Unavailable source effects](unavailable-callee-effects-keep-bindings-open.md),
[read-only aliases are not immutable](read-only-alias-not-immutable.md),
[operand footprints versus effects](operand-footprint-not-call-effects.md),
[static call bindings](static-call-bindings.md).

## Earlier following-read occurrence

The saved [LOCK byte-mask record/CSVs](../history/data/p-byte-following-20261009.tar.gz.md)
also reports an initial family blocked by an intervening `llvm.assume` with
inaccessible memory effects. Its historical ordinary-memory write check was
corrected while retaining execution-transfer checks. This was a following-read
lowering condition, distinct from SC's callback-writer inventory; neither
context grants pointer authority or a per-rule whole-image admission delta.
