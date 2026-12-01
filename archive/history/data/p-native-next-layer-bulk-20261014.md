# p-native-next-layer-bulk-20261014

Recorded 2026-10-10 from `results/p-native-next-layer-bulk-20261014`. Run date 2026-10-14 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-next-layer-bulk-20261014.md](../../../experiments/p-asm-files/native-next-layer-bulk-20261014.md):

> WK image `.build/p-native-next-layer-bulk-20261014/image`, SHA51a53f1c3344;
> compiler definition, separate
> capture definition.
> No new KOperation, entry test, program load, budget or verifier change.

Recorded command/input/tool observations:

- `p-native-next-layer-bulk-20261014/registry/initcalls.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-native-next-layer-bulk-20261014/registry/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `p-native-next-layer-bulk-20261014/selection.json.gz`: entries[30].status=failed
- `p-native-next-layer-bulk-20261014/selection.json.gz`: entries[44].status=failed
- `p-native-next-layer-bulk-20261014/report.md.gz`: | Group | Size | Newly registered | Newly admitted | Check |
- `p-native-next-layer-bulk-20261014/report.md.gz`: [counts/identities](native-next-layer-bulk-20261014-summary.csv).
- `p-native-next-layer-bulk-20261014/report.md.gz`: complete uncompiled-callee table, excluding executed roots, admitted support
- `p-native-next-layer-bulk-20261014/registry/initcalls.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-native-next-layer-bulk-20261014/registry/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-native-next-layer-bulk-20261014/registry/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 59 regular files and read 50 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-native-next-layer-bulk-20261014/csv-preflight.csv.gz: some rows disagree with the table header; the CSV records the extent
- p-native-next-layer-bulk-20261014/csv-preflight.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- p-native-next-layer-bulk-20261014/csv-preflight-summary.csv.gz: some rows disagree with the table header; the CSV records the extent
- p-native-next-layer-bulk-20261014/csv-preflight-summary.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-native-next-layer-bulk-20261014.001.csv](p-native-next-layer-bulk-20261014.001.csv), [p-native-next-layer-bulk-20261014.002.csv](p-native-next-layer-bulk-20261014.002.csv), [p-native-next-layer-bulk-20261014.003.csv](p-native-next-layer-bulk-20261014.003.csv), [p-native-next-layer-bulk-20261014.004.csv](p-native-next-layer-bulk-20261014.004.csv).
