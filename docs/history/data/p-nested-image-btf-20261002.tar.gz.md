# p-nested-image-btf-20261002.tar.gz

Recorded 2026-10-10 from `results/p-nested-image-btf-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 651,264 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/import-layout/image-btf.md](../../../docs/history/retired-experiments/p-planner/import-layout/image-btf.md):

> The matching `vmlinux` BTF contains one concrete definition for 20 of the
> 23 distinct names absent from paired object DWARF, two concrete definitions
> for `inet6_dev`, and forward declarations only for `sfp_bus` and
> `udp_tunnel_nic`. Across the 45 missing target occurrences this is 39 unique
> full, 2 ambiguous full, and 4 forward-only. The planner reads BTF once and
> records these availability counts beside each affected native handle import.
> Per-name type IDs/sizes and per-target statuses are under
> `results/p-nested-image-btf-20261002/raw/import-types/layouts/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-nested-image-btf-20261002/raw/discovery.tsv`: rows=23084
- `p-nested-image-btf-20261002/raw/discovery.tsv`: counts.kind.ops_table=8180
- `p-nested-image-btf-20261002/raw/discovery.tsv`: counts.kind.callback_unresolved=3693
- `p-nested-image-btf-20261002/generated/boundary-summary.tsv`: rows=4
- `p-nested-image-btf-20261002.tar.gz:artifact-counts`: regular_files=224
- `p-nested-image-btf-20261002.tar.gz:artifact-counts`: member_bytes=7075102

The extract contains 13,722 observation/field/table rows from 21 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 224 regular files and read 223 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- p-nested-image-btf-20261002/raw/import-types/layouts/nested-layout-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-nested-image-btf-20261002/raw/import-types/layouts/nested-access-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-nested-image-btf-20261002/raw/import-types/layouts/import-layout-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-nested-image-btf-20261002/raw/import-types/layouts/nested-image-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-nested-image-btf-20261002/raw/import-types/layouts/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-nested-image-btf-20261002/raw/import-types/import-dwarf-checks.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-nested-image-btf-20261002/raw/import-types/counts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-nested-image-btf-20261002/raw/service-gap-objects.tsv: no unambiguous named header; cells retained by position, column meanings need review

11 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-nested-image-btf-20261002.tar.gz.001.csv](p-nested-image-btf-20261002.tar.gz.001.csv), [p-nested-image-btf-20261002.tar.gz.002.csv](p-nested-image-btf-20261002.tar.gz.002.csv), [p-nested-image-btf-20261002.tar.gz.header-audit.csv](p-nested-image-btf-20261002.tar.gz.header-audit.csv).
