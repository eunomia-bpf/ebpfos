# The memory policy saves downstream work, not predicate time

Two more ordinary native/compiled KVM pairs alternate the existing agent's
unchanged and resource-aware is_mergeable_anon_vma bodies. The same verified
policy is switched at the real Linux entry; no extension hook or scheduler
policy is used. Raw: `results/ev-eval-20261016-10/ordinary/`.
[Benefit](state-benefit.csv), [all memory samples](state-memory.csv).

| Pair | Native ns/protection pair | Unchanged compiled | Revised compiled | Reduction against unchanged |
|---|---:|---:|---:|---:|
| First | 2,175 | 2,279 | 939 | 58.8% |
| Second | 2,117 | 2,288 | 876 | 61.7% |

Each native median uses eight samples, each compiled version four. Each
sample performs200,000 timed read/write protection pairs, checks data and
runs fork/COW checks. The only workload change is naming the worker before
setup so the separate observed arms can select its calls. Ordinary arms
have no source observers. Native and compiled guests remain independent;
unchanged/native median ratios1.048/1.081 expose their variation.

The [per-state observer](../overhead/state-analysis.md) shows that the revised
predicate itself has shared-state medians40–50ns, versus30–40ns for unchanged
compiled and30ns for native. Revised shared populated calls return false,
avoiding ordinary merge work downstream. The workload improvement therefore
does not imply a faster predicate or a semantics-preserving compiler change.
Observed workload times include instrumentation and are kept separate.

This reuses the [existing C policy proposal](budget-merge.patch),
[compiled condition](budget_policy.c) and retained candidate; it is not a new
policy generation or whole modified-source compilation. Ordinary revised
arenas retain three VMAs rather than one. The earlier measured unmap costs,
metadata growth and [persistent allocation failure after code rollback](lifecycle-analysis.md)
remain limitations. A native changed-policy oracle, broader application
benefit and general state recovery remain open. No verifier/JIT rule, field
write authority, compiler or kernel image changes; the inherited-cap image
is still partial native Linux.
