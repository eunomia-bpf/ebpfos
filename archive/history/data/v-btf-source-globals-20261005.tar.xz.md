# v-btf-source-globals-20261005.tar.xz

Recorded 2026-10-10 from `results/v-btf-source-globals-20261005.tar.xz`. Run date 2026-10-05 (name); workstream V; stored allocation 95,907,840 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw archive: `results/v-btf-source-globals-20261005.tar.xz`. It retains frozen
> C++ sources/plugins, native ABI, focused/control/replay/full objects, compiler
> logs, all wire/decoded guest logs, tests, audits and comparisons. The unchanged
> 1,031 source units and full control objects are reused from
> `results/v-btf-parameter-20261005.tar.xz`, with input member names and SHA-256s
> in `captured-inputs.json`. Their expanded copies and the reused build output
> are removed after compilation; no large image or linked IR is duplicated.
> See the complete table.

Recorded command/input/tool observations:

- `results/v-btf-source-globals-20261005/full/10724-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/v-btf-unified/work/functions/10724/8.bc -o /workspaces/repository/.build/v-btf-unified/work/objects/10724.o
- `results/v-btf-source-globals-20261005/full/12603-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/v-btf-unified/work/functions/12603/8.bc -o /workspaces/repository/.build/v-btf-unified/work/objects/12603.o
- `results/v-btf-source-globals-20261005/full/13283-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/v-btf-unified/work/functions/13283/8.bc -o /workspaces/repository/.build/v-btf-unified/work/objects/13283.o

Observed results (source statements, including failed attempts):

- `results/v-btf-source-globals-20261005/recorded-full-build.tsv`: counts.reason.error: invalid operand in inline asm: 'shrl $$12,${0:k}=4
- `results/v-btf-source-globals-20261005/recorded-full-build.tsv`: counts.reason.LLVM ERROR: Branch target out of insn range=4
- `results/v-btf-source-globals-20261005/full-cohort.tsv`: rows=1031
- `results/v-btf-source-globals-20261005/recorded-full-build.tsv`: rows=1031
- `results/v-btf-source-globals-20261005/recorded-full-build.tsv`: counts.stage.built=784
- `results/v-btf-source-globals-20261005/candidate-config.json`: steps[4].passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,ebpfos-lower-wide-mul-compare,ebpfos-lower-wide-mul-shift,ebpfos-lower-const-tables,internalize,globaldce,verify
- `results/v-btf-source-globals-20261005/candidate-config.json`: entry_steps[0].passes=ebpfos-route-publish-entry,verify
- `results/v-btf-source-globals-20261005/layout-cohort.tsv`: rows=5

The extract contains 93,898 observation/field/table rows from 2207 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 35,520 regular files and read 18,384 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [v-btf-source-globals-20261005.tar.xz.001.csv](v-btf-source-globals-20261005.tar.xz.001.csv), [v-btf-source-globals-20261005.tar.xz.002.csv](v-btf-source-globals-20261005.tar.xz.002.csv), [v-btf-source-globals-20261005.tar.xz.003.csv](v-btf-source-globals-20261005.tar.xz.003.csv), [v-btf-source-globals-20261005.tar.xz.004.csv](v-btf-source-globals-20261005.tar.xz.004.csv), [v-btf-source-globals-20261005.tar.xz.005.csv](v-btf-source-globals-20261005.tar.xz.005.csv), [v-btf-source-globals-20261005.tar.xz.006.csv](v-btf-source-globals-20261005.tar.xz.006.csv), [v-btf-source-globals-20261005.tar.xz.007.csv](v-btf-source-globals-20261005.tar.xz.007.csv), [v-btf-source-globals-20261005.tar.xz.008.csv](v-btf-source-globals-20261005.tar.xz.008.csv), [v-btf-source-globals-20261005.tar.xz.009.csv](v-btf-source-globals-20261005.tar.xz.009.csv), [v-btf-source-globals-20261005.tar.xz.010.csv](v-btf-source-globals-20261005.tar.xz.010.csv), [v-btf-source-globals-20261005.tar.xz.011.csv](v-btf-source-globals-20261005.tar.xz.011.csv), [v-btf-source-globals-20261005.tar.xz.012.csv](v-btf-source-globals-20261005.tar.xz.012.csv), [v-btf-source-globals-20261005.tar.xz.013.csv](v-btf-source-globals-20261005.tar.xz.013.csv), [v-btf-source-globals-20261005.tar.xz.014.csv](v-btf-source-globals-20261005.tar.xz.014.csv).
