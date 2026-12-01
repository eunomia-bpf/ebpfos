# u-resume-null-checks-20261013

Recorded 2026-10-10 from `results/u-resume-null-checks-20261013`. Run date 2026-10-13 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is u resume null checks 20261013. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-resume-null-checks-20261013/resume-bpf-before-positive-load.log.gz`: libbpf: prog 'resume_entry': BPF program load failed: -EACCES
- `u-resume-null-checks-20261013/resume-bpf-before-positive-load.log.gz`: libbpf: prog 'resume_entry': failed to load: -EACCES
- `u-resume-null-checks-20261013/resume-bpf-execute.log.gz`: RESULT,0,30,19,23,8,13
- `u-resume-null-checks-20261013/resume-bpf-execute.log.gz`: RESULT,1,7288707563474518320,7288707563474518312,23,11,13
- `u-resume-null-checks-20261013/resume-bpf-execute.log.gz`: RESULT,2,4354685564936845435,4354685564936845420,23,10,11
- `u-resume-null-checks-20261013/resume-native-execute.log.gz`: RESULT,2046,6037138355157825935,6037138355157825922,23,119,13
- `u-resume-null-checks-20261013/resume-native-execute.log.gz`: RESULT,2047,17889057499357787589,17889057499357787462,23,122,13
- `u-resume-null-checks-20261013/resume-native-execute.log.gz`: RESULT,2048,976045074520456839,976045074520456842,23,19,13

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 50 regular files and read 44 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-resume-null-checks-20261013.001.csv](u-resume-null-checks-20261013.001.csv).
