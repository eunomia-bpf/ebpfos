# r-guest-deadline-20261006.tar.gz

Recorded 2026-10-10 from `results/r-guest-deadline-20261006.tar.gz`. Run date 2026-10-06 (name); workstream R; stored allocation 1,146,880 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/NATIVE-COHORT.md](../../../docs/history/runtime-before-end-state/NATIVE-COHORT.md):

> Raw: `results/r-guest-deadline-20261006.tar.gz` (71 verified payloads,
> 1,144,214 bytes; SHA256 `5dfa0926d3e15a715210f6f02fcc91d57efc7f690e1614c80f89210655886b17`);
> verdicts, counters, comparisons, exact command/patch and guest transcripts retained.
> Restored objects and guest build outputs were removed after validation;
> retired the unused older array-variant cut archive (1.96 GB), retaining its
> object archive and small compiler/native inputs for other workstreams. The c850 matching992-root
> round is still building in M2's active variant; this control is not its result.
> Next consume that completed batch for end-to-end composition rather than
> starting another kernel or compiler build of the same cohort.

Recorded command/input/tool observations:

- `r-guest-deadline-20261006/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 21:19:53 UTC 2026
- `r-guest-deadline-20261006/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 21:19:53 UTC 2026
- `r-guest-deadline-20261006/composed/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 21:19:53 UTC 2026

Observed results (source statements, including failed attempts):

- `r-guest-deadline-20261006/composed/guest-wire.log`: COMPOSED_RESULT substituted=23 exercised=21 compiled_calls=6270 fallbacks=0 first_divergence=-1
- `r-guest-deadline-20261006/composed/guest.log`: COMPOSED_RESULT substituted=23 exercised=21 compiled_calls=6270 fallbacks=0 first_divergence=-1
- `r-guest-deadline-20261006/per-provider-counters.tsv`: rows=23
- `r-guest-deadline-20261006/guest-wire.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-guest-deadline-20261006/guest-wire.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-guest-deadline-20261006/build.tsv`: outcomes[978].reason=<inline asm>:1:2: error: invalid register/token name
- `r-guest-deadline-20261006/build.tsv`: outcomes[979].reason=
- `r-guest-deadline-20261006/build.tsv`: outcomes[980].reason=

The extract contains 54,840 observation/field/table rows from 49 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 71 regular files and read 67 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [r-guest-deadline-20261006.tar.gz.001.csv](r-guest-deadline-20261006.tar.gz.001.csv), [r-guest-deadline-20261006.tar.gz.002.csv](r-guest-deadline-20261006.tar.gz.002.csv), [r-guest-deadline-20261006.tar.gz.003.csv](r-guest-deadline-20261006.tar.gz.003.csv), [r-guest-deadline-20261006.tar.gz.004.csv](r-guest-deadline-20261006.tar.gz.004.csv), [r-guest-deadline-20261006.tar.gz.005.csv](r-guest-deadline-20261006.tar.gz.005.csv), [r-guest-deadline-20261006.tar.gz.006.csv](r-guest-deadline-20261006.tar.gz.006.csv).
