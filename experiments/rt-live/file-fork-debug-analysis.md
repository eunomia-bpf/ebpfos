# Bounded replay of the unresolved fork/exit fault

Five diagnostic KVM boots did **not** reproduce the earlier userspace memcpy
fault. They pass608 fork/thread lifecycle cases and40 old-view handovers:
three baseline boots with32 lifecycle cases each,then a separate native and
compiled stress pair with256 disjoint cases each. This is negative reproduction
evidence, **not a fix or proof that the original failure is gone**. Coverage
and per-call cost receive no new credit. The original failed cohort remains
retained by the [handover report](file-handover-analysis.md).
[Runs](../../archive/experiments/rt-live/file-fork-debug-data/runs.csv),
[lifecycle receipts](../../archive/experiments/rt-live/file-fork-debug-data/lifecycle.csv).

The diagnostic controller restores the earlier default pthread-stack handover
fixture and installs a child-local SIGSEGV/SIGBUS handler before pthread_create.
The handler writes registers and attempts a kernel-mediated stack copy without
allocator calls,then exits the failing process. All608 fault files stay empty.
No signal was captured and no caller of the original fault was established.
The two cohorts retain differing exact source/binary/build receipts. Stress
uses64 exit cases per kind/group with disjoint shared-file offsets;it is a
workload bound,not a compiler/verifier budget. No target object,field declaration,
manager,observer,kernel,verifier or boundary contract is changed.

The same retained L1-enabled Linux7.1.8#6 boots separately with no target loads
for each native arm. Compiled arms bind31 exports/group,41 graphs;entry
observers never attach,so actual compiled-call counts and costs are unmeasured.
The full ordered baseline native table matches both baseline compiled tables
(7,972 rows each);the stress native/compiled tables match11,780 rows each.
Those counts include controller receipts and are not all native-equivalence
proof. Existing inverse,selection-recovery,BusyBox and final graph-retirement
checks pass. These scoped replays are not a whole-image batch or generalPoC5/6
acceptance. Diagnosis of the initial failure remains open;in particular,
signal instrumentation or a changed controller layout may affect reproduction.
[Comparisons](../../archive/experiments/rt-live/file-fork-debug-data/comparisons.csv),
[image](../../archive/experiments/rt-live/file-fork-debug-data/images.csv).

Raw: `results/rt-file-fork-debug-20261018-01/`. Three CRC-checked ZIPs retain
both exact input cohorts/SDK/source/compiler tools and all five guest outputs.
The prior execution image stays at its cited retained path. Expanded owned
build/guest duplicates retire after this analysis and CSVs are pushed.
[Archives](../../archive/experiments/rt-live/file-fork-debug-data/archives.csv).

After diagnostic commit `59ca0db9a` pushed,cleanup removed3,031 owned
expanded files/43,950,080 allocated bytes summed by path.
All five retained archive/image hashes stay identical;three ZIP CRC checks
and608 passing lifecycle receipts read back. This is not net filesystem
reclamation. The active owner-fork step and retained RT toolkit stay in the
same build root,under3GB. [Removed](../../archive/experiments/rt-live/file-fork-debug-data/cleanup.csv),
[retained](../../archive/experiments/rt-live/file-fork-debug-data/retained.csv),
[readback](../../archive/experiments/rt-live/file-fork-debug-data/post-retirement-readback.csv).
