# q-kop-report-fields-20261005.tar.gz

Recorded 2026-10-10 from `results/q-kop-report-fields-20261005.tar.gz`. Run date 2026-10-05 (name); workstream Q; stored allocation 315,392 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> Fresh data emission against the matching `20261005-c58c6a6dc` IR (1,016 roots)
> matches all sixteen preceding recorded files, including eleven runtime headers
> and 4,659 intrinsic rows. No descriptor, proof or native byte changed. This
> report-only change reran no KVM batch or full census; execution evidence remains
> the preceding canonical admission/test-run -524 and the test-enabled image's
> 64 successful four-vCPU executions in
> `results/q-kop-explicit-reloc-20261005/`.
>
> Raw before/after reports, red/green tests and matching canonical output are in
> `results/q-kop-report-fields-20261005/`. **Measured movement: roots unblocked
> +0; no new admission or composed-function gain established.**

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `q-kop-report-fields-20261005/red-test.log`: FAIL: test_candidate_report_preserves_multiline_fields (__main__.DataTest.test_candidate_report_preserves_multiline_fields)
- `q-kop-report-fields-20261005/red-test.log`: AssertionError: 3 != 1
- `q-kop-report-fields-20261005/data/opcode-manifest.tsv`: rows=20
- `q-kop-report-fields-20261005/data/opcode-manifest.tsv`: counts.mc_opcode.PAUSE=1
- `q-kop-report-fields-20261005/data/opcode-manifest.tsv`: counts.mc_opcode.PUSHF64=1
- `q-kop-report-fields-20261005.tar.gz:artifact-counts`: regular_files=72
- `q-kop-report-fields-20261005.tar.gz:artifact-counts`: member_bytes=1541549
- `q-kop-report-fields-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 72 regular files and read 35 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- q-kop-report-fields-20261005/before/candidate-opcodes.tsv: 2 rows disagree with the table header
- q-kop-report-fields-20261005/before/candidate-opcodes.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-report-fields-20261005/after/candidate-opcodes.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-kop-report-fields-20261005.tar.gz.001.csv](q-kop-report-fields-20261005.tar.gz.001.csv), [q-kop-report-fields-20261005.tar.gz.002.csv](q-kop-report-fields-20261005.tar.gz.002.csv).
