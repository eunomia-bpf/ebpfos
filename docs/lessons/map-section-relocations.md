# Globalizing maps did not repair section relocations

Making map symbols and BTF variables globally visible does not necessarily convert LLVM’s section-relative relocation into a symbol-specific map reference.

## What happened

The 2026-10-04 [I stopped-lane STATUS](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md), two-map repair, records local SECTION relocations remaining after globalization. LLVM encoded the map offset in LDIMM64’s addend while libbpf selected storage by relocation convention. The repair produced distinct OBJECT relocations, retained instructions/data, and checked both actual map values in matching-registration KVM. The experiment belongs to the retired native pipeline, not general source admission.

An earlier failure in the same storage-emission path was map retention. The [I archive, Step 11](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md) records `llvm.used` splitting ELF `.maps` into distinct sections, while `llvm.compiler.used` still allowed internalization. The delivered 2026-10-04 repair retained counters through the compiler's ordinary public-API lists instead. Matching-image KVM reduced object-open failures from 178 to 68, revealing 16 previously masked native-section failures, but admissions stayed 140/1,031. The six-case multi-map execution fixture used a separate diagnostic image. Its success and the independently reproduced +2 emitted objects do not establish a canonical admission gain. Evidence: [3aca4844](https://github.com/eunomia-bpf/ebpfos/commit/3aca4844), `results/i-cut-20261004/map-export/`, `map-export-fixture/` and `counter-control-two/`.

