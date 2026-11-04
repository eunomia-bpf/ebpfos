# Robust futex broken chain — retained report

Commands retain their original repository working-directory context.

## Original README

# A bad robust-list node and later owner-death cleanup

**Question:** does an inaccessible first node prevent cleanup of later locks
whose nodes and words remain accessible? Can a pending pointer rescue them?

**Setup:** native C++17 in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0, QEMU 8.2.2.
An explicit robust-list head and two offset-8 nodes occupy separate pages of
shared anonymous memory. A child registers the list, owns both words, and
blocks on a command pipe. One parent waiter sleeps on the second word using
shared-key `FUTEX_WAIT_BITSET`, match-any mask and a one-second absolute
monotonic deadline. No waiter uses the first word.

After proc confirms actual sleep, a command makes the child change its first
page's protection and acknowledge completion. Proc confirms its new permissions,
the head and second page still writable, the parent's first page still writable,
and the child blocked again before exit. Each case has an untouched child/list/
waiter reference in the same initial state. Six sequential repetitions per
policy; both forks precede threads. These are constructed robust ABI states,
not a pthread mutex implementation or a compiled component.

**Result:** 36 cases completed, 72 owners reaped, 72 waiters joined; final wakes
found no registrations. Every reference cleaned up the second lock. `H` means
owner TID plus `FUTEX_WAITERS`; `D` means `FUTEX_WAITERS | FUTEX_OWNER_DIED`.

| First node action/state | First / second after exit, 6/6 | Second wakes naturally | Change median, us |
|---|---|---|---|
| Retain writable, held | D / D | Yes | 0.405 |
| No access, held | H / H | No | 25.19 |
| Read-only, held | H / H | No | 14.30 |
| Bypass first in head, then no access | H / D | Yes | 14.70 |
| No access, held; second also pending | H / H | No | 19.61 |
| Read-only; first word initially zero | 0 / D | Yes | 17.52 |

All 18 stranded waiters remained asleep across a deliberate 5 ms observation.
A manual wake drained each without changing its held word. The bypass control
drops first-lock cleanup; it is not a correct retirement procedure. Raw waits
return zero on wake, which does not establish mutex acquisition or recovery.

Protection changes plus clocks (and the head store for bypass) took
9.34–7,856.70 us; timing excludes command acknowledgement and proc inspection.
Natural candidate returns took 0.047–3.448 ms after the timestamp just before
owner exit, median 0.152 ms; references 0.037–6.200 ms. Quiet observations took
5.09–11.75 ms; manual wake to return 45.28–1,163.91 us. Scheduling outliers are
retained; these costs are not complete retirement pauses or latency bounds.
The guest selected `kvm-clock`.

**What it teaches:** cleanup depends on the entire preceding traversal and,
for held locks, writable words. A bad earlier node can suppress cleanup of an
accessible later node and its pending operation. Storage retained in the
parent's address space does not supply access in the dying owner's address space.
[Lesson](../lessons/robust-futex-exit-state.md#px1-robust-futex-traversal-fault).

**Raw:** [compressed console/build/version logs, commands and checked analysis](../../results/px1-robust-futex-broken-chain-20261010a).
All records parsed without repair. Results untracked; image read in place;
temporary executable/initramfs removed. No whole-image batch ran.
No BTF migration, PI locking, code replacement or actual storage reclamation.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --native \
  --probe experiments/proto/archive/process-versions/robust-futex-broken-chain \
  --out results/px1-robust-futex-broken-chain-REPEAT
```

**Next question:** can a migration that retains every word but reorders nodes
change which locks receive owner-death cleanup when the list exceeds Linux's
traversal limit?
