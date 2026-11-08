# Alternatives spanning an exception entry (2026-10-03)

The pre-P section pass now selects a single `alt_instr` replacement inside
an outer exception-table entry whose `from` and `to` fields refer to labels
`1` and `2`. It rebuilds those labels around the selected instruction and
keeps the original `__ex_table` entry, including its fixup type. This is
variant selection, not fault-operation lowering; P still owns the selected
instruction and the remaining exception behavior.

The pinned whole-image inventory contains 242 instances of this shape.
The four-vCPU feature vector selects `call rep_movs_alternative` at 231
`rep movsb` sites because FSRM is absent. The 11 `rep stosb` sites use an
FSRS bit absent from the recorded vector and remain untouched. Extracted
`xfpregs_set` IR passed LLVM verification with the selected call, both
outer fault labels, and the type-3 exception entry. Focused tests executed
both selected variants natively and checked that their active assembly
retains the exception entry.

The full paired 999-function matching-image run used the same optimized IR,
image, feature vector, bound pairs, KOperation table, and pinned P plugin
as the preceding auxiliary-alternative run. Clang/LLVM was 18.1.3. Three
real four-vCPU KVM guest batches completed with begin/end markers.

| Run | BPF objects | Stock verifier admissions |
| --- | ---: | ---: |
| Prior auxiliary-alternative pass | 259 / 999 | 94 / 999 |
| Exception-spanning alternative pass | 260 / 999 | 94 / 999 |

The sole compile gain was `___task_rq_lock`, whose direct form inventory
contains no alternative plus exception entry; its guest load failed on
unresolved external BTF. No affected direct root gained compilation or
admission. The measured aggregate moved **+1 compiled / 0 admitted**;
the demonstrated causal movement was **0 compiled / 0 admitted**. Raw
coverage, form inventories, compiler logs, and guest verifier logs are
under `results/u-sections-20261003/canonical-exalt/`.

Synthetic-entry admission is not live compiled execution. Arena isolation
is not verification. Exception-table stores, MSR/FPU fault types, and
multi-entry FPU alternatives still need their own semantics; the pass does
not discard their entries.
