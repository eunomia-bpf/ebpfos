# q-kop-rerun-inputs-20261005.tar.gz

Recorded 2026-10-10 from `results/q-kop-rerun-inputs-20261005.tar.gz`. Run date 2026-10-05 (name); lane Q; stored allocation 569,344 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> Preparation was rerun on the pinned 1,031-root matching-image IR with LLVM
> 18.1.3 and the retained C++ plugin from the preceding batch. IDs, form
> records and ready records are byte-for-byte identical to
> `results/q-kop-btf-catalog-20261005/`. The closure diagnostic retains 893
> blocked roots and 120 blocking forms. Raw data, metadata regression, reports
> and source snapshots are under `results/q-kop-rerun-inputs-20261005/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `q-kop-rerun-inputs-20261005/koperation-data.md`: MCContext is alive. Unresolved fixups are rejected. Literal source bytes are
- `q-kop-rerun-inputs-20261005/koperation-data.md`: and symbolic data expressions, require source lifting and are rejected here.
- `q-kop-rerun-inputs-20261005/whole-ready.tsv.gz`: rows=583
- `q-kop-rerun-inputs-20261005/koperation-data.md`: `p-x86-koperation-data` module pass emits the existing L1 data headers and
- `q-kop-rerun-inputs-20261005/koperation-data.md`: clang++ -fPIC -shared -O2 tools/componentizer/plan/x86_ir_pass.cpp \
- `q-kop-rerun-inputs-20261005/README.md`: failed; the corrected test checks the retained intrinsic directly.
- `q-kop-rerun-inputs-20261005.tar.gz:artifact-counts`: regular_files=35
- `q-kop-rerun-inputs-20261005.tar.gz:artifact-counts`: member_bytes=1233647

The extract contains 15,224 observation/field/table rows from 11 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 35 regular files and read 21 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- q-kop-rerun-inputs-20261005/whole-ready.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-kop-rerun-inputs-20261005.tar.gz.001.csv](q-kop-rerun-inputs-20261005.tar.gz.001.csv), [q-kop-rerun-inputs-20261005.tar.gz.002.csv](q-kop-rerun-inputs-20261005.tar.gz.002.csv).
