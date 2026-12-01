# i-module-asm-cut-check-20261006.tar.gz

Recorded 2026-10-10 from `results/i-module-asm-cut-check-20261006.tar.gz`. Run date 2026-10-06 (name); workstream I; stored allocation 2,293,760 bytes.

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

- `i-module-asm-cut-check-20261006/cut-debug-comparison.json`: previously_admitted_units_identical[0]=__accumulate_pelt_segments
- `i-module-asm-cut-check-20261006/cut-debug-comparison.json`: previously_admitted_units_identical[1]=__x64_sys_rseq
- `i-module-asm-cut-check-20261006/cut-debug-comparison.json`: previously_admitted_units_identical[2]=arch_cpu_idle_exit
- `i-module-asm-cut-check-20261006/note.txt`: Host diagnostic only: same original address table for both cuts, before the 69 source-origin aliases used in the measured full round. Not an executed corrected-pass canonical round. Both cuts ran serially under the shared kernel-build lock. Restart-interrupted attempts are not counted.
- `i-module-asm-cut-check-20261006.tar.gz:artifact-counts`: regular_files=19
- `i-module-asm-cut-check-20261006.tar.gz:artifact-counts`: member_bytes=10904776

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 19 regular files and read 19 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- i-module-asm-cut-check-20261006/debug-unit-sha256.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-module-asm-cut-check-20261006/diagnostic-native-addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-module-asm-cut-check-20261006/frozen-unit-sha256.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-module-asm-cut-check-20261006.tar.gz.001.csv](i-module-asm-cut-check-20261006.tar.gz.001.csv).
