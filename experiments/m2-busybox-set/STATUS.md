# BusyBox kernel: whole-image measurement

**Stock own-body admitted 1,448/20,965 (6.91%);
closure-complete 1,380/20,965 (6.58%)
over the batch's recorded graph.** All-eBPF boot/BusyBox untested.
WK changed verification order to check the root first; this delta includes that measurement repair.


| Metric | Current full batch |
| --- | ---: |
| Original IR functions measured / compiled | 20,965 / 12,902 |
| Own-body admitted / closure-complete | 1448 / 1380 |
| Auxiliary measured / compiled / admitted | 203 / 155 / 7 |
| Common-core measured / compiled / admitted / closure-complete (of 2127) | 2125 / 716 / 14 / 13 |

Canonical: `Ubuntu LLVM version 18.1.3`, Linux `2d3e88d9f`,
stock KVM verifier with unchanged limits. IR/BTF/image remain at
`/workspaces/canonical/20261006-2d3e88d9f/`; [WK report](../wk-whole-kernel/STATUS.md).
Frozen configured image: 21,462 ELF functions (497 lack original IR);
closure-complete 1,387/21,462 (6.46%),
including auxiliaries. 20,984 image names measured; other bodies
remain unmeasured. The changed persistent ELF is not recounted.

## Main failure stages

| Failure stage | Functions | Leading class |
| --- | ---: | --- |
| libbpf_failure | 8,950 | unresolved_symbol: 8,950 |
| codegen | 5,893 | x86 inline assembly reached BPF backend: 4,522 |
| types | 2,170 | LLVM ERROR: unresolved indirect call target set before BPF code generation: 2,168 |
| verifier_failure | 1,533 | pointer_provenance: 740 |
| not_checked | 931 | load_entry: 905 |
| not_global | 26 | global_linkage: 26 |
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
| Whole-batch change | 392 gained, 0 lost; net +392. No per-rule attribution. | Owner's representative native/BPF KVM test required |

Raw WK rows/graph/KVM logs:`results/wk-20261008T014152Z`; M2 join:`results/m2-wk-full-014152-20261008.tar.gz`.
Rerun:`python3 experiments/m2-busybox-set/join_wk.py --run results/wk-20261008T014152Z --out results/m2-wk-full-014152-20261008 --publish`.
[Historical fixture results](../../docs/history/m2-closure-measurement-rounds.md)
are excluded. [IDIOMS.md](IDIOMS.md) is frozen. [Switching](../../docs/idioms/component-switching.md)
remains obligations only; P10/VIEWS/model extensions are deferred under the
[current phase](../../docs/implementation.md#current-phase-whole-image-batch-failures-fixed-by-cluster).
