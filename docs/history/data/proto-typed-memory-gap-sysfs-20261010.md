# proto-typed-memory-gap-sysfs-20261010

Recorded 2026-10-10 from `results/proto-typed-memory-gap-sysfs-20261010`. Run date 2026-10-10 (name); lane PROTO; stored allocation 40,960 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/typed-memory-gap/README.md](../../../experiments/proto/typed-memory-gap/README.md):

> Raw final run: compressed
> serial, all calibration logs in `guest-output.tar.gz`, WK baseline, rows, sources
> and experimental image SHA in `command.json.gz`.
> Full record and command
> retain stale-image/rebuild/sysfs attempts, context extents and BTF IDs.
> Condensation evidence
> retains the original snapshot. The
> stored-value lesson and
> optional-BTF lesson document
> these traps. The prototype reuses U's setup; no competing model is implemented.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-typed-memory-gap-sysfs-20261010/rows.json.gz`: [5].wk_own_body_verdict=rejected
- `proto-typed-memory-gap-sysfs-20261010/rows.json.gz`: [6].wk_own_body_verdict=rejected
- `proto-typed-memory-gap-sysfs-20261010/rows.json.gz`: [0].wk_own_body_verdict=admitted
- `proto-typed-memory-gap-sysfs-20261010/rows.json.gz`: [0].wk_admitted=true
- `proto-typed-memory-gap-sysfs-20261010/rows.json.gz`: [1].wk_own_body_verdict=admitted
- `proto-typed-memory-gap-sysfs-20261010/wk-baseline.json.gz`: device_is_bound.subprogram_verdicts[1].raw_function=__wk_btf_5f5f656270666f735f726561645f36345f6138
- `proto-typed-memory-gap-sysfs-20261010/wk-baseline.json.gz`: device_is_bound.subprogram_verdicts[1].subprogram=2
- `proto-typed-memory-gap-sysfs-20261010/wk-baseline.json.gz`: device_is_bound.subprogram_verdicts[1].verdict=admitted

The extract contains 205 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 8 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [proto-typed-memory-gap-sysfs-20261010.001.csv](proto-typed-memory-gap-sysfs-20261010.001.csv).
