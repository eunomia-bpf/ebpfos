# Bounded inner loops (2026-10-05)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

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

The iterator pass visited only top-level loops, but its lowering rejects loops
containing children. It therefore missed bounded inner loops. It now visits
the original source leaves, retaining block identities and refreshing LLVM
LoopInfo/ScalarEvolution after each lowering. Generated iterator loops are not
new candidates. Existing source predicates, first iterations, arithmetic
widths, proven bounds and exit cleanup remain intact.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/p-inner-iterators-20261005.tar.gz](../../results/p-inner-iterators-20261005.tar.gz).

[Full technical record and rounds](../../history/2026-10-10-p-planner-rounds.md#loop-inner-iterators).
