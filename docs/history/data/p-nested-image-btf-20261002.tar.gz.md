# p-nested-image-btf-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Header audit, 2026-10-10: 2 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive is retained for a complete reread. See [p-nested-image-btf-20261002.tar.gz.header-audit.csv](p-nested-image-btf-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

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

- `p-nested-image-btf-20261002/raw/discovery.tsv`: counts.kind.ops_table=8180
- `p-nested-image-btf-20261002/raw/discovery.tsv`: counts.kind.callback_unresolved=3693
- `p-nested-image-btf-20261002/raw/discovery.tsv`: counts.kind.callback=266
- `p-nested-image-btf-20261002/raw/discovery.tsv`: counts.kind.syscall_table=369
- `p-nested-image-btf-20261002/raw/discovery.tsv`: counts.kind.exported_symbol=10278
- `p-nested-image-btf-20261002/raw/discovery.tsv`: counts.kind.module_import=298
- `p-nested-image-btf-20261002/generated/discovery-summary.tsv`: counts.kind.exported_symbol=1
- `p-nested-image-btf-20261002/generated/discovery-summary.tsv`: counts.kind.ops_table=1
- `p-nested-image-btf-20261002/generated/discovery-summary.tsv`: counts.kind.callback_unresolved=1
- `p-nested-image-btf-20261002/generated/discovery-summary.tsv`: counts.kind.syscall_table=1
- `p-nested-image-btf-20261002/generated/discovery-summary.tsv`: counts.kind.module_import=1
- `p-nested-image-btf-20261002/generated/discovery-summary.tsv`: counts.kind.callback=1

The extract contains 10,614 observation/field/table rows from 20 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 224 regular files and read 222 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [p-nested-image-btf-20261002.tar.gz.key-001.csv](p-nested-image-btf-20261002.tar.gz.key-001.csv), [p-nested-image-btf-20261002.tar.gz.key-002.csv](p-nested-image-btf-20261002.tar.gz.key-002.csv).
