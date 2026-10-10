# docs-cleanup-typed-memory-gap-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-typed-memory-gap-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 4,096 bytes.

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

- `original-README.md`: | `__bpf_lru_node_move_to_free` | 0/1 | rejected | first pointer store rejects |
- `original-README.md`: **Zero newly admitted WK failures are demonstrated.** This is one currently
- `original-README.md`: | Actual source body | Candidate loads | WK baseline | Result |
- `original-README.md`: | `device_is_bound` | 2/2 | already admitted | typed chain reads load in caller context |
- `original-README.md`: | `task_prio` | 3/3 | already admitted | current-task and group-leader reads load |
- `current-README.md`: | no authority table / permission for `next` instead | rejected: field missing |
- `current-README.md`: | **scalar 7 stored into `list_head.prev`** | **admitted, never executed** |
- `current-README.md`: | `current_task` per-CPU slot dereference | rejected: `invalid mem access 'scalar'` |

The extract contains 29 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-typed-memory-gap-20261010.tar.gz.001.csv](docs-cleanup-typed-memory-gap-20261010.tar.gz.001.csv).
