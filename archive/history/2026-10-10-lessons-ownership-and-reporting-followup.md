# Ownership and reporting lessons, 2026-10-10

The [small CSV extract](2026-10-10-lessons-ownership-and-reporting-followup.csv) records retained check counts from `results/lessons-ownership-review-20261010/checks.log.gz`. Extraction on 2026-10-10 adds the data record required by CONTRIBUTING.md; it changes no earlier scope or execution claim. The compressed raw log and source inventory remain retained.

This continues [the registration/storage review](2026-10-10-lessons-registration-and-storage-followup.md) from `92a1b225` through source [aed5879e4ae13df4af505af0f75903d07ce84582](https://github.com/eunomia-bpf/ebpfos/commit/aed5879e4ae13df4af505af0f75903d07ce84582). H1 owns [history through September](before-2026-10-problems.md), H2 owns [October 1–6](2026-10-01-to-06-problems.md), and LS owns this continuation of [October 6–10](2026-10-06-to-now-problems.md) and the shared index. Later source findings are outside this fixed review; their index entries remain preserved.

## Review performed

Rechecked shared Git status first and reread CONTRIBUTING.md, design.md, implementation.md and lessons.md. Reviewed the **34 intervening commits**, their current compiler and prototype changes, and changes to the era collections. The parent chronology through the boundary contains **4,962 commits**, including **1,904 dated October 6 or later**. Current compilation, verifier, switching, measurement and infrastructure findings were completed first; H1/H2 continue the earlier individual records.

The in-place Git scan covered **830 history files**, including **438 Markdown records**, **30 idiom files** and all **44 design-file revisions**. It read **71,377,001 bytes**, including the design snapshots, expanding compressed text in memory. No idiom or design-file revision occurs in this delta. The new history records preserve the full mask-placement and robust-owner-relocation reports, alongside the preceding review. The era collections add earlier recurrences; they do not change the current architecture.

The [first full review](2026-10-10-lessons-review.md), [its continuation](2026-10-10-lessons-review-continuation.md), [ordered review](2026-10-10-lessons-end-state-review.md), [current continuation](2026-10-10-lessons-current-continuation.md), [era collection](2026-10-06-to-now-problems.md), [current-era follow-up](2026-10-10-lessons-current-era-followup.md), [entry/proof review](2026-10-10-lessons-entry-and-proof-followup.md) and registration/storage review retain the complete-review coverage of the original lessons, stopped workstreams and design pivots. These inventory counts describe reviewed source scope, not execution or correctness.

This workstream ran documentation checks and read retained evidence; it reran no compiler, verifier, KVM or workload control. Canonical IR, BTF and images were read in place and never copied. Canonical stock #10 BPF loop fixtures and dirty #63 native robust-futex controls keep their distinct identities. Inferred mechanisms and prospective alternatives remain distinguished from measured results.

## Two further traps, one file each

These findings were separated from broader notes. Each has the problem, dated evidence, cause, semantic/verifier/performance/effort/design trade-offs, decision and rule location, early recognition and related lessons.

| Kind | Lesson | Evidence and limit |
| --- | --- | --- |
| Compilation and lifting | [Read-only local address merges](../lessons/read-only-merge-local-effects.md) | [ae8123cf](https://github.com/eunomia-bpf/ebpfos/commit/ae8123cf) corrects two local stores previously classified as callback effects; 65 other hub rows and all 804 core rows stay unchanged. No storage fact is assigned to foreign alternatives; no stock or KVM gain. |
| Infrastructure | [IR definition order](../lessons/ir-function-order-reporting.md) | [b83df693](https://github.com/eunomia-bpf/ebpfos/commit/b83df693) corrects phi-width reporting by selecting the named recurrence from saved IR. Original report retained; guest programs and measurements unchanged. |

## Seven existing records completed

Each previously short record now contains all requested sections. Failed attempts and limits remain evidence.

| Kind | Lesson | Evidence and result |
| --- | --- | --- |
| Compilation and lifting | [Complete-copy ABI precedence](../lessons/copy-reader-abi-precedence.md) | [9d4e5e8a](https://github.com/eunomia-bpf/ebpfos/commit/9d4e5e8a): early address preparation erased the original complete-copy graph. Preserving its interface restores the actual 72-byte Linux body; stock admission and 512 separate native comparisons pass. Whole-image delta pending. |
| Verification model | [Mask placement across calls](../lessons/px2-loop-mask-call-placement.md) | [28c713f3](https://github.com/eunomia-bpf/ebpfos/commit/28c713f3): eight loads and 32,768 comparisons pass, but moving the mask increases static proof work and adds an argument; globals stay unchanged. One fewer JIT byte is no speed measurement. |
| Verification model | [Local counter width](../lessons/px2-loop-counter-width.md) | [b83df693](https://github.com/eunomia-bpf/ebpfos/commit/b83df693): eight loads and 32,768 comparisons pass; proven 32-bit local arithmetic saves four JIT bytes while verifier work and BPF slots stay unchanged. No general Linux narrowing rule. |
| Components and switching | [Robust owner-exit registration](../lessons/robust-futex-exit-state.md#px1-robust-futex-exit-registration) | [0155fd67](https://github.com/eunomia-bpf/ebpfos/commit/0155fd67): 32 native cases distinguish owner-exit lists, waiter keys and saved pointers. Moving both registrations still leaves the suspended caller's old pointer. No compiled migration. |
| Components and switching | [Pending robust operation roots](../lessons/robust-futex-exit-state.md#px1-robust-futex-pending-state) | [e58da3b6](https://github.com/eunomia-bpf/ebpfos/commit/e58da3b6): corrected 36-case native run shows an unlinked pending root, and a stale pending pointer updates old storage despite successful replacement wake delivery. Earlier oracle failure retained. |
| Infrastructure | [Guest memory without host OOM](../lessons/guest-memory-without-host-oom.md) | [859b66b0](https://github.com/eunomia-bpf/ebpfos/commit/859b66b0): guest panic and missing completion despite QEMU exit zero; host OOM counter unchanged. Preparation is complete, but missing verdicts await individual retries. |
| Infrastructure | [Process-command self-match](../lessons/process-command-text-self-match.md) | [9d4e5e8a](https://github.com/eunomia-bpf/ebpfos/commit/9d4e5e8a): argument matching selected its own shell, causing signal 15/exit 143. Executable filtering repairs diagnostic cleanup; the interrupted command supplies no verdict. |

## Recurrences and current scope

Three existing records keep source notes without duplicate trap files. [Source census authority](../lessons/source-census-authority.md) links the distinct local-merge correction without treating visible APIC users as exclusive ownership. [Protocol-phase state](../lessons/protocol-oracle-phase-state.md) records the robust-pending oracle's invalid equality between an earlier resumed read and post-exit words: the failed value was not printed, and corrected observations include both held and dead values. [Guest-output attribution](../lessons/interleaved-serial-records.md) records exact recovery of U's printk-split archive with gzip CRC and expected members, preserving raw serial.

At the source boundary [WK status](https://github.com/eunomia-bpf/ebpfos/blob/aed5879e/experiments/wk-whole-kernel/STATUS.md) retains completed `212020` at **2,829 own-body admissions / 2,602 closure-complete**, with no per-rule attribution. Active `001808` has **13,851 compiled original bodies**, down 42; the complete stock/closure delta remains pending. Preparation's 14,077 compiled original/auxiliary bodies and 14,004 load candidates are separate denominators. The focused copy recovery and bounded loops do not substitute for the full batch, compiled switching, all-eBPF boot or BusyBox execution.

## Checks and delivery

Documentation checks pass for all six requested sections, dates and evidence in **309 reviewed records**; unique index entries and summaries; every lesson present at the source boundary; local links/anchors; and parent commits/exact historical paths. Live H1/H2 entries participate in index/link checks without claiming their full section review here. The source-membership check caught the counter-width file missing from the index; its individual line was added. Compressed inventory and check output live under `results/lessons-ownership-review-20261010/`.

The index is edited by individual literal patches, preserving other workstreams' lines; its former writer remains removed. Small verified steps stage explicit paths, commit on main and push normally. Foreign product edits remain untouched. These are documentation checks, not new product or execution tests.
