# Read merges, pointer-loop barriers and completion delivery

This 2026-10-10 continuation reviews fixed source
[`f92017066aa8152615da341dd6edc55edebd2605`](https://github.com/eunomia-bpf/ebpfos/commit/f92017066aa8152615da341dd6edc55edebd2605)
after the [preceding nonnull/pending-state review](2026-10-10-lessons-contracts-and-pending-state-followup.md)
at `e12f6f9a`. Eight existing short lesson records receive complete problem,
dated evidence, root cause, options, decision, detection and related sections.
One existing selected-cohort lesson receives new evidence. No uncovered distinct
source-era trap required a duplicate file. Current compilation, verifier and
replacement obligations were reviewed first; index lines were edited by hand.

Raw: `results/lessons-merges-and-delivery-review-20261010/`. The adjacent
[CSV](2026-10-10-lessons-merges-and-delivery-followup.csv) records small audit
counts. Compressed inventory, full delta bodies, changed-analysis scope,
era-owner/idiom patch, publication membership and checks remain untracked and
retained. LS ran no compiler or KVM guest, copied no canonical IR/BTF/image,
changed no product code and deleted no raw. Execution claims below cite the
experiment owners' existing reports and CSVs.

## Source coverage and reading

The inventory accounts for all 7,448 parent commits from the first commit,
4,390 dated October 6 onward, 13,128 history files (3,485 Markdown), 32 idiom
files and 45 design revisions. Expanded bytes including design snapshots total
6,275,164,728. This is inventory scope, not a new whole-document reading claim.
The preceding review chain retains earlier full-history coverage. This
continuation reads all 78 new full commit bodies, 25 changed data analyses'
189 complete prose paragraphs, the complete era-owner/idiom delta patch and
M2's changed maintenance paragraph. Large data-index and retirement tables are
inventoried rather than claimed freshly read row by row. Analysis tables are
excluded from the prose-reading count. Output split across chunks was resumed.

AGENTS and current design were read in full; implementation and index sections
were read. The fixed delta changes the integer record idiom, not the design.
Whole primary readings include the integer-fragment report, three pointer-loop
reports, three native completion analyses, native BZHI report, SC read-alternative
report and three WK selected-cohort analyses. WK's live cleanup tails are later
maintenance; source-era verdicts stay bounded by the fixed cut. No fresh whole
reading of the long assembly report is claimed. Its packed-vector result is
read in the complete changed data analysis and existing vector lesson.

H1 and H2 own their historical cross-checks. Their complete changed coverage
and chronology patches retain source-inferred pointer/loop risks, actual
compiler controls and absent historical execution separately. H1 preserves
940 document paths, 1,203 original parent bodies and three unrelated-topic
summaries with all 99 mappings. H2 preserves 3,852 Markdown revisions,
2,031 parent/252 kernel bodies and 255 recovery-analysis versions. No retired
arena/donor/native executor or historical budget change is revived. Evidence:
[H1 coverage](before-2026-10-reading.md),
[unrelated mappings](before-2026-10-consolidation.csv),
[H2 coverage](2026-10-01-to-06-reading.md).

## Compilation and stock checking

| Completed lesson | Evidence and design obligation |
| --- | --- |
| [Native record padding and fragments](../lessons/native-record-padding-and-debug-slices.md) | Exact ten-byte payloads retain sixteen-byte private allocation. Complete register/debug slices preserve native values and logical linking type. Two Linux bodies emit but have no scoped original admission; six generic exports admit and 4,096 separately run native/BPF pairs match. |
| [Eight/nine-group bracket](../lessons/px2-nonnull-record-loop-admits-eight-groups.md) | Pointer-32 admits at 576,971 processed instructions; pointer-36 stops at 1,000,001 in caller address formation. Scalar forms admit at 6,283/6,619. Smaller frames do not establish lower verifier work. |
| [Remainder bounds](../lessons/px2-record-pointer-remainders-keep-verifier-work.md) | Bounds 33–35 retain the same completed counters as 32; 3,360 BPF/native checks each match. The measured group transition does not explain pruning or prove general monotonicity. |
| [Hidden nullable callee](../lessons/px2-smaller-loop-reveals-nullable-global-callee.md) | Bound-35 ordinary caller finishes before independent callee validation rejects its first nullable read at 573,082 aggregate instructions. Nonnull admits at 576,971; the failed prefix is not a cheaper completed proof. |
| [BZHI index and carry](../lessons/bzhi-index-does-not-wrap-at-register-width.md) | Native 576-pair controls distinguish byte-selected indices from masked shifts and expose 104 equal-value/different-carry pairs. Defined flags and full narrow writes remain independent requirements. |

The linked lessons cite dated commits, owner reports, raw paths and adjacent
CSVs. Integer ABI storage adds no source-object memory authority; canonical
stock load and separate test-run-capable execution images retain distinct
scope. Nested stack-array pointer OR, debug-emission and optimized-away-store
failures remain visible. Pointer-loop fixtures are C diagnostics, not automatic
Linux lowerings; failed BPF forms never execute. Matching final snapshots do
not prove intermediate effects, faults or concurrency. No runtime cycles,
pointer-chain authority, U memory-model resolution or WK gain follows.

Packed i64 SIMD state in
[6ffc41e9](https://github.com/eunomia-bpf/ebpfos/commit/6ffc41e91f68a11461ce684638b1ec53f390d4ad)
changes BLAKE2s from 78 spill slots/codegen failure to 57 slots/456-byte frame,
then stock rejects nullable-pointer arithmetic. SHA RORX grows 64 to 66 spills
and still exceeds the unchanged frame limit. Four other vector bodies retain
compilation with larger text. The separate 1,024-pair native/BPF family does
not execute those originals. Existing
[vector/frame lesson](../lessons/assembly-stack-and-vectors.md) already owns
this trap; no duplicate was added. [Data analysis and CSVs](data/p-vector-phis-20261010.tar.gz.md).

SC's [read-alternatives repair/CSV](../archive/experiments/sc-static-calls/READ-ALTERNATIVES-20261010.md),
published in
[b981a17a](https://github.com/eunomia-bpf/ebpfos/commit/b981a17a2645d64cc599bf42ca3a8f70c57065fe),
retains both actual firmware callback fields and unions their producers rather
than selecting one nominally distinct input. Compatible call prototypes remain
required; unknown inputs/writers and unavailable dispatch representations stay
open. Two existing C++ compiler controls pass; four canonical calls were queried
with no KVM or admission gain. The owner has already updated
[equal storage versus callable closure](../lessons/equal-storage-graphs-do-not-close-callback-merge.md);
LS preserves that repair rather than restating it as a new rule.

## Components and switching

Three completed files distinguish counted state from future operations:
[completion state](../lessons/px1-completion-state-transfer.md),
[saved producer](../lessons/px1-completion-old-producer.md) and
[result owner](../lessons/px1-completion-result-owner.md).
Their complete native KVM analyses retain respectively 128 cases/512 waits,
48 producer cases and 48 result-owner cases with adjacent CSVs. Boolean state
loses 36 later waits despite equal initial readiness; exact count copying
still strands all sixteen saved-pointer notifications on old storage; redirecting
only completion then delivers all notifications while leaving all sixteen
replacement payloads stale. Whole-request reload controls preserve 32 result
sets in the last fixture, under its explicit stable-selection assumptions.

Each diagnostic retains objects/code. The first runs sequential native waits;
the latter two use controlled producer gates and join actual native workers.
No sleeping waiter migration, arbitrary old-frame
rewriting, concurrent publication race, rollback, reclamation, generated BTF
migration or compiled eBPF protocol is established. Instrumented copy/wait
intervals supply no ordinary-call or general switching cost. P4/P5 in
[design](../../docs/design.md) owns abstract state, effects and whole-call preservation;
the lessons add no transitional native coexistence mechanism.

## Measurement and infrastructure

[Selected stock scope](../lessons/partial-stock-cohort-scope.md) now separates
two new nonleaf root admissions from one complete root closure: a real callee
loop rejection keeps the other closure open. Five selected members total
5 compiled / 4 admitted / 3 complete. The twelve changed, previously non-admitted
leaf cohort has four successes, five rejections and three unchecked bodies;
two named body successes survive unsuccessful ENOSPC whole-load returns.
The separate changed, formerly admitted cohort retains all four admissions and
closures. It can detect losses within those four leaves, not elsewhere.
[Nonleaf](wk-runs/wk-20261010T132432Z-early-closed-nonleaf.md),
[changed leaves](wk-runs/wk-20261010T132432Z-early-changed-leaves.md),
[regression leaves](wk-runs/wk-20261010T132432Z-early-regression-leaves.md).

The selected 32.120803/32.510685/14.344307-second clocks exclude parent build,
full compilation and remaining preparations. Multiple artifacts changed, no
entry executes and the changed-plugin replay/full stock delta remains pending.
The completed headline remains WK `110731`; the selected clocks do not replace
the last whole-image 35.10-minute one-plugin measurement. Actual bodies/callees,
named verdicts, cache keys and raw triplets are read back, not substituted with
placeholder bodies. Publication precedes cleanup; parent objects and compressed
evidence remain protected in the cited analyses.

Changed data reviews also keep headerless source-defined columns, unescaped
assembly text, differing historical stage recipes, interrupt/retry attempts,
preparation-only snapshots and canonical versus test-run images separate.
The source-resolved indexed-GS, locked-bit and module-source raw retirements
retain published analyses/CSVs; no rerun or current-image gain is inferred.
Existing table, log, identity, path-base and failure-propagation lessons own
these recurrences, avoiding duplicate traps.

## Manual index and checks

Publication membership freezes independently at
[`0a2a2bb178847882c476819662ac75593bfa42b2`](https://github.com/eunomia-bpf/ebpfos/commit/0a2a2bb178847882c476819662ac75593bfa42b2).
Its eight missing entries are restored individually by hand. Four are completed
source-era lessons above; four later publications are read only for indexing:
[BEXTR](../lessons/bextr-start-clipping-and-cleared-carry.md),
[per-message printk limit](../lessons/printk-record-limit-truncates-case-fields.md),
[concurrent raw removal](../lessons/concurrent-raw-removal-during-inventory.md) and
[static-pointer work/state trade-off](../lessons/px2-static-pointer-dispatch-work-and-states-diverge.md).
Their later experiments and short structures are not promoted into this fixed
source review. BZHI's former BEXTR appendix now links the distinct owner file;
no separate start/length trap is lost. Concurrent lines and dirty files remain
preserved. The index generator remains absent.

Checks validate complete reviewed sections, dates/evidence, unique index lines,
surviving source/publication membership, local links/anchors and historical Git
targets. Foreign dirty documents are checked at the named publication, and
later pending entries stay outside its link scope. Removed historical documents
are checked in Git; missing raw is not claimed available. The adjacent CSV
records counts and compressed bytes; every retained gzip is decoded. These
are documentation checks only. Analysis and CSV are pushed before any possible
raw deletion; all LS raw remains retained.

The first documentation check found the report's CSV link before that extract
had been written. Writing its actual inventory rows before checking, then
completing the check/extract, resolves this publication-order diagnostic. The
retained check observation records it; no compiler or guest result changed.

The final checks cover 721 complete structures and 1,182 named publication
targets, including 1,176 fixed-source lesson files. Four older reviewed
structures are checked historically; two absent historical raw links are not
claimed retained. The CSV contains 35 data rows below 1 MB, and all nine
compressed audit files decode. Later pending index lines remain preserved
outside the named publication's link scope.
