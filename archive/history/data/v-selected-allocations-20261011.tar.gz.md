# v-selected-allocations-20261011.tar.gz

Recorded 2026-10-10 from `results/v-selected-allocations-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/SELECTED-ALLOCATIONS-20261011.md](../../../experiments/v-verifier/SELECTED-ALLOCATIONS-20261011.md):

> Raw `results/v-selected-allocations-20261011/`, compressed as
> `results/v-selected-allocations-20261011.tar.gz`, retains commands, compiler
> artifacts, derived units and guest logs. Canonical IR/BTF/images are referenced
> in place. Key CSV,
> paired outputs.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-selected-allocations-20261011/differential/bpf-kvm.log`: ADMITTED btf=13 functions=4 globals=4 instructions=112
- `v-selected-allocations-20261011/differential/stock-verifier.log`: processed 117 insns (limit 1000000) max_states_per_insn 1 total_states 5 peak_states 5 mark_read 0
- `v-selected-allocations-20261011/host-arrays/summary.json`: bounded_loop_counts=6
- `v-selected-allocations-20261011/summary.json`: [0].error=null
- `v-selected-allocations-20261011/summary.json`: [1].error=null
- `v-selected-allocations-20261011/wk-source-row.json`: own_body_admitted=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 332 regular files and read 66 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-selected-allocations-20261011.tar.gz.001.csv](v-selected-allocations-20261011.tar.gz.001.csv).
