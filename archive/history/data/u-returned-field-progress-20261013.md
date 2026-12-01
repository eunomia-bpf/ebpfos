# u-returned-field-progress-20261013

Recorded 2026-10-10 from `results/u-returned-field-progress-20261013`. Run date 2026-10-13 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

Experiment context and CSV data: [archive/experiments/u-imports/returned-field-progress-20261013.md](../../archive/experiments/u-imports/returned-field-progress-20261013.md).

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-returned-field-progress-20261013/core-and-real-callers-pcpu_next_md_free_region.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EACCES
- `u-returned-field-progress-20261013/core-and-real-callers-pcpu_next_md_free_region.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EACCES
- `u-returned-field-progress-20261013/core-and-real-callers-pcpu_next_md_free_region.load.log.gz`: libbpf: failed to load object '/pcpu_next_md_free_region.o'
- `u-returned-field-progress-20261013/core-and-real-callers-pcpu_chunk_refresh_hint.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-returned-field-progress-20261013/core-and-real-callers-pcpu_chunk_refresh_hint.load.log.gz`: libbpf: failed to load object '/pcpu_chunk_refresh_hint.o'
- `u-returned-field-progress-20261013/native-returned-field-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 628115 (timeout)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 48 regular files and read 35 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-returned-field-progress-20261013.001.csv](u-returned-field-progress-20261013.001.csv).
