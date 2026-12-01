# lk-entries-20261004.tar.gz

Recorded 2026-10-10 from `results/lk-entries-20261004.tar.gz`. Run date 2026-10-04 (name); workstream LK; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Entry/member update: STATUS.md and
> `results/lk-entries-20261004/r-composed/` record **24 active programs / 25 admitted
> source functions / 23 initially confirmed composed sources** on R's original
> route image, with zero fallback/native imports and identical BusyBox output.
> The VMA helper has no own entry: three members, two entries, two helper copies.
> Selected policy stays 1 global/4 static, duplication is 1.2. All five selected
> sources execute every epoch. Later totals 23/22/24 are incidental activity,
> not a claimed gain. Twenty cached providers remain unchanged; the loader
> excludes legacy objects by `members.tsv`, not just exported entries.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `lk-entries-20261004/untimed-copy-build/members.tsv`: rows=3
- `lk-entries-20261004/untimed-copy-build/entries.tsv`: rows=2
- `lk-entries-20261004.tar.gz:artifact-counts`: regular_files=2
- `lk-entries-20261004.tar.gz:artifact-counts`: member_bytes=226

The extract contains 41 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-entries-20261004.tar.gz.001.csv](lk-entries-20261004.tar.gz.001.csv).
