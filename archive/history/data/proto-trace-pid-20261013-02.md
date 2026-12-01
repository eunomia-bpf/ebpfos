# proto-trace-pid-20261013-02

Recorded 2026-10-10 from `results/proto-trace-pid-20261013-02`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/trace-pid-verified-steps/analysis.md](../../../experiments/proto/archive/loops/trace-pid-verified-steps/analysis.md):

> Separate four-vCPU, 1-GiB KVM guests boot Linux
> `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0/binutils 2.42, image SHA256
> `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
> BPF uses LLVM 18.1.3/BPF v3 and unchanged stock verifier/JIT semantics and limits
> on that diagnostic image. Actual QEMU 8.2.2 commands, serial output, versions,
> source snapshots, objects and full verifier logs remain compressed under
> `results/proto-trace-pid-20261013-02/`. WK's selected L1 image is different;
> this is no unmodified-upstream-image or original WK admission claim.

Recorded command/input/tool observations:

- `proto-trace-pid-20261013-02/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-trace-pid-20261013-02/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !8, splitDebugInlining: false, nameTableKind: None)
- `proto-trace-pid-20261013-02/ir-16.log.gz`: !39 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-trace-pid-20261013-02/published-README.md.gz`: an even counter, and replacing the tentative result after failed sequence
- `proto-trace-pid-20261013-02/published-analysis.md.gz`: WK `20261013T140427Z` records a compiled, rejected `trace_pid_list_is_set` on
- `proto-trace-pid-20261013-02/landed-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/proto-trace-pid-20261013-02/work/assembly.so", "-passes=p-x86-lower,verify", "/workspaces/repository/results/proto-trace-pid-20261013-02/work/source.bc", "-o", "/workspaces/repository/results/proto-trace-pid-20261013-02/work/lowered.bc"], "rc": 0}
- `proto-trace-pid-20261013-02/published-README.md.gz`: **Result.** Unsplit rejects at instruction 39 after 202 processed instructions.
- `proto-trace-pid-20261013-02/native/kernel.log.gz`: [    1.749023] busybox (69) used greatest stack depth: 13848 bytes left
- `proto-trace-pid-20261013-02/native/kernel.log.gz`: [    1.753103] busybox (70) used greatest stack depth: 13520 bytes left
- `proto-trace-pid-20261013-02/native/kernel.log.gz`: [    4.699619] control (74) used greatest stack depth: 12848 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 106 regular files and read 66 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-trace-pid-20261013-02/published-attempts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-trace-pid-20261013-02/published-cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-trace-pid-20261013-02/published-permanent-odd.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-trace-pid-20261013-02/published-measurements.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-trace-pid-20261013-02/compiled/permanent-odd.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-trace-pid-20261013-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-trace-pid-20261013-02/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-trace-pid-20261013-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-trace-pid-20261013-02.001.csv](proto-trace-pid-20261013-02.001.csv).
