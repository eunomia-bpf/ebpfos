# Assignment markers can describe complete stack storage

A source stack object can have its complete layout recorded by assignment
tracking even when no debug declaration describes it. Missing that metadata
leaves real storage facts unresolved; treating a fragment as the whole object
would invent bounds. [Historical repair](https://github.com/eunomia-bpf/ebpfos/commit/eb7b7e942).

## What happened

On 2026-10-09 [eb7b7e942](https://github.com/eunomia-bpf/ebpfos/commit/eb7b7e94223efd826086bdb4e3ec85375f82ce60)
repairs complete local pointer-slot recognition. The 2026-10-10
[durable recovery](../history/data/v-pointer-joins-20261009.tar.gz.md) preserves
its initial failure, final bounded comparison and exclusions after raw
retirement; no experiment was rerun for this lesson.

The [pointer-join record and CSVs](../history/data/v-pointer-joins-20261009.tar.gz.md) retain a failed initial local-slot control and a successful final native/BPF KVM comparison. Saved `recipes.json` identifies missing assignment-marker recognition in the initial compiler; that guest rejects nullable memory and executes no BPF cases. The final control admits and matches its native arm. These are original bounded results, with no current Linux admission or new execution attributed to this review.

## Root cause

Assignment tracking can describe an allocation through `dbg.assign` rather than a debug declaration. Looking only for declarations can miss source layout even though executable storage exists. The [historical repair](https://github.com/eunomia-bpf/ebpfos/commit/eb7b7e942) supplies the actual implementation: `localPointerRepresentationStorage` reads declaration intrinsics/records and assignment intrinsics/records tied to the allocation. The same saved header was inspected before another lane retired the archive; this lesson refers to its durable Git source, not to currently available raw.

An assignment marker must name that exact allocation, with empty address and variable expressions. A fragment or an adjusted field address does not describe the complete object. The saved implementation also requires a fixed single stack allocation, exact whole-object type size, an in-bounds complete pointer slot and an agreeing mutable, unannotated source layout. The final host controls retain partial, outside, dynamic, untyped, owned, RCU, const and atomic exclusions; these are compiler diagnostics.

## Options and trade-offs

Reading both metadata forms preserves source-layout evidence at additional compiler-analysis cost. Treating every assignment as a declaration would invent complete bounds for partial storage; ignoring assignments can leave a real source obligation unresolved. Neither form grants pointee type, ownership, lifetime or write authority. Copying address bits still leaves subsequent read graphs and stock verification required. The old type pass on the final control continues to reject nullable memory.

The compiler owns metadata interpretation; [AGENTS.md safety](../../AGENTS.md#safety-invariant) and [typed memory obligations](../history/idioms/memory-model.md) own authority and verifier constraints. No verifier budget/rule changes follow from this fact. Separate historical image/compiler identities remain in the record; boot/BusyBox and general concurrent equivalence are untested.

## Decision and rule location

Recognize both declaration and assignment metadata only when they describe
that exact complete allocation. The rule lives in the C++
[pointer-storage pass](../../tools/componentizer/idioms/pointer_representation_stores.h),
with [local-storage controls](../../tools/componentizer/idioms/test_local_pointer_storage.cpp).
It recovers source facts for [design compilation](../../docs/design.md#architecture);
it supplies no lifetime, field permission or stock-verifier exception. The
historical final control is not a current whole-image admission delta.

## Notice it early

Inspect debug records attached to the actual alloca when a fixed source object
has executable storage but no recovered layout. Pair full-object assignment
markers with fragments, adjusted addresses and conflicting types before
counting coverage. Compare old/final type-pass behavior and actual guest cases;
metadata recognition and verifier success are separate results. The
[recovered control record](../history/data/v-pointer-joins-20261009.tar.gz.md)
retains that initial/final distinction. Runtime costs remain unmeasured.

The [split scalar record ABI/CSVs](../../experiments/p-asm-files/native-record-abi-20261014.md)
repeat this trap in native parameter materialization: Clang18 uses whole-address
`dbg.assign` in controls and `dbg.declare` in the retained Linux setter.
Recognize both only with complete actual entry stores before every observation.
`DbgAssignIntrinsic` also subclasses `DbgValueInst`; exclude it from direct
argument-value handling.24 host controls retain missing-marker, reversed-word,
early-observation and contract refusals. The generic native/adapter KVM family
matches16,384 pairs; ten Linux callers compile3→5, admission WK pending.
Evidence: compressed `results/p-native-record-abi-20261014/`.

## Related lessons

[Recovered parameter consistency](recovered-parameter-node-consistency.md),
[debug type recovery](debug-type-recovery.md),
[typed-memory obligations](typed-memory-model.md).

The [2026-10-14 result-ABI controls](../../experiments/v-verifier/IMPLICIT-RESULT-READERS-20261014.md) repeat this trap: Clang18 describes the caller object with `dbg.assign`, so the declaration-only positive control failed. Both complete forms are now read; value fragments, differing source records, short allocations, escaped functions and absent callers refuse. The separate-native 2,048-pair comparison agrees; all six Linux readers still reject their input prototypes.

The [October 15 pointer-cell repair/CSV](../archive/experiments/sc-static-calls/STACK-POINTER-STORAGE-20261015.md)
finds the related storage-kind gap in whole `dbg.value(DW_OP_deref)` records.
The effect lookup considered records, while a stack slot containing a data
pointer also needs a storage description when its complete pointee graph has
no unique BTF identity. Retain every matching native pointer cell, checking
its exact width, source pointee kind, qualifiers and tags; do not recover its
pointee identity or callable ABI. Existing code transport and callable loads
mark the entire allocation when no native member can represent the slot.
Fifteen new controls retain fragments, address-only descriptions, short/multiple
allocations, overruns and code-value refusals; the baseline fails the positive.
The complete35-store/21-function stack group, within464 checked bodies, loses
13 unknown stores in11 functions. Pointer identities and call-field sets stay
unchanged. Raw is compressed under `results/sc-stack-storage-20261015/`; no
admission or execution gain is claimed.
