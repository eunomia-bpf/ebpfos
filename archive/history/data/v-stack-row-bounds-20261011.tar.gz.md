# v-stack-row-bounds-20261011.tar.gz

Recorded 2026-10-10 from `results/v-stack-row-bounds-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/STACK-ROW-LIMIT-20261011.md](../../../experiments/v-verifier/STACK-ROW-LIMIT-20261011.md):

> Raw `results/v-stack-row-bounds-20261011/`, retained as
> `results/v-stack-row-bounds-20261011.tar.gz`, contains both failed bounds
> attempts, exact candidate sources/plugins, selected units, emitted objects,
> host checks and complete differential logs. Canonical IR/BTF/images remain
> referenced in place. V ran no whole-image reader, compile batch or load loop.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-stack-row-bounds-20261011/differential/bpf-kvm.log`: ADMITTED btf=13 functions=3 globals=3 instructions=55
- `v-stack-row-bounds-20261011/differential/stock-verifier.log`: processed 80 insns (limit 1000000) max_states_per_insn 1 total_states 5 peak_states 5 mark_read 0
- `v-stack-row-bounds-20261011/differential.log`: {"entry": "stack_read", "paired_cases": 8192, "differences": 0, "distinct_results": 512}
- `v-stack-row-bounds-20261011/host-controls-alignment/summary.json`: implicit_and_early_exit_counts_unchanged=true
- `v-stack-row-bounds-20261011/host-controls-final/summary.json`: bounded_loop_counts=6
- `v-stack-row-bounds-20261011/host-controls-final/summary.json`: implicit_and_early_exit_counts_unchanged=true

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 174 regular files and read 46 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-stack-row-bounds-20261011/alignment-check.log: text exceeded the reader limit; its size is recorded in the CSV
- v-stack-row-bounds-20261011/first-bound/check.log: text exceeded the reader limit; its size is recorded in the CSV

CSV extracts: [v-stack-row-bounds-20261011.tar.gz.001.csv](v-stack-row-bounds-20261011.tar.gz.001.csv).
