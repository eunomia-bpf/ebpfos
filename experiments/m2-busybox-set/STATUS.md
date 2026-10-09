# BusyBox kernel: whole-image measurement

**Stock own-body admitted 2,676/20,965 (12.76%);
closure-complete 2,492/20,965 (11.89%)
over the batch's recorded graph.** All-eBPF boot/BusyBox untested.


| Metric | Current full batch |
| --- | ---: |
| Original IR functions measured / compiled | 20,965 / 13,572 |
| Own-body admitted / closure-complete | 2676 / 2492 |
| Auxiliary measured / compiled / admitted | 355 / 223 / 11 |
| Common-core measured / compiled / admitted / closure-complete (of 2081) | 2079 / 738 / 52 / 45 |

Compiler: `Ubuntu LLVM version 18.1.3`. Stock verifier on guest image SHA256 `b068d04e3e74`, BTF `2148e80a7b61`; unchanged limits.
Guest build: `/workspaces/canonical/20261006-2d3e88d9f`.
Source IR/BTF: `/workspaces/canonical/20261006-2d3e88d9f/`;
[WK report](../wk-whole-kernel/STATUS.md).
Frozen configured image: 21,462 ELF functions (497 lack original IR);
closure-complete 2,500/21,462 (11.65%),
including auxiliaries. 20,994 image names measured; other bodies
remain unmeasured. The changed persistent ELF is not recounted.

## Main failure stages

| Failure stage | Functions | Leading classes |
| --- | ---: | --- |
| libbpf_failure | 9,265 | unresolved_symbol: 9,247; elf_section: 18 |
| codegen | 5,224 | x86 inline assembly reached BPF backend: 4,677 |
| types | 2,169 | LLVM ERROR: unresolved indirect call target set before BPF code generation: 2,167 |
| verifier_failure | 1,187 | pointer_provenance: 438 |
| not_checked | 366 | load_entry: 366 |
| link_failure | 74 | linked_types: 68 |
| btf_failure | 3 | other: 3 |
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
| Whole-batch change | 80 gained, 4 lost; net +76. No per-rule attribution. | Owner's representative native/BPF KVM test required |

WK raw rows/graph/KVM logs for `wk-20261009T091650Z` and its prior batch have been deleted.
Audited M2 counts, closure membership and gain/loss lists remain in
`results/m2-wk-full-091650-20261009.tar.gz`; the earlier current-count recheck is
`results/m2-wk-retention-recheck-20261009.tar.gz`. Fresh recomputation from WK rows
is unavailable until a completed batch is retained.
Read the audited snapshot:`tar -xOf results/m2-wk-full-091650-20261009.tar.gz m2-wk-full-091650-20261009/STATUS.md`.
[Historical fixture results](../../docs/history/m2-closure-measurement-rounds.md)
are excluded. [IDIOMS.md](IDIOMS.md) is frozen. [Switching](../../docs/idioms/component-switching.md)
remains obligations only; P10/VIEWS/model extensions are deferred under the
[current phase](../../docs/implementation.md#current-phase-whole-image-batch-failures-fixed-by-cluster).
