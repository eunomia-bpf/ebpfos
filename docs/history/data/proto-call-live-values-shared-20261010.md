# proto-call-live-values-shared-20261010

Recorded 2026-10-10 from `results/proto-call-live-values-shared-20261010`. Run date 2026-10-10 (name); lane PROTO; stored allocation 1,994,752 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/call-live-values/README.md](../../../experiments/proto/call-live-values/README.md):

> Passing raw compiler/stack/JIT diagnostics, KVM logs and timing samples
> (about 1.8 MiB); initial setup failure.
> Canonical inputs read in place.
> Full record and command.
> Spill lesson;
> global-layout lesson.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-call-live-values-shared-20261010/timing.txt.gz`: result name=inline_0 cycles_per_iteration=4.639648 ticks_per_iteration=2.169922 samples=101 iterations=1024
- `proto-call-live-values-shared-20261010/timing.txt.gz`: result name=call_0 cycles_per_iteration=8.641602 ticks_per_iteration=4.876953 samples=101 iterations=1024
- `proto-call-live-values-shared-20261010/timing.txt.gz`: result name=inline_2 cycles_per_iteration=6.468750 ticks_per_iteration=3.501953 samples=101 iterations=1024
- `proto-call-live-values-shared-20261010/timing.txt.gz`: result name=call_8 cycles_per_iteration=18.600586 ticks_per_iteration=11.537109 samples=101 iterations=1024
- `proto-call-live-values-shared-20261010/timing.txt.gz`: result name=inline_16 cycles_per_iteration=30.527344 ticks_per_iteration=19.507812 samples=101 iterations=1024
- `proto-call-live-values-shared-20261010/timing.txt.gz`: result name=call_16 cycles_per_iteration=40.519531 ticks_per_iteration=26.167969 samples=101 iterations=1024

The extract contains 276 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 41 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [proto-call-live-values-shared-20261010.001.csv](proto-call-live-values-shared-20261010.001.csv).
