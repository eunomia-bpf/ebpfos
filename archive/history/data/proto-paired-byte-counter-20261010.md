# proto-paired-byte-counter-20261010

Recorded 2026-10-10 from `results/proto-paired-byte-counter-20261010`. Run date 2026-10-10 (name); workstream PROTO; stored allocation 12,517,376 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/paired-byte-counter/README.md](../../../experiments/proto/archive/native-abi/paired-byte-counter/README.md):

> **Data/raw:** results.csv, eight rows/3,425 bytes: both
> attempts, proof counts, timings and coverage. Unavailable translated/JIT
> sizes and named checks lost to log saturation are blank.
> results/proto-paired-byte-counter-20261010/:
> ~11.7 MiB compressed inputs, objects, both KVM runs/logs, translated controls
> and comparisons; expanded extractor `extract.py-final.gz`. Evidence retained;
> canonical inputs read in place. No whole-image run.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-paired-byte-counter-20261010/stats-7-loader.txt.gz`: libbpf: prog 'entry': BPF program load failed: -E2BIG
- `proto-paired-byte-counter-20261010/stats-7-loader.txt.gz`: libbpf: prog 'entry': failed to load: -E2BIG
- `proto-paired-byte-counter-20261010/stats-2-verifier.txt.gz`: stack depth 0+0
- `proto-paired-byte-counter-20261010/stats-2-verifier.txt.gz`: processed 386747 insns (limit 1000000) max_states_per_insn 4 total_states 5532 peak_states 5531 mark_read 0
- `proto-paired-byte-counter-20261010/static_u32_ascending-verifier.txt.gz`: processed 330 insns (limit 1000000) max_states_per_insn 5 total_states 22 peak_states 22 mark_read 0
- `proto-paired-byte-counter-20261010/static_u8_descending-verifier.txt.gz`: processed 150176 insns (limit 1000000) max_states_per_insn 4 total_states 2148 peak_states 2148 mark_read 0
- `proto-paired-byte-counter-20261010:artifact-counts`: regular_files=94
- `proto-paired-byte-counter-20261010:artifact-counts`: member_bytes=12226109

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 94 regular files and read 28 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [proto-paired-byte-counter-20261010.001.csv](proto-paired-byte-counter-20261010.001.csv), [proto-paired-byte-counter-20261010.002.csv](proto-paired-byte-counter-20261010.002.csv), [proto-paired-byte-counter-20261010.003.csv](proto-paired-byte-counter-20261010.003.csv), [proto-paired-byte-counter-20261010.004.csv](proto-paired-byte-counter-20261010.004.csv), [proto-paired-byte-counter-20261010.005.csv](proto-paired-byte-counter-20261010.005.csv), [proto-paired-byte-counter-20261010.006.csv](proto-paired-byte-counter-20261010.006.csv), [proto-paired-byte-counter-20261010.007.csv](proto-paired-byte-counter-20261010.007.csv), [proto-paired-byte-counter-20261010.008.csv](proto-paired-byte-counter-20261010.008.csv), [proto-paired-byte-counter-20261010.009.csv](proto-paired-byte-counter-20261010.009.csv), [proto-paired-byte-counter-20261010.010.csv](proto-paired-byte-counter-20261010.010.csv), [proto-paired-byte-counter-20261010.011.csv](proto-paired-byte-counter-20261010.011.csv), [proto-paired-byte-counter-20261010.012.csv](proto-paired-byte-counter-20261010.012.csv), [proto-paired-byte-counter-20261010.013.csv](proto-paired-byte-counter-20261010.013.csv), [proto-paired-byte-counter-20261010.014.csv](proto-paired-byte-counter-20261010.014.csv), [proto-paired-byte-counter-20261010.015.csv](proto-paired-byte-counter-20261010.015.csv), [proto-paired-byte-counter-20261010.016.csv](proto-paired-byte-counter-20261010.016.csv), [proto-paired-byte-counter-20261010.017.csv](proto-paired-byte-counter-20261010.017.csv), [proto-paired-byte-counter-20261010.018.csv](proto-paired-byte-counter-20261010.018.csv).
