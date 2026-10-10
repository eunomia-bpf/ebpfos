# Globalizing maps did not repair section relocations

Making map symbols and BTF variables globally visible does not necessarily convert LLVM’s section-relative relocation into a symbol-specific map reference.

## What happened

The 2026-10-04 [I stopped-lane STATUS](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md), two-map repair, records local SECTION relocations remaining after globalization. LLVM encoded the map offset in LDIMM64’s addend while libbpf selected storage by relocation convention. The repair produced distinct OBJECT relocations, retained instructions/data, and checked both actual map values in matching-registration KVM. The experiment belongs to the retired native pipeline, not general source admission.

An earlier failure in the same storage-emission path was map retention. The [I archive, Step 11](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md) records `llvm.used` splitting ELF `.maps` into distinct sections, while `llvm.compiler.used` still allowed internalization. The delivered 2026-10-04 repair retained counters through the compiler's ordinary public-API lists instead. Matching-image KVM reduced object-open failures from 178 to 68, revealing 16 previously masked native-section failures, but admissions stayed 140/1,031. The six-case multi-map execution fixture used a separate diagnostic image. Its success and the independently reproduced +2 emitted objects do not establish a canonical admission gain. Evidence: [3aca4844](https://github.com/eunomia-bpf/ebpfos/commit/3aca4844), `results/i-cut-20261004/map-export/`, `map-export-fixture/` and `counter-control-two/`.

## Root cause

The source report identifies a mismatch between symbol visibility and relocation representation. Inference: one-map fixtures concealed wrong-object binding because there was no second plausible map.

## Options and trade-offs

Globalizing names is low effort but insufficient for correct libbpf binding. Editing BPF objects afterward is prohibited. Correct IR/global/section construction lets LLVM emit the intended relocation with compiler effort, preserving storage identity and stock loading. Multi-map negative controls expose observed bugs without a new product identity gate. Runtime performance is unchanged by reporting the proper binding.

## Decision and rule location

[Design Compilation](../design.md) forbids post-codegen object rewriting; [AGENTS.md](../../AGENTS.md) permits checks for observed wrong bindings.

## Notice it early

Use at least two distinct initialized objects and inspect symbol/addend relocations. Confirm actual loaded data, not just object-open success.

## Related lessons

[explicit relocations](explicit-relocations.md), [btf storage extent](btf-storage-extent.md), [descriptor id drift](descriptor-id-drift.md).
