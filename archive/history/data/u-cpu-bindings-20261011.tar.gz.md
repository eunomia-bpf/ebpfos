# u-cpu-bindings-20261011.tar.gz

Recorded 2026-10-10 from `results/u-cpu-bindings-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/percpu-operands-20261011.md](../../archive/experiments/u-imports/percpu-operands-20261011.md):

> Every verifier message,
> differential counts,
> identities,
> machine instruction,
> selected compilation and host checks.
> Raw **`results/u-cpu-bindings-20261011/`** is compressed and retained, including
> the frozen compiler sources and initial failures. The first arm rejects two
> required global positives; its native GS setup also fails and supplies no
> comparison. Final matrix: two static admissions, five required rejections,
> two valid trusted per-CPU globals still blocked by argument type classification.
> Only the read executes; no admitted writer or failed program executes.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-cpu-bindings-20261011/new-compile/11528/assembly.gz`: LLVM ERROR: Could not load library '/workspaces/repository/.build/u-cpu-bindings-next/tools/assembly.so': /workspaces/repository/.build/u-cpu-bindings-next/tools/assembly.so: cannot open shared object file: No such file or directory
- `u-cpu-bindings-20261011/new-compile/54/assembly.gz`: LLVM ERROR: Could not load library '/workspaces/repository/.build/u-cpu-bindings-next/tools/assembly.so': /workspaces/repository/.build/u-cpu-bindings-next/tools/assembly.so: cannot open shared object file: No such file or directory
- `u-cpu-bindings-20261011/initial/candidate-control.log.gz`: OPERAND case=read admitted=0 errno=13 executed=0
- `u-cpu-bindings-20261011/initial/candidate-control.log.gz`: OPERAND case=update admitted=0 errno=13 executed=0
- `u-cpu-bindings-20261011/initial/candidate-control.log.gz`: OPERAND case=missing_field admitted=0 errno=13 executed=0
- `u-cpu-bindings-20261011/final/candidate-control.log.gz`: OPERAND case=untrusted_argument admitted=0 errno=13 executed=0 global=1
- `u-cpu-bindings-20261011/final/candidate-control.log.gz`: OPERAND case=global_read admitted=0 errno=13 executed=0 global=1
- `u-cpu-bindings-20261011/final/candidate-control.log.gz`: OPERAND case=global_update admitted=0 errno=13 executed=0 global=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 153 regular files and read 85 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-cpu-bindings-20261011.tar.gz.001.csv](u-cpu-bindings-20261011.tar.gz.001.csv).
