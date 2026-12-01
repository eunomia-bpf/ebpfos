# Registration, storage and proof lessons, 2026-10-10

The [small CSV extract](2026-10-10-lessons-registration-and-storage-followup.csv) records retained check counts from `results/lessons-registration-review-20261010/checks.log.gz`. Extraction on 2026-10-10 adds the data record required by CONTRIBUTING.md; it changes no earlier scope or execution claim. The compressed raw log and source inventory remain retained.

This continues [the entry/proof review](2026-10-10-lessons-entry-and-proof-followup.md)
from `051ba581` through
[92a1b225a69df47f34a18c7cfe9fd1e436329d6f](https://github.com/eunomia-bpf/ebpfos/commit/92a1b225a69df47f34a18c7cfe9fd1e436329d6f).
H1 owns [history through September](before-2026-10-problems.md), H2 owns
[October 1–6](2026-10-01-to-06-problems.md), and LS owns this continuation
of [October 6–10](2026-10-06-to-now-problems.md) and the shared index.
Later commits are outside this fixed review's evidence boundary; their
index entries remain preserved rather than silently counted as reviewed.

## Review performed

Rechecked shared Git status first and reread CONTRIBUTING.md, design.md,
implementation.md and lessons.md. Reviewed **48 intervening commits**,
including the preceding review's delivery, their corrective diffs and the
new prototype and archived round reports. The complete parent chronology
contains **4,928 commits**, with **1,870 dated October 6 or later**.
Current compilation, verifier, switching and measurement work came first;
H1/H2 continue the older individual records.

The in-place Git scan covered **827 history files**, including **435 Markdown
records**, and **30 idiom files**, reading **70,724,332 bytes** after expanding
compressed text in memory. Revisited all **44 design-file changes**;
none occurs in this delta. The one changed idiom is
[scalar table reads](../idioms/constant-tables.md), whose new mutable case
retains actual loads. The [first full review](2026-10-10-lessons-review.md),
[second pass](2026-10-10-lessons-review-continuation.md),
[ordered review](2026-10-10-lessons-end-state-review.md),
[prior continuation](2026-10-10-lessons-current-continuation.md),
[era collection](2026-10-06-to-now-problems.md),
[first era follow-up](2026-10-10-lessons-current-era-followup.md) and entry
review retain coverage of the original lessons, design pivots and stopped
workstreams. Inventory counts describe source scope, not execution or correctness.

This workstream ran documentation checks and read compressed evidence in place;
it reran no compiler, verifier, KVM or workload control. No canonical IR,
BTF or image was copied. Claims retain the actual compiler/image identities:
canonical stock #10 loop fixtures, dirty #63 native futex controls and the
separate Clang-built bootstrap overlay are not merged into one identity.
Inferred mechanisms, prospective alternatives and unmeasured code remain
labelled. Native carriers are diagnostics, not end-state runtime code.

## Four further traps, one file each

These files separate findings previously appended to broader notes or
missing as individual lessons. Each has the problem, dated evidence, cause,
semantic/verifier/performance/effort/design trade-offs, decision and existing
rule location, early recognition and related lessons.

| Kind | Lesson | Evidence and limit |
| --- | --- | --- |
| Compilation and lifting | [MC rule without image binding](../lessons/mc-rule-without-image-binding.md) | [895fe045](https://github.com/eunomia-bpf/ebpfos/commit/895fe045): four bodies compile with matching existing L1 descriptors; paired diagnostic outputs are identical. Two pointer exchanges still need typed storage/alignment. No scoped admission gain. |
| Compilation and lifting | [Mutable loads remain live](../lessons/mutable-table-loads-stay-live.md) | [ba7fd7ef](https://github.com/eunomia-bpf/ebpfos/commit/ba7fd7ef): original cache-mode baseline rejects; fixed body admits and matches 4,096 separate KVM pairs. Two PMU bodies emit but their admission/execution remains unmeasured. Shared storage and writes stay intact. |
| Measurement | [First emitted blocker](../lessons/first-emitted-failure-attribution.md) | [895fe045](https://github.com/eunomia-bpf/ebpfos/commit/895fe045): raw-only replay changes 349 cause labels/238 owners after a later exception had displaced an earlier GS refusal; no compiler batch rerun. |
| Infrastructure | [Invalid whole-variable fragment](../lessons/debug-fragment-whole-variable.md) | [fa215f46](https://github.com/eunomia-bpf/ebpfos/commit/fa215f46): LLVM rejects a fragment covering the entire pointer; valid 32-bit partial metadata then remains unusable as a complete storage view. Host-only setup fix, no authority or admission. |

## Eight existing records completed

Each formerly short record now contains all requested sections and retains
the failed attempt or experimental limitation rather than replacing it
with a successful-control narrative.

| Kind | Lesson | Evidence and result |
| --- | --- | --- |
| Compilation and lifting | [Native string attribute removal](../lessons/native-string-attribute-removal.md) | [ba7fd7ef](https://github.com/eunomia-bpf/ebpfos/commit/ba7fd7ef): forceattrs leaves `fentry-call`; the existing normal C++ driver emits both selected bodies. Cause inferred from retained IR/assembly; diagnostic partly transcribed, no new product rule. |
| Verification model | [Bootstrap call registration](../lessons/bootstrap-btf-call-registration.md) | [71f5e770](https://github.com/eunomia-bpf/ebpfos/commit/71f5e770): BTF parses at seven stages, but identical RCU calls reject before registration; invalid ownership/scopes still reject afterward. Twenty-eight admission observations/nine executions in one real boot, not complete bootstrap. |
| Verification model | [Optimizer merged source call sites](../lessons/px2-branch-call-merging.md) | [f51b377c](https://github.com/eunomia-bpf/ebpfos/commit/f51b377c): all twelve objects have one call; 86,016 matching oracle results do not establish the intended distinct-site comparison. |
| Verification model | [Branch-selected bounds](../lessons/px2-shared-call-loop-bounds.md) | [aff2dfcb](https://github.com/eunomia-bpf/ebpfos/commit/aff2dfcb): one site/equal callee bytes, 679/381 or 668/381 static/global processed instructions versus 380/379 uniform control. All 24,576 results match; the reuse explanation is inferred, and remapping bounds changes semantics. |
| Components and switching | [Captured wake masks](../lessons/futex-address-and-wait-state.md#px1-futex-wake-bitset-state) | [ea2e11bf](https://github.com/eunomia-bpf/ebpfos/commit/ea2e11bf): default-mask recreation wakes both tasks for a mask rejected by retained/requeued registrations despite equal words/deadlines. Native-only, explicit retry after EINTR, 32 cases. |
| Components and switching | [Requeue reversal loses identity](../lessons/futex-address-and-wait-state.md#px1-futex-requeue-not-inverse) | [9da3fecf](https://github.com/eunomia-bpf/ebpfos/commit/9da3fecf): reverse one from an occupied destination swaps a resident with the moved waiter while restoring counts. Eight offsets/four policies; no Linux FIFO guarantee or compiled rollback algorithm. |
| Infrastructure | [Instruction-format member](../lessons/native-bpf-instruction-array.md) | [71f5e770](https://github.com/eunomia-bpf/ebpfos/commit/71f5e770): classic `insns` failed typed eBPF relocation binding before KVM; the carrier uses `insnsi`. Equal eight-byte instruction size was insufficient. |
| Infrastructure | [Compressed derived input](../lessons/derived-unit-compression-format.md) | [ba7fd7ef](https://github.com/eunomia-bpf/ebpfos/commit/ba7fd7ef): raw bitcode failed unconditional gzip decoding before guests. Corrected invocation supplies the actual original-body differential; canonical IR unchanged. |

## Recurrences and source scope

Four existing records retain recurring evidence with precise links rather
than adding duplicate traps: [assembly residue](../lessons/assembly-backend-residue.md)
and [debug descriptions](../lessons/debug-type-recovery.md) now link their
distinct new records; [descriptor identity](../lessons/descriptor-id-drift.md)
and [zero-gain probes](../lessons/zero-gain-probes.md) cite their current controls.

[6e1e4d20](https://github.com/eunomia-bpf/ebpfos/commit/6e1e4d20) demonstrates
the missing-descriptor distinction for existing frame-address lowering.
With matching clean L1 image #32, three core bodies emit; two scalar
observations admit/execute and two dereferences reject. Actual MOVs are in
the JIT; source-PC equality and WK admission remain unestablished. The
104 frozen RETURNADDR rows are candidates, not predicted successful gains.

[fa215f46](https://github.com/eunomia-bpf/ebpfos/commit/fa215f46) withholds
the storage-layout candidate after all 804 core rows and 67 hub/update rows
remain unchanged. Product changes were removed. It supplies no stock load,
KVM differential or target-set closure. Unlike the earlier stale-baseline
example, this measured candidate did not alter the ranked current rows;
both belong to the existing zero-gain working-loop lesson.

The history additions preserve complete bootstrap, branch-bound, selective
wake and partial-requeue reports, plus the prior global-loop, repeated-call
and restart reports. Their archive links and caller working-directory
context remain evidence, not active transitional product paths. H1/H2's
historical native-bridge, resource, callback and workload records remain
indexed without turning old repaired fixtures into current admission gains.

At this boundary [WK](https://github.com/eunomia-bpf/ebpfos/blob/92a1b225/experiments/wk-whole-kernel/STATUS.md)
still reports completed `212020` at **2,829 own-body / 2,602 closure-complete**,
with +20 (21 gains/one unmeasured loss), no per-rule attribution. Active
`001808` compilation is down 42, and its full stock/closure verdict is
pending. Ready-stock remains a selected 7,810-original checkpoint. The
mutable-read focused result does not replace those whole-image metrics.
Typed memory, complete closures, compiled switching, all-eBPF boot and
BusyBox execution remain open at the source boundary.

## Checks and delivery

Document checks pass for sections, dates and evidence in **299 reviewed
records**, unique index entries/summaries, every source-boundary lesson,
local links/anchors and parent commits/exact historical paths. Later H1/H2
entries participate in index/link checks without a claim of their complete
section review here. A guessed runner link failed the focused check and was
corrected to its actual `archive/experiments/v-verifier` path; full checks then pass.
Read-only scan metadata and check output are compressed under
`results/lessons-registration-review-20261010/`.

The index is edited by individual literal patches; its former writer stays
removed. Concurrent entries are preserved. Small verified steps stage
explicit paths, commit on main and push normally; foreign product edits are
untouched. These are documentation checks, not new product or execution tests.
