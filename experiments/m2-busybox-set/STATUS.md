# BusyBox kernel: whole-image measurement

**WK stock-admitted 391/20,965 (1.87%);
closure-complete 294/20,965 (1.40%)
over the batch's recorded graph.** All-eBPF boot/BusyBox untested.
Baseline limitation: isolated mutable globals could be folded during O2. Counts describe this compiler output; source-equivalent admission is not established.


| Metric | Current full batch |
| --- | ---: |
| Original IR functions measured / compiled | 20,965 / 13,623 |
| Stock-admitted / closure-complete | 391 / 294 |
| Auxiliary measured / compiled / admitted | 42 / 40 / 2 |
| Common-core measured / compiled / admitted / closure-complete (of 2118) | 2116 / 973 / 13 / 7 |

Canonical: `Ubuntu LLVM version 18.1.3`, Linux `2d3e88d9f`,
stock KVM verifier with unchanged limits. IR/BTF/image remain at
`/workspaces/canonical/20261006-2d3e88d9f/`; [WK report](../wk-whole-kernel/STATUS.md).
The saved configured-image denominator is 21,462 ELF functions (497 lack original
IR bodies). Its measured closure-complete share, including auxiliary image bodies,
is 296/21,462 (1.38%);
20,979 image names measured. Other bodies remain unmeasured.
The changed persistent ELF is not recounted.

## Main failure stages

| Failure stage | Functions | Leading class |
| --- | ---: | --- |
| libbpf_failure | 9,372 | unresolved_symbol: 8,107 |
| codegen | 7,342 | —: 7,342 |
| verifier_failure | 2,013 | btf_prototype: 924 |
| not_global | 1,811 | global_linkage: 1,811 |
| link_failure | 36 | linked_codegen: 24 |

Stock loads need compiled callee bodies. Link/libbpf failures are separate from
stock rejections; class names are diagnostic clusters, not idiom proofs.
Admission requires successful named global-root prototype verification.
No load-test entry is executed; source execution equivalence remains untested.

## Core and closure join

[CORE.md](CORE.md) ranks the current WK graph. Its 2,118 image functions
form the common dependency priority set; reach does not predict admission gains.
Closure coverage conjoins current verdicts over every reachable batch member;
auxiliary verdicts count in dependencies, never in the source denominator;
external or unresolved indirect edges and unmeasured helpers block callers,
including cycles. WK/M2 closure count agreement: True.
Recorded target alternatives remain; historical fixtures add no coverage.
Unmeasured graph nodes: 0.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| M2 results join; no compiler change | 0 | Report arithmetic / saved KVM verdict comparison; no new execution |
| Compiler-rule delta | Not established: needs two comparable full batches. | Owner's representative native/BPF KVM test required |

Raw WK rows/graph/KVM logs:`results/wk-20261007T223250Z`; M2 join:`results/m2-wk-full-join-20261008.tar.gz`.
Rerun:`python3 experiments/m2-busybox-set/join_wk.py --run results/wk-20261007T223250Z --out results/m2-wk-full-join-20261008 --publish`.
[Historical fixture results](../../docs/history/m2-closure-measurement-rounds.md)
are excluded. [IDIOMS.md](IDIOMS.md) is frozen. [Switching](../../docs/idioms/component-switching.md)
remains obligations only; P10/VIEWS/model extensions are deferred under the
[current phase](../../docs/implementation.md#current-phase-whole-image-batch-failures-fixed-by-cluster).
