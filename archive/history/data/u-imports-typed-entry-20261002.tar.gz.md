# Typed file entry admission and state roots, October 2

Raw: `results/u-imports-typed-entry-20261002.tar.gz`. [The typed-entry report](../../archive/experiments/u-imports/P-TYPED-ENTRY-ADMISSION.md) describes source-defined read/write callbacks from P's same-build x86 Kbuild IR, compiled with Clang 18.1.3 and generated file-frame adapters. The real four-vCPU KVM guest is Linux `7.1.8-00193-g72237ebe70b9-dirty`, Clang/LLD 18.1.3. The source BTF and later guest image differ; this does not establish their layout identity.

The [diagnostic CSV](u-imports-typed-entry-20261002.tar.gz.diagnostics.csv) preserves both guest attempts. Libbpf rejects `syscall/ebpfos_component_call` before a valid program-type submission. Diagnostic objects using the stock `syscall` section admit `ops_provider` for the debugfs and tracefs read/write adapters. `F_GUEST_END` and the carrier exit remain separate from those load results. The guest did not call these programs or replace native file methods. External `noop_llseek` and the unpublished `bad_file_open` adapter remain outside the submitted package. The section repair changes loading metadata; it neither rewrites BPF instructions nor changes verifier semantics.

The same archive's [state-root report](../../archive/experiments/u-imports/P-STATE-ROOT-PROVENANCE.md) joins retained writable-global names to same-build BTF/ELF sections, with numeric-suffix fallback explicitly weaker than an exact name. The linked original extract preserves the per-root table, and the supplemental CSV gives its section/evidence distributions. Native lock nodes and other shared globals remain barriers to private component storage; section location alone supplies no ownership, update protocol or lifetime. This screen produced no new admission or execution result.

The extraction hold was `empty-bound-pairs.tsv`: it contains only the explicit `acquire` / `release` / `status` heading. The [historical writer](https://github.com/eunomia-bpf/ebpfos/blob/072b381e/tools/componentizer/imports/bind.c) defines this format. The supplemental CSV records the schema and absence of pair records; this is not a lock-pair success. The [original extract](u-imports-typed-entry-20261002.tar.gz.001.csv) keeps earlier positional data and other saved diagnostics.

These observations remain historical facts for the saved source and image. The native import and arena mechanisms are retired by [the current design](../../design.md); neither adapter admission nor section matching proves current closure compilation, component authority or an eBPF kernel boot. This review streamed selected text without rerunning the compiler or guest or copying images, IR, BTF or objects. Storage and retirement are in the [inventory](INDEX.md).

Reader inspection version: 9.

Table format revision: 2.

Key-data format revision: 2.
