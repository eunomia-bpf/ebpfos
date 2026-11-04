# Shared-address-space callers during view updates, 2026-10-16

Two BusyBox-launched process groups each run two policy-calling threads while
their main thread alternates the process's memory-policy version 256 times.
Both groups share Linux's file/page-cache implementation. Separate native
and compiled four-CPU, 2-GB KVM guests pass; no kernel change was needed.

| Observation | Native | Compiled |
|---|---:|---:|
| Additional updates / VMA binding replacements | 512 / 17,920 | 512 / 17,920 |
| Callback invocations during concurrent updates | 1,526,714,368 | 1,158,104,064 |
| Batches checked against a completed update | 1,476,244 | 1,111,413 |
| Batches whose userspace brackets cross an update | 14,688 | 19,548 |
| Errors | 0 | 0 |

The threads call the existing diagnostic measurement ioctl on a real, unsplit
file VMA. Each ioctl holds the mm read lock, resolves its operations pointer,
then calls the selected policy 1,024 times. Every sum must be entirely deny
or entirely allow. A userspace epoch brackets the separate FD selection and
rebind operation. When a batch starts and ends in the same completed epoch,
its result must match that epoch's version. Every update waits for both
threads to acknowledge the new epoch before proceeding. Epochs are test
coordination only; no epoch check enters the kernel call path.

This exercises concurrent readers against the existing mm write lock and
immutable VMA-operation replacement. A crossing userspace bracket does not
establish exactly when a callback ran inside the kernel. This is bounded
execution evidence, not a race proof. Concurrent actual `mprotect` split
calls are not measured by these reader threads; the separate phase checks
continue to exercise Linux's original split caller at fresh interior points.

The earlier five-phase test also passes in each guest: eight updates,
150 replacements, 128 policy checks, 40 private COW pairs, four rejected
updates with eight unchanged-policy checks, plus 1,002 earlier object/file
checks. Forked children keep their original versions throughout the parent
stress. Both verified view graphs survive with child mappings alone, then
retire after the final unmap. The same live RT manager publishes eight
tables, refuses ten requests, and passes real-entry readback, switch and
restore checks. No extra program load occurs during the 512 stress updates.

Before starting the threads, callback-plus-loop medians over 640 windows
of 1,024 calls per version are **2.139 ns deny / 2.158 ns allow compiled**
versus **1.523 / 1.523 ns native**. Lookup and locking are outside the timed
loop. These are window averages from one resident copy per version, not
individual-call tails or a causal speedup. The exact previously tested kernel
is reused: its 71-byte `__split_vma` caller prefix is unchanged, with zero
added per-call version-selection instructions. Stock JIT frame cost remains.

Raw execution, worker source/binary, commands, verifier/JIT output and guest
logs: `results/pp-concurrent-20261016-01/`. Exact reused image:
`results/pp-rebind-image-20261016-01/bzImage.gz`; reused RT binaries and source
snapshots: `results/pp-rebind-20261016-01/`. Identity remains Linux 7.1.8 #6,
Clang/LLD18.1.3, CONFIG_NET=n, older pair-entry API and historical
2,048-subprogram cap. Policy graphs use two functions, verifying at 6/8
instructions; this does not establish pristine upstream-budget admission.
There is no whole-image batch or verifier/budget change. Native attachment
and rebinding remain a diagnostic carrier; RT publication and policy bodies
are verified eBPF, while page-cache/COW algorithms remain native Linux.
General direct-call routing and integration into RT's full current workload
remain open.

[Concurrency summary](../../archive/experiments/pp-process-versions/concurrent-data/concurrent-summary.csv),
[thread observations](../../archive/experiments/pp-process-versions/concurrent-data/concurrent-callers.csv),
[updates](../../archive/experiments/pp-process-versions/concurrent-data/concurrent-updates.csv),
[costs](../../archive/experiments/pp-process-versions/concurrent-data/costs.csv),
[prior phase outcomes](../../archive/experiments/pp-process-versions/concurrent-data/outcomes.csv),
[lifetimes](../../archive/experiments/pp-process-versions/concurrent-data/lifetime.csv), and
[RT journal](../../archive/experiments/pp-process-versions/concurrent-data/rt-integration.csv) reproduce with
`concurrent_report.py --run results/pp-concurrent-20261016-01 --out <directory>`.
`concurrent_run.py` reconstructs the guest with the retained image/runtime
and builds only the C caller worker with GCC 13.3 and pthreads.

After evidence commit `aacb0c625` reached origin/main, the owned build tree
was removed with no live cwd/file/mapping references. The
[retirement extract](../../archive/experiments/pp-process-versions/concurrent-data/build-retirement.csv) records 47,345,664
allocated bytes removed. Exact compressed execution inputs and the reused
image remain; no `.build/pp-*` tree remains. Raw retirement record:
`results/pp-concurrent-20261016-01/build-retirement.json.gz`.
