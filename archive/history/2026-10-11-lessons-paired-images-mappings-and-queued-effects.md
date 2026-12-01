# Paired images, mapping validity and queued effects

This review continues the [pointer-origin/task-frame review](2026-10-10-lessons-origins-bounds-and-task-frames-followup.md)
from `50922b86b1023a56e7b4025052d0dbfd9f30cc9c` through fixed parent source
`f41c12566fb2e14545a1268e3c6bb9eb7512fa62` (2026-10-11). The
[adjacent key CSV](2026-10-11-lessons-paired-images-mappings-and-queued-effects.csv)
lists all 36 complete parent commit bodies, the 125-path inventory scope,
16 complete changed data analyses, three complete WK reports and seven
complete primary experiment documents. M2 history, P's batch and producer
lesson updates were read as chronological deltas. Data inventory inspection
projects 29 changed run names, allocated bytes and raw statuses; it does
not claim a fresh reading of every retained-data record.

[CONTRIBUTING.md](../../CONTRIBUTING.md), the [Must read list](../../docs/dev/lessons.md#must-read),
[design](../../docs/design.md) and the current phase/workstream table were read first.
There are no product source, kernel gitlink, design or idiom changes in this
fixed interval. Earlier eras, stopped-workstream experiments and design pivots
remain inherited through [H1](before-2026-10-reading.md),
[H2](2026-10-01-to-06-reading.md) and the
[October 6–10 coverage chain](2026-10-06-to-now-problems.md).
Later concurrent publications are checked only for index membership and
belong to the next outcome review.

Current compilation and verification came first. WK publishes three
completed batches, with no test-entry execution:

| Run | Compiled | Own-body admitted | Closure-complete | Actual comparison |
|---|---:|---:|---:|---|
| [181917, stock](wk-runs/wk-20261010T181917Z.md) | 13,964 | 2,922 | 2,711 | Same stock source/image versus 162136; multiple compiler changes |
| [201109, L1](wk-runs/wk-20261010T201109Z.md) | 14,227 | 2,947 | 2,728 | Paired image/BTF change with frozen compiler artifacts/pass list |
| [222602, L1](wk-runs/wk-20261010T222602Z.md) | 14,198 | 2,958 | 2,737 | Later compiler changes on the same L1 image/BTF |

All denominators are 20,965. The paired arms compile their bindings and
bodies against each actual descriptor BTF/image rather than replaying
numeric KOperation IDs. Their configuration difference is empty; the
image delta includes other L1 changes and does not isolate the typed-store
rule. The paired CSV retains 34 gained/nine lost admissions and 18 gained/one
lost closures. The later compiler round loses 29 compilations while gaining
11 admissions and nine closures, with no admission/closure losses. Its
aggregate publication does not name those 29 lost bodies or establish a
cause; the saved complete function table remains the diagnostic source.
[Measurement scope](../lessons/measurement-identity-drift.md) and
[regressions](../lessons/regressions-before-new-rules.md) now retain these
different comparisons and trade-offs. Pre-report cache clocks are neither
complete incremental latency nor runtime speed. All-eBPF boot/BusyBox remain
untested in the [fixed-source status](https://github.com/eunomia-bpf/ebpfos/blob/f41c12566fb2e14545a1268e3c6bb9eb7512fa62/experiments/wk-whole-kernel/STATUS.md).

SC's [registration-span analysis](../archive/experiments/sc-static-calls/CORE-REGISTRATION-SPANS-20261010.md)
queries two real bodies in canonical and WK-prepared IR, preserving the
24-byte copy and eight-byte terminator as unresolved writes. An allocation
count and a separately filtered output index need their source relation;
an allocator attribute or NULL guard alone cannot supply it. Unknown
APIC/clock updates and unavailable scheduler effects remain. The existing
[static-binding lesson](../lessons/static-call-bindings.md) now compares
keeping those refusals with recovering the relation, and explains why
index masking or assumed private inputs would lose source behavior.
No compiler change, stock load, differential run or admission follows from
the query or its overlapping priority counts.

The [page-table pilot](../../experiments/proto/archive/native-abi/page-table-typed-update/analysis.md)
uses separate native mapping and landed-rule load guests. Its first
volatile-struct assignment fails before KVM; the explicit volatile field
store retry preserves full width. In 1,024 private local updates, 512
unflushed reads/stores use the old page and all 512 invalidated cases use
the new page, with both pages kept live. Seven load-only programs give
four admissions/three rejections: scalar PTE bits, including unproved PFN
zero, are not physical-page references. Context eligibility also differs
between fentry and the existing syscall invalidation service. The producer's
[mapping lesson](../lessons/page-table-type-does-not-prove-mapping.md) now
has the problem paragraph, dated commit, six sections, trade-offs and related
lessons. It distinguishes object-access checks from mapping ownership,
page lifetime and shootdown, without proposing another verifier extension.
Native window timings include restoration and calls; no compiled MM,
remote reclamation or invalidation cost is established.

The [actual timer-requeue pilot](../../experiments/proto/archive/runtime/timer-queued-work-drain/analysis.md)
passes 16 native cases after a real timer queues a sleeping work item again.
Eight cancellation cases remove the successor; eight flush cases execute
both invocations. All 24 executed work rearms are suppressed after shutdown.
Both API returns are true for different reasons; body markers and separately
sampled task fields do not prove frame completion. Code stays resident,
with no retirement or eBPF execution. The existing
[effect-retirement lesson](../lessons/effect-ledger-retirement.md) now compares
those drain choices against source-required effects and retains finite-graph,
clock and join-boundary limits. Existing join and serial-recovery records
already have producer recurrence updates; no duplicate lesson is added.

P's [withheld private-frame trial](../../experiments/p-asm-files/BATCH.md)
partitions the retained partial SHA-RORX MC unit. Private storage falls
536 to 256 bytes, pre-layout total 1,148 to 868, while spill slots rise
66 to 68 and spill storage stays 516 bytes. Both arms still fail the
512-byte backend limit. The [existing stack lesson](../lessons/assembly-stack-and-vectors.md)
retains this host-only, uncommitted-rule scope: structural compaction is
neither final allocated-frame size nor compilation/admission. No further
representation trial or guest ran in this review.

Infrastructure recurrences remain in their existing files. The recovered
[LFENCE archive](data/p-inline-lfence-20261008.tar.gz.md) distinguishes missing
headers, non-PIC relocation, generator/plugin interface failure and later
host controls. The already published
[artifact-role lesson](../lessons/generator-used-as-llvm-pass-plugin.md) now
has all six sections, date/commit evidence and design trade-offs. Its missing
binary is not reconstructed, and historical catalog packaging does not
reinstate a product generator. The
[union-alias archive](data/v-const-union-alias-20261009.tar.gz.md) preserves
baseline/candidate stale assertions, early failed BPF arms, final bounded
pairs and pre-lowering source contracts. The
[retired LK refresh](data/lk-refresh-20261005.tar.gz.md) preserves unnamed-BTF
fallback, hexadecimal address schemas, mixed image inputs and historical
native-route scope; it adds no current compiled-kernel admission.

Six older P data reports supply retrospective evidence. Their
former narrative is preserved in adjacent `analysis-history.csv`, while
new summaries keep host diagnostics separate from family guest observations
and leave missing invocations/identities unknown. Existing lessons already
cover these problems. Retirement/publication ledger statuses are storage
records, not new execution evidence; this workstream deletes no raw.

Six existing lesson files retain every original non-heading line in order;
all required sections, 142 local paths and ten anchors pass documentation
checks. Index changes are hand edits, retaining other workstreams' entries and
28 Must read records. The key CSV is LF and below 1 MB. This workstream creates
no lesson or results directory, reruns no compiler/verifier/KVM experiment,
copies no canonical IR/BTF/image and deletes no raw output. These checks
validate documentation, not source equivalence or a safety proof.
