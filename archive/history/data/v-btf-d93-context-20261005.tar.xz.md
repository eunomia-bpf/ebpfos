# v-btf-d93-context-20261005.tar.xz

Recorded 2026-10-10 from `results/v-btf-d93-context-20261005.tar.xz`. Run date 2026-10-05 (name); workstream V; stored allocation 59,793,408 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw: `results/v-btf-d93-context-20261005.tar.xz`, containing source units,
> compiler snapshots/plugins, object arms, source/hash and byte comparisons,
> all four guest wire logs and complete verdicts. Original source units reuse
> `results/v-btf-parameter-20261005.tar.xz`; the exact original prior objects
> reuse `results/v-btf-context-20261005.tar.xz`. Expanded evidence and owned
> build intermediates are deleted after archive integrity/artifact checks.
> The paired native-output control has zero bindings and demonstrates no
> composed execution. V composed gain is zero.

Recorded command/input/tool observations:

- `results/v-btf-d93-context-20261005/old-build/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `results/v-btf-d93-context-20261005/old-build/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `results/v-btf-d93-context-20261005/candidate/13011-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/v-btf-d93-context/candidate/functions/13011/10.bc -o /workspaces/repository/.build/v-btf-d93-context/candidate/objects/13011.o

Observed results (source statements, including failed attempts):

- `results/v-btf-d93-context-20261005/replay/outcomes.tsv`: counts.first_failure_stage.=9
- `results/v-btf-d93-context-20261005/replay/outcomes.tsv`: counts.first_failure.=9
- `results/v-btf-d93-context-20261005/replay/koperation-data/opcode-manifest.tsv`: rows=20
- `results/v-btf-d93-context-20261005/replay/koperation-data/opcode-manifest.tsv`: counts.mc_opcode.PAUSE=1
- `results/v-btf-d93-context-20261005/replay/koperation-data/opcode-manifest.tsv`: counts.mc_opcode.PUSHF64=1
- `v-btf-d93-context-20261005.tar.xz:artifact-counts`: member_bytes=287799147
- `v-btf-d93-context-20261005.tar.xz:artifact-counts`: elf_headers.class_2_machine_62_type_3=35
- `v-btf-d93-context-20261005.tar.xz:artifact-counts`: elf_headers.class_2_machine_247_type_1=369

The extract contains 73,276 observation/field/table rows from 906 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 14,869 regular files and read 7,554 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-btf-d93-context-20261005.tar.xz.001.csv](v-btf-d93-context-20261005.tar.xz.001.csv), [v-btf-d93-context-20261005.tar.xz.002.csv](v-btf-d93-context-20261005.tar.xz.002.csv), [v-btf-d93-context-20261005.tar.xz.003.csv](v-btf-d93-context-20261005.tar.xz.003.csv), [v-btf-d93-context-20261005.tar.xz.004.csv](v-btf-d93-context-20261005.tar.xz.004.csv), [v-btf-d93-context-20261005.tar.xz.005.csv](v-btf-d93-context-20261005.tar.xz.005.csv), [v-btf-d93-context-20261005.tar.xz.006.csv](v-btf-d93-context-20261005.tar.xz.006.csv), [v-btf-d93-context-20261005.tar.xz.007.csv](v-btf-d93-context-20261005.tar.xz.007.csv), [v-btf-d93-context-20261005.tar.xz.008.csv](v-btf-d93-context-20261005.tar.xz.008.csv), [v-btf-d93-context-20261005.tar.xz.009.csv](v-btf-d93-context-20261005.tar.xz.009.csv), [v-btf-d93-context-20261005.tar.xz.010.csv](v-btf-d93-context-20261005.tar.xz.010.csv).
