# v-bound-graph-20261012.tar.gz

Recorded 2026-10-10 from `results/v-bound-graph-20261012.tar.gz`. Run date 2026-10-12 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/BOUND-NUMERIC-GRAPHS-20261012.md](../../../experiments/v-verifier/BOUND-NUMERIC-GRAPHS-20261012.md):

> # Numeric graphs after constant binding
>
> Raw: `results/v-bound-graph-20261012/`; key CSV.
>
> | Rule | Functions newly admitted | Differential test |
> | --- | --- | --- |
> | Fold constant-bound source guards before numeric-use proofs; recheck available call graphs after specialization | Pending WK; repairs repeat-preparation profile loss in four existing control callers | 2,048 separate-native KVM observations, zero differences; 2,033 distinct results |

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-bound-graph-20261012/differential-final/native-kvm.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 3243414 (timeout)
- `v-bound-graph-20261012/differential-final/stock-verifier.log.gz`: processed 314 insns (limit 1000000) max_states_per_insn 1 total_states 16 peak_states 16 mark_read 0
- `v-bound-graph-20261012/differential-final/bpf-kvm.log.gz`: ADMITTED btf=13 functions=11 globals=11 instructions=269
- `v-bound-graph-20261012/differential/stock-verifier.log.gz`: processed 314 insns (limit 1000000) max_states_per_insn 1 total_states 16 peak_states 16 mark_read 0
- `v-bound-graph-20261012/differential/bpf-kvm.log.gz`: ADMITTED btf=13 functions=11 globals=11 instructions=269
- `v-bound-graph-20261012/differential/bpf-kvm.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 3242776 (timeout)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 22 regular files and read 22 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-bound-graph-20261012.tar.gz.001.csv](v-bound-graph-20261012.tar.gz.001.csv).
