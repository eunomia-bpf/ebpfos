# docs-cleanup-wait-entry-rebind-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-wait-entry-rebind-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/wait-entry-rebind/README.md](../../../experiments/proto/wait-entry-rebind/README.md):

> Passing console/build/identity logs, commands and analysis;
> failed setup logs and failure record.
> Image read in place; temporary module/initramfs removed.
> Full record and command.
> Initialization lesson.
> Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: The first setup run failed before measurements: `init_waitqueue_func_entry`
- `original-report.md`: setup. Its compressed crash log is retained as a failed run, not a switch result.
- `original-report.md`: **Result.** The corrected run completed all 17 cases and unloaded without
- `current-report.md`: [failed setup logs and failure record](../../../results/px1-wait-rebind-20261010a/).
- `references.txt`: docs/lessons/px1-wait-entry-initialization.md:7:On 2026-10-10 [b28d53b1](https://github.com/eunomia-bpf/ebpfos/commit/b28d53b1) retained the failed first KVM setup: `init_waitqueue_func_entry` followed by `prepare_to_wait` on a zero-initialized global entry left NULL links; later `list_del_init` faulted and the run ended `PX1_EXIT=137`, with no switch result. Explicit `INIT_LIST_HEAD` before preparation corrected construction; all 17 corrected cases passed. See [the report](../../experiments/proto/wait-entry-rebind/README.md), failed `results/px1-wait-rebind-20261010a/console.log.gz` and passing `results/px1-wait-rebind-20261010b/co
- `references.txt`: docs/lessons/px1-wait-entry-initialization.md:19:[AGENTS.md](../../AGENTS.md) owns faithful failed-run reporting. Construction is corrected in the [probe](../../experiments/proto/wait-entry-rebind/probe.c); this is a diagnostic setup fact, not a new product policy.

The extract contains 22 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-wait-entry-rebind-20261010.tar.gz.001.csv](docs-cleanup-wait-entry-rebind-20261010.tar.gz.001.csv).
