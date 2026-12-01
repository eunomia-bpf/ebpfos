# proto-utf16-conversion-20261013-05

Recorded 2026-10-10 from `results/proto-utf16-conversion-20261013-05`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/utf16-conversion-verified-steps/README.md](../../../experiments/proto/archive/loops/utf16-conversion-verified-steps/README.md):

> Analysis, measurements, coverage,
> comparisons, attempts. Successful compressed raw:
> `results/proto-utf16-conversion-20261013-05/`; host inspection and attempts
> `-01/` through `-04/` retain the build, private-writer and missing-function-info
> failures. The existing #63 dirty diagnostic image has SHA256
> `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`;
> its verifier/JIT semantics and budgets are unchanged. WK uses its recorded L1
> context. Live buffer authority/lifetime, aliasing/concurrency and same-context
> compiled re-entry remain open. No product edit, original WK gain, native-set
> entry, KOperation or whole-image batch.

Recorded command/input/tool observations:

- `proto-utf16-conversion-20261013-05/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-utf16-conversion-20261013-05/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `proto-utf16-conversion-20261013-05/ir-16.log.gz`: !35 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-utf16-conversion-20261013-05/selection.json.gz`: per_function.own_body_verdict=rejected
- `proto-utf16-conversion-20261013-05/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-utf16-conversion-20261013-05/status-addition.txt.gz`: [UTF16 conversion with partial output/CSV](../../../experiments/proto/archive/loops/utf16-conversion-verified-steps/README.md): utf16s_to_utf8s and actual utf32_to_utf8 callee cut completed/ignored input, width search and continuation stores. Exact four edges and required saved source values recorded for U; malformed high-surrogate peeks remain unconsumed and partial UTF8 bytes are preserved. Step/group admit at 804/867; 3,952 separate-native KVM comparisons preserve 255,416 reads, 122,008 writes and every pending output prefix, zero errors. WK 140427Z records 841 overlapping BusyBox paths; original gain zero. Limits/encoding unchanged, no new KOperati
- `proto-utf16-conversion-20261013-05/published-README.md.gz`: actual callee. Reuse the parser's [C++ cut](../integer-parser-verified-steps/shape.cpp)
- `proto-utf16-conversion-20261013-05/published-README.md.gz`: **Result.** Unsplit rejects its 8,193-jump sequence after 49,197 processed
- `proto-utf16-conversion-20261013-05/compiled/16-verifier.log.gz`: processed 867 insns (limit 1000000) max_states_per_insn 3 total_states 54 peak_states 54 mark_read 0
- `proto-utf16-conversion-20261013-05/native/kernel.log.gz`: [    1.438118] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-utf16-conversion-20261013-05/native/kernel.log.gz`: [    1.448227] busybox (68) used greatest stack depth: 13848 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 105 regular files and read 66 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-utf16-conversion-20261013-05/published-attempts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-utf16-conversion-20261013-05/published-cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-utf16-conversion-20261013-05/published-measurements.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-utf16-conversion-20261013-05/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-utf16-conversion-20261013-05/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-utf16-conversion-20261013-05/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-utf16-conversion-20261013-05.001.csv](proto-utf16-conversion-20261013-05.001.csv).
