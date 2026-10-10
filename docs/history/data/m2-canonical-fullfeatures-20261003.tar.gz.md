# m2-canonical-fullfeatures-20261003.tar.gz

Recorded 2026-10-10 from `results/m2-canonical-fullfeatures-20261003.tar.gz`. Run date 2026-10-03 (name); lane M2; stored allocation 127,660,032 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-06-implementation-before-end-state.md](../../../docs/history/2026-10-06-implementation-before-end-state.md):

> # Implementation TODO
>
> The one current TODO. Architecture: `design.md`. Abandoned paths:
> `history/2026-10-01-abandoned-paths.md`.
> Raw evidence goes under `results/<run>/` (untracked).
>
> ## Goal
>
> Fully automatic compilation of existing kernel code into eBPF components that
> run on the stock verifier and take over live objects. Main metric: of the
> kernel functions a BusyBox run executes (one canonical matching-image set,
> `experiments/m2-busybox-set/STATUS.md`), how many run composed in KVM in
> place of their native version with output identical to native. Compiled and
> verifier-admitted counts are supporting numbers. Each function is its own
> unit: callees that exist natively are imports (compiled export when
> available, otherwise a counted native call), so progress accumulates per
> function instead of per call tree. Canonical inputs live on the PVC, never
> under `/tmp`. Admission comes from static proof by the stock verifier: type
> information our lowering loses is carried or recovered from BTF. Runtime
> checks are not a main path; any runtime-checked fallback is explicit, counted
> apart from verified functions, and falls back to native on failure instead of
> returning substitute values.
>
> ## Current numbers (2026-10-04)
>
> - V's fresh pinned-image reload (2026-10-05, compiler form integration
>   `81e40e4b`): **891 compiled / 221 admitted programs**, zero verdict changes
>   against the normalized source-audited selection; 222 previously included
>   an empty object. First rejection classes **(a)/(b)/(c) 101/56/51 [context excerpt ends]

Recorded command/input/tool observations:

- `m2-canonical-fullfeatures-20261003/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-canonical-fullfeatures-20261003/work/3551/optimized.bc -o /workspaces/repository/results/m2-canonical-fullfeatures-20261003/objects/3551.o
- `m2-canonical-fullfeatures-20261003/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-canonical-fullfeatures-20261003/work/6345/optimized.bc -o /workspaces/repository/results/m2-canonical-fullfeatures-20261003/objects/6345.o
- `m2-canonical-fullfeatures-20261003/work/3162/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-canonical-fullfeatures-20261003/work/3162/optimized.bc -o /workspaces/repository/results/m2-canonical-fullfeatures-20261003/objects/3162.o

Observed results (source statements, including failed attempts):

- `m2-canonical-fullfeatures-20261003/work/3551/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m2-canonical-fullfeatures-20261003/work/6345/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m2-canonical-fullfeatures-20261003/ready-koperations/classes.tsv`: rows=62
- `m2-canonical-fullfeatures-20261003/ready-koperations/classes.tsv`: counts.status.ready=47
- `m2-canonical-fullfeatures-20261003/ready-koperations/classes.tsv`: counts.status.descriptor_needed=11
- `m2-canonical-fullfeatures-20261003.tar.gz:artifact-counts`: member_bytes=633768870
- `m2-canonical-fullfeatures-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=10
- `m2-canonical-fullfeatures-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=108

The extract contains 73,016 observation/field/table rows from 59 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,123 regular files and read 2,727 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- m2-canonical-fullfeatures-20261003/bound-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-fullfeatures-20261003/section-features.tsv: 768 rows disagree with the table header
- m2-canonical-fullfeatures-20261003/section-features.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-canonical-fullfeatures-20261003.tar.gz.001.csv](m2-canonical-fullfeatures-20261003.tar.gz.001.csv), [m2-canonical-fullfeatures-20261003.tar.gz.002.csv](m2-canonical-fullfeatures-20261003.tar.gz.002.csv), [m2-canonical-fullfeatures-20261003.tar.gz.003.csv](m2-canonical-fullfeatures-20261003.tar.gz.003.csv), [m2-canonical-fullfeatures-20261003.tar.gz.004.csv](m2-canonical-fullfeatures-20261003.tar.gz.004.csv), [m2-canonical-fullfeatures-20261003.tar.gz.005.csv](m2-canonical-fullfeatures-20261003.tar.gz.005.csv), [m2-canonical-fullfeatures-20261003.tar.gz.006.csv](m2-canonical-fullfeatures-20261003.tar.gz.006.csv), [m2-canonical-fullfeatures-20261003.tar.gz.007.csv](m2-canonical-fullfeatures-20261003.tar.gz.007.csv), [m2-canonical-fullfeatures-20261003.tar.gz.008.csv](m2-canonical-fullfeatures-20261003.tar.gz.008.csv).
