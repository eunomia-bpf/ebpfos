# BusyBox kernel: whole-image measurement

**Stock own-body admitted 2,495/20,965 (11.90%);
closure-complete 2,338/20,965 (11.15%)
over the batch's recorded graph.** All-eBPF boot/BusyBox untested.


| Metric | Current full batch |
| --- | ---: |
| Original IR functions measured / compiled | 20,965 / 13,794 |
| Own-body admitted / closure-complete | 2495 / 2338 |
| Auxiliary measured / compiled / admitted | 325 / 209 / 9 |
| Common-core measured / compiled / admitted / closure-complete (of 2081) | 2079 / 782 / 46 / 40 |

Compiler: `Ubuntu LLVM version 18.1.3`. Stock verifier on guest image SHA256 `b068d04e3e74`, BTF `2148e80a7b61`; unchanged limits.
Guest build: `/workspaces/canonical/20261006-2d3e88d9f`.
Source IR/BTF: `/workspaces/canonical/20261006-2d3e88d9f/`;
[WK report](../wk-whole-kernel/STATUS.md).
Frozen configured image: 21,462 ELF functions (497 lack original IR);
closure-complete 2,344/21,462 (10.92%),
including auxiliaries. 20,992 image names measured; other bodies
remain unmeasured. The changed persistent ELF is not recounted.

## Main failure stages

| Failure stage | Functions | Leading classes |
| --- | ---: | --- |
| libbpf_failure | 9,380 | unresolved_symbol: 9,362; elf_section: 18 |
| codegen | 5,002 | x86 inline assembly reached BPF backend: 4,325 |
| types | 2,169 | LLVM ERROR: unresolved indirect call target set before BPF code generation: 2,167 |
| verifier_failure | 980 | pointer_provenance: 356 |
| not_checked | 847 | load_entry: 847 |
| link_failure | 91 | linked_types: 62 |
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
| Whole-batch change | 116 gained, 3 lost; net +113. No per-rule attribution. | Owner's representative native/BPF KVM test required |

Raw WK rows/graph/KVM logs:`results/wk-20261009T004617Z`; M2 join:`results/m2-wk-full-004617-20261009.tar.gz`.
Rerun:`python3 experiments/m2-busybox-set/join_wk.py --run results/wk-20261009T004617Z --out results/m2-wk-full-004617-20261009 --publish`.
[Historical fixture results](../../docs/history/m2-closure-measurement-rounds.md)
are excluded. [IDIOMS.md](IDIOMS.md) is frozen. [Switching](../../docs/idioms/component-switching.md)
remains obligations only; P10/VIEWS/model extensions are deferred under the
[current phase](../../docs/implementation.md#current-phase-whole-image-batch-failures-fixed-by-cluster).
