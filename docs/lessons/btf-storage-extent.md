# Debug storage extents did not always match linked ELF

Native debug information can describe objects optimized away or resized by LTO. Emitting all those descriptions as live BTF variables creates an invalid storage inventory.

## What happened

The 2026-10-04–05 [native globals record](../history/toolchain-before-end-state/whole-kernel/NATIVE-GLOBALS.md) and [I global-BTF archive](../history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md) record stock BTF rejections from discarded objects, stale sizes and duplicate CU definitions. A failed private encoder build skipped the patch and produced six DATASEC overlaps, including duplicate `init_uts_ns`. Flexible-array, narrowed scalar and assembly-only storage cases remained separately scoped; compiler identities explicitly include patched pahole.

On 2026-10-10 a minimal SC raw-BTF control failed the compiler's pointer-size
comparison. Raw BTF carries no architecture pointer width; libbpf returned
zero with only a custom integer name, then eight when the same control
included an eight-byte fundamental `unsigned long`. The host remained 64-bit.
The control metadata was corrected; the product comparison was unchanged.
Evidence: `results/sc-array-index-effects-20261010.tar.gz`,
`unknown-pointer-width.json`, `known-pointer-width.json`,
`pointer-width-failure.log`, `pointer-width.cpp`. libbpf's
`kernel/tools/lib/bpf/btf.c:btf__pointer_size` documents this inference.

## Root cause

Inference: a source description was treated as evidence of actual linked storage. Cached encoder binaries could also fail to match the patched producer source.

## Options and trade-offs

Emitting every debug node is easy and creates invalid overlap/extent claims. Omitting all variables avoids that failure but loses useful types. Matching actual ELF OBJECT name, section, address and positive exact extent costs encoder work and preserves real source storage. Ambiguous or stale types must stay unavailable. This fits P2/P3/P4, without changing verifier validation or runtime cost.

## Decision and rule location

[Design Compilation](../design.md) uses matching LTO layouts/BTF; [AGENTS.md](../../AGENTS.md) requires the real patched compiler identity.

## Notice it early

Compare source/debug extents with actual ELF allocation and validate BTF before publishing a pin. Verify the built encoder includes its current patch.

## Related lessons

[debug type recovery](debug-type-recovery.md), [changed vmlinux](changed-vmlinux.md), [source census authority](source-census-authority.md).
