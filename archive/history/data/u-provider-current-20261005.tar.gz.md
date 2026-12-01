# u-provider-current-20261005.tar.gz

Recorded 2026-10-10 from `results/u-provider-current-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 3,506,176 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/PROVIDER-BOUND-DD9.md](../../archive/experiments/u-imports/PROVIDER-BOUND-DD9.md):

> Raw full round: `results/u-provider-full-dd9-20261005.tar.gz` (SHA-256
> `6f5b5348921b9c8aa5aec3aea8500ad678ec3b94f88c29bfaebd36d3a37c2dd6`).
> Focused runs: `results/u-provider-two-dd9-20261005.tar.gz`,
> `results/u-provider-current-20261005.tar.gz`, and the reverted offset trial
> `results/u-offset-current-20261005.tar.gz`. Baseline:
> `results/r-unified-dd9ff-20261005.tar.gz`. All expanded U results and the U
> build were removed after archiving. The newer 1,062-function dd9ff M2 set has
> not yet completed this provider-bound run; the 1,009-root comparison is exact
> for its own frozen selection and image.

Recorded command/input/tool observations:

- `u-provider-current-20261005/12117-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/u-provider-current/round/functions/12117/11.bc -o /workspaces/repository/.build/u-provider-current/round/objects/12117.o
- `u-provider-current-20261005/12391-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/u-provider-current/round/functions/12391/11.bc -o /workspaces/repository/.build/u-provider-current/round/objects/12391.o
- `u-provider-current-20261005/12644-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/u-provider-current/round/functions/12644/11.bc -o /workspaces/repository/.build/u-provider-current/round/objects/12644.o

Observed results (source statements, including failed attempts):

- `u-provider-current-20261005/12117-5.log`: indirect_target	dup_mmap	hw_failure_emergency_action_func	native_import
- `u-provider-current-20261005/12117-5.log`: indirect_target	__SCT__amd_pmu_branch_add	hw_failure_emergency_action_func	native_import
- `u-provider-current-20261005/12117-5.log`: indirect_target	dup_mmap	error	native_import
- `u-provider-current-20261005/12117-5.log`: indirect_target	__SCT__amd_pmu_branch_add	error	native_import
- `u-provider-current-20261005/whole-0.log`: indirect_candidates	input_pass_values	3619	74	type
- `u-provider-current-20261005.tar.gz:artifact-counts`: regular_files=1822
- `u-provider-current-20261005.tar.gz:artifact-counts`: member_bytes=23117221

The extract contains 18,499 observation/field/table rows from 96 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,822 regular files and read 958 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-provider-current-20261005.tar.gz.001.csv](u-provider-current-20261005.tar.gz.001.csv), [u-provider-current-20261005.tar.gz.002.csv](u-provider-current-20261005.tar.gz.002.csv), [u-provider-current-20261005.tar.gz.003.csv](u-provider-current-20261005.tar.gz.003.csv).
