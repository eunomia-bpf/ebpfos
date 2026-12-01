# Current-era entry, proof and restart lessons, 2026-10-10

The [small CSV extract](2026-10-10-lessons-entry-and-proof-followup.csv) records retained check counts from `results/lessons-entry-proof-review-20261010/checks.log.gz`. Extraction on 2026-10-10 adds the data record required by AGENTS.md; it changes no earlier scope or execution claim. The compressed raw log and source inventory remain retained.

This continues [the preceding current-era review](2026-10-10-lessons-current-era-followup.md)
from `e9c50b04` through
[051ba581cadc446ceca5daac7c5df0d286ae968b](https://github.com/eunomia-bpf/ebpfos/commit/051ba581cadc446ceca5daac7c5df0d286ae968b).
H1 owns [history through September](before-2026-10-problems.md), H2 owns
[October 1–6](2026-10-01-to-06-problems.md), and LS owns this continuation
of [October 6–10](2026-10-06-to-now-problems.md) plus the shared index.
Later source findings remain outside this fixed review boundary even when
their lessons are preserved in [the index](../../docs/dev/lessons.md).

## Review performed

Rechecked Git status first, reread AGENTS.md, design.md, implementation.md
and lessons.md, then reviewed the **37 intervening commits**, their
corrective diffs and prototype/results descriptions. The complete parent
chronology through the boundary contains **4,880 commits**, including
**1,822 dated October 6 or later**. Current compiler, verifier and runtime
obligations were completed before unrelated historical workload records.

The in-place Git corpus scan covered **818 history files**, including
**426 Markdown records**, and **30 idiom files**: **70,653,599 bytes** after
expanding compressed text in memory. All **44 design-file changes** were
revisited, including the predecessor of the deletion revision; none occurs
in this delta. The [first project review](2026-10-10-lessons-review.md),
[second pass](2026-10-10-lessons-review-continuation.md),
[ordered review](2026-10-10-lessons-end-state-review.md),
[earlier continuation](2026-10-10-lessons-current-continuation.md),
[era collection](2026-10-06-to-now-problems.md) and preceding follow-up
retain the complete chronology, design pivots and stopped-lane coverage.
Inventory counts describe review scope, not proof that the compiler works.

This lane ran documentation checks only, without rerunning a compiler,
verifier, KVM or application control. No canonical IR, BTF or image was
copied. Individual records attribute execution to the source commits and
their actual images; the dirty prototype #63 image is not silently called
the canonical stock #10 image. Host-only candidate results, accepted and
executed controls, rejected objects and incomplete whole-image verdicts
remain distinct. Inferred causes and prospective designs are labelled.

## Further traps separated into individual files

Three new files separate distinct problems from broader notes. Each has
the problem, dated evidence, root cause, alternatives and their semantic,
stock-verifier, performance, effort and architecture trade-offs, decision
and existing rule location, early recognition and related lessons.

| Kind | Lesson | Evidence and limit |
| --- | --- | --- |
| Components and switching | [Guarded entry skips required work](../lessons/recursion-guard-skipped-work.md) | [c5596337](https://github.com/eunomia-bpf/ebpfos/commit/c5596337): 17 of 2,176 timer attempts executed; 2,159 misses protected storage. Distinct instances delivered 2,058, a bounded control rather than a general OS-entry solution. |
| Measurement | [Corrupted entry-kind accounting](../lessons/entry-kind-spill-accounting.md) | Same experiment: independent 100,000 task/2,119 timer attempts became 97,885/4,234 reported calls. JIT spills and count differences support the inferred misclassification of 2,115 outer calls, not 2,115 actual timer failures. |
| Measurement | [Stale expected admission gain](../lessons/current-baseline-before-candidate.md) | [83770964](https://github.com/eunomia-bpf/ebpfos/commit/83770964): the original byte export already admitted under the current baseline; the dense storage-view candidate had 1,112 host pairs only and was withheld without KVM execution or new admission credit. |

## Six current records completed

Existing short prototype findings now have every requested section. Their
failed setup/control attempts and bounded scopes remain alongside successes.

| Kind | Lesson | Evidence and result |
| --- | --- | --- |
| Verification model | [Private-stack entry contract](../lessons/private-stack-entry-guard.md) | [c5596337](https://github.com/eunomia-bpf/ebpfos/commit/c5596337): each instance admitted at 99 instructions/433 JIT bytes/1,181 processed instructions. Exact JIT uses per-program, per-CPU storage; an invalid native guard bypass is not a verifier defect. NMI and general recursion remain open. |
| Verification model | [Caller bounds lost at global verification](../lessons/px2-global-loop-caller-bounds.md) | [54832f2f](https://github.com/eunomia-bpf/ebpfos/commit/54832f2f): masked static/global loop bytes match, but the global reaches 1,000,001 processed instructions. Four accepted controls match 8,192 oracle cases; inserting their source guard/mask into arbitrary Linux would change behavior. |
| Components and switching | [Restart reads changed mappings](../lessons/futex-address-and-wait-state.md#px1-futex-restart-mapping-state) | [8ac0566a](https://github.com/eunomia-bpf/ebpfos/commit/8ac0566a): all six unmapped/no-stop waits expire normally, while stop/continue returns EFAULT for unmapped storage and EAGAIN for changed values. Native-only observation; no migration or eBPF restart algorithm. |
| Measurement | [Repeated callee proof work](../lessons/px2-repeated-loop-proof-work.md) | [9af44287](https://github.com/eunomia-bpf/ebpfos/commit/9af44287): one identical emitted callee per object; 128 static/global call sites use 42,804/1,093 processed instructions, with equal pair code sizes and 20,480 matching oracle results overall. These are proof-work counts, not cycle timings or a universal growth law. |
| Infrastructure | [Original narrow diagnostic arguments](../lessons/narrow-scalar-differential-driver.md) | [83770964](https://github.com/eunomia-bpf/ebpfos/commit/83770964): the i32/i64 eligibility filter refused an original i8 export before guests ran. Widths 1–64 now use its exact LLVM argument type; 4,096 original baseline KVM pairs cover all byte values with six words matching. |
| Infrastructure | [Configured tracepoint suffix](../lessons/bare-tracepoint-name-suffix.md) | [c5596337](https://github.com/eunomia-bpf/ebpfos/commit/c5596337): the first native build failed before KVM. Header-derived `_tp` call/attach names reached the actual trace entry; this is a configured-header fact, not a product matcher rule. |

## Recurrences and open obligations

The existing [partial checkpoint lesson](../lessons/partial-stock-cohort-scope.md)
now places the dated ready-stock event under evidence, separate from its
root cause. [9c63f046](https://github.com/eunomia-bpf/ebpfos/commit/9c63f046)
records 1,854 admitted originals out of 7,810 prepared originals, with
12 gains/14 losses on that same-name cohort. Nine losses have own-body
stops and five are unmeasured; seven auxiliary loads have six successes.
Thirty-five saturated logs remain uncached. Its raw-only ID/scope recovery
and stop before duplicate load groups repeat [prepared inventory](../lessons/px2-prepared-inventory.md)
and [duplicate batches](../../docs/dev/lessons/duplicate-image-batches.md), without a new
whole-image result. Interrupted checks remain unmeasured.

The private-stack and caller-bound controls repeat
[log-capacity failures](../lessons/px2-verifier-log-capacity.md), including
ENOSPC on a 99-instruction entry and saturation of 32-MiB rejection logs.
Changing buffer capacity or using statistics-only diagnostics changed no
program proof budget. Statistics do not recover missing named checks.
The futex control repeats [interleaved serial records](../lessons/interleaved-serial-records.md);
only an exact known notice is removed from its parsing view, with raw
output unchanged and every outlier retained.

The preserved [assembly carry report](2026-10-10-p-asm-files-rounds.md#carry-batch-report-before-condensation)
repeats the earlier distinction between four newly compiled bodies, zero
scoped admissions and a successful instruction-family differential. Its
matching L1 descriptor/image differs from canonical BTF; it adds no new
canonical headline gain. H1/H2's new retrospective lessons on callbacks,
metadata, retained bodies and historical workloads remain in the index;
their earlier native-route evidence does not become current admission credit.

At this source boundary the [WK report](https://github.com/eunomia-bpf/ebpfos/blob/051ba581/experiments/wk-whole-kernel/STATUS.md)
still separates completed `212020` (**2,829 own-body / 2,602 closure-complete**)
from active preparation and partial feedback. The completed +20 is
21 gains and one unmeasured loss, with no single-rule attribution. Active
compilation is down 42 (17 gains/59 losses), including eight previously
admitted and five previously closed bodies that no longer compile.
Typed memory, actual closures, full stock admission, compiled switching,
all-eBPF boot and BusyBox execution remain open. The design is not changed.

## Checks and shared-index handling

The index was edited with literal individual-line patches only. All files
at the frozen source boundary remain indexed; concurrent entries are kept,
with summaries and group corrections when needed. The old index helper
remains removed. Later branch-call and futex-bitset findings are indexed
without claiming their experiments within this frozen review.

Checks pass for all required sections, dates and evidence in **287 reviewed
records**, unique index entries/summaries, source-boundary membership,
local document links/anchors and cited parent commits/exact Git paths.
H1/H2's later files are included in index/link checks, without claiming
their full section review here. Read-only check output and source inventory
are compressed under `results/lessons-entry-proof-review-20261010/`.
Small verified steps stage explicit paths, commit on main and push normally;
foreign product changes are preserved. These are documentation checks,
not compiler tests or safety proofs.
