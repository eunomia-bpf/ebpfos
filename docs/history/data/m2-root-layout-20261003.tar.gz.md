# m2-root-layout-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m2-root-layout-20261003.tar.gz`. Run date 2026-10-03 (name); lane M2; stored allocation 58,023,936 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The latest M2 selected set, `results/m2-root-layout-20261003/merged/`, was
> **254 compiled / 97 admitted** on the same image and linked IR. Both fd
> functions were compiled and rejected there. Adding only newly admitted
> candidate rows to that selected set yields **254 compiled / 99 admitted
> (+0/+2)**. The complete selected table, reused object links, prior table and
> counts are in `results/s-busybox-constant-gep-20261003/selected/`. This combines
> individually verified objects from multiple generic compiler configurations;
> the combined 254-object set has not been batch reloaded or run composed.
> The paired 235-object pipeline is an isolated control for the rule, not a
> replacement for M2's broader pipeline. Relative to S's prior 237/88 pair,
> both arms share three codegen losses (`___task_rq_lock`, `_raw_read_lock`,
> `get_fs_type`) and one gain (`uprobe_munmap`), outside the paired effect. All 88 earlier admissions remain in this final pair.

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Input: the older 993-function selection in
> `results/m2-root-layout-20261003/merged/coverage.tsv` and the raw guest logs
> named by each coverage row. `audit.py` extracts the named first missing BTF
> symbol or the terminal stock-verifier diagnostic for each of the three
> assigned rejection classes. Raw per-function rows and grouped counts are in
> `results/v-verifier-canonical-20261003/`.
> The guest reports Linux 7.1.8; the matching image SHA-256 is
> `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
> The compiler reports Ubuntu Clang/LLVM 18.1.3.

Recorded command/input/tool observations:

- `m2-root-layout-20261003/retry/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-root-layout-20261003/retry/work/3551/optimized.bc -o /workspaces/repository/results/m2-root-layout-20261003/retry/objects/3551.o
- `m2-root-layout-20261003/retry/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-root-layout-20261003/retry/work/6345/optimized.bc -o /workspaces/repository/results/m2-root-layout-20261003/retry/objects/6345.o
- `m2-root-layout-20261003/retry/work/3162/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-root-layout-20261003/retry/work/3162/optimized.bc -o /workspaces/repository/results/m2-root-layout-20261003/retry/objects/3162.o
- `m2-root-layout-20261003/retry/work/12290/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-root-layout-20261003/retry/work/12290/optimized.bc -o /workspaces/repository/results/m2-root-layout-20261003/retry/objects/12290.o
- `m2-root-layout-20261003/retry/work/11679/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-root-layout-20261003/retry/work/11679/optimized.bc -o /workspaces/repository/results/m2-root-layout-20261003/retry/objects/11679.o
- `m2-root-layout-20261003/retry/work/12247/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-root-layout-20261003/retry/work/12247/optimized.bc -o /workspaces/repository/results/m2-root-layout-20261003/retry/objects/12247.o
- `m2-root-layout-20261003/retry/work/4501/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-root-layout-20261003/retry/work/4501/optimized.bc -o /workspaces/repository/results/m2-root-layout-20261003/retry/objects/4501.o
- `m2-root-layout-20261003/retry/work/11528/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-root-layout-20261003/retry/work/11528/optimized.bc -o /workspaces/repository/results/m2-root-layout-20261003/retry/objects/11528.o

Observed results (source statements, including failed attempts):

- `m2-root-layout-20261003/merged/coverage.tsv`: counts.first_failure.unmapped_x86_operation=714
- `m2-root-layout-20261003/merged/coverage.tsv`: counts.first_failure.unresolved_external_btf=74
- `m2-root-layout-20261003/merged/coverage.tsv`: counts.first_failure.verifier_pointer_type=35
- `m2-root-layout-20261003/merged/coverage.tsv`: counts.first_failure.=97
- `m2-root-layout-20261003/merged/coverage.tsv`: counts.first_failure.verifier_invalid_access=31
- `m2-root-layout-20261003/merged/coverage.tsv`: counts.first_failure.verifier_unknown_opcode=11
- `m2-root-layout-20261003/retry/machine-table.tsv`: counts.kind.asm=572
- `m2-root-layout-20261003/retry/machine-table.tsv`: counts.kind.intrinsic=2
- `m2-root-layout-20261003/retry/machine-table.tsv`: counts.kind.module_asm=384
- `m2-root-layout-20261003/retry/machine-table.tsv`: counts.call_kind.call=563
- `m2-root-layout-20261003/retry/machine-table.tsv`: counts.call_kind.callbr=11
- `m2-root-layout-20261003/retry/machine-table.tsv`: counts.call_kind.module=384

The extract contains 31,359 observation/field/table rows from 12 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,594 regular files and read 1,167 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m2-root-layout-20261003/retry/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-root-layout-20261003/retry/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-root-layout-20261003/retry/guests/0/guest.log: 4980437 bytes of text not read
- m2-root-layout-20261003/retry/patterns.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [m2-root-layout-20261003.tar.gz.key-001.csv](m2-root-layout-20261003.tar.gz.key-001.csv), [m2-root-layout-20261003.tar.gz.key-002.csv](m2-root-layout-20261003.tar.gz.key-002.csv), [m2-root-layout-20261003.tar.gz.key-003.csv](m2-root-layout-20261003.tar.gz.key-003.csv).
