# BusyBox kernel: whole-image measurement

**Stock own-body admitted 2,866/20,965 (13.67%);
closure-complete 2,659/20,965 (12.68%)
over the last completed batch's recorded graph.** All-eBPF boot/BusyBox untested.


| Metric | Last completed batch (`wk-20261010T110731Z`) |
| --- | ---: |
| Original IR functions measured / compiled | 20,965 / 13,896 |
| Own-body admitted / closure-complete | 2866 / 2659 |
| Auxiliary measured / compiled / admitted | 328 / 201 / 5 |
| Common-core measured / compiled / admitted / closure-complete (of 1923) | 1921 / 775 / 72 / 58 |

Compiler: `Ubuntu LLVM version 18.1.3`. Stock verifier on guest image SHA256 `b068d04e3e74`, BTF `2148e80a7b61`; unchanged limits.
Guest build: `/workspaces/canonical/20261006-2d3e88d9f`.
Source IR/BTF: `/workspaces/canonical/20261006-2d3e88d9f/`;
[WK report](../wk-whole-kernel/STATUS.md) and [published analysis](../../docs/history/wk-runs/wk-20261010T110731Z.md) describe this completed stock batch.
Frozen configured image: 21,462 ELF functions (497 lack original IR);
closure-complete 2,662/21,462 (12.40%),
including auxiliaries. 20,968 image names measured; other bodies
remain unmeasured. The changed persistent ELF is not recounted.

Active `132432` [ready-object checkpoint/CSV](../../docs/history/wk-runs/wk-20261010T132432Z-ready-stock-checkpoint.md): 9,757 selected originals, 2,337 admitted / 2,203 closed; +34 admissions / +33 closures, zero selected losses. The 11,208 other originals are outside this comparison. Full-image admission/closure remains pending; earlier overlapping checkpoints are not additional gains. Entries were loaded, never executed.

## Main failure stages

| Failure stage | Functions | Leading classes |
| --- | ---: | --- |
| libbpf_failure | 9,502 | unresolved_symbol: 9,484; elf_section: 18 |
| assembly-requirements | 4,624 | assembly: typed CPU/context storage binding required: 3,711 |
| types | 2,168 | LLVM ERROR: unresolved indirect call target set before BPF code generation: 2,168 |
| verifier_failure | 1,081 | pointer_provenance: 371 |
| not_checked | 382 | load_entry: 382 |
| codegen | 277 | unimplemented opcode: 109 |
| link_failure | 64 | linked_types: 64 |
| not_global | 1 | global_linkage: 1 |

Loads require compiled callees. Classes are diagnostic observations.
Stock checks a named global body even if a later callee rejects its load.
Unchecked bodies add no admission. Load entries are never executed;
source equivalence remains untested.

## Core and closure join

[CORE.md](CORE.md) tracks this completed graph's dependencies; this batch uses 1,923 core functions.
Coverage conjoins all reachable source and auxiliary bodies through cycles;
missing bodies and open targets block callers.
WK/M2 closure count agreement: True. Historical fixtures add no coverage.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| M2 results join; no compiler change | 0 | Report arithmetic / saved KVM verdict comparison; no new execution |
| Whole-batch change | 10 gained, 0 lost; net +10. No per-rule attribution. | Owner's representative native/BPF KVM test required |

Raw WK rows/graph/KVM logs: `results/wk-20261010T110731Z`; [WK analysis/CSV](../../docs/history/wk-runs/wk-20261010T110731Z.md). M2 only read these saved records and compared prior `073245` verdicts.
[Previous reports](../../docs/history/2026-10-10-m2-busybox-set-rounds.md) and
[historical fixture results](../../docs/history/m2-closure-measurement-rounds.md)
are excluded. [IDIOMS.md](IDIOMS.md) is frozen. [Switching](../../docs/idioms/component-switching.md)
remains obligations only; P10/VIEWS/model extensions are deferred under the
[current phase](../../docs/implementation.md#current-phase-whole-image-batch-failures-fixed-by-cluster).

[Counts CSV](STATUS-110731-counts.csv); [changed functions CSV](STATUS-110731-changes.csv).
