# BusyBox kernel: whole-image measurement

**Stock own-body admitted 1,445/20,965 (6.89%);
closure-complete 1,377/20,965 (6.57%)
over the batch's recorded graph.** All-eBPF boot/BusyBox untested.
WK changed verification order to check the root first; this delta includes that measurement repair.


| Metric | Current full batch |
| --- | ---: |
| Original IR functions measured / compiled | 20,965 / 12,902 |
| Own-body admitted / closure-complete | 1445 / 1377 |
| Auxiliary measured / compiled / admitted | 203 / 155 / 7 |
| Common-core measured / compiled / admitted / closure-complete (of 2127) | 2125 / 716 / 14 / 13 |

Canonical: `Ubuntu LLVM version 18.1.3`, Linux `2d3e88d9f`,
stock KVM verifier with unchanged limits. IR/BTF/image remain at
`/workspaces/canonical/20261006-2d3e88d9f/`; [WK report](../wk-whole-kernel/STATUS.md).
Frozen configured image: 21,462 ELF functions (497 lack original IR);
closure-complete 1,384/21,462 (6.45%),
including auxiliaries. 20,984 image names measured; other bodies
remain unmeasured. The changed persistent ELF is not recounted.

## Main failure stages

| Failure stage | Functions | Leading class |
| --- | ---: | --- |
| libbpf_failure | 8,950 | unresolved_symbol: 8,950 |
| codegen | 5,893 | x86 inline assembly reached BPF backend: 4,522 |
| types | 2,170 | LLVM ERROR: unresolved indirect call target set before BPF code generation: 2,168 |
| verifier_failure | 1,527 | pointer_provenance: 734 |
| not_checked | 943 | load_entry: 905 |
| not_global | 23 | global_linkage: 23 |
| link_failure | 14 | linked_optimize: 13 |

Loads require compiled callees. Classes are diagnostic observations.
Stock checks a named global body even if a later callee rejects its load.
Unchecked bodies add no admission. Load entries are never executed;
source equivalence remains untested.

## Core and closure join

[CORE.md](CORE.md) tracks current dependencies; this batch uses 2,127 core functions.
Coverage conjoins all reachable source and auxiliary bodies through cycles;
missing bodies and open targets block callers.
WK/M2 closure count agreement: True. Historical fixtures add no coverage.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| M2 results join; no compiler change | 0 | Report arithmetic / saved KVM verdict comparison; no new execution |
| Saved-log attribution correction | -3 recorded bodies; -3 closures. No compiler gain. | Saved stock checks; ambiguous BTF names excluded; no new execution |

Raw WK rows/graph/KVM logs:`results/wk-20261008T014152Z`; M2 join:`results/m2-wk-attribution-20261008.tar.gz`.
Rerun:`python3 experiments/m2-busybox-set/join_wk.py --run results/wk-20261008T014152Z --out results/m2-wk-attribution-20261008 --publish`.
[Historical fixture results](../../docs/history/m2-closure-measurement-rounds.md)
are excluded. [IDIOMS.md](IDIOMS.md) is frozen. [Switching](../../docs/idioms/component-switching.md)
remains obligations only; P10/VIEWS/model extensions are deferred under the
[current phase](../../docs/implementation.md#current-phase-whole-image-batch-failures-fixed-by-cluster).
