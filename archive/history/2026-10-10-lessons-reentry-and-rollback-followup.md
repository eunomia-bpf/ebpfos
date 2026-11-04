# Continuation work and externally observed rollback: lessons review

This 2026-10-10 continuation reviews source through
`fcf7e2104c2e37a6f2a39f622c22934152f74343`, following the
[split-global and effect-history review](2026-10-10-lessons-fragments-and-effects-followup.md)
whose source remains `4a8490921b650d160f30969649ec46353000a106`.
Seven individual lessons are completed, three related records updated and
two distinct traps separated into new files. A duplicate CMPXCHG lesson is
consolidated into its already indexed record and its data-analysis link repaired.
Seven index omissions are added by hand; two later producer publications are
read only for indexing at `23b75dd7f93001e388a7b72373367d1f8abd3043`.
This documentation lane runs no compiler, verifier or guest.

Raw documentation output is compressed and retained under
`results/lessons-reentry-and-rollback-review-20261010/`.
The adjacent [key CSV](2026-10-10-lessons-reentry-and-rollback-followup.csv)
records inventory, reading, publication and documentation-check counts.
This analysis and extract are pushed before any future raw retirement.
Other lanes' raw availability follows their published records; this review
deletes none of it and copies no canonical IR, BTF or image.

## Fixed-source reading and full-history coverage

The fixed-source inventory contains 7,613 parent commits, including 4,555
dated October 6 or later; 13,288 history files, including 3,512 Markdown;
32 idiom files; and 45 design revisions. Expanded history/idiom/design
size is 6,305,870,916 bytes. These are inventory counts, not a fresh claim
to read every byte. Complete earlier coverage remains in the predecessor
chain and the separate [H1](before-2026-10-reading.md) and
[H2](2026-10-01-to-06-reading.md) registers.

This continuation reads all 49 delta commit bodies, the complete prose of
21 changed data analyses comprising 159 paragraphs, and the complete era-owner,
M2-history and idiom delta patch. It inventories 79 changed history/idiom
paths. No design revision appears in the delta. It reads the complete current
design, repository rules, current lane status and index introduction, the
relevant prototype reports and lessons, the full fixed ready-stock report,
the complete six-row SC dispatch CSV and the corrected metadata/counting
control's relevant function block. Data INDEX/RETIREMENT membership and
large experiment CSVs are inventory, not newly claimed complete prose reading.

## Completed current compiler and runtime lessons

| Kind | Record | Evidence and resulting distinction |
| --- | --- | --- |
| Compilation and lifting | [Conditional CMPXCHG register writes](../lessons/cmpxchg-register-failure-retains-destination-upper-bits.md), completed | `7f873580f` retains two native AMD initializations and 144 rejected destination-upper-bit predictions. Conditional full-register writes and original operand aliases matter; original EINVAL and guest exit remain. No Intel execution, memory atomicity or BPF replacement follows. The second file describing the same failure is removed, with its data record linked here. |
| Compilation and lifting | [Named-metadata pointer iteration](../lessons/named-metadata-iterator-yields-pointer-values.md), completed; [debug intrinsics in call counts](../lessons/debug-intrinsics-are-callbase.md), new | `ae317c9d3` retains separate compilation and assertion failures. Pointer-value iteration repairs the former; excluding debug intrinsics in the narrow callable-target assertion repairs the latter. Four terminal host controls and the existing suite pass; no product effect-analysis exemption or stock gain follows. |
| Compilation and lifting | [Distinct callback field alternatives](../lessons/equal-storage-graphs-do-not-close-callback-merge.md), updated | `ae317c9d3` supplies a shared dispatcher without merging nominal identities. Every field retains its own producers and publication; an observer on either input blocks both representations. The control emits 366 BPF instructions and zero CALLX, without admission or execution. Actual firmware writers remain open. |
| Measurement | [Native continuation size and cost](../lessons/px2-native-continuation-size-and-cost.md), completed | `620f1ed99` retains 20,480 final checks, 704,016 boundaries and 5,040 samples across 48 workloads. Cheap 44-visit loops favor 16 over 40 visits per step despite more calls. Native userspace cycles do not predict BPF acceptance/JIT cost or kernel-context continuation safety. |
| Components and switching | [Rollback after pipe consumption](../lessons/px1-rollback-consumed-pipe.md), completed | `f1ea32595` restores all local fields in 72 native cases, yet 40 complete reader histories repeat bytes. Unread draining cannot retract a separate process's consumed prefix. Local snapshots, final syscall success and compensation do not establish invisible rollback or actual replacement. |
| Infrastructure | [Reader history bounds](../lessons/px1-reader-history-buffer-bound.md), completed | The same producer retains a fortified host build failure before KVM and a corrected bounded append. The post-read check did not protect the preceding destination/count arithmetic; no runtime overflow is claimed. |
| Infrastructure | [Concatenated gzip and sequential tar](../lessons/concatenated-gzip-tar-stream-reader.md), new; [recompression costs](../lessons/cached-log-recompression.md), updated | `883d2b1d8` retains the failed `r|gz` audit and corrected `gzip.GzipFile` plus `r|` readback of all 9,765 triplets. Reader clocks, complete audit clocks and partial checkpoint clocks remain distinct. The reader trap now has its own file; compression trade-offs remain in their existing file. |
| Infrastructure | [Executable modes](../lessons/cached-output-lost-executable-mode.md), updated | The repeated native-loop packaging observation is consolidated into its existing guest recurrence. The failed `/init` attempt supplies no benchmark result; unchanged benchmark bytes complete only after execute modes are restored. |
| Infrastructure | [Obsolete macro body](../lessons/macro-edit-retained-obsolete-body.md), completed; [setup fields in extracts](../lessons/extract-schema-omitted-setup-fields.md), completed | `3e9f224af` and the recovered build/execution analyses retain a failed host build separately from the corrected native run and later CSV-writer exception. Re-extraction of the same intact experiments supplies no second guest execution or missing raw bytes. |

