# v-global-record-allocation-20261011.tar.gz

Recorded 2026-10-10 from `results/v-global-record-allocation-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/GLOBAL-RECORD-ALLOCATION-20261011.md](../../../experiments/v-verifier/GLOBAL-RECORD-ALLOCATION-20261011.md):

> Raw `results/v-global-record-allocation-20261011/`, compressed as
> `results/v-global-record-allocation-20261011.tar.gz`, retains commands,
> frozen compiler, derived units, objects and both guest comparisons.
> Canonical IR/BTF/images are referenced in place.
> Key CSV,
> paired outputs.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-global-record-allocation-20261011/wk-source-row.json`: failed_subprogram=has_managed_zone
- `v-global-record-allocation-20261011/wk-source-row.json`: own_body_evidence.verdict=rejected
- `v-global-record-allocation-20261011/differential/bpf-kvm.log`: ADMITTED btf=13 functions=3 globals=3 instructions=54
- `v-global-record-allocation-20261011/differential/stock-verifier.log`: processed 54 insns (limit 1000000) max_states_per_insn 0 total_states 3 peak_states 3 mark_read 0
- `v-global-record-allocation-20261011/host-existing-arrays/summary.json`: bounded_loop_counts=6
- `v-global-record-allocation-20261011/wk-source-row.json`: verdict_cache_origin.load_id=12551
- `v-global-record-allocation-20261011/wk-source-row.json`: verdict_cache_origin.run=/workspaces/repository/results/wk-20261010T201109Z
- `v-global-record-allocation-20261011/wk-source-row.json`: verdict_cached=true

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 301 regular files and read 56 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-global-record-allocation-20261011.tar.gz.001.csv](v-global-record-allocation-20261011.tar.gz.001.csv).
