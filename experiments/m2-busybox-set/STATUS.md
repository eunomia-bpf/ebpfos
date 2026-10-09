# BusyBox kernel: whole-image measurement

**Stock own-body admitted 2,600/20,965 (12.40%);
closure-complete 2,415/20,965 (11.52%)
over the batch's recorded graph.** All-eBPF boot/BusyBox untested.


| Metric | Current full batch |
| --- | ---: |
| Original IR functions measured / compiled | 20,965 / 13,585 |
| Own-body admitted / closure-complete | 2600 / 2415 |
| Auxiliary measured / compiled / admitted | 360 / 224 / 11 |
| Common-core measured / compiled / admitted / closure-complete (of 2081) | 2079 / 738 / 49 / 42 |

Compiler: `Ubuntu LLVM version 18.1.3`. Stock verifier on guest image SHA256 `b068d04e3e74`, BTF `2148e80a7b61`; unchanged limits.
Guest build: `/workspaces/canonical/20261006-2d3e88d9f`.
Source IR/BTF: `/workspaces/canonical/20261006-2d3e88d9f/`;
[WK report](../wk-whole-kernel/STATUS.md).
Frozen configured image: 21,462 ELF functions (497 lack original IR);
closure-complete 2,423/21,462 (11.29%),
including auxiliaries. 20,994 image names measured; other bodies
remain unmeasured. The changed persistent ELF is not recounted.

## Main failure stages

| Failure stage | Functions | Leading classes |
| --- | ---: | --- |
| libbpf_failure | 9,266 | unresolved_symbol: 9,248; elf_section: 18 |
| codegen | 5,211 | x86 inline assembly reached BPF backend: 4,665 |
| types | 2,169 | LLVM ERROR: unresolved indirect call target set before BPF code generation: 2,167 |
| verifier_failure | 1,298 | pointer_provenance: 519 |
| not_checked | 354 | load_entry: 354 |
| link_failure | 64 | linked_types: 58 |
| btf_failure | 2 | other: 2 |
| not_global | 1 | global_linkage: 1 |

Loads require compiled callees. Classes are diagnostic observations.
Stock checks a named global body even if a later callee rejects its load.
Unchecked bodies add no admission. Load entries are never executed;
source equivalence remains untested.

## Core and closure join

[CORE.md](CORE.md) tracks current dependencies; this batch uses 2,081 core functions.
Coverage conjoins all reachable source and auxiliary bodies through cycles;
missing bodies and open targets block callers.
WK/M2 closure count agreement: True. Historical fixtures add no coverage.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| M2 results join; no compiler change | 0 | Report arithmetic / saved KVM verdict comparison; no new execution |
| Whole-batch change | 24 gained, 0 lost; net +24. No per-rule attribution. | Owner's representative native/BPF KVM test required |

Raw WK rows/graph/KVM logs:`results/wk-20261009T061904Z`; M2 join:`results/m2-wk-full-061904-20261009.tar.gz`.
Rerun:`python3 experiments/m2-busybox-set/join_wk.py --run results/wk-20261009T061904Z --out results/m2-wk-full-061904-20261009 --publish`.
[Historical fixture results](../../docs/history/m2-closure-measurement-rounds.md)
are excluded. [IDIOMS.md](IDIOMS.md) is frozen. [Switching](../../docs/idioms/component-switching.md)
remains obligations only; P10/VIEWS/model extensions are deferred under the
[current phase](../../docs/implementation.md#current-phase-whole-image-batch-failures-fixed-by-cluster).
