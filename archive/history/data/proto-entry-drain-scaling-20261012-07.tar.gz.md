# proto-entry-drain-scaling-20261012-07.tar.gz

Recorded 2026-10-10 from `results/proto-entry-drain-scaling-20261012-07.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/entry-drain-scaling/analysis.md](../../../experiments/proto/archive/runtime/entry-drain-scaling/analysis.md):

> The completed separate native/eBPF KVM executions in
> `results/proto-entry-drain-scaling-20261012-07/` match all 13,635 observations.
> Three independently loaded copies of the same object admit: 422 BPF
> instruction slots, 2,146 total JIT bytes, 6,216 bytes of fixture storage,
> 53,431 processed instructions and 2,276 verifier states per load. All eight
> public runtime functions receive named independent successes. The processed
> limit is 1,000,000. Their complete level-two logs are each 37,985,516 bytes
> before compression. The image, compiler, runtime snapshots and actual QEMU
> commands are retained compressed; four vCPUs and 1 GiB guest RAM are used,
> with the controller pinned to CPU zero. This is the existing L1 image named
> in the README, with no new verifier extension or changed budget.

Recorded command/input/tool observations:

- `proto-entry-drain-scaling-20261012-07/compiler-version.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-entry-drain-scaling-20261012-07/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct 11 23:48:08 UTC 2026
- `proto-entry-drain-scaling-20261012-07/bpf-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !31, globals: !34, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-entry-drain-scaling-20261012-07/README.md.gz`: rejected by the ordinary argument checks.
- `proto-entry-drain-scaling-20261012-07/null/control.log.gz`: libbpf: prog 'scaling_entry': BPF program load failed: -EINVAL
- `proto-entry-drain-scaling-20261012-07/README.md.gz`: **Result.** All 13,635 protocol observations match the separate native run,
- `proto-entry-drain-scaling-20261012-07/README.md.gz`: with zero errors. Three copies admit at 53,431 processed instructions; the
- `proto-entry-drain-scaling-20261012-07/analysis.md.gz`: final `-07/null/` is rejected as `arg#0 is expected to be non-NULL`, before
- `proto-entry-drain-scaling-20261012-07/analysis.md.gz`: loads. No missing result becomes a rejection or an executed comparison.
- `proto-entry-drain-scaling-20261012-07/analysis.md.gz`: The [summary CSV](measurements.csv) reports medians of the three loaded-copy

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 80 regular files and read 49 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-entry-drain-scaling-20261012-07/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-drain-scaling-20261012-07/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-drain-scaling-20261012-07/compiled/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-drain-scaling-20261012-07/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-drain-scaling-20261012-07/null/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-drain-scaling-20261012-07/null/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-drain-scaling-20261012-07/null/timings.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-drain-scaling-20261012-07/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

11 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-entry-drain-scaling-20261012-07.tar.gz.001.csv](proto-entry-drain-scaling-20261012-07.tar.gz.001.csv).
