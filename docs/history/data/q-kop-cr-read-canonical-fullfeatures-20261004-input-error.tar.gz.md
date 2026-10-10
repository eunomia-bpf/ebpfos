# q-kop-cr-read-canonical-fullfeatures-20261004-input-error.tar.gz

Recorded 2026-10-10 from `results/q-kop-cr-read-canonical-fullfeatures-20261004-input-error.tar.gz`. Run date 2026-10-04 (name); lane Q; stored allocation 7,352,320 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/p-planner/kop-opcodes/cr-read-binding-result.md](../../../experiments/p-planner/kop-opcodes/cr-read-binding-result.md):

> The generic rerun wrapper's default variant and one full-feature invocation
> with a nonexistent import-pairs path failed before a comparable measurement;
> their diagnostics remain at `results/q-kop-cr-read-canonical-20261004/` and
> `results/q-kop-cr-read-canonical-fullfeatures-20261004-input-error/`.

Recorded command/input/tool observations:

- `q-kop-cr-read-canonical-fullfeatures-20261004-input-error/work/12696/u_bound.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/q-kop-cr-read-canonical-fullfeatures-20261004/u.so -passes=u-bound-imports,verify /workspaces/repository/results/q-kop-cr-read-canonical-fullfeatures-20261004/work/12696/pruned.bc -o /workspaces/repository/results/q-kop-cr-read-canonical-fullfeatures-20261004/work/12696/u.bc
- `q-kop-cr-read-canonical-fullfeatures-20261004-input-error/work/11111/u_bound.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/q-kop-cr-read-canonical-fullfeatures-20261004/u.so -passes=u-bound-imports,verify /workspaces/repository/results/q-kop-cr-read-canonical-fullfeatures-20261004/work/11111/pruned.bc -o /workspaces/repository/results/q-kop-cr-read-canonical-fullfeatures-20261004/work/11111/u.bc
- `q-kop-cr-read-canonical-fullfeatures-20261004-input-error/work/3551/u_bound.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/q-kop-cr-read-canonical-fullfeatures-20261004/u.so -passes=u-bound-imports,verify /workspaces/repository/results/q-kop-cr-read-canonical-fullfeatures-20261004/work/3551/pruned.bc -o /workspaces/repository/results/q-kop-cr-read-canonical-fullfeatures-20261004/work/3551/u.bc

Observed results (source statements, including failed attempts):

- `q-kop-cr-read-canonical-fullfeatures-20261004-input-error/work/12696/u_bound.log`: LLVM ERROR: cannot read generated import bindings
- `q-kop-cr-read-canonical-fullfeatures-20261004-input-error/work/11111/u_bound.log`: LLVM ERROR: cannot read generated import bindings
- `q-kop-cr-read-canonical-fullfeatures-20261004-input-error/whole-forms.tsv`: rows=53395
- `q-kop-cr-read-canonical-fullfeatures-20261004-input-error/whole-forms.tsv`: counts.kind.module_asm=16233
- `q-kop-cr-read-canonical-fullfeatures-20261004-input-error/whole-forms.tsv`: counts.kind.asm=32547
- `q-kop-cr-read-canonical-fullfeatures-20261004-input-error.tar.gz:artifact-counts`: regular_files=2999
- `q-kop-cr-read-canonical-fullfeatures-20261004-input-error.tar.gz:artifact-counts`: member_bytes=32539175
- `q-kop-cr-read-canonical-fullfeatures-20261004-input-error.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=12

The extract contains 46,509 observation/field/table rows from 301 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2,999 regular files and read 2,953 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- q-kop-cr-read-canonical-fullfeatures-20261004-input-error/whole-ready-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-kop-cr-read-canonical-fullfeatures-20261004-input-error.tar.gz.001.csv](q-kop-cr-read-canonical-fullfeatures-20261004-input-error.tar.gz.001.csv), [q-kop-cr-read-canonical-fullfeatures-20261004-input-error.tar.gz.002.csv](q-kop-cr-read-canonical-fullfeatures-20261004-input-error.tar.gz.002.csv), [q-kop-cr-read-canonical-fullfeatures-20261004-input-error.tar.gz.003.csv](q-kop-cr-read-canonical-fullfeatures-20261004-input-error.tar.gz.003.csv), [q-kop-cr-read-canonical-fullfeatures-20261004-input-error.tar.gz.004.csv](q-kop-cr-read-canonical-fullfeatures-20261004-input-error.tar.gz.004.csv), [q-kop-cr-read-canonical-fullfeatures-20261004-input-error.tar.gz.005.csv](q-kop-cr-read-canonical-fullfeatures-20261004-input-error.tar.gz.005.csv), [q-kop-cr-read-canonical-fullfeatures-20261004-input-error.tar.gz.006.csv](q-kop-cr-read-canonical-fullfeatures-20261004-input-error.tar.gz.006.csv).
