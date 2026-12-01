# docs-cleanup-native-history-recovery-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-native-history-recovery-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/performance/native-history-recovery/README.md](../../../experiments/proto/archive/performance/native-history-recovery/README.md):

> Compressed raw (~1.7 MiB): sources/build, object/executable/disassembly/addresses, KVM identity/serial, samples/spreads/trial groups. Image read in place; no input copies/product change/full batch. Full report/reproduction/next question. Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: 101 rounds rotate 32 cases and alternate self/foreign pair order. Zero foreign targets compares identical histories at every recovery length. Brackets: `lfence; rdtsc` and `rdtscp; lfence`, with no counter-read syscall between history and timing. Units are elapsed **TSC ticks, not hardware CPU cycles**. The timed batch includes setup, calls, accumulation and result store; paired differences use identical brackets without subtraction of an empty measurement.
- `original-report.md`: **Result:** KVM matched 66,560 varied input/word/guard-byte checks, 6,464 history sums, 6,464 recovery sums (including empty batches) and 6,464 timed sums. Extra ticks for the entire sixteen-call batch, median (middle half of 101 pairs):
- `original-report.md`: All elapsed samples were multiples of 22 ticks; this does not identify the clock mechanism. Self-history medians were 814 or 836 ticks (up to 858 on the foreign side after one recovery call). At zero recovery, the three consecutive trial groups had positive foreign-history medians in every target set. At 2–64 calls, their medians were all negative. At 256, group medians were zero except 64 targets in the final group (+11 ticks); all group middle halves included zero.
- `current-report.md`: | Rule | Functions newly admitted | Differential test |
- `docs-cleanup-native-history-recovery-20261010.tar.gz:artifact-counts`: regular_files=4
- `docs-cleanup-native-history-recovery-20261010.tar.gz:artifact-counts`: member_bytes=8750

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-cleanup-native-history-recovery-20261010.tar.gz.001.csv](docs-cleanup-native-history-recovery-20261010.tar.gz.001.csv).
