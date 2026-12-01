# v-literal-record-inputs-20261012.tar.gz

Recorded 2026-10-10 from `results/v-literal-record-inputs-20261012.tar.gz`. Run date 2026-10-12 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/LITERAL-RECORD-INPUTS-20261012.md](../../../experiments/v-verifier/LITERAL-RECORD-INPUTS-20261012.md):

> # Literal scalar-record inputs
>
> Raw: `results/v-literal-record-inputs-20261012/`; key CSV.
>
> | Rule | Functions newly admitted | Differential test |
> | --- | --- | --- |
> | Bind complete immutable scalar-record tables into their real leaf bodies before address transport; inline those bound bodies for existing table-value lowering | Pending WK; 47 calls in 23 actual CPU-path callers change, three dynamic/unbound calls remain | 2,048 separate-native KVM observations, zero differences; 1,270 distinct results |

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-literal-record-inputs-20261012/previous/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EINVAL
- `v-literal-record-inputs-20261012/previous/bpf-kvm.log.gz`: libbpf: prog '__v_scalar_driver': failed to load: -EINVAL
- `v-literal-record-inputs-20261012/differential/stock-verifier.log.gz`: processed 1746 insns (limit 1000000) max_states_per_insn 5 total_states 59 peak_states 50 mark_read 0
- `v-literal-record-inputs-20261012/differential/bpf-kvm.log.gz`: ADMITTED btf=13 functions=2 globals=7 instructions=483
- `v-literal-record-inputs-20261012/differential/bpf-kvm.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 3201059 (timeout)
- `v-literal-record-inputs-20261012/previous/bpf-kvm.log.gz`: libbpf: failed to load object '/program.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 22 regular files and read 22 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-literal-record-inputs-20261012.tar.gz.001.csv](v-literal-record-inputs-20261012.tar.gz.001.csv).
