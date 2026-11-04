# Linux split callers during process-view updates, 2026-10-16

Two BusyBox-launched groups each run two C threads calling `mprotect` while
their main thread changes the process's memory-policy view. The requests now
reach Linux's original `__split_vma` caller, extending the previous concurrent
measurement-ioctl test. Separate native and compiled four-CPU, 2-GB KVM guests
pass with the saved kernel and RT runtime; no kernel change was needed.
The selected routines are Linux's constant-denial `special_mapping_split`
and an intentional allow variant; neither dereferences its VMA argument.
The diagnostic carrier installs this decision in RAMFS VMA operations while
preserving their file data and original fault handlers.

| Observation per guest | Native | Compiled |
|---|---:|---:|
| View updates | 512 | 512 |
| Existing VMA bindings replaced | 278,724 | 281,248 |
| Fresh-page policy requests | 2,052 | 2,052 |
| Policy checks after completed updates, including initial checks | 1,028 | 1,028 |
| Racing requests using old / new versions | 989 / 35 | 1,001 / 23 |
| Successful permission restores | 1,017 | 1,023 |
| Shared alias bytes checked | 16,777,216 | 16,777,216 |
| Errors | 0 | 0 |

Each thread owns a bound VMA over the same 8-MB regular RAMFS file. Every
request uses a fresh interior page, separated from the previous request by
an untouched page. An allow splits the VMA at both boundaries; restoring
permissions preserves those boundaries because the existing lifetime close
callback prevents merging. A deny returns `EINVAL` before splitting. The
test checks the update's returned VMA count against the exact growth caused
by successful requests. Different native/compiled interleavings produce
different replacement counts; these counts are not a performance comparison.

Before each update the main thread releases both callers to issue one racing
request. Linux's mm write lock orders their syscalls against rebinding. The
main thread then publishes completion and waits for one fresh request from
each thread, both of which must use the new version. Threads use condition
variables outside the kernel calls; no test coordination or version check
is added to the kernel call path. Racing results show both syscall orders,
not simultaneous execution inside the lock or a general race proof.

All four mappings share the same backing pages. Disjoint markers written
through the bound mappings become visible through both groups' unbound
aliases; each group verifies the entire 8-MB contents and rendezvous values.
Page-cache and fault handlers remain the same native Linux implementation.

The earlier five-phase workload also passes: eight updates, 150 replacements,
128 policy checks, 40 COW pairs, four rejected updates/eight unchanged-policy
checks, and 1,002 earlier object/file checks per guest. Forked children keep
their original policy while the parent threads update. Both verified policy
graphs retire after the final child unmap. The same live RT manager publishes
eight views, refuses ten requests, and passes real-entry readback, switch and
restore checks throughout. The stress reuses those verified graphs.

Before the stress, callback-plus-loop medians from 640 windows of 1,024 calls
per version are **2.149 ns deny / 2.168 ns allow compiled**, versus
**1.523 / 1.523 ns native**. Lookup and locking precede the timed loop. These
are window averages from one resident code copy per version, not individual
call tails or whole-syscall costs. The exact kernel image is reused; its
71-byte `__split_vma` caller prefix is unchanged. Version selection adds no
per-call instructions; the measured total costs still include stock JIT
frame and code-layout effects.

Raw KVM execution, sources, binaries, commands, verifier/JIT output and
guest logs: `results/pp-split-20261016-01/`. Exact reused image:
`results/pp-rebind-image-20261016-01/bzImage.gz`; retained RT binaries and
source snapshots: `results/pp-rebind-20261016-01/`. Identity remains Linux
7.1.8 #6, Clang/LLD18.1.3, CONFIG_NET=n, the older pair-entry API and historical
2,048-subprogram cap. The policy graphs verify at 6/8 instructions with two
functions each; this is not pristine upstream-budget admission. Native
attachment and rebinding remain a diagnostic carrier; RT publication and
policy bodies execute as verified eBPF. General direct-call routing and
adoption in RT's full current workload remain open. No whole-image batch or
verifier/budget change was performed.

[Outcomes](../../archive/experiments/pp-process-versions/split-data/split-outcomes.csv), [every update](../../archive/experiments/pp-process-versions/split-data/split-updates.csv),
[callers](../../archive/experiments/pp-process-versions/split-data/split-callers.csv), [shared data](../../archive/experiments/pp-process-versions/split-data/split-shared.csv),
[callback costs](../../archive/experiments/pp-process-versions/split-data/costs.csv), [prior phase outcomes](../../archive/experiments/pp-process-versions/split-data/outcomes.csv),
[lifetimes](../../archive/experiments/pp-process-versions/split-data/lifetime.csv) and [RT journal](../../archive/experiments/pp-process-versions/split-data/rt-integration.csv)
reproduce with `split_report.py --run results/pp-split-20261016-01 --out <directory>`.
`concurrent_run.py --mprotect-callers` reuses the image/runtime and builds only
the GCC 13.3 C caller worker with pthreads.

After evidence commit `7470af992` reached origin/main, the owned build was
removed with no live cwd/file/mapping references. The
[retirement extract](../../archive/experiments/pp-process-versions/split-data/build-retirement.csv) records 47,411,200
allocated bytes removed. Exact compressed inputs/output and the reused
image remain; no `.build/pp-*` tree remains. Raw retirement record:
`results/pp-split-20261016-01/build-retirement.json.gz`.
