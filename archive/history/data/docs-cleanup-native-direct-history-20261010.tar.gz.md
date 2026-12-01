# docs-cleanup-native-direct-history-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-native-direct-history-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/performance/native-direct-history/README.md](../../../experiments/proto/archive/performance/native-direct-history/README.md):

> Compressed raw (~1.7 MiB): frozen sources/builds, object/executable/disassembly, batch-byte comparison, addresses, KVM serial/identity, all samples/groups. Image read in place; no canonical copies/product changes/full batch. Full report/reproduction/next question. Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: Each sample warms 256 calls through its selected mode, then makes 256 calls through the shared indirect jump to self or cyclic sets of 1/8/64 foreign targets. Recovery is 0/1/2/16/256 calls through the selected mode, outside timing; zero enters the wrapper without a target call. The timed batch has sixteen calls, input 255. 101 rounds rotate forty cases and alternate self/foreign order; zero foreign targets compares identical histories. Brackets: `lfence; rdtsc` and `rdtscp; lfence`, no counter-read syscall after history. Elapsed **TSC ticks, not hardware CPU cycles**, including outer call, setup, accumulation and result store. Pair
- `original-report.md`: **Result:** KVM matched 66,560 varied input/word/guard-byte checks and 8,080 history, recovery and timed sums each. Extra ticks for the whole sixteen-call batch: median (middle half of 101 pairs).
- `original-report.md`: At 16/256 recovery calls, all medians were zero and middle halves included zero. At two or more, all three consecutive trial-group medians were also zero. All elapsed samples were multiples of 22 ticks, with most absolute medians 814 or 836. Every direct paired middle half included zero; smaller effects remain unresolved. Indirect zero-recovery ranges for 1/64 targets were positive, with positive medians in each trial group.
- `current-report.md`: | Rule | Functions newly admitted | Differential test |
- `docs-cleanup-native-direct-history-20261010.tar.gz:artifact-counts`: regular_files=4
- `docs-cleanup-native-direct-history-20261010.tar.gz:artifact-counts`: member_bytes=8216

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-cleanup-native-direct-history-20261010.tar.gz.001.csv](docs-cleanup-native-direct-history-20261010.tar.gz.001.csv).
