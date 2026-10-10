# v-selected-tables-20261010.tar.gz

Recorded 2026-10-10 from `results/v-selected-tables-20261010.tar.gz`. Run date 2026-10-10 (name); lane V; stored allocation 22,482,944 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw: public results,
> original byte export (baseline admission; dense-view candidate withheld, 1,112 host pairs only),
> chained tables,
> nested tables,
> scalar ABI,
> packed tables,
> private returns,
> packed diagnostic,
> frozen reads.
> Full table/failures/exclusions/evidence descriptions.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-selected-tables-20261010/regression/summary.json`: mutable_weak_volatile_atomic_and_mismatched_objects_excluded=true
- `v-selected-tables-20261010/summary.json`: initial_driver_failure=32/64-bit-only filter returned status 2 before KVM
- `v-selected-tables-20261010/differential-baseline/bpf-kvm.log`: ADMITTED btf=13 functions=2 globals=2 instructions=13
- `v-selected-tables-20261010/differential-baseline/stock-verifier.log`: processed 12 insns (limit 1000000) max_states_per_insn 0 total_states 1 peak_states 1 mark_read 0
- `v-selected-tables-20261010/regression/fixed-ir.log`: br label %table.result
- `v-selected-tables-20261010/wk-affected.json`: subprogram_verdicts[0].raw_function=__wk_btf_6270665f6f70636f64655f696e5f696e736e7461626c65
- `v-selected-tables-20261010/wk-affected.json`: subprogram_verdicts[0].subprogram=1
- `v-selected-tables-20261010/wk-affected.json`: subprogram_verdicts[0].verdict=rejected

The extract contains 644 observation/field/table rows from 10 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 123 regular files and read 64 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [v-selected-tables-20261010.tar.gz.001.csv](v-selected-tables-20261010.tar.gz.001.csv).
