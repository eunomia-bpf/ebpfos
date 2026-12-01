# i-module-asm-objects-20261005.tar.gz

Recorded 2026-10-10 from `results/i-module-asm-objects-20261005.tar.gz`. Run date 2026-10-05 (name); workstream I; stored allocation 210,436,096 bytes.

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

Observed results (source statements, including failed attempts):

- `i-module-asm-objects-20261005.tar.gz:artifact-counts`: regular_files=763
- `i-module-asm-objects-20261005.tar.gz:artifact-counts`: member_bytes=562630392
- `i-module-asm-objects-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=763

The extract contains 4 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 763 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-module-asm-objects-20261005.tar.gz.001.csv](i-module-asm-objects-20261005.tar.gz.001.csv).
