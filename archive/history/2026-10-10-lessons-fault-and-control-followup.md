# Fault and control lessons, 2026-10-10

This continues [the effects/observation review](2026-10-10-lessons-effects-and-observation-followup.md) from `0da8e37c` through source [cd117a69816f0e30dbb3a3c31a82bc7a4ceddc7a](https://github.com/eunomia-bpf/ebpfos/commit/cd117a69816f0e30dbb3a3c31a82bc7a4ceddc7a). H1 owns [history through September](before-2026-10-problems.md), H2 owns [October 1–6](2026-10-01-to-06-problems.md), and LS owns this continuation of [October 6–10](2026-10-06-to-now-problems.md) and the shared index. Later source findings remain outside this fixed review, even when their index entries are present.

## Review performed

Rechecked Git status first and reread CONTRIBUTING.md, design.md, implementation.md and the lesson index. Reviewed **76 intervening commits**, including the previous review's delivery, compiler and prototype controls, report condensation and historical data extraction. The full parent chronology through the boundary contains **5,079 commits**, including **2,021 dated October 6 or later**. Current compilation, verification and switching findings were completed before current reporting/infrastructure records; earlier workload records remain H1/H2's individual lessons.

The in-place Git scan revisited **1,555 history files**, including **750 Markdown records**, **30 idiom files** and all **44 design-file revisions**. It read **203,636,876 bytes**, including design snapshots, expanding compressed text in memory. There are **737 changed history/idiom paths**, mostly the data workstream's analyses and CSV extracts of older runs. No design revision occurs in the delta; the changed [table idiom](../idioms/constant-tables.md) adds exact immutable scalar-field selection alongside the earlier address/stride analysis. Inventory counts describe review scope, rather than compiler or execution coverage.

The preceding report chain retains review of the initial operator lessons, stopped workstreams, complete earlier chronology and design pivots. New retained histories include likelihood, pairing, robust-list order, untrusted faults, signed faults, and the accumulated WK, M2, SC, U, V and assembly reports. Condensing current status pages does not remove their retained technical evidence or restore earlier pilot recipes.

This workstream performed source reading and documentation checks only. It reran no compiler, verifier, KVM or workload experiment, copied no canonical IR/BTF/image and deleted no raw output. Stock #10 loop fixtures and dirty #63 native/fault controls remain distinct images; native carriers are diagnostics. Individual lessons identify inferred mechanisms and untested alternatives.

## Four further traps, one file each

| Kind | Lesson | Evidence and limit |
| --- | --- | --- |
| Compilation and lifting | [Exact immutable scalar fields](../lessons/immutable-record-field-selection.md) | [04ddaef7](https://github.com/eunomia-bpf/ebpfos/commit/04ddaef7): three reads folded, focused global admits, 4,096 varied-input KVM pairs match; 46→153 slots. No whole-image gain yet. |
| Verification model | [Zero frequency is not unreachable](../lessons/zero-weight-not-unreachable.md) | [34bd2b54](https://github.com/eunomia-bpf/ebpfos/commit/34bd2b54): each unlikely fixture executes 2,992 valid count>1 cases despite zero continuation weight. No source path was removed. |
| Measurement | [Missing unreadable-register diagnostic](../lessons/unreadable-register-diagnostic.md) | [74668b54](https://github.com/eunomia-bpf/ebpfos/commit/74668b54): recovers the actual `R0 !read_ok` EXIT failure from the frozen rejected row, retaining original and recovered fields. No admission change. |
| Measurement | [Head/tail omissions](../lessons/bounded-log-previews.md) | [cd117a69](https://github.com/eunomia-bpf/ebpfos/commit/cd117a69): full selected small logs replace middle-omitting previews; coordinate scope remains explicit. Possible loss of middle-only failures is inferred from the slicing code, rather than a claimed new guest verdict. |

Each file contains the problem, dated evidence, cause, options with semantic/verifier/performance/effort trade-offs, decision and current rule location, early recognition and related lessons. Distinct traps previously combined in likelihood and return-register notes now have separate records.

## Ten current records completed

| Kind | Lesson | Evidence and result |
| --- | --- | --- |
| Verification model | [Pairing recurrence steps](../lessons/px2-loop-pairing.md) | [e25b45d0](https://github.com/eunomia-bpf/ebpfos/commit/e25b45d0): eight loads/32,768 comparisons; less measured proof work, larger BPF/JIT code. Pure recurrence evidence permits no generic effectful-loop reorder. |
| Verification model | [Odd-step placement](../lessons/px2-paired-odd-placement.md) | [f2747aa7](https://github.com/eunomia-bpf/ebpfos/commit/f2747aa7): eight loads/32,768 comparisons; equal size but opposite static proof-cost changes for ascending/descending masks. Exact pruning cause unestablished. |
| Verification model | [SMAP before fixup](../../docs/dev/lessons/smap-before-exception-fixup.md) | [56d13791](https://github.com/eunomia-bpf/ebpfos/commit/56d13791): initial native NULL oops prevents compiled NULL execution; final kernel-range control completes 1,280 compiled calls. Address class and saved flags limit recovery. |
| Components and switching | [Bounded robust order](../lessons/robust-futex-exit-state.md#px1-robust-futex-bounded-order) | [379ec0c4](https://github.com/eunomia-bpf/ebpfos/commit/379ec0c4): 36 native cases preserve members/words while swapping which boundary lock remains held. Pending membership consumes a traversal slot. |
| Components and switching | [Timer notification invalidation](../lessons/timer-lifetime-and-deadlines.md#px1-posix-timer-pending-invalidation) | [47979988](https://github.com/eunomia-bpf/ebpfos/commit/47979988): 36 native cases; removed timer notifications become undeliverable while readiness survives until dequeue. Independent same-signal events survive. |
| Measurement | [Likelihood without changed output](../lessons/px2-loop-branch-likelihood.md) | [34bd2b54](https://github.com/eunomia-bpf/ebpfos/commit/34bd2b54): twelve loads/49,152 comparisons; hints retain IR weights but identical BPF bytes and measured proof work. No timing result. |
| Measurement | [Signed exported load modes](../lessons/signed-probe-dump-modes.md) | [0a827ae8](https://github.com/eunomia-bpf/ebpfos/commit/0a827ae8): sixteen loads/6,656 reads, 2,432 actual faults. Signed internal probe modes survive export; narrow v4 saves two slots but preserves no native fault flag. |
| Infrastructure | [Cache metadata lock](../lessons/cache-global-hash-lock.md) | [14917cb4](https://github.com/eunomia-bpf/ebpfos/commit/14917cb4): host control distinguishes independent input reads and retained digest reuse; 76 WK tests pass. Running replay retains old method; no measured image speedup. |
| Infrastructure | [Tar-stream text adapter](../lessons/streaming-tar-text-wrapper.md) | [f691ca77](https://github.com/eunomia-bpf/ebpfos/commit/f691ca77): Python 3.12 wrapper queries absent seekability before reading the CSV; decoded sequential lines repair orchestration without archive installation. |
| Infrastructure | [CSV terminators](../lessons/csv-writer-git-whitespace.md) | [47979988](https://github.com/eunomia-bpf/ebpfos/commit/47979988): explicit LF repairs 37 Git whitespace findings with identical parsed values. Valid CRLF was a publication issue. |

## Recurrences and measurement boundaries

Three related records were updated: [complete storage addresses](../lessons/constant-storage-address-chains.md) distinguishes field projection from flattening, [source fault semantics](../lessons/fault-semantics.md) retains the narrow/signed recurrence, and [defined return registers](../lessons/probe-defined-return-register.md) links the separate parser trap. The historical citation in [dependency ABI drift](../lessons/third-party-dependency-abi-drift.md) was corrected to [8bcda900](https://github.com/eunomia-bpf/ebpfos/blob/8bcda900/experiments/v-verifier/TYPE-FIELD-RECOVERY.md), where the census file actually exists, preserving the original harness revision in the cited report.

At the boundary [WK status](https://github.com/eunomia-bpf/ebpfos/blob/cd117a69/experiments/wk-whole-kernel/STATUS.md) still reports **13,851 compiled / 2,813 own-body admitted / 2,605 closure-complete**, each out of 20,965 original functions. The completed deltas remain **-42 / -16 / +3**, without per-rule attribution. [U's extracted losses](https://github.com/eunomia-bpf/ebpfos/blob/cd117a69/archive/experiments/u-imports/STATUS.md) distinguish body failures from 27 pre-body/unmeasured stops. Recovering one diagnostic changes attribution rather than these counts.

[SC](https://github.com/eunomia-bpf/ebpfos/blob/cd117a69/archive/experiments/sc-static-calls/STATUS.md) retains unknown APIC/clock updates and no immediate producer-rule closure gain. [M2's completed core graph](https://github.com/eunomia-bpf/ebpfos/blob/cd117a69/experiments/m2-busybox-set/CORE.md) has 2,051 nodes, including 1,928 image functions and 123 other nodes, reached by 14,345 of its 21,462 saved image roots. That graph denominator differs from WK's measured-function denominator. Priority, complete dependency graphs and condensed tables establish neither admission nor BusyBox execution. All-eBPF boot and compiled switching remain open.

## Data and checks

`results/lessons-fault-and-control-review-20261010/` contains compressed source inventory/chronology and documentation-check output. The adjacent [CSV extract](2026-10-10-lessons-fault-and-control-followup.csv), below 1 MB, records source counts, check counts and verdict. This result directory contains documentation diagnostics, with no compiler or guest result. Raw remains retained; the analysis and extract are committed and pushed together.

Checks pass for six requested sections, dates and evidence in **336 reviewed records**, unique index entries and one-sentence summaries, every source-boundary lesson, local links/anchors and parent commits/exact historical paths. H1/H2 and later additions participate in index/link checks without a claim that this continuation completed all their file structures. The check found and repaired the historical citation above. A later paired-counter prototype's bare index line received its summary and verification-model placement; its source work remains outside this boundary.

The index was edited with individual literal patches, preserving concurrent entries. Its former helper remains removed. Small steps stage explicit paths, commit on main and push normally; shared product changes remain untouched. Transient remote unpack/ref failures were retried normally and did not require destructive Git operations.
