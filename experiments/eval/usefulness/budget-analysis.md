# A resource-aware revision keeps the small-process benefit

The agent revised the already linked ordinary memory function
`is_mergeable_anon_vma`, with no extension hook. It now defers a populated,
shared anonymous-VMA merge only when the process has fewer than 128 VMAs and
more than 16 VMAs of headroom below Linux's mapping limit. Other cases use
the original decisions. Raw: `results/ev-eval-20261016-07/`.
[Benefit/control](budget-benefit.csv), [individual timings](budget-samples.csv),
[resource summaries](budget-resource-summary.csv), [all cases](budget-resource-samples.csv).

Three independent native/compiled guest pairs retain a 59.7–61.2% reduction
against unchanged compiled code on the 200,000-pair protection benchmark:

| Pair | Native ns/pair | Unchanged compiled | Revised compiled |
|---|---:|---:|---:|
| First | 2,097 | 2,257 | 881 |
| Repeat 1 | 2,113 | 2,206 | 889 |
| Repeat 2 | 2,154 | 2,294 | 890 |

Whole benchmark commands fall 59.6–61.0%, including process launch, data
checks and fork/COW checks. The timed arena grows from one to three VMAs.
An identical-code control differs by +2.2%; its versions do not contain the
policy change. Ordinary timing arms have no source-call observers.

The earlier resource failure is repaired **in these tests**. All twelve
changed-version samples across the three pairs complete 512/512 protection
pairs under mapping headroom that previously failed after 256. Eight-region
cases with headroom 2, 4, 8 and 16 also complete, retaining 17 arena VMAs.
With headroom 32 the changed policy retains 33 rather than 17 VMAs; unmap is
18.2 µs versus 9.6–11.0 µs unchanged. This is still a lifecycle tradeoff.
At 64, 512 and 4,096 regions the changed and original arena counts match
(129, 1,025 and 8,193); the policy no longer creates the previously measured
extra 1.5 MiB of VMA body payload in the 4,096-region case. All arenas unmap,
data checks pass and every guest mapping limit is restored. Timings of large
cases vary; no general speedup or unchanged-cost guarantee is inferred.

A separate observed pair confirms the source decision. Revised code returns
false in 1,976,150/1,976,406 populated, shared cases below 128 VMAs; the other
256 retain the original merge decision. All 356,864 corresponding larger
cases return true. Unchanged compiled/native code returns true in its
populated, shared cases. Observer read failures are zero.
[Counts](budget-observers.csv). These measurements mix concurrent and fixed
work, and do not pair each source input across separate guests.

[The C proposal](budget-merge.patch) is implemented by compiling
[the predicate](budget_policy.c) against types dumped from the matching image
with libbpf, then linking it into the retained original function with the
[evaluation C++ transformation](budget_merge.cpp). Existing generic readonly
load lowering handles the two source pointer reads; existing typed-global
binding supplies the real mapping-limit allocation. No verifier rule, budget,
field-write authority, layout or product lowering changes. This is a scoped
revision of retained compiler output, not a fresh whole modified-Linux build.
The original/revised loads process 137/242 verifier instructions under the
same 1,000,000 limit; root JIT sizes are 380/457 bytes, excluding callees.

Preparation failures remain explicit: a mismatched wchar module flag fails
host linking; matching the kernel's `-fshort-wchar` fixes emission. The first
KVM candidate instead fails libbpf symbol compatibility before verification:
plain `int` cannot describe this image's typed global-storage record. The
existing storage pass repairs its declaration without relaxing compatibility.
[Preparation extract](budget-preparation.csv). The runner now reports that
controller error before trying to read the absent completion summary.

This establishes an agent-proposed, verified, live-switched policy with a
measured benefit and tested resource mitigation. A native build of the changed
policy, broader memory workloads, adversarial state transitions and a general
resource bound remain unmeasured. The threshold is a local decision guard,
not a proof about future allocation success. All guests remain a partially
replaced native Linux on the inherited 2,048-subprogram-cap image, rather than
a complete compiled kernel or pristine upstream-budget result. Exact commands,
sources, verifier logs and the runtime candidate remain in raw; extract with
`python3 experiments/eval/budget_report.py --raw results/ev-eval-20261016-07`.
