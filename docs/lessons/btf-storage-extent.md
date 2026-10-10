# Debug storage extents did not always match linked ELF

Native debug information can describe objects optimized away or resized by LTO. Emitting all those descriptions as live BTF variables creates an invalid storage inventory.

## What happened

The 2026-10-04–05 [native globals record](../history/toolchain-before-end-state/whole-kernel/NATIVE-GLOBALS.md) and [I global-BTF archive](../history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md) record stock BTF rejections from discarded objects, stale sizes and duplicate CU definitions. A failed private encoder build skipped the patch and produced six DATASEC overlaps, including duplicate `init_uts_ns`. Flexible-array, narrowed scalar and assembly-only storage cases remained separately scoped; compiler identities explicitly include patched pahole.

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
