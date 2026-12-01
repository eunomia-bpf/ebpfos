# pp-owner-discovery-20261016-02

Recorded 2026-10-10 from `results/pp-owner-discovery-20261016-02`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is pp owner discovery 20261016 02. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `pp-owner-discovery-20261016-02/asan.log.gz`: ==2102617==ERROR: AddressSanitizer: SEGV on unknown address 0x000000000008 (pc 0x57eafcf2ef89 bp 0x0e568270012e sp 0x7ffd8ba3ba40 T0)
- `pp-owner-discovery-20261016-02/setup-notes.txt.gz`: Host setup notes: gdb was not installed. Clang 18 ASAN linking failed because its runtime archives were absent. The retained symbolized failure was produced by the GCC ASAN build whose exact argv and output are retained in asan-build.log.gz and asan.log.gz.
- `pp-owner-discovery-20261016-02/asan.log.gz`: SUMMARY: AddressSanitizer: SEGV /usr/lib/llvm-18/include/llvm/IR/Value.h:255 in llvm::Value::getType() const

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-owner-discovery-20261016-02.001.csv](pp-owner-discovery-20261016-02.001.csv).
