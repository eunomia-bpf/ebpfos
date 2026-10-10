# v-core-offsets-20261010.tar.gz

Recorded 2026-10-10 from `results/v-core-offsets-20261010.tar.gz`. Run date 2026-10-10 (name); lane V; stored allocation 12,853,248 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw: public,
> record fields (`summary.json`, `wk-affected.json`, `differential-{baseline,fixed,control}/`, `core-codegen/`, `host/`),
> mutable reads,
> byte export (baseline admitted; dense-view withheld, 1,112 host pairs only),
> chained,
> nested,
> scalar ABI,
> packed,
> private returns,
> packed diagnostic,
> frozen.
> Full report/rounds.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-core-offsets-20261010/baseline-run.log`: RuntimeError: bpf KVM did not complete; see raw serial
- `v-core-offsets-20261010/differential-baseline/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-core-offsets-20261010/control-run.log`: {"entry": "v_finite_padded_read", "paired_cases": 4096, "differences": 0, "distinct_results": 464}
- `v-core-offsets-20261010/wk-affected.json`: [1].subprogram_verdicts[0].raw_function=__wk_btf_6e74705f7469636b5f6c656e677468
- `v-core-offsets-20261010/wk-affected.json`: [1].subprogram_verdicts[0].subprogram=1
- `v-core-offsets-20261010/wk-affected.json`: [1].subprogram_verdicts[0].verdict=rejected

The extract contains 2,181 observation/field/table rows from 21 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 289 regular files and read 174 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [v-core-offsets-20261010.tar.gz.001.csv](v-core-offsets-20261010.tar.gz.001.csv).
