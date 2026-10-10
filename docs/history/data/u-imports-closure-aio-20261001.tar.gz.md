# u-imports-closure-aio-20261001.tar.gz

Recorded 2026-10-10 from `results/u-imports-closure-aio-20261001.tar.gz`. Run date 2026-10-01 (name); lane U; stored allocation 217,088 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/P-SCOPED-COMPILE-IN.md](../../../experiments/u-imports/P-SCOPED-COMPILE-IN.md):

> The donor count is a static count of **unbound** import edges at this
> chosen boundary. No native wrapper was bound or called, no compiled export
> was available, and no runtime `D_L` value was measured. The unrestricted
> first pass defines 324/346 original occurrences, but its 3,727 pending C
> function rows have no subsystem cut; these two counts answer different
> questions. The unrestricted AIO diagnostic was interrupted after 308
> provider-unit additions, without a closed component result. Its partial
> raw records are at `results/u-imports-closure-aio-20261001/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-imports-closure-aio-20261001/components/fs/aio.c_aio_ring_fops/imports.tsv`: rows=7
- `u-imports-closure-aio-20261001/components/fs/aio.c_aio_ring_fops/imports.tsv`: counts.status.compiled=7
- `u-imports-closure-aio-20261001/components/fs/aio.c_aio_ring_fops/provider-slices.tsv`: rows=220
- `u-imports-closure-aio-20261001.tar.gz:artifact-counts`: regular_files=541
- `u-imports-closure-aio-20261001.tar.gz:artifact-counts`: member_bytes=2083146
- `u-imports-closure-aio-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1

The extract contains 2,194 observation/field/table rows from 6 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 541 regular files and read 541 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-imports-closure-aio-20261001/components/fs/aio.c_aio_ring_fops/provider-slices.tsv: scalar small_rows[219][1] too large for a key-data record
- u-imports-closure-aio-20261001/components/fs/aio.c_aio_ring_fops/recursion.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-closure-aio-20261001/components/fs/aio.c_aio_ring_fops/recursion.tsv: scalar small_rows[307][2] too large for a key-data record

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-imports-closure-aio-20261001.tar.gz.001.csv](u-imports-closure-aio-20261001.tar.gz.001.csv).
