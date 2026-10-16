# The ordinary-memory benefit survives rejected candidate admissions

The agent's existing resource-aware is_mergeable_anon_vma policy remains
verified and callable after repeated faulty replacement attempts. Two new
native/compiled guest pairs alternate unchanged and revised bodies after
six live refusals in each compiled guest. Raw:
`results/ev-eval-20261016-09/live-plain/`.
[Fixed-work benefit](resident-benefit.csv), [fixed memory samples](resident-fixed.csv),
[before/after refusal samples](resident-memory.csv).

| Pair | Native ns/protection pair | Unchanged compiled | Revised compiled | Revised reduction |
|---|---:|---:|---:|---:|
| First | 2,165 | 2,416 | 945 | 60.9% |
| Second | 2,164 | 2,161 | 883 | 59.1% |

Each native median uses eight samples; each compiled version uses four.
The workload uses 200,000 read/write protection pairs and checks data and
fork/COW behavior. Ordinary arms have no source-call observers; optional
serial stage output occurs outside the timed jobs. The revised algorithm
does less merging, so this is a policy/workload benefit, not a compiler speedup.
The arena retains three VMAs rather than one. The unchanged loaded-copy/native
spread remains visible, and inputs are not paired between separate guests.

Eight before-refusal and 24 after-refusal workloads also pass. Their individual
timings are retained, with counted and ordinary samples labeled separately.
The same candidate and types are reused; this follow-up proposes no new policy,
adds no write authority and makes no product compiler/kernel changes. The
[C proposal](budget-merge.patch) and [compiled predicate](budget_policy.c) stay
ordinary memory code without an extension hook. No scheduler policy changes.

The prior resource/lifecycle limits remain: deferred merges retain metadata,
increase unmap cost and can cause ENOMEM when a later mapping limit is lowered.
Code rollback alone does not remove that fragmentation. These positive refusal
and narrow performance results do not establish a general improvement or
state inverse. A native changed-policy oracle and broader applications remain
open; see [resource-aware revision](budget-analysis.md) and
[persistent-state recovery](lifecycle-analysis.md).
