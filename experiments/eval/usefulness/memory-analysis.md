# Live evolution of ordinary memory-management code

An agent-proposed policy in already linked `is_mergeable_anon_vma` reduces
protection-change time by **63.0–64.5%** across three KVM comparisons. This
ordinary memory path has no existing extension hook; Linux's normal callers
use the replacement at its original entry. Scheduler policies are excluded.
The cost is three VMAs instead of one for the measured region.

The [resource follow-up](resource-analysis.md) finds earlier ENOMEM and higher
metadata/unmap cost. The loop gain below does not establish a general improvement.

Raw: `results/ev-eval-20261016-04/` (unsuccessful equality fast path) and
`results/ev-eval-20261016-05/` (merge policy). Eleven guests complete with zero
controller errors: two pilot arms, three ordinary native/compiled pairs,
two separate observation arms and an identical-code control.
[Completions](memory-completions.csv), [all 440 workload samples](memory-workloads.csv).

The [proposed C change](defer-merge.patch) returns false when the two anonymous
memory records are equal and non-NULL, retaining separate VMAs. All original
checks remain on other paths. The evaluation's [C++ LLVM tool](merge_fast.cpp)
inserts this condition into the retained lowered body, preserving original
reads, metadata, contracts, layouts and field permissions. This implements
the C diff; a fresh Linux C-to-eBPF build of the modified tree is not claimed.
Product compiler, kernel, verifier and JIT are unchanged. The new version is
verified before its address is published.

[The workload](memory_mappings.c) maps five pages with inaccessible outer
pages, faults the inner three, then performs 200,000 pairs of read-only /
read-write `mprotect` changes on the middle page, checking contents every
iteration. A child then performs 1,000 pairs and writes its private page;
the parent checks copy-on-write isolation and performs another 1,000 pairs.
`/proc/self/maps` counts VMAs before/after timed work. No selected kernel
function is invoked directly. Four samples per version alternate in order
1,2,2,1,1,2,2,1 within each compiled guest.

| Guest | Native ns/pair | Unchanged ns/pair | New policy ns/pair | Less time |
|---|---:|---:|---:|---:|
| 0 | 2,295.26 | 2,492.50 | 903.02 | 63.77% |
| 1 | 2,337.69 | 2,748.20 | 1,017.26 | 62.98% |
| 2 | 2,571.58 | 2,570.07 | 912.73 | 64.49% |

Whole commands, including startup and fork/COW checks, take 184–210 ms
changed versus 519–559 ms unchanged (62.4–64.6% less). The region starts
with one VMA and ends with one unchanged or three under the policy. An
independent switch between identical unchanged objects changes pair timing
by −0.71%; both retain one VMA. [Benefit/control](memory-benefit.csv).
The changed policy avoids kernel work; this is not compiler speedup for
identical work. BusyBox changes are inconsistent (−1.8% to +5.0% reduction).

Separate return observers record 3,637,128 native, 1,689,423 old compiled
and 1,917,196 new compiled calls. The new version returns false in all
1,906,575 populated shared-record cases; native/old return true in all such
cases. Read failures and recursion misses are zero. Combined span/argument
observation gives native/old/new medians 70/80/80 ns, with 2,048 reservoir
samples each; context-switch exclusions remain reported. These instrumented
spans do not establish ordinary per-call cost or a reduction in the function's
own cost. [Source observations and exclusions](memory-source.csv).

Two hundred entries are installed together. Twelve switches run alongside
memory/BusyBox work and a heartbeat. Ordinary policy switch medians are
12.74/16.20/13.83 ms, including request update, publication and readback.
[Requests](memory-switches.csv), [heartbeat gaps](memory-disruption.csv).
Across new compiled arms, 2,400 live-target/restored-byte checks pass. A faulty
version of the real memory function rejects a scalar-address read before
publication in four guests. Stale updates reject; forced workload termination restores
native bindings and recovery BusyBox passes. This does not undo completed
memory effects. [Safety checks](memory-checks.csv).

Verification processes 137/175 instructions under the unchanged million
budget; root JIT code grows 380→435 bytes. The benefit comes from deferring
merges. [Code](memory-code.csv), [cold loads](memory-loads.csv). The earlier
equality-only change shows no benefit (2.84% slower). Its first transform
refuses ambiguity; an observation-controller build also fails before any
guest. Both failures and corrected successful builds remain in raw.
[Attempts](memory-attempts.csv).

All guests use the same Linux 7.1.8 #6 image, Clang/LLD 18.1.3, four vCPUs,
2 GiB and actual TSC readbacks. [Identity](memory-identity.csv). This is
partially replaced native Linux with the inherited 2,048-subprogram cap
(upstream 256), not whole-image admission or an all-eBPF kernel. No whole-image
batch runs. Bounded functional checks are not a proof. More VMAs consume
metadata and can reach mapping limits earlier. Those costs and allocation
churn are measured in the later resource follow-up; a native changed-policy
oracle remains unmeasured.
This is a workload-specific policy, not a general deployment recommendation.

Reproduction follows the main README using RT's utility manifest as both
inputs, `--memory-workload`, and the retained normal candidate manifest
`results/ev-eval-20261016-05/candidate/functions.json`. Exact commands, sources,
inputs and KVM logs remain in raw. [Extractor](memory_report.py) accepts
`--early results/ev-eval-20261016-04 --policy results/ev-eval-20261016-05`.
The equality-only build was removed after analysis commit `3ecd5aca9` was
pushed; [cleanup](memory-cleanup.csv). Tools were archived and byte-checked.
The policy build was removed after completed-report commit `721444fd3`
was pushed. Its tools and original component inputs were archived and
byte-checked; raw guests and both candidates remain. The input-archive
readback initially used an absolute member name; retrying with tar’s stored
relative name passes all 400 byte checks (raw `input-archive-readback.json.gz`).
Borrowed inputs and other workstreams’ trees remain.
