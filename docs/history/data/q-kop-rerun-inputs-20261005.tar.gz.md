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
- `q-kop-rerun-inputs-20261005/whole-ready.tsv.gz`: 582 data rows; columns: 16282, asm, IyBfX3Jhd19zYXZlX2ZsYWdzCglwdXNoZiA7IHBvcCAkMA==, PXIsfnttZW1vcnl9LH57ZGlyZmxhZ30sfntmcHNyfSx+e2ZsYWdzfQ==, aTY0ICgp, start_kernel, 1, call
- `q-kop-rerun-inputs-20261005/koperation-data.md`: `p-x86-koperation-data` module pass emits the existing L1 data headers and
- `q-kop-rerun-inputs-20261005/koperation-data.md`: clang++ -fPIC -shared -O2 tools/componentizer/plan/x86_ir_pass.cpp \
- `q-kop-rerun-inputs-20261005/frontier/executed-frontier.tsv`: rows=1031
- `q-kop-rerun-inputs-20261005/frontier/executed-frontier.tsv`: counts.baseline_failure.=1031
- `q-kop-rerun-inputs-20261005/README.md`: failed; the corrected test checks the retained intrinsic directly.

The extract contains 10,498 observation/field/table rows from 9 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 35 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- q-kop-rerun-inputs-20261005/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-rerun-inputs-20261005/whole-forms.tsv.gz: decompressed text exceeds 2000000 bytes bytes of text not read
- q-kop-rerun-inputs-20261005/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-rerun-inputs-20261005/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [q-kop-rerun-inputs-20261005.tar.gz.001.csv](q-kop-rerun-inputs-20261005.tar.gz.001.csv), [q-kop-rerun-inputs-20261005.tar.gz.002.csv](q-kop-rerun-inputs-20261005.tar.gz.002.csv).
