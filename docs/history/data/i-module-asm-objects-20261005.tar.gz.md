# i-module-asm-objects-20261005.tar.gz

Recorded 2026-10-10 from `results/i-module-asm-objects-20261005.tar.gz`. Run date 2026-10-05 (name); lane I; stored allocation 210,436,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md):

> Raw paired build/load/composition, exact-object hashes, candidate and import
> inventories, and failed diagnostic attempts are preserved in
> `results/i-module-asm-20261005.tar.gz`; all 763 exact emitted objects are in
> `results/i-module-asm-objects-20261005.tar.gz` (210,427,980 compressed bytes,
> every object SHA256 verified). Only the 21 admitted objects remain in the
> active build variant. Successful debug-definition host/KVM
> validation is in `results/i-module-asm-validation-20261006.tar.gz`.
> The completed serial host cut comparison preserves 925/979 bitcode units
> byte-for-byte; 54 retain changed debug information. All 21 previously admitted
> units are unchanged. Both diagnostics use the same original address table,
> before the 69 source-origin aliases used in the measured round; this is not
> an exact replay of that round. Raw hashes, commands and cut manifests are in
> `results/i-module-asm-cut-check-20261006.tar.gz`. Restart-interrupted attempts
> are not counted. No new full-cohort admission or running count is inferred
> for `0f56bb91`; its execution evidence is the separate stock-KVM fixture.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 763 regular files and read 0 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [i-module-asm-objects-20261005.tar.gz.001.csv](i-module-asm-objects-20261005.tar.gz.001.csv).
