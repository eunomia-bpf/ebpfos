# proto-folio-pte-source-bound-20261012-02.tar.gz

Recorded 2026-10-10 from `results/proto-folio-pte-source-bound-20261012-02.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/px2-verifier-log-capacity.md](../../../docs/lessons/px2-verifier-log-capacity.md):

> The October 12 PTE source-bound prototype/CSVs
> retains two 64-MiB level-two ENOSPC logs in
> `results/proto-folio-pte-source-bound-20261012-02/`, each exactly 67,108,863
> bytes. Their tails show different budget stops but do not make the saturated
> logs complete. The `-03` guest retries only those exact objects on the same
> image at level four with a one-MiB buffer: E2BIG confirms 8,193 jumps at
> 245,658 processed instructions for unrestricted code and 1,000,001 instructions
> for the full-page bound. Work/state counts match; no source entry executes
> in the retry. The already complete step/group successes and 11,232 separate
> native/JIT comparisons remain in `-02/`. No verifier budget, image or program
> is changed to address log capacity.

Recorded command/input/tool observations:

- `proto-folio-pte-source-bound-20261012-02/ir-16.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)
- `proto-folio-pte-source-bound-20261012-02/ir-16.log.gz`: !44 = distinct !DICompileUnit(language: DW_LANG_C11, file: !45, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-folio-pte-source-bound-20261012-02/ir-16.log.gz`: !51 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-folio-pte-source-bound-20261012-02/ir-16.log.gz`: !401 = !{i32 0, i32 14634, !"__SCK__tp_func_x86_fpu_xstate_check_failed", !402}
- `proto-folio-pte-source-bound-20261012-02/ir-16.log.gz`: !1202 = !{i32 0, i32 14441, !"__SCK__tp_func_bpf_xdp_link_attach_failed", !1203}
- `proto-folio-pte-source-bound-20261012-02/ir-16.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-folio-pte-source-bound-20261012-02/ir-16.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-folio-pte-source-bound-20261012-02/ir-16.log.gz`: !47 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-folio-pte-source-bound-20261012-02/analysis.md.gz`: then precisely the expected PTE prefix: successful entries plus one mismatch
- `proto-folio-pte-source-bound-20261012-02/analysis.md.gz`: 6,552, at most 31. Every pending prefix matches and preserves the result
- `proto-folio-pte-source-bound-20261012-02/analysis.md.gz`: sentinel. Completed and invalid-state controls pass; call totals include them.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 87 regular files and read 55 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-folio-pte-source-bound-20261012-02/attempts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-folio-pte-source-bound-20261012-02/coverage.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-folio-pte-source-bound-20261012-02/measurements.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-folio-pte-source-bound-20261012-02/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-folio-pte-source-bound-20261012-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-folio-pte-source-bound-20261012-02/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-folio-pte-source-bound-20261012-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-folio-pte-source-bound-20261012-02.tar.gz.001.csv](proto-folio-pte-source-bound-20261012-02.tar.gz.001.csv).
