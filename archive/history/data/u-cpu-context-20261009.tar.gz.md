# u-cpu-context-20261009.tar.gz

Recorded 2026-10-10 from `results/u-cpu-context-20261009.tar.gz`. Run date 2026-10-09 (name); workstream U; stored allocation 4,096 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is u cpu context 20261009. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-cpu-context-20261009/summary.json`: remaining_regressions[0].failure[0]=infinite loop detected at insn 38
- `u-cpu-context-20261009/summary.json`: remaining_regressions[0].failure[1]=36
- `u-cpu-context-20261009/summary.json`: stock.newly_admitted_measured=0
- `u-cpu-context-20261009/summary.json`: remaining_regressions[0].admitted=false
- `u-cpu-context-20261009/summary.json`: regression_totals.differential=Existing nr_processes 4096 separate native/BPF KVM pairs, zero differences: results/u-regressions-20261009.tar.gz
- `u-cpu-context-20261009.tar.gz:artifact-counts`: regular_files=2
- `u-cpu-context-20261009.tar.gz:artifact-counts`: member_bytes=2918

The extract contains 86 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-cpu-context-20261009.tar.gz.001.csv](u-cpu-context-20261009.tar.gz.001.csv).
