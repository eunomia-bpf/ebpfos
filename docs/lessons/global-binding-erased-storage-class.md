# Importing a global erased the section needed for per-CPU lowering

A compiler transformation can preserve a global's name and C type while discarding the storage-class fact needed by a later machine operation. Renaming the object into an import section does not erase the source's per-CPU semantics.

## What happened

On 2026-10-05 [2461a94b](https://github.com/eunomia-bpf/ebpfos/commit/2461a94b) and [LK's cut-fallback record](../history/toolchain-before-end-state/lk-native-routes/STATUS.md#c-cut-fallback-and-preserved-per-cpu-source-facts-2026-10-05) report three of six linked units failing codegen because early native-global binding changed `.data..percpu` to `.ksyms` before the machine pass could classify GS storage. The fix retained the original section as LLVM metadata and consumed it in machine lowering. Early/repeated and normal late binding emitted identical executable bytes in Clang/BPF controls; unclassified GS storage still failed. Rebuilding those units restored six compiled and five stock-admitted linked functions, versus three compiled and two admitted, on the old matching f696 image. The sixth retained its typed-container rejection. Raw: `results/lk-cpp-cut-fallback-20261005/kvm-final/`. This restored linked-form coverage, not a gain over the six per-function admissions or a BusyBox execution result.

## Root cause

The first transformation replaced the representation a later analysis used as its source fact. Neither an external import name nor a debug pointee type identifies the current CPU instance.

## Options and trade-offs

Delaying binding can preserve the fact but constrains pass order. Retaining descriptive origin metadata lets both orders agree with modest compiler effort. Guessing that all imported GS addresses are per-CPU would invent storage authority; the observed negative control retains refusal. The historical `.ksyms` native binding is retired. Today's compiler still needs source storage identity through transformations and faithful compiled per-CPU instance selection under stock pointer rules, without native-state copies. Representation preservation supplies no synchronization proof or speed claim.

## Decision and rule location

The historical passes preserved the source section; [Design compilation and in-place data](../design.md) owns source identity, and [the per-CPU idiom](../idioms/per-cpu-pointers.md) owns instance semantics. No restored native import or blanket pointer grant follows.

## Notice it early

Run early, late and repeated pass orders on the same per-CPU source. Inspect which storage fact survives, compare executable output and retain a case whose origin is unknown.
