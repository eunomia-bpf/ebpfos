# Importing a global erased the section needed for per-CPU lowering

The [SC CPU-instance key check/CSV](../archive/experiments/sc-static-calls/CPU-KEY-DESTINATIONS-20261013.md)
finds five false key-write effects in four canonical SMP bodies: integer
address reconstruction hid their recognized current-CPU source objects.
Reusing that identity only for fully contained writes separates those stores;
it must not make mutable instance values constant template projections.
The same four WK prepared bodies already separate these five writes and retain
six unresolved stores, so canonical precision gives no measured WK gain.
Ten generic controls retain crossing/unknown destinations, actual key writes
and the missing-storage refusal. Raw:
`results/sc-key-destinations-20261013/`; no KVM or closure gain is claimed.

## Linked-source preparation recurrence, 2026-10-12

[U's paired core check/CSV](../archive/experiments/u-imports/cpu-link-preparation-20261012.md)
finds the same loss in the load-test driver: it cleared `cpu_number`'s native
per-CPU section before GS lowering, although the source name, type and metadata
remained. Retaining that section clears `_prb_read_valid`'s preparation stop;
the real body then rejects at its nullable descriptor access, 32 processed
instructions. Paired prepared modules differ only in the retained section.
The read-only GS control matches 1,024 separate-native records on four CPUs.
Raw `results/u-cpu-link-repair-20261012/` retains both compiler arms and complete
failure; no original-body admission, phase proof or new annotation follows.

The [initializer accounting follow-up/CSV](../archive/experiments/u-imports/cpu-initializers-20261012.md)
finds another consumer of the same lost representation: the field tool skipped
the initializer retained as source metadata after a template became external.
It now combines that constant with GS writers at the original CPU-area field.
Eight new host cases and 43 compatibility cases pass without changing input IR
or authority tables; all effective fields stay nullable. The real nofault-copy
source clears its GS stop, but KVM cannot open its object because retained
`init_task` state references an `init_stack` extern without BTF. Raw
`results/u-cpu-initializers-20261012/` retains that new storage failure;
no admission or general initializer/publication proof follows.

[U's source-only initializer repair/CSV](../archive/experiments/u-imports/cpu-initializer-witnesses-20261012.md)
retains that evidence without emitting copied `init_task` storage. LLVM
`available_externally` definitions and preserved source debug declarations keep
all paired initializer facts and authority tables identical. Ordinary uses and
source retention keep storage live; restored uses restore the original linkage
and debug. Linkage alone exposed orphan BTF extern variables, and debug deferral
initially hid facts from a reader; both counterexamples are repaired in the
final form. KVM now opens the actual nofault-copy object, but its first argument
is unsized and verification stops before the body at five instructions. Raw
`results/u-cpu-witnesses-20261012/`; zero admission gains, annotations +0.

[The October 14 load-driver regression/CSV](../archive/experiments/sc-static-calls/INITIALIZER-WITNESS-DRIVER-20261014.md)
finds that the later measurement driver changes every mutable definition to
external linkage, including available-external source witnesses. It thereby
emits `init_mm` and revives its unused `init_top_pgt` dependency. Keeping that
LLVM storage distinction restores `flush_tlb_one_user` in paired matching-image
KVM loads; the before artifact exactly matches WK's failure and all 72
code bytes remain identical. The entry is not executed; aggregate
closure acceptance remains WK's containing run. Raw paired evidence and 194
existing witness assertions are retained under
`results/sc-initializer-witness-driver-20261014/`.

[Later opaque assembly](../archive/experiments/u-imports/late-asm-witnesses-20261012.md)
exposes another ordering counterexample: an early return can preserve an
allocation on the first walk yet leave it retired when assembly appears after
that walk. The native instruction then has an unresolved data symbol. The
final rule restores original linkage and debug for the complete initializer
graph, including declaration-only dependencies, before proceeding. Removing
the assembly permits retirement again. Sixteen host cases pass 194 checks;
native KVM observes the restored private word and the existing four-CPU read
matches 1,024 separate-native records. Real nofault-copy remains stopped at its
argument contract; no original admission or non-null promotion follows.

A compiler transformation can preserve a global's name and C type while discarding the storage-class fact needed by a later machine operation. Renaming the object into an import section does not erase the source's per-CPU semantics.

## What happened

On 2026-10-05 [2461a94b](https://github.com/eunomia-bpf/ebpfos/commit/2461a94b) and [LK's cut-fallback record](../history/toolchain-before-end-state/lk-native-routes/STATUS.md#c-cut-fallback-and-preserved-per-cpu-source-facts-2026-10-05) report three of six linked units failing codegen because early native-global binding changed `.data..percpu` to `.ksyms` before the machine pass could classify GS storage. The fix retained the original section as LLVM metadata and consumed it in machine lowering. Early/repeated and normal late binding emitted identical executable bytes in Clang/BPF controls; unclassified GS storage still failed. Rebuilding those units restored six compiled and five stock-admitted linked functions, versus three compiled and two admitted, on the old matching f696 image. The sixth retained its typed-container rejection. Raw: `results/lk-cpp-cut-fallback-20261005/kvm-final/`. This restored linked-form coverage, not a gain over the six per-function admissions or a BusyBox execution result.

## Root cause

The first transformation replaced the representation a later analysis used as its source fact. Neither an external import name nor a debug pointee type identifies the current CPU instance.

## Options and trade-offs

Delaying binding can preserve the fact but constrains pass order. Retaining descriptive origin metadata lets both orders agree with modest compiler effort. Guessing that all imported GS addresses are per-CPU would invent storage authority; the observed negative control retains refusal. The historical `.ksyms` native binding is retired. Today's compiler still needs source storage identity through transformations and faithful compiled per-CPU instance selection under stock pointer rules, without native-state copies. Representation preservation supplies no synchronization proof or speed claim.

## Decision and rule location

The historical passes preserved the source section; [Design compilation and in-place data](../../docs/design.md) owns source identity, and [the per-CPU idiom](../history/idioms/per-cpu-pointers.md) owns instance semantics. No restored native import or blanket pointer grant follows.

## Notice it early

Run early, late and repeated pass orders on the same per-CPU source. Inspect which storage fact survives, compare executable output and retain a case whose origin is unknown.


The [retained preemption-binding handoff](../history/data/lk-preempt-binding-20261005.tar.gz.md) supplies a separate scope-inventory recurrence from the same early-binding problem. Both original and bound source describe one opening helper and one closing helper from actual GS preemption assembly. With preserved `ebpfos.native.section`, early/repeated and late orders produce the same executable sections and one split-scope join, with private helpers and a global root. Ordinary storage and a different symbol still fail code generation rather than gaining the special preemption effect. The real `cut:_raw_read_lock` component instead stops at `get_fs_type`'s unknown interface type version after assembly lowering, so planned placement is not admission. Separate #108 KVM executes only the synthetic constant-return fixture. The retired native-import route supplies no current whole-kernel result; preserving source storage facts remains relevant.

The [complete October 14 symbol-group check/CSV](../archive/experiments/sc-static-calls/OPEN-SYMBOL-GROUP-20261014.md)
finds 66 of 222 load objects use image-linked inputs rather than the separately
compiled unit. Replaying the latter gives a different baseline. Restore the
actual cached driver input and WK's subsequent native-boundary stage before
comparing objects; nine changed driver modules become identical final objects
after that complete route. The remaining 54 object pairs retain identical
code and executable relocations. KVM restores two named bodies; three first
storage failures reveal another unavailable symbol. Raw commands and paired
triplets stay under `results/sc-open-symbols-20261014/`; no entry is executed.


The [98-root CPU-offset class measurement/CSV](../history/wk-runs/wk-cpu-offset-rule-20261017T041505Z/analysis.md) findsan earlier pass erasing another producer: finite-array expansion replaces the original offset load withscalar choices before native binding canselect the original CPU instance. Of98 named failures,67 areunlinked and32 lost prior own admission. Deferring that exactsource shape preserves the later binder's checks; it suppliesno index orpointer fact. Host56 valid cases match;KVM recovery remainspending. The first host stage control usedpre-retarget x86 input fora BPF-only pass,andits expecteddispatch assertion waswrong;usingthe actual cached BPF assembly stage reproduces the two before-rule dispatches. The initial83-size assertion also confusedthe whole class withthe smaller unlinked cohort; retain the actual98/67 domains.

The [paired98-root KVM readback](../history/wk-runs/wk-cpu-offset-rule-20261017T041505Z/paired-readback.md) completes this recurrence:97 same-route CPU arithmetic stops fall to1,35 own bodies admit/0 lose,31 of32 selected previous losses recover.27 complete objects load;8 named roots stop later in real callees. Source closure and entry activation remain separate;the rule grants no trust,extent,lifetime or write authority.
