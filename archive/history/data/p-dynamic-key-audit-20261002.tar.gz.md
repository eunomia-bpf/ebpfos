# p-dynamic-key-audit-20261002.tar.gz

Reviewed 2026-10-10. Raw: `results/p-dynamic-key-audit-20261002.tar.gz`. Storage, availability and freed allocation are in the [index](INDEX.md).

This host audit joined earlier E2 field-access trace keys to the planner's saved exact IR sites. Inputs were the E2 dynamic-site table plus the October 1 planner IR and inventory. The archived generated planner tables describe that source snapshot; this audit ran no new guest and admitted or executed no component. The [experiment analysis](../../archive/experiments/p-planner/dynamic-key-match.md) records the input paths, invocation and unchanged planner output after removing its aggregate contract field.

The [supplemental CSV](p-dynamic-key-audit-20261002.tar.gz.diagnostics.csv) preserves each trace-key join and the named status/unit/count summary. Aggregating the per-key execution weights and key classifications reproduces every saved summary cell. Exact matches join module basename, function, structure, field offset, access direction and source line. Unmatched keys retain a changed field offset at the same remaining identifiers; their execution weights were not transferred to current offsets. Matching identifiers does not establish semantic field identity, state equality or workload equivalence, and a same-line offset change only supports the reported layout-drift explanation.

The [historical writer](https://github.com/eunomia-bpf/ebpfos/blob/3dc542566/tools/componentizer/plan/dynamic_key_audit.py) emits `summary.tsv` without a header as status, unit and count. That resolves the reader's positional-schema hold. Original extracts and the earlier header-audit cells remain below. This diagnosis still describes the saved trace/source join; it provides no current admission or boot claim, and no rerun of today's compiler.

Reader inspection version: 9.

Table format revision: 2.

Key-data format revision: 2.

CSV extracts: [p-dynamic-key-audit-20261002.tar.gz.001.csv](p-dynamic-key-audit-20261002.tar.gz.001.csv), [p-dynamic-key-audit-20261002.tar.gz.header-audit.csv](p-dynamic-key-audit-20261002.tar.gz.header-audit.csv), [p-dynamic-key-audit-20261002.tar.gz.diagnostics.csv](p-dynamic-key-audit-20261002.tar.gz.diagnostics.csv).
