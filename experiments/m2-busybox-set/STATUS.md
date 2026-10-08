# BusyBox kernel: whole-image measurement

**Stock own-body admitted 1,056/20,965 (5.04%);
closure-complete 989/20,965 (4.72%)
over the batch's recorded graph.** All-eBPF boot/BusyBox untested.


| Metric | Current full batch |
| --- | ---: |
| Original IR functions measured / compiled | 20,965 / 13,778 |
| Own-body admitted / closure-complete | 1056 / 989 |
| Auxiliary measured / compiled / admitted | 183 / 156 / 5 |
| Common-core measured / compiled / admitted / closure-complete (of 2126) | 2124 / 1045 / 13 / 12 |

Canonical: `Ubuntu LLVM version 18.1.3`, Linux `2d3e88d9f`,
stock KVM verifier with unchanged limits. IR/BTF/image remain at
`/workspaces/canonical/20261006-2d3e88d9f/`; [WK report](../wk-whole-kernel/STATUS.md).
The saved configured-image denominator is 21,462 ELF functions (497 lack original
IR bodies). Its measured closure-complete share, including auxiliary image bodies,
is 994/21,462 (4.63%);
20,983 image names measured. Other bodies remain unmeasured.
The changed persistent ELF is not recounted.

## Main failure stages

| Failure stage | Functions | Leading class |
| --- | ---: | --- |
| libbpf_failure | 9,628 | unresolved_symbol: 9,628 |
| codegen | 7,187 | x86 inline assembly reached BPF backend: 5,481 |
| not_checked | 1,564 | load_entry: 1,539 |
| verifier_failure | 1,487 | pointer_provenance: 705 |
| not_global | 26 | global_linkage: 26 |
| link_failure | 17 | linked_optimize: 13 |

Stock loads need compiled callee bodies. Link/libbpf failures are separate from
stock rejections; class names are diagnostic clusters, not idiom proofs.
Admission requires named global-root prototype verification. A body can pass
before a later callee rejects its load; unchecked bodies add no admission.
No load-test entry is executed; source execution equivalence remains untested.

## Core and closure join

[CORE.md](CORE.md) tracks current dependencies; this batch uses 2,126 core functions.
Coverage conjoins current admissions over every reachable member, including
auxiliaries and cycles; missing bodies and open targets block callers.
WK/M2 closure count agreement: True. Historical fixtures add no coverage.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| M2 results join; no compiler change | 0 | Report arithmetic / saved KVM verdict comparison; no new execution |
| Saved-log attribution correction | +67 recorded bodies; +0 closures. No compiler gain. | Saved stock named-body checks; no new execution |

Raw WK rows/graph/KVM logs:`results/wk-20261008T002802Z`; M2 join:`results/m2-wk-body-join-20261008.tar.gz`.
Rerun:`python3 experiments/m2-busybox-set/join_wk.py --run results/wk-20261008T002802Z --out results/m2-wk-body-join-20261008 --publish`.
[Historical fixture results](../../docs/history/m2-closure-measurement-rounds.md)
are excluded. [IDIOMS.md](IDIOMS.md) is frozen. [Switching](../../docs/idioms/component-switching.md)
remains obligations only; P10/VIEWS/model extensions are deferred under the
[current phase](../../docs/implementation.md#current-phase-whole-image-batch-failures-fixed-by-cluster).
