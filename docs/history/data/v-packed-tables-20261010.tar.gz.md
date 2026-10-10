# v-packed-tables-20261010.tar.gz

Recorded 2026-10-10 from `results/v-packed-tables-20261010.tar.gz`. Run date 2026-10-10 (name); lane V; stored allocation 24,821,760 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw: results/v-table-fields-20261010.tar.gz (compiler snapshots, two focused source units/stages, host checks, baseline and both KVM controls), results/v-packed-tables-20261010.tar.gz (core inputs/stage diagnostics, frozen compilers, host controls, KVM logs and baseline rejection), results/v-register-results-20261010.tar.gz (compiler snapshots, focused inputs/diagnostics, control bitcode, both KVM serial logs and stock verifier output; includes the initial wrong-name diagnostic), results/v-packed-read-checkpoint-20261010.tar.gz, results/v-frozen-pointer-reads-20261010.tar.gz. Every rule, previous differential result, regression, restriction and evidence path remains in the full table in history.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-packed-tables-20261010/differential-run.log`: RuntimeError: bpf KVM did not complete; see raw serial
- `v-packed-tables-20261010/differential-baseline-run.log`: RuntimeError: bpf KVM did not complete; see raw serial
- `v-packed-tables-20261010/differential-multi/bpf-kvm.log`: ADMITTED btf=13 functions=4 globals=5 instructions=746
- `v-packed-tables-20261010/differential-multi/stock-verifier.log`: processed 21013 insns (limit 1000000) max_states_per_insn 14 total_states 2102 peak_states 706 mark_read 0
- `v-packed-tables-20261010/differential/bpf-kvm.log`: ADMITTED btf=13 functions=4 globals=4 instructions=390
- `v-packed-tables-20261010/summary.json`: host.mutable_weak_volatile_atomic_and_mismatched_objects_excluded=true
- `v-packed-tables-20261010/decimal-units/functions-0.tsv`: rows=2
- `v-packed-tables-20261010/differential-multi-run.log`: {"entry": "integer_lookup_multi", "paired_cases": 4096, "differences": 0, "distinct_results": 3840}

The extract contains 1,308 observation/field/table rows from 13 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 214 regular files and read 104 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [v-packed-tables-20261010.tar.gz.001.csv](v-packed-tables-20261010.tar.gz.001.csv).
