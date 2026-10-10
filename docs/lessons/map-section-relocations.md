# Globalizing maps did not repair section relocations

Making map symbols and BTF variables globally visible does not necessarily convert LLVM’s section-relative relocation into a symbol-specific map reference.

## What happened

The 2026-10-04 [I stopped-lane STATUS](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md), two-map repair, records local SECTION relocations remaining after globalization. LLVM encoded the map offset in LDIMM64’s addend while libbpf selected storage by relocation convention. The repair produced distinct OBJECT relocations, retained instructions/data, and checked both actual map values in matching-registration KVM. The experiment belongs to the retired native pipeline, not general source admission.

An earlier failure in the same storage-emission path was map retention. The [I archive, Step 11](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md) records `llvm.used` splitting ELF `.maps` into distinct sections, while `llvm.compiler.used` still allowed internalization. The delivered 2026-10-04 repair retained counters through the compiler's ordinary public-API lists instead. Matching-image KVM reduced object-open failures from 178 to 68, revealing 16 previously masked native-section failures, but admissions stayed 140/1,031. The six-case multi-map execution fixture used a separate diagnostic image. Its success and the independently reproduced +2 emitted objects do not establish a canonical admission gain. Evidence: [3aca4844](https://github.com/eunomia-bpf/ebpfos/commit/3aca4844), `results/i-cut-20261004/map-export/`, `map-export-fixture/` and `counter-control-two/`.

The October 5 [whole typed-entry rebuild in b8d01b32](https://github.com/eunomia-bpf/ebpfos/blob/b8d01b32/experiments/i-indirect/typed-entry/README.md) records six bad relocations after llvm.used created unique GNU-retained .maps sections. The C++ ebpfos-route-finalize-maps pass exported definitions and used compiler retention after final internalization, before codegen. [The actual repair](https://github.com/eunomia-bpf/ebpfos/commit/b8d01b32) changed IR construction and the full compiler recipe, without editing emitted ELF or bytecode. All 768 final objects opened with libbpf and had a single TRACING/FENTRY root; stock admissions stayed seven. Raw: `results/i-pointer-entry-20261005/cohort/` and its cited full guest census. The subsequent [wide-entry report](https://github.com/eunomia-bpf/ebpfos/blob/6e39f1eb/experiments/i-indirect/typed-entry/README.md) wired that finalizer into the standard prepare_unified.py recipe.

## Root cause

The source report identifies a mismatch between symbol visibility and relocation representation. Inference: one-map fixtures concealed wrong-object binding because there was no second plausible map.

Inference from [the explicit GNU-retained section diagnosis](https://github.com/eunomia-bpf/ebpfos/blob/b8d01b32/experiments/i-indirect/typed-entry/README.md): preserving a global against optimization with llvm.used also selected section semantics incompatible with the intended libbpf map layout. Retention, visibility and loader relocation representation needed to be correct together after the last internalization.

## Options and trade-offs

Globalizing names is low effort but insufficient for correct libbpf binding. Editing BPF objects afterward is prohibited. Correct IR/global/section construction lets LLVM emit the intended relocation with compiler effort, preserving storage identity and stock loading. Multi-map negative controls expose observed bugs without a new product identity gate. Runtime performance is unchanged by reporting the proper binding.

A compiler finalizer costs modest pipeline work and preserves actual map definitions while allowing LLVM to emit loader-compatible storage. Using llvm.used alone is simple but triggered the observed section split; dropping retention loses needed state. Post-emission section editing would bypass compiler responsibilities and is excluded. [The repaired census](https://github.com/eunomia-bpf/ebpfos/blob/b8d01b32/experiments/i-indirect/typed-entry/README.md) established openability and unchanged stock admissions, not compiled state equivalence or speed. This recurrence strengthens [Design Compilation](../design.md)'s requirement to emit the actual loadable object through the compiler.

## Decision and rule location

[Design Compilation](../design.md) forbids post-codegen object rewriting; [AGENTS.md](../../AGENTS.md) permits checks for observed wrong bindings.

## Notice it early

Use at least two distinct initialized objects and inspect symbol/addend relocations. Confirm actual loaded data, not just object-open success.

Check .maps sections, OBJECT symbols and relocation targets after the final production pipeline, including internalization. Exercise multiple retained maps, then open the exact emitted objects with the actual libbpf before attributing failures to the verifier. [Whole map-finalizer record](https://github.com/eunomia-bpf/ebpfos/blob/b8d01b32/experiments/i-indirect/typed-entry/README.md).

## Related lessons

[explicit relocations](explicit-relocations.md), [btf storage extent](btf-storage-extent.md), [descriptor id drift](descriptor-id-drift.md).
