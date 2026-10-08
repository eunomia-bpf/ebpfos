# BusyBox kernel: whole-image measurement

**WK stock-admitted 989/20,965 (4.72%);
closure-complete 989/20,965 (4.72%)
over the batch's recorded graph.** All-eBPF boot/BusyBox untested.
Current run preserves shared-state visibility; the prior private-global baseline and multiple compiler changes prevent per-rule attribution.


| Metric | Current full batch |
| --- | ---: |
| Original IR functions measured / compiled | 20,965 / 13,778 |
| Stock-admitted / closure-complete | 989 / 989 |
| Auxiliary measured / compiled / admitted | 183 / 156 / 5 |
| Common-core measured / compiled / admitted / closure-complete (of 2126) | 2124 / 1045 / 12 / 12 |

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
| libbpf_failure | 9,629 | unresolved_symbol: 9,629 |
| codegen | 7,187 | —: 7,187 |
| verifier_failure | 3,117 | pointer_provenance: 774 |
| not_global | 26 | global_linkage: 26 |
| link_failure | 17 | linked_optimize: 13 |

Stock loads need compiled callee bodies. Link/libbpf failures are separate from
stock rejections; class names are diagnostic clusters, not idiom proofs.
Admission requires successful named global-root prototype verification.
No load-test entry is executed; source execution equivalence remains untested.

## Core and closure join

[CORE.md](CORE.md) ranks 2,126 common dependency image functions.
Coverage conjoins current admissions over every reachable member, including
auxiliaries and cycles; missing bodies and open targets block callers.
WK/M2 closure count agreement: True. Historical fixtures add no coverage.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| M2 results join; no compiler change | 0 | Report arithmetic / saved KVM verdict comparison; no new execution |
| Whole-batch change | 725 gained, 127 lost; net +598. No per-rule attribution. | Owner's representative native/BPF KVM test required |

Raw WK rows/graph/KVM logs:`results/wk-20261008T002802Z`; M2 join:`results/m2-wk-current-join-20261008.tar.gz`.
Rerun:`python3 experiments/m2-busybox-set/join_wk.py --run results/wk-20261008T002802Z --out results/m2-wk-current-join-20261008 --publish`.
[Historical fixture results](../../docs/history/m2-closure-measurement-rounds.md)
are excluded. [IDIOMS.md](IDIOMS.md) is frozen. [Switching](../../docs/idioms/component-switching.md)
remains obligations only; P10/VIEWS/model extensions are deferred under the
[current phase](../../docs/implementation.md#current-phase-whole-image-batch-failures-fixed-by-cluster).
