# u-bound-native-callers-20261014

Recorded 2026-10-10 from `results/u-bound-native-callers-20261014`. Run date 2026-10-14 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/bound-native-callers-20261014/analysis.md](../../archive/experiments/u-imports/bound-native-callers-20261014/analysis.md):

> The complete **11-function lock-binding group gains two own bodies and two
> complete KVM loads**: `futex_exec_release` and `futex_exit_release`. Both arms
> apply U's literal-name rule; the candidate also uses V's generic typed task
> caller. This is combined evidence for the two already committed compiler
> rules, not a new per-function lowering or a WK closure gain.
> Every paired verdict, four invalid callers and 2,048 execution records
> are extracted from `results/u-bound-native-callers-20261014/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-bound-native-callers-20261014/complete-13002-after.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-bound-native-callers-20261014/complete-13002-after.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-bound-native-callers-20261014/complete-13002-after.load.log.gz`: libbpf: failed to load object '/13002-after.o'
- `u-bound-native-callers-20261014/complete-6633-before.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EACCES
- `u-bound-native-callers-20261014/complete-6633-before.load.log.gz`: libbpf: failed to load object '/6633-before.o'
- `u-bound-native-callers-20261014/execution-bpf-final-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 2143431 (timeout)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 364 regular files and read 118 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-bound-native-callers-20261014.001.csv](u-bound-native-callers-20261014.001.csv).
