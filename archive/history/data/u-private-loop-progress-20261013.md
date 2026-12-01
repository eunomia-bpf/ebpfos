# u-private-loop-progress-20261013

Recorded 2026-10-10 from `results/u-private-loop-progress-20261013`. Run date 2026-10-13 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is u private loop progress 20261013. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-private-loop-progress-20261013/diff-link-wchar-failure.log.gz`: error: linking module flags 'wchar_size': IDs have conflicting values in '/workspaces/repository/.build/u-private-loop-progress/entry.bc' and 'llvm-link'
- `u-private-loop-progress-20261013/scope-before-load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-private-loop-progress-20261013/diff-bpf-execute.log.gz`: RESULT,0,0,1,0,0,1393753992385309920,18364758544493064720
- `u-private-loop-progress-20261013/diff-bpf-execute.log.gz`: RESULT,1,3,2,1,1,1393753992385309920,18364758544493064720
- `u-private-loop-progress-20261013/diff-bpf-execute.log.gz`: RESULT,2,8,3,2,2,1393753992385309920,18364758544493064720
- `u-private-loop-progress-20261013/scope-before-load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-private-loop-progress-20261013/scope-before-load.log.gz`: libbpf: failed to load object '/before.o'
- `u-private-loop-progress-20261013/diff-native-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 3637993 (timeout)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 57 regular files and read 27 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-private-loop-progress-20261013.001.csv](u-private-loop-progress-20261013.001.csv).
