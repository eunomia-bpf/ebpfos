# BusyBox kernel: whole-image measurement

**Stock own-body admitted 2,856/20,965 (13.62%);
closure-complete 2,650/20,965 (12.64%)
over WK's current full-batch graph.** All-eBPF boot/BusyBox untested.


| Metric | Current WK full batch (`wk-20261010T073245Z`) |
| --- | ---: |
| Original IR functions measured / compiled | 20,965 / 13,885 |
| Own-body admitted / closure-complete | 2856 / 2650 |
| Auxiliary measured / compiled / admitted | 355 / 226 / 11 |
| Common-core measured / compiled / admitted / closure-complete (of 1928) | 1926 / 777 / 72 / 58 |

Compiler: `Ubuntu LLVM version 18.1.3`. Stock verifier on guest image SHA256 `b068d04e3e74`, BTF `2148e80a7b61`; unchanged limits.
Guest build: `/workspaces/canonical/20261006-2d3e88d9f`.
Source IR/BTF: `/workspaces/canonical/20261006-2d3e88d9f/`;
[WK report](../wk-whole-kernel/STATUS.md) carries active partial results;
they do not replace these completed stock verdicts.
Frozen configured image: 21,462 ELF functions (497 lack original IR);
closure-complete 2,658/21,462 (12.38%),
including auxiliaries. 20,994 image names measured; other bodies
remain unmeasured. The changed persistent ELF is not recounted.

## Main failure stages

| Failure stage | Functions | Leading classes |
| --- | ---: | --- |
| libbpf_failure | 9,490 | unresolved_symbol: 9,472; elf_section: 18 |
| assembly-requirements | 4,624 | assembly: typed CPU/context storage binding required: 3,711 |
| types | 2,168 | LLVM ERROR: unresolved indirect call target set before BPF code generation: 2,168 |
| verifier_failure | 1,086 | pointer_provenance: 373 |
| not_checked | 388 | load_entry: 388 |
| codegen | 288 | unimplemented opcode: 106 |
| link_failure | 64 | linked_types: 64 |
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
| Whole-batch change | 17 gained, 1 lost; net +16. No per-rule attribution. | Owner's representative native/BPF KVM test required |
| WK earlier `loop-counts.so`, diagnostic comparison `103220` | Six own-body gains; `tk_xtime_add` loses admission and closure. No closure gains. Canonical headline remains `073245`. | Saved stock loads; entries not executed. [Named results/CSV](../../docs/history/wk-runs/wk-20261010T103220Z-comparison.md) |
| WK active checkpoint `110731`; no per-rule attribution | Scoped stock: `init_scattered_cpuid_features` regains named admission and leaf closure; twelve ready compilation gains unchecked at dependencies. Full admission/closure pending; headline remains `073245`. Compilation gains 14 originals and loses 3. | [Compiler results/CSV](../../docs/history/wk-runs/wk-20261010T110731Z-compiler-checkpoint.md); [early stock results/CSV](../../docs/history/wk-runs/wk-20261010T110731Z-early-ready-stock.md). Entries never executed. |

Raw WK rows/graph/KVM logs:`results/wk-20261010T073245Z`; [M2 join](../../results/m2-wk-joined-073245-20261010.tar.gz).
Rerun:`python3 experiments/m2-busybox-set/join_wk.py --run results/wk-20261010T073245Z --out results/m2-wk-joined-073245-20261010 --publish`.
[Previous reports](../../docs/history/2026-10-10-m2-busybox-set-rounds.md) and
[historical fixture results](../../docs/history/m2-closure-measurement-rounds.md)
are excluded. [IDIOMS.md](IDIOMS.md) is frozen. [Switching](../../docs/idioms/component-switching.md)
remains obligations only; P10/VIEWS/model extensions are deferred under the
[current phase](../../docs/implementation.md#current-phase-whole-image-batch-failures-fixed-by-cluster).

[Counts CSV](STATUS-073245-counts.csv); [changed functions CSV](STATUS-073245-changes.csv).
