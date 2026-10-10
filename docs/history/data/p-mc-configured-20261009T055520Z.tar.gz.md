# p-mc-configured-20261009T055520Z.tar.gz

Recorded 2026-10-10 from `results/p-mc-configured-20261009T055520Z.tar.gz`. Run date 2026-10-09T05:55:20Z (name); lane P; stored allocation 180,326,400 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p mc configured 20261009T055520Z. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-mc-configured-20261009T055520Z/STATUS.md`: | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2167 | SC | indirect call, unknown loop bound, pointer walk: 317 | `ZSTD_DCtx_loadDictionary_advanced`, `ZSTD_DCtx_refDDict`, `ZSTD_DCtx_reset` |
- `p-mc-configured-20261009T055520Z/STATUS.md`: | offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 63 | V | per CPU: 30 | `acpi_cpc_valid`, `acpi_get_processor_handle`, `acpi_map_cpuid` |
- `p-mc-configured-20261009T055520Z/STATUS.md`: Last completed run: compiled **14220/20,965**; own-body admitted **2609/20,965**; closure-complete **2428/20,965**. All-eBPF boot/BusyBox untested.
- `p-mc-configured-20261009T055520Z/STATUS.md`: | codegen: x86 inline assembly reached BPF backend (invalid register/token name: 3259, invalid operand: 299, register constraint {ax}: 257, flag constraint {@cc..}: 255, register constraint {cx}: 190, other register constraint: 46) | 4326 | P | field write, possible write, unknown effects…: 288 | `BUG_func`, `___d_drop`, `___migrate_enable` |
- `p-mc-configured-20261009T055520Z/whole-run-audit.json.gz`: failed_loads_retaining_global_success=181
- `p-mc-configured-20261009T055520Z.tar.gz:artifact-counts`: regular_files=734
- `p-mc-configured-20261009T055520Z.tar.gz:artifact-counts`: member_bytes=246496291

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 734 regular files and read 22 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-mc-configured-20261009T055520Z/auxiliary-functions.jsonl.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- p-mc-configured-20261009T055520Z/function-debug-names.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- p-mc-configured-20261009T055520Z/per-function.jsonl.gz: decompressed text exceeds 2000000 bytes bytes of text not read

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-mc-configured-20261009T055520Z.tar.gz.001.csv](p-mc-configured-20261009T055520Z.tar.gz.001.csv), [p-mc-configured-20261009T055520Z.tar.gz.002.csv](p-mc-configured-20261009T055520Z.tar.gz.002.csv).
