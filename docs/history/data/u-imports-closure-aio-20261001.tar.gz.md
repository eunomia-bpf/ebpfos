# u-imports-closure-aio-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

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

- `u-imports-closure-aio-20261001/components/fs/aio.c_aio_ring_fops/imports.tsv`: 7 data rows; columns: import, status
- `u-imports-closure-aio-20261001/components/fs/aio.c_aio_ring_fops/frontier.tsv`: panic
- `u-imports-closure-aio-20261001/components/fs/aio.c_aio_ring_fops/recursion.tsv`: 2	/workspaces/repository/kernel/kernel/panic.c	add_taint,check_panic_on_warn,get_taint,panic_on_this_cpu,print_tainted,print_tainted_verbose
- `u-imports-closure-aio-20261001/INTERRUPTED.txt`: Unrestricted AIO expansion was interrupted after 308 provider-unit additions; no final closure or admission result is claimed. Recursion and log files remain.

The extract contains 15 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 541 regular files and read 540 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-imports-closure-aio-20261001/components/fs/aio.c_aio_ring_fops/provider-slices.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-closure-aio-20261001/components/fs/aio.c_aio_ring_fops/frontier.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-closure-aio-20261001/components/fs/aio.c_aio_ring_fops/koperations.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-closure-aio-20261001/components/fs/aio.c_aio_ring_fops/recursion.tsv: structured text exceeds the preview; full table extraction pending

CSV extracts: [u-imports-closure-aio-20261001.tar.gz.key-001.csv](u-imports-closure-aio-20261001.tar.gz.key-001.csv).
