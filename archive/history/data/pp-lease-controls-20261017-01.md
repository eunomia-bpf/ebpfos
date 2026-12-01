# pp-lease-controls-20261017-01

Recorded 2026-10-10 from `results/pp-lease-controls-20261017-01`. Run date 2026-10-17 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/lease-analysis.md](../../archive/experiments/pp-process-versions/lease-analysis.md):

> Raw evidence: `results/pp-lease-host-20261017-01/`,
> `results/pp-lease-controls-20261017-01/`,
> `results/pp-lease-regression-20261017-01/`,
> `results/pp-lease-image-20261017-01/`, and
> `results/pp-lease-kvm-20261017-{01,02}/`. Preparation 01 was explicitly killed
> after controller/worker compilation and before guest launch: inspection found
> incoming view descriptors must be copied before selector 127 is replaced.
> Its original receipt incorrectly says before controller compilation; a separate
> correction retains the successful build logs. No alias failure or execution is
> claimed for 01. Only corrected 02 runs KVM. Exact sources, generated C, tools,
> configured headers, relative includes, original LLVM, objects, commands,
> logs and report inputs are retained. Attempts.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `pp-lease-controls-20261017-01/wrong-view-build.log.gz`: /workspaces/repository/.build/pp-lease-host-20261017-01/controls-01/ops_owned_fixture.c:10:23: error: static assertion failed
- `pp-lease-controls-20261017-01/overlap-build.log.gz`: /workspaces/repository/.build/pp-lease-host-20261017-01/controls-01/ops_owned_fixture.c:10:23: error: static assertion failed
- `pp-lease-controls-20261017-01/references.csv`: numeric.get_calls.count=10
- `pp-lease-controls-20261017-01/references.csv`: numeric.put_calls.count=10
- `pp-lease-controls-20261017-01/wrong-table-build.log.gz`: /workspaces/repository/.build/pp-lease-host-20261017-01/controls-01/ops_owned_fixture.c:101:50: error: passing argument 2 of ‘ebpfos_prepare_owned_operations’ from incompatible pointer type [-Werror=incompatible-pointer-types]
- `pp-lease-controls-20261017-01/wrong-table-build.log.gz`: /workspaces/repository/.build/pp-lease-host-20261017-01/controls-01/ops_owned_fixture.c:102:37: error: passing argument 1 of ‘ebpfos_operations_preserved’ from incompatible pointer type [-Werror=incompatible-pointer-types]
- `pp-lease-controls-20261017-01/execute.log.gz`: case,passed,get_calls,put_calls,old_view_references,new_view_references

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 22 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-lease-controls-20261017-01.001.csv](pp-lease-controls-20261017-01.001.csv).
