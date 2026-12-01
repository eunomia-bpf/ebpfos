# r-build-retention-20261006.tar.gz

Recorded 2026-10-10 from `results/r-build-retention-20261006.tar.gz`. Run date 2026-10-06 (name); workstream R; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/NATIVE-COHORT.md](../../../docs/history/runtime-before-end-state/NATIVE-COHORT.md):

> Six host diagnostics pass, including failed readback preserving both originals
> and a previous archive. The same helper restored and retired all **790 actual
> ELFs** from the completed 6531 build, with every archive payload compared by
> GNU tar. Its retained object archive is now212,291,977 bytes; ELF bytes are
> unchanged. The existing cut archive was left intact, with only its report tables
> expanded. Raw diagnostics: `results/r-build-retention-20261006.tar.gz`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `r-build-retention-20261006/retention.json`: metric_change.admitted=0

The extract contains 7 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [r-build-retention-20261006.tar.gz.001.csv](r-build-retention-20261006.tar.gz.001.csv).
