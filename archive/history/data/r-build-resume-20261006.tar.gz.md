# r-build-resume-20261006.tar.gz

Recorded 2026-10-10 from `results/r-build-resume-20261006.tar.gz`. Run date 2026-10-06 (name); workstream R; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/NATIVE-COHORT.md](../../../docs/history/runtime-before-end-state/NATIVE-COHORT.md):

> `--reuse-build <completed-results>` restores orchestration from the recorded
> compiler recipe and every final build outcome, without native/BPF compilation.
> Fresh admission and composition write a separate output, preserving prior
> failed guest diagnostics. The host suite passes21 diagnostics; a live408/992
> partial table and duplicate-root control are rejected before any guest work.
> Raw host diagnostics: `results/r-build-resume-20261006.tar.gz`.
> No new execution is inferred from this host step: latest measured755 built /
> 23 admitted /21 clean running is the preceding matching9ac KVM control above;
> compiled/admitted/composed movement from the resume API is unmeasured, not a gain.
> The current matching992 M2 round remains in progress.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `r-build-resume-20261006/diagnostic.json`: admitted=23
- `r-build-resume-20261006/host-tests.log`: ...{"cohort": 2, "paired_baseline": false, "seed_admitted_names": 2, "baseline_compiled": null, "compiled": 2, "baseline_admitted": null, "admitted": 1, "running": 0, "compiled_calls": 0, "fallbacks": 0, "native_control_equal": true}

The extract contains 15 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [r-build-resume-20261006.tar.gz.001.csv](r-build-resume-20261006.tar.gz.001.csv).
