# BusyBox kernel: whole-image measurement

**Stock own-body admitted 1,759/20,965 (8.39%);
closure-complete 1,648/20,965 (7.86%)
over the batch's recorded graph.** All-eBPF boot/BusyBox untested.
WK measurement repair: Stock log level 2 retains earlier successful global checks; ordinary BPF sections let libbpf link native init/function/data sections. Source bodies and prototypes are unchanged. This delta includes the repair.


| Metric | Current full batch |
| --- | ---: |
| Original IR functions measured / compiled | 20,965 / 13,736 |
| Own-body admitted / closure-complete | 1759 / 1648 |
| Auxiliary measured / compiled / admitted | 318 / 202 / 8 |
| Common-core measured / compiled / admitted / closure-complete (of 2133) | 2131 / 766 / 16 / 14 |

Compiler: `Ubuntu LLVM version 18.1.3`. Stock verifier on guest image SHA256 `b068d04e3e74`, BTF `2148e80a7b61`; unchanged limits.
Guest build: `/workspaces/canonical/20261006-2d3e88d9f`.
Source IR/BTF: `/workspaces/canonical/20261006-2d3e88d9f/`;
[WK report](../wk-whole-kernel/STATUS.md).
Frozen configured image: 21,462 ELF functions (497 lack original IR);
closure-complete 1,655/21,462 (7.71%),
including auxiliaries. 20,986 image names measured; other bodies
remain unmeasured. The changed persistent ELF is not recounted.

## Main failure stages

| Failure stage | Functions | Leading classes |
| --- | ---: | --- |
| libbpf_failure | 9,350 | unresolved_symbol: 9,332; elf_section: 18 |
| codegen | 5,060 | x86 inline assembly reached BPF backend: 4,340 |
| types | 2,169 | LLVM ERROR: unresolved indirect call target set before BPF code generation: 2,167 |
| verifier_failure | 1,685 | pointer_provenance: 819 |
| not_checked | 911 | load_entry: 911 |
| link_failure | 30 | linked_optimize: 22 |
| not_global | 1 | global_linkage: 1 |

Loads require compiled callees. Classes are diagnostic observations.
Stock checks a named global body even if a later callee rejects its load.
Unchecked bodies add no admission. Load entries are never executed;
source equivalence remains untested.

## Core and closure join

[CORE.md](CORE.md) tracks current dependencies; this batch uses 2,133 core functions.
Coverage conjoins all reachable source and auxiliary bodies through cycles;
missing bodies and open targets block callers.
WK/M2 closure count agreement: True. Historical fixtures add no coverage.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| M2 results join; no compiler change | 0 | Report arithmetic / saved KVM verdict comparison; no new execution |
| Whole-batch change | 284 gained, 0 lost; net +284. No per-rule attribution. | Owner's representative native/BPF KVM test required |

Raw WK rows/graph/KVM logs:`results/wk-20261008T055751Z`; M2 join:`results/m2-wk-full-055751-20261008.tar.gz`.
Rerun:`python3 experiments/m2-busybox-set/join_wk.py --run results/wk-20261008T055751Z --out results/m2-wk-full-055751-20261008 --publish`.
[Historical fixture results](../../docs/history/m2-closure-measurement-rounds.md)
are excluded. [IDIOMS.md](IDIOMS.md) is frozen. [Switching](../../docs/idioms/component-switching.md)
remains obligations only; P10/VIEWS/model extensions are deferred under the
[current phase](../../docs/implementation.md#current-phase-whole-image-batch-failures-fixed-by-cluster).
