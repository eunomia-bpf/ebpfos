# proto-serio-match-20261013-03

Recorded 2026-10-10 from `results/proto-serio-match-20261013-03`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/serio-match-verified-steps/analysis.md](../../../experiments/proto/archive/loops/serio-match-verified-steps/analysis.md):

> Separate four-vCPU/1-GiB native/BPF KVM guests boot the existing Linux
> `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0/binutils 2.42, image SHA256
> `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
> BPF uses LLVM 18.1.3/BPF v3, unchanged stock verifier/JIT semantics and the
> 1,000,000 processed-instruction limit. This differs from WK's L1 image and
> is no unmodified-upstream-image claim. Actual QEMU 8.2.2 commands, serial logs,
> compiler versions, original/transformed objects and full verifier logs remain
> compressed under `results/proto-serio-match-20261013-03/`.

Recorded command/input/tool observations:

- `proto-serio-match-20261013-03/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-serio-match-20261013-03/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `proto-serio-match-20261013-03/ir-16.log.gz`: !38 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-serio-match-20261013-03/published-README.md.gz`: bypasses its corresponding port-field read. The first mismatch advances once;
- `proto-serio-match-20261013-03/published-analysis.md.gz`: Completed WK `140427Z` records `serio_match_port` compiled but rejected for an
- `proto-serio-match-20261013-03/published-README.md.gz`: **Result.** Unsplit rejects at instruction 70 after 208 processed instructions.
- `proto-serio-match-20261013-03/published-README.md.gz`: | 4 / 5 | Resumption phase / completed result; result stays sentinel while pending. |
- `proto-serio-match-20261013-03/native/kernel.log.gz`: [    0.617772] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-serio-match-20261013-03/native/kernel.log.gz`: [    0.620123] busybox (70) used greatest stack depth: 13848 bytes left
- `proto-serio-match-20261013-03/native/kernel.log.gz`: [    0.631117] busybox (73) used greatest stack depth: 13808 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 97 regular files and read 61 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-serio-match-20261013-03/published-attempts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-serio-match-20261013-03/published-cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-serio-match-20261013-03/published-measurements.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-serio-match-20261013-03/published-boundaries.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-serio-match-20261013-03/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-serio-match-20261013-03/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-serio-match-20261013-03/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-serio-match-20261013-03.001.csv](proto-serio-match-20261013-03.001.csv).
