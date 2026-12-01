# u-returning-calls-20261012

Recorded 2026-10-10 from `results/u-returning-calls-20261012`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is u returning calls 20261012. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-returning-calls-20261012/host-second-cut.log.gz`: LLVM ERROR: no_loop
- `u-returning-calls-20261012/missing-callee-calls-scope-pcpu-pcpu_chunk_refresh_hint.group-load.log.gz`: libbpf: failed to find BTF for extern 'pcpu_block_update' [43] section: -2
- `u-returning-calls-20261012/missing-callee-calls-scope-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 3535806 (timeout)
- `u-returning-calls-20261012/initial-calls-bpf-verifier.log.gz`: processed 842 insns (limit 1000000) max_states_per_insn 1 total_states 70 peak_states 70 mark_read 0
- `u-returning-calls-20261012/calls-native-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 3547177 (timeout)
- `u-returning-calls-20261012/initial-calls-native-execute.log.gz`: RESULT,2046,12329309658489136848,1490,709
- `u-returning-calls-20261012/initial-calls-native-execute.log.gz`: RESULT,2047,10630158735093396396,122,13
- `u-returning-calls-20261012/initial-calls-native-execute.log.gz`: RESULT,2048,1582550352685178672,21,13

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 184 regular files and read 126 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-returning-calls-20261012.001.csv](u-returning-calls-20261012.001.csv), [u-returning-calls-20261012.002.csv](u-returning-calls-20261012.002.csv).
