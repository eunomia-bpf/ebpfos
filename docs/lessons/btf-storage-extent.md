# Debug storage extents did not always match linked ELF

Native debug information can describe objects optimized away or resized by LTO. Emitting all those descriptions as live BTF variables creates an invalid storage inventory.

## What happened

The 2026-10-04–05 [native globals record](../history/toolchain-before-end-state/whole-kernel/NATIVE-GLOBALS.md) and [I global-BTF archive](../history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md) record stock BTF rejections from discarded objects, stale sizes and duplicate CU definitions. A failed private encoder build skipped the patch and produced six DATASEC overlaps, including duplicate `init_uts_ns`. Flexible-array, narrowed scalar and assembly-only storage cases remained separately scoped; compiler identities explicitly include patched pahole.

The complete [global-VAR handoff](../history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md) records additional 2026-10-05 storage cases. A per-file assembly-declaration prototype emitted conflicting records for a C global declared and defined in different files; the full-LTO definition-aware pass replaced it. Initialized flexible-array objects needed their real DATASEC allocation while keeping the genuine prefix type (`init_mm`: 1,216-byte prefix, 1,224-byte allocation). LLVM-narrowed scalar storage needed its actual one-byte allocation and separate source value reconstruction. A first incomplete-array attempt also admitted zero-size ELF objects into DATASEC and failed stock BTF_LOAD; positive exact allocation fixed it. Raw: `results/i-{whole-link,flexible,narrow,array}-var-btf-20261005.tar.gz`, with exact names and controls in the linked document. Those metadata probes established stock BTF loading, not provider execution; later shared-root controls retained an actual `__x64_sys_rseq` member-boundary regression rather than attributing overall cohort movement to metadata.

## Root cause

Inference: a source description was treated as evidence of actual linked storage. Cached encoder binaries could also fail to match the patched producer source.

## Options and trade-offs

Emitting every debug node is easy and creates invalid overlap/extent claims. Omitting all variables avoids that failure but loses useful types. Matching actual ELF OBJECT name, section, address and positive exact extent costs encoder work and preserves real source storage. Ambiguous or stale types must stay unavailable. This fits P2/P3/P4, without changing verifier validation or runtime cost.

## Decision and rule location

[Design Compilation](../design.md) uses matching LTO layouts/BTF; [AGENTS.md](../../AGENTS.md) requires the real patched compiler identity.

## Notice it early

Compare source/debug extents with actual ELF allocation and validate BTF before publishing a pin. Verify the built encoder includes its current patch.

## Related lessons

[raw BTF pointer width inference](raw-btf-pointer-width-inference.md), [debug type recovery](debug-type-recovery.md), [changed vmlinux](changed-vmlinux.md), [source census authority](source-census-authority.md).

The retained [October 4 native-globals record](../history/data/i-native-globals-20261004.tar.gz.md) distinguishes its contemporary patched pahole v1.28 identity from later v1.31 documentation. Its compact raw preserves native verdicts and matching-image input tables, but the former full guest/control archive is unavailable at this review. The reported repair removes first relocation barriers without adding admissions; later stock failures remain explicit. Encoder metadata validity does not establish source closure, permitted native calls or execution of global reads.
