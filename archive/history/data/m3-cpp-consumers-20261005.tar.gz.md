# m3-cpp-consumers-20261005.tar.gz

Recorded 2026-10-10 from `results/m3-cpp-consumers-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M3; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md):

> `field_report.py` renders only the C++ summary. The generated field report now
> instructs U to consume the TSV directly, removing its deleted Python accessor
> reference. Counts remain **9,708** rows, **6,444** candidates, **2,390** ambiguous
> with no selected owner, and **874** no-writer. Reproduction is in `README.md`.
> Raw query comparison and tests: `results/m3-cpp-consumers-20261005/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m3-cpp-consumers-20261005/comparison.json`: busybox_total=1031

The extract contains 10 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m3-cpp-consumers-20261005.tar.gz.001.csv](m3-cpp-consumers-20261005.tar.gz.001.csv).
