# proto-bitmap-word-loop-20261011.tar.gz

Recorded 2026-10-10 from `results/proto-bitmap-word-loop-20261011.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/bitmap-word-loop/README.md](../../../experiments/proto/archive/loops/bitmap-word-loop/README.md):

> Analysis, admission, loop shapes,
> BTF linkage, attempts, guest,
> saved WK row. Raw: `results/proto-bitmap-word-loop-20261011/`;
> `retry/` contains the one KVM run. Failed host construction remains compressed.
> The existing caller-bound lesson
> and exit-PHI lesson are updated.

Recorded command/input/tool observations:

- `proto-bitmap-word-loop-20261011/3-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-bitmap-word-loop-20261011/4-ir.log.gz`: !11 = distinct !DICompileUnit(language: DW_LANG_C11, file: !12, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `proto-bitmap-word-loop-20261011/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-bitmap-word-loop-20261011/5-unfold.log.gz`: unfold: /usr/lib/llvm-18/include/llvm/IR/Instructions.h:2807: void llvm::PHINode::setIncomingValue(unsigned int, Value *): Assertion `V && "PHI node got a null value!"' failed.
- `proto-bitmap-word-loop-20261011/publication-analysis.md.gz`: One stock KVM guest made six load attempts: three admitted and three rejected.
- `proto-bitmap-word-loop-20261011/publication-analysis.md.gz`: # A bounded extent admitted the unchanged core bitmap scan
- `proto-bitmap-word-loop-20261011/0-shape.log.gz`: global,unbounded,97
- `proto-bitmap-word-loop-20261011/lesson-before-checkpoint-exit-phi.md.gz`: The [2026-10-05 unified loop record](../history/toolchain-before-end-state/p-loop-native-entries/UNIFIED.md) reports that the first loop-enabled cohort compiled 776 roots: `folio_batch_move_lru` and `folios_put_refs` regressed to invalid LLVM modules. `SplitEdge` created LCSSA PHIs in iterator cleanup, and the added exhaustion edge had no incoming value. Supplying the original latch's last-iteration value restored both objects. The final combined comparison was 778 to 779 compiled; its sole new object came from the separate [DIV scratch fix](static-helper-scratch-allocation.md). No cohort admission or running gain was measured. Nati
- `proto-bitmap-word-loop-20261011/lesson-before-checkpoint-exit-phi.md.gz`: Leaving the source loop unchanged avoids the defect but retains its stock proof-work failure. Completing PHIs with the source's last-iteration value requires CFG/SSA analysis and preserves the original exit result; inventing zero would make valid IR with wrong behavior. Bounded iterators add setup/cleanup work, whose cost must be measured. This is generic C++ compiler work fitting [Design P2/P3/P4](../design.md), with stock budgets unchanged.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 206 regular files and read 134 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-bitmap-word-loop-20261011/2-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-bitmap-word-loop-20261011/5-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-bitmap-word-loop-20261011/publication-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-bitmap-word-loop-20261011/publication-attempts.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-bitmap-word-loop-20261011/0-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-bitmap-word-loop-20261011/publication-guest.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-bitmap-word-loop-20261011/3-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-bitmap-word-loop-20261011/1-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

9 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-bitmap-word-loop-20261011.tar.gz.001.csv](proto-bitmap-word-loop-20261011.tar.gz.001.csv).
