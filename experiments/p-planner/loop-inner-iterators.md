# Bounded inner loops (2026-10-05)

## Measured result

Paired replay of R's completed array pin (`9b5306aa`): **1,062 cut roots**,
LLVM **18.1.3**, frozen producer **49127d63**, kernel **dd9ff6c42** / Linux
7.1.8. Every load and composed run uses R's actual image, SHA-256
`90717257cc01231afc0f804d1a68d87e6d615e990d37382ec4b4399e2f226897`.

| Metric | R completed round | Range-guard control | This replay |
| --- | ---: | ---: | ---: |
| Compiled | 791 | 791 | 791 |
| Stock admitted | 21 | 22 | 22 |
| Bound together | 21 | 22 | 22 |
| Clean running | 18 | 18 | 19 |

**This change adds zero compiled roots and zero admissions.** All 22 admitted
objects are byte-identical to the control. Its extra observed running root,
`cycles_to_nsec_safe`, was uncalled in the control; this is coverage variation,
not a compiler gain. The +1 admission versus R is the earlier `6032268b`
range guard: `reusable_anon_vma` has **14 compiled calls / zero fallback**.

All admitted objects are substituted together in real four-vCPU / 3 GiB KVM.
The final run records **1,836 compiled calls / zero fallbacks**, native-equal
BusyBox output, divergence -1 and both guest exits zero. Uncalled/excluded:
`kernfs_active`, `ksoftirqd_should_run`, `tracefs_d_revalidate`. These are
workload observations, including background calls, not a general correctness
proof.

## C++ compiler change

The iterator pass visited only top-level loops, but its lowering rejects loops
containing children. It therefore missed bounded inner loops. It now visits
the original source leaves, retaining block identities and refreshing LLVM
LoopInfo/ScalarEvolution after each lowering. Generated iterator loops are not
new candidates. Existing source predicates, first iterations, arithmetic
widths, proven bounds and exit cleanup remain intact.

Source leaves have disjoint lifetimes. They now share one iterator stack slot,
plus a second slot when a large proven bound needs two concurrent iterators.
Every exit destroys the active resources before another leaf initializes them.
This fixes an observed regression: discovery alone made `__zap_vma_range`
exceed the BPF stack limit; shared storage restores its compilation. No
arbitrary iteration cap, verifier change or stack-budget increase is used.

Seven new native differential fixtures compare **7,000 cases**: unknown outer
trip count, three loop levels, siblings, bypass, breaks, returns, volatile
arrays and one-time prelude effects. The harness checks balanced cleanup,
non-overlap and reuse of the same storage. LLVM verification and BPF emission
pass. The old control fails the fixture because it never lowers the inner
loop. Existing **12,000 comparisons**, oversized-bound rejection and twelve
large-bound cases also pass. Run the new fixture with
`python3 tools/componentizer/plan/test_loop_nested_iterators.py`.

## Scope and remaining failures

A C++ IRReader/LoopInfo/SCEV census selected **82 source roots**, including
20 with bounded inner candidates. All 82 were rebuilt; remaining objects were
reused verbatim. The control rebuilds the 20 nested candidates with the old
traversal and `6032268b` guard; the other 62 have identical recorded iterator
lowerings to R. The final recipe changes only the loop plugin. Of 791 prior
objects, 51 change; there are no compiled gains or losses.

The new pass lowers **36 additional loops in 17 roots**. Nine reach codegen
success and remain rejected on native-call authority, pointer tagging,
pointer arithmetic, field writes/atomics or object-range checks. Eight still
fail codegen on existing assembly/ABI/stack problems. Two candidates fail
entry construction; `n_tty_write`'s candidate shape remains unsupported.
The observed 14 first `bounds_or_loop` failures remain. Persistent loaded
pointer state, multiple resumable loops and the tree walks/`hrtimer_active`
are still open. Source section metadata remains lane U's responsibility;
architectural instructions remain lane Q's responsibility.

Raw: **`results/p-inner-iterators-20261005.tar.gz`**: census, both producer
snapshots, native tests, compiler rows/failures, original regression replay,
control and final matching-image guests, counters and object comparisons.
An initial large-bound test used a retired default plugin path and failed;
the explicit final plugin rerun passed, with both logs retained. Completed
outputs are compressed; large IR/images stay outside results. Removed Python
generators were neither restored nor called.
