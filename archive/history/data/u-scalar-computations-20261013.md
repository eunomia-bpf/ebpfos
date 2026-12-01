# u-scalar-computations-20261013

Recorded 2026-10-10 from `results/u-scalar-computations-20261013`. Run date 2026-10-13 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is u scalar computations 20261013. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `u-scalar-computations-20261013/_find_last_bit-missing-call-debug-location.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/u-scalar-computations/loop-counts.so -passes=ebpfos-scalar-computations,verify /workspaces/repository/.build/u-busybox-next-group/_find_last_bit/callback.bc -o /workspaces/repository/.build/u-scalar-computations/_find_last_bit/scalar.bc

Observed results (source statements, including failed attempts):

- `u-scalar-computations-20261013/six-scalar-calculations-_find_last_bit.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -ENOSPC
- `u-scalar-computations-20261013/six-scalar-calculations-_find_last_bit.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -ENOSPC
- `u-scalar-computations-20261013/six-scalar-calculations-_find_last_bit.load.log.gz`: libbpf: failed to load object '/_find_last_bit.o'
- `u-scalar-computations-20261013/six-scalar-calculations-__lookup_mnt.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-scalar-computations-20261013/six-scalar-calculations-__lookup_mnt.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-scalar-computations-20261013/six-scalar-calculations-__lookup_mnt.load.log.gz`: libbpf: failed to load object '/__lookup_mnt.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 130 regular files and read 95 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-scalar-computations-20261013.001.csv](u-scalar-computations-20261013.001.csv).
