# i-boundary-unified-objects-20261006.tar.gz

Recorded 2026-10-10 from `results/i-boundary-unified-objects-20261006.tar.gz`. Run date 2026-10-06 (name); workstream I; stored allocation 205,377,536 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md):

> Raw exact compiler snapshots, commands, all root verdicts, object hashes,
> paired stage changes and both guest consoles are compressed under
> `results/i-boundary-unified-20261006.tar.gz` (**33,123 hash-verified files /
> 18,041,560 compressed bytes**). All **764** emitted objects are separately
> hash-verified in `results/i-boundary-unified-objects-20261006.tar.gz`
> (**205,372,699 compressed bytes**).
> Only the 21 admitted objects remain in the single reused active variant;
> completed source IR and guest files are retired. Focused address-value and
> stock memory-rejection evidence is independently archived in step 43.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `i-boundary-unified-objects-20261006.tar.gz:artifact-counts`: regular_files=764
- `i-boundary-unified-objects-20261006.tar.gz:artifact-counts`: member_bytes=564086184
- `i-boundary-unified-objects-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=764

The extract contains 4 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 764 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-boundary-unified-objects-20261006.tar.gz.001.csv](i-boundary-unified-objects-20261006.tar.gz.001.csv).
