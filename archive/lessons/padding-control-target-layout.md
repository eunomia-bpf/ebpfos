# A padding control used a layout the pass had already replaced

A source-layout test can fail to exercise its intended padding when an earlier pass changes the module's target DataLayout. The result says what happened under the transformed layout, not whether the custom source layout was preserved.

## What happened

The 2026-10-10 [77b3d16a](https://github.com/eunomia-bpf/ebpfos/commit/77b3d16a) byte-atomic control attempted a custom `i16` padding case. `p-x86-lower` changes the module to BPF DataLayout before lifting, so that host control did not retain the intended custom layout. Its failed output remains in `results/p-bitword-20261010.tar.gz`; [recorded failure](machine-flags-and-atomicity.md). The actual supported-array controls use their checked padding-free spans. No source-layout preservation or execution claim follows from the failed custom control.

## Root cause

The fixture assumed its initial DataLayout still applied at the instruction matcher. An earlier target conversion invalidated that assumption; the failure cannot be interpreted as a control over the original custom padding.

## Options and trade-offs

Reading only the initial IR is cheap and misses pass-order effects. Checking the actual layout at the relevant pass isolates the intended condition with modest test effort. A custom-layout-preserving product pipeline would need a general argument for every source type and backend access; inventing a padding policy to pass this fixture would change Linux semantics. The control itself changes neither stock admission nor runtime cost. These choices support [Design source-identical layouts and P4](../../docs/design.md), without claiming the existing pipeline solved arbitrary layouts.

## Decision and rule location

The failed control is retained and explicitly excluded as preservation evidence. [Design Compilation](../../docs/design.md) owns the source-layout requirement; the supported array rule checks actual layout and initialization rather than this invalid assumption.

## Notice it early

Inspect target triple and DataLayout immediately before the tested transformation. Include a layout-sensitive assertion that distinguishes the intended case from one normalized away earlier.

## Related lessons

[Initialized atomic spans](initialized-array-atomic-span.md), [target triple before a pass](target-triple-before-specific-pass.md), [source alignment versus verifier storage](source-alignment-versus-verifier-storage.md).