The October 5 [whole typed-entry rebuild in b8d01b32](https://github.com/eunomia-bpf/ebpfos/blob/b8d01b32/experiments/i-indirect/typed-entry/README.md) records six bad relocations after llvm.used created unique GNU-retained .maps sections. The C++ ebpfos-route-finalize-maps pass exported definitions and used compiler retention after final internalization, before codegen. [The actual repair](https://github.com/eunomia-bpf/ebpfos/commit/b8d01b32) changed IR construction and the full compiler recipe, without editing emitted ELF or bytecode. All 768 final objects opened with libbpf and had a single TRACING/FENTRY root; stock admissions stayed seven. Raw: `results/i-pointer-entry-20261005/cohort/` and its cited full guest census. The subsequent [wide-entry report](https://github.com/eunomia-bpf/ebpfos/blob/6e39f1eb/experiments/i-indirect/typed-entry/README.md) wired that finalizer into the standard prepare_unified.py recipe.

On October 4 at 11:57 UTC, [the whole 11:57 record](https://github.com/eunomia-bpf/ebpfos/blob/2f0c27d4d13af7e0e76e8b78315ff4794efaf651/experiments/v-verifier/STATUS.md) initially treated the post-export 867-object load as a full compiler result: 174 admitted and 693 rejected, split into 87 type/provenance, 50 source-proof and 556 other first barriers. At 12:05, [the whole 12:05 correction](https://github.com/eunomia-bpf/ebpfos/blob/a4c6a24da6c1f595e26c91d494cac8c3f1d87a7e/experiments/v-verifier/STATUS.md) invalidated that interpretation. Object 927.o had three .maps definitions, but all three executable relocations named the section symbol instead of the distinct objects; private maps bound to the first map. The 693 guest diagnostics stayed in cut-decision-table-invalid-map-export.tsv as exploratory observations. The last valid selected census remained 867 compiled/175 admitted, with 79/43/570 first barriers. The invalid objects supplied neither a value-preserving compiler result nor a measured type regression. Raw invalid load: results/i-loader-20261004/map-exports-guest/.

## Root cause

The source report identifies a mismatch between symbol visibility and relocation representation. Inference: one-map fixtures concealed wrong-object binding because there was no second plausible map.

Inference from [the explicit GNU-retained section diagnosis](https://github.com/eunomia-bpf/ebpfos/blob/b8d01b32/experiments/i-indirect/typed-entry/README.md): preserving a global against optimization with llvm.used also selected section semantics incompatible with the intended libbpf map layout. Retention, visibility and loader relocation representation needed to be correct together after the last internalization.

The specific wrong binding is documented by [the whole 12:05 correction](https://github.com/eunomia-bpf/ebpfos/blob/a4c6a24da6c1f595e26c91d494cac8c3f1d87a7e/experiments/v-verifier/STATUS.md). Inference: once storage identities changed, later access diagnostics described the wrongly bound program; exposing more verifier messages did not establish that Linux's original objects had been preserved.

## Options and trade-offs

Globalizing names is low effort but insufficient for correct libbpf binding. Editing BPF objects afterward is prohibited. Correct IR/global/section construction lets LLVM emit the intended relocation with compiler effort, preserving storage identity and stock loading. Multi-map negative controls expose observed bugs without a new product identity gate. Runtime performance is unchanged by reporting the proper binding.

A compiler finalizer costs modest pipeline work and preserves actual map definitions while allowing LLVM to emit loader-compatible storage. Using llvm.used alone is simple but triggered the observed section split; dropping retention loses needed state. Post-emission section editing would bypass compiler responsibilities and is excluded. [The repaired census](https://github.com/eunomia-bpf/ebpfos/blob/b8d01b32/experiments/i-indirect/typed-entry/README.md) established openability and unchanged stock admissions, not compiled state equivalence or speed. This recurrence strengthens [Design Compilation](../design.md)'s requirement to emit the actual loadable object through the compiler.

Keeping the invalid table preserves the observed stock-checker responses at small reporting cost, while withholding compiler/admission credit prevents those responses from standing in for faithful Linux storage. Removing the table would hide a real failed experiment. Repairing distinct map references at LLVM emission costs compiler work and needs multi-object value controls; a loader success alone cannot establish correct state identity. No runtime performance gain is measured by this correction. [the whole 11:57 record](https://github.com/eunomia-bpf/ebpfos/blob/2f0c27d4d13af7e0e76e8b78315ff4794efaf651/experiments/v-verifier/STATUS.md) and [the whole 12:05 correction](https://github.com/eunomia-bpf/ebpfos/blob/a4c6a24da6c1f595e26c91d494cac8c3f1d87a7e/experiments/v-verifier/STATUS.md); current [Compilation and component field ownership](../design.md) require the actual objects and their uses.

## Decision and rule location

[Design Compilation](../design.md) forbids post-codegen object rewriting; [AGENTS.md](../../AGENTS.md) permits checks for observed wrong bindings.

The later record explicitly withdrew the map-export census as a value-preserving result while retaining its raw failures; the historical valid selection remained separate. [the whole 12:05 correction](https://github.com/eunomia-bpf/ebpfos/blob/a4c6a24da6c1f595e26c91d494cac8c3f1d87a7e/experiments/v-verifier/STATUS.md) documents that decision. [Design Compilation](../design.md) owns faithful state emission, and [AGENTS.md Execution evidence](../../AGENTS.md) owns honest attribution of observed failures.

## Notice it early

Use at least two distinct initialized objects and inspect symbol/addend relocations. Confirm actual loaded data, not just object-open success.

Check .maps sections, OBJECT symbols and relocation targets after the final production pipeline, including internalization. Exercise multiple retained maps, then open the exact emitted objects with the actual libbpf before attributing failures to the verifier. [Whole map-finalizer record](https://github.com/eunomia-bpf/ebpfos/blob/b8d01b32/experiments/i-indirect/typed-entry/README.md).

Before using a repaired map census to classify new type or range failures, compare each definition with every executable relocation and exercise distinct initialized values. If several definitions still name one section symbol, preserve the diagnostics and withhold semantic credit until the identities are correct. [the whole 12:05 correction](https://github.com/eunomia-bpf/ebpfos/blob/a4c6a24da6c1f595e26c91d494cac8c3f1d87a7e/experiments/v-verifier/STATUS.md).

## Related lessons

[explicit relocations](explicit-relocations.md), [btf storage extent](btf-storage-extent.md), [descriptor id drift](descriptor-id-drift.md).