Every completed or new lesson includes its problem, dated evidence, root cause,
design options and costs, current decision/rule location, early diagnostics and
related lessons. Current compilation, runtime, measurement and infrastructure
work takes priority; no unrelated historical workload file is expanded here.

## Other reviewed work and existing coverage

The [ready-object checkpoint](wk-runs/wk-20261010T132432Z-ready-stock-checkpoint.md)
selects 9,757 originals and eight auxiliaries; 11,208 originals lie outside that
compared cohort. Original admissions gain 34 and closures 33 with zero selected
losses against `110731`, including earlier overlapping checkpoints. These are
not additional gains to sum. Named body admission remains distinct from whole
load and complete dependency closure. The independent audit matches actual
loaded keys and 4,754 closed source-body occurrences. Entries are loaded,
never executed; multiple compiler changes prevent per-rule attribution and
the whole-image `132432` result is pending at this fixed source.
[Partial cohorts](../lessons/partial-stock-cohort-scope.md) and
[offline reuse](../lessons/offline-cache-validity.md) already cover these limits.

V recovery retains historical fixture-table schemas, original successful and
failed comparisons, unmeasured source execution and unknown bitcode paths.
Result-projection preparation is explicitly connected to its completed archive;
structure-return preparation retains no terminal outcome at this source.
The completed global-fragment BTF result remains the previous lesson's scoped
repair, without new whole-image or source execution credit. SIMD pressure and
the earlier negation/cancellation observations recur under existing lessons.
[Result preparation](data/v-result-projections-20261010.md),
[completed archive](data/v-result-projections-20261010.tar.gz.md),
[structure-return preparation](data/v-sret-results-20261010.md).

H1 and H2 separate copied iterator arithmetic from unresolved call binding.
The configured signed-wrap mismatch is a source inference, without established
actual caller exposure or boundary execution. Their compiler-barrier review
distinguishes generator depth from a failed host map setup. H1 keeps 368 targets
and all 99 original mappings in three unrelated-topic summaries; H2 keeps
397 dated entries linking 311 lessons. M2 history preserves the complete
`110731` headline and separate partial `132432` feedback. The typed-pointer-store
rollout remains held after the admitted nullable-destination counterexample;
this review changes no memory rule, stock budget, kernel gitlink or gain.
[Iterator arithmetic](../lessons/copied-iterator-no-wrap-assumptions.md),
[barrier representation](../lessons/compiler-barrier-runtime-call.md),
[M2 history](2026-10-10-m2-busybox-set-rounds.md),
[nullable destination](../lessons/nullable-reload-is-not-a-valid-write-destination.md).

## Separate publication scope and documentation checks

The publication snapshot has 1,206 lesson files and 1,199 index lines before
seven manual additions. Five additions are fixed-source or this lane's new
records: native continuation, consumed-output rollback, reader bounds, debug
intrinsic counting and gzip streaming. Two later records are read solely for
their index summaries: [XADD output order](../lessons/xadd-sum-write-wins-over-old-value-output.md)
and [shared-pipe draining](../lessons/px1-rollback-shared-pipe-drain.md).
Their experiments and later compiler work are outside the 49-commit review.
Concurrent lines are preserved; no index generator is used or restored.

Checks cover completed structures and dated evidence, unique grouped index
entries, surviving fixed-source and publication membership, local links/anchors,
and real referenced Git commits/paths. Removed documents retain historical
availability checks, rather than a claim of live presence. Foreign dirty
documents are checked at the publication revision when needed. The adjacent
CSV records exact counts; these are documentation checks, not product or
guest tests. Compressed review files are decoded for integrity and the CSV
remains below 1 MB. [AGENTS.md](../../AGENTS.md) owns the existing publication
and shared-checkout rules; the removed index-writing helper stays absent.

Validation covers 744 complete structures and all 1,206 publication targets;
all 1,201 surviving fixed-source lesson files are indexed once. The consolidated
CMPXCHG duplicate is the one removed fixed-source file. Four earlier removed
structure records are checked at historical revisions, and two missing historical
raw paths are recorded without asserting live availability. Eight compressed
review files are integrity-decoded; final link/Git counts and compressed byte
totals are in the adjacent CSV.
