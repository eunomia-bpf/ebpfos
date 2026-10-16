# An agent revises the memory policy after its concurrency costs appear

The agent adds one condition to the existing ordinary is_mergeable_anon_vma
policy: defer a populated shared merge only when mm_users reads exactly one,
in addition to the existing map-count/headroom conditions. The
[C proposal](single-user-merge.patch) and [compiled condition](single_user_policy.c)
respond to the earlier inconsistent concurrent gains and retained VMAs.
The function already links at its real Linux entry and has no extension hook.

Two ordinary native/compiled KVM pairs alternate the original compiled body
and this revision. Each native median uses eight samples, each compiled
version four, with200,000 timed protection pairs and separate data/fork/COW
checks. The revised single-thread process retains a57.0–58.0% reduction
against unchanged compiled code:

| Pair | Native ns/pair | Unchanged compiled | Revised policy |
|---|---:|---:|---:|
| First | 2,048 | 2,109 | 885 |
| Second | 2,102 | 2,227 | 957 |

Raw: `results/ev-eval-20261016-12/`.
[Benefit](single-user-benefit.csv), [memory samples](single-user-memory.csv),
[thread summaries](single-user-thread-summary.csv), [all thread cases](single-user-threads.csv).
Only the `ordinary` groups supply ordinary timing; their version1 is the
original decision and version2 the revision. `previous-policy` and `observer`
instead use the earlier resource-aware policy as version1, with instrumentation
active. Their timings are not ordinary performance estimates.

The revised threaded arenas keep3,9,33 and65 VMAs for1,4,16 and32 workers,
matching their before counts and the original body. The previous policy
retains5,17,65 and65. This includes the one-worker test, which has both a
parent and worker thread sharing the address space; it intentionally loses
that policy's fast path. Concurrent durations remain variable and no general
thread-throughput improvement is claimed. In a separate observed guest,
each policy sees84,800 populated shared calls with multiple users. Previous
policy returns false33,600 times; the revision returns false zero times.
[Observed decisions](single-user-observer.csv). Read failures, unexpected
nonpositive user counts and observer recursion misses are zero. These are
bounded observations, not a proof that thread creation can never race a
snapshot of mm_users. That counter includes other references and is not an
exclusive-ownership or lifetime proof.

All800 static resource cases complete without failed pairs, restore mapping
limits and release arenas. All224 threaded cases pass and release arenas.
However, both new lifecycle runs still retain33 VMAs and ENOMEM after a later
limit reduction and code rollback. Ordinary protection calls recover17 VMAs
and allocation under the same limit. The guard changes future decisions;
it does not undo existing fragmentation. [Resource cases](single-user-resources.csv),
[lifecycle states](single-user-lifecycle.csv).

Clang18.1.3 compiles the new C fragment against the retained native-image BTF
header. The archived generic native-global pass and readonly-load outliner
link it into the retained original body; three source-pointer reads replace
the earlier two. [Preparation](single-user-preparation.csv). This is not a
whole modified-Linux translation-unit build. Original and revised verification
process137/254 instructions; prior-policy/revised process242/254. Both policy
root JIT extents are457 bytes, which does not measure their whole callees.
No write authority, verifier rule/budget, kernel image or JIT change.

All seven KVM guests use the matching older image, four vCPUs/2GiB and actual
TSC readbacks. This remains one compiled memory entry in partial native Linux,
with its inherited2,048-subprogram cap and unchanged million-instruction
limit. A native changed-policy oracle, broad application benefit, integration
into the current267-entry image and general state recovery remain open.
