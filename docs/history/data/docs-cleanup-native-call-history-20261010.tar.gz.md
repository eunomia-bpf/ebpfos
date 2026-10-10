# docs-cleanup-native-call-history-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-native-call-history-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/native-call-history/README.md](../../../experiments/proto/native-call-history/README.md):

> Compressed raw (~1.6 MiB): sources/build, object/executable, relocations/disassembly/addresses, KVM identity/serial, every sample/summary. Canonical image read in place; no input copies/full batch. Full report/reproduction/next question. Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: Time brackets are `lfence; rdtsc` and `rdtscp; lfence`, with no counter-read syscall between history and timing. Results are elapsed **TSC ticks, not hardware CPU cycles**; batch setup, calls, accumulation and the result store are included. For batch lengths 1/16/4,096, 101 rounds rotate fifteen cases and alternate self/changed-history measurement order. A zero-other-target case compares identical histories. No empty-bracket subtraction: paired differences use identical brackets.
- `original-report.md`: **Result:** All 66,560 varied unsigned input/word/guard-byte checks across 65 functions, 3,030 history sums and 3,030 timed sums matched the C++ oracle in KVM. Paired extra ticks for the *entire measured batch*, median (middle half of 101 pairs):
- `original-report.md`: Self-history medians were 110–132 ticks for one call, 814 for sixteen, and 191,224 for 4,096. The sixteen-call penalties are 2.750 ticks/call for 1–8 other targets and 4.125 for 64. All recorded elapsed samples were multiples of 22 ticks; this observation does not identify the clock or hardware mechanism. One-call measurements cannot resolve a smaller penalty.
- `current-report.md`: Self medians: 110–132/814/191,224 ticks for 1/16/4,096 calls. Sixteen-call penalties: 2.750 ticks/call (1–8 targets), 4.125 (64). All elapsed samples multiples of 22; no clock-mechanism inference; smaller one-call penalties unresolved. Long 64-target median 0.559 ticks/call; trial-group medians 1,738/2,332/1,331 ticks, final middle half −1,562–4,972. Long identical-history control also broad: no universal price.
- `current-report.md`: | Rule | Functions newly admitted | Differential test |
- `current-report.md`: [Compressed raw](../../../results/proto-native-call-history-20261010/) (~1.6 MiB): sources/build, object/executable, relocations/disassembly/addresses, KVM identity/serial, every sample/summary. Canonical image read in place; no input copies/full batch. [Full report/reproduction/next question](../../../docs/history/2026-10-10-proto-native-call-history-rounds.md). [Preservation audit](../../../results/docs-cleanup-native-call-history-20261010.tar.gz).

The extract contains 20 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-native-call-history-20261010.tar.gz.001.csv](docs-cleanup-native-call-history-20261010.tar.gz.001.csv).
