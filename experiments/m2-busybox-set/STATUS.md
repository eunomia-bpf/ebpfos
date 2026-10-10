# BusyBox kernel: whole-image measurement

**Stock own-body admitted 2,840/20,965 (13.55%);
closure-complete 2,639/20,965 (12.59%)
over the last completed batch's recorded graph.** All-eBPF boot/BusyBox untested.


| Metric | Last completed batch (`wk-20261010T035509Z`) |
| --- | ---: |
| Original IR functions measured / compiled | 20,965 / 13,875 |
| Own-body admitted / closure-complete | 2840 / 2639 |
| Auxiliary measured / compiled / admitted | 357 / 226 / 11 |
| Common-core measured / compiled / admitted / closure-complete (of 1928) | 1926 / 776 / 72 / 58 |

Compiler: `Ubuntu LLVM version 18.1.3`. Stock verifier on guest image SHA256 `b068d04e3e74`, BTF `2148e80a7b61`; unchanged limits.
Guest build: `/workspaces/canonical/20261006-2d3e88d9f`.
Source IR/BTF: `/workspaces/canonical/20261006-2d3e88d9f/`;
[WK report](../wk-whole-kernel/STATUS.md) carries active partial results;
they do not replace these completed stock verdicts.
Frozen configured image: 21,462 ELF functions (497 lack original IR);
closure-complete 2,647/21,462 (12.33%),
including auxiliaries. 20,994 image names measured; other bodies
remain unmeasured. The changed persistent ELF is not recounted.

## Main failure stages

| Failure stage | Functions | Leading classes |
| --- | ---: | --- |
| libbpf_failure | 9,482 | unresolved_symbol: 9,464; elf_section: 18 |
| assembly-requirements | 4,626 | assembly: typed CPU/context storage binding required: 3,711 |
| types | 2,168 | LLVM ERROR: unresolved indirect call target set before BPF code generation: 2,168 |
| verifier_failure | 1,081 | pointer_provenance: 372 |
| not_checked | 408 | load_entry: 408 |
| codegen | 296 | unimplemented opcode: 106 |
| link_failure | 63 | linked_types: 63 |
| not_global | 1 | global_linkage: 1 |

Loads require compiled callees. Classes are diagnostic observations.
Stock checks a named global body even if a later callee rejects its load.
Unchecked bodies add no admission. Load entries are never executed;
source equivalence remains untested.

## Core and closure join

[CORE.md](CORE.md) tracks this completed graph's dependencies; this batch uses 1,928 core functions.
Coverage conjoins all reachable source and auxiliary bodies through cycles;
missing bodies and open targets block callers.
WK/M2 closure count agreement: True. Historical fixtures add no coverage.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| M2 results join; no compiler change | 0 | Report arithmetic / saved KVM verdict comparison; no new execution |
| Whole-batch change | 30 gained, 3 lost; net +27. No per-rule attribution. | Owner's representative native/BPF KVM test required |

Raw WK rows/graph/KVM logs:`results/wk-20261010T035509Z`; [M2 join](../../results/m2-wk-joined-035509-20261010.tar.gz).
Rerun:`python3 experiments/m2-busybox-set/join_wk.py --run results/wk-20261010T035509Z --out results/m2-wk-joined-035509-20261010 --publish`.
[Previous reports](../../docs/history/2026-10-10-m2-busybox-set-rounds.md) and
[historical fixture results](../../docs/history/m2-closure-measurement-rounds.md)
are excluded. [IDIOMS.md](IDIOMS.md) is frozen. [Switching](../../docs/idioms/component-switching.md)
remains obligations only; P10/VIEWS/model extensions are deferred under the
[current phase](../../docs/implementation.md#current-phase-whole-image-batch-failures-fixed-by-cluster).

[Counts CSV](STATUS-035509-counts.csv); [changed functions CSV](STATUS-035509-changes.csv).
