# The conditional memory benefit survives balanced ordering

The existing agent proposal in ordinary `mm/vma.c` is compared in shuffled,
balanced order while one libsodium process and allocation stay alive. The
original/revised complete-source bodies freshly verify and switch at the
original `is_mergeable_anon_vma` entry. This function has no extension hook;
the [existing C change](single-user-merge.patch) defers selected populated
merges for a small address space and single-mm-user snapshot. No new policy
edit or scheduler policy is introduced.

| Allocation mode | Revised/original geometric paired ratio, repeat 1 | Repeat 2 |
|---|---:|---:|
| Default locked | 1.0573x | 0.9921x |
| Explicit public unlock | 0.4020x | 0.3825x |

Unlocked batches cost 59.8–61.8% less in these two ordinary boots. Their
32 adjacent policy-pair ratios range 0.274–0.521x; all are below 1. This
extends the earlier original-first result with both selection orders in each
boot. It does not establish a universal speedup, confidence interval or broad
application benefit. Default locking has zero selected-entry batch calls and
no demonstrated policy benefit. Public `sodium_munlock` removes memory locking
before initialization; the unlocked workload is not security-equivalent to
the default allocation. [Guest summaries](balanced-summary.csv),
[all adjacent pairs](balanced-pairs.csv), [blocks](balanced-blocks.csv).

The complete comparison also retains separate native controls and two loaded
copies of the original body. Requested slot labels in the native control do
not change its implementation. The identical-body control tests copy/selection
variation without the source edit. Its unlocked geometric ratios are
1.0030/0.9752x; the separate native labels give 1.0017/1.0394x. Neither shows
the policy comparison's large separation. All controls, outliers, excluded warm-ups,
measured batches and the two seeds remain visible. Each boot supplies 16
measured batches per slot and eight blocks; these correlated measurements
are not 16 independent boot replicates. [Actual order](balanced-order.csv),
[every batch](balanced-batches.csv), [method](../overhead/balanced-analysis.md).

An update makes the 256-byte buffer writable, updates 32 data/shadow words,
then makes it inaccessible. A measured batch includes 16,384 updates and 16
fork/COW snapshots. Initial allocation, publication, the preceding warm-up and
cleanup are excluded. This is a custom C client of unmodified libsodium, not
complete application or cryptographic throughput. It is not directly the
earlier pool benchmark, whose COW checks were outside the timer.

The revised root is larger, 720 versus 508 JIT bytes. The benefit comes from
a different merge decision and downstream work, not a smaller compiler output.
Warm-up lets original code perform ordinary merges after a changed selection;
it is not a general state inverse. Extra VMAs, larger-pool regressions and
the earlier ENOMEM after code rollback remain. The mm_users check is a
snapshot, not an ownership/lifetime proof. [State/lock observations](balanced-states.csv),
[prior resource controls](pool-analysis.md), [bounded safety](../safety/balanced-analysis.md).

Raw: `results/ev-eval-20261016-29/`.
[Exact image, tools, timing and inherited limits](../overhead/balanced-analysis.md).
