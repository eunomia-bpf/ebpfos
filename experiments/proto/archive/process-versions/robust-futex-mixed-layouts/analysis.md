# One robust-list offset across two layouts

**Setup:** native C++17 in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0, QEMU 8.2.2.
Two explicit C++ layouts put the held word 8 or 16 bytes after the list link;
each also has a mapped, aligned unrelated field at the other offset.
Child owns two locks in one robust list, blocks in pipe read; get_robust_list/proc confirm registration/sleep.
Parent changes head offset while owner blocked; pending null;
both nodes and every field remain mapped. No mutex implementation is copied.

One parent waiter per held word sleeps on its shared key using
`FUTEX_WAIT_BITSET`, match-any mask and a one-second absolute monotonic deadline.
Proc confirms actual sleep and arguments. Each case has a separate untouched
owner with two offset-8 nodes and two reference waiters. Six sequential
repetitions of each policy; both forks precede the four waiter threads.

**Result:** all 30 cases completed: 60 owners reaped, 120 threads joined,
zero remaining registrations in final wakes. Every reference cleaned up both
locks. `H` is the original owner TID plus `FUTEX_WAITERS`; `D` is
`FUTEX_WAITERS | FUTEX_OWNER_DIED`, with the TID cleared.

| Node offsets | Head offset at exit | First / second word, 6/6 | Unrelated field changed |
|---|---|---|---|
| 8 / 8 | 8 | D / D | No |
| 16 / 16 | 16 | D / D | No |
| 8 / 16 | 8 | D / H | No |
| 8 / 16 | Changed 8 to 16 | H / D | No |
| 8 / 16; first unrelated field contains H | Changed 8 to 16 | H / D | First field becomes D |

Ordinary unrelated fields contain `0x3fffffff`, which does not match the
owner. Each mixed case left one waiter asleep across a deliberate 5 ms
observation. A manual wake then drained it without changing its held word.
Diagnostic wakes are not recovery; raw wait returns zero;
mutex acquisition and `EOWNERDEAD` recovery are outside the experiment.

The offset store plus two clock calls took 0.170–0.780 us, median 0.205 us;
this excludes quiescing, migration and publication. Natural candidate returns
took 0.039–5.145 ms after the timestamp immediately before owner exit, median
0.162 ms; references 0.040–7.360 ms, median 0.268 ms. Quiet observations took
5.15–14.91 ms; manual wake to return 46.48–482.57 us. Scheduling outliers are
retained. Boot reported TSC skew and selected `kvm-clock`; these are measurements,
not latency bounds.

**Open:** list-wide offset cannot describe mixed layouts; changing it strands one lock or changes an unrelated owner-ID field. Per-object layout information does not change registration ABI. Inaccessible-node cleanup remains untested.
[Lesson](../../../../../archive/lessons/robust-futex-exit-state.md#px1-robust-futex-mixed-offsets).

**Limits:** constructed native robust ABI states, not valid mixed-layout
pthread mutexes or a Linux defect. No eBPF admission, BTF migration, concurrent
owner mutation, PI locking, code replacement or storage reclamation.

**Raw:** [compressed console/build/version logs, commands and checked analysis](../../../../../results/px1-robust-futex-mixed-layouts-20261010a).
30 records parsed without repair; existing image read in place; executable/initramfs removed; no whole-image batch.

[Full report/reproduction](../../../../../archive/history/2026-10-10-proto-robust-futex-mixed-layouts-rounds.md). [Audit](../../../../../results/docs-cleanup-robust-futex-mixed-layouts-20261010.tar.gz).
