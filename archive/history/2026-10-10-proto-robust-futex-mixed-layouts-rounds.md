# Robust futex mixed layouts — retained report

Commands retain their original repository working-directory context.

## Original README

# One robust-list offset across two layouts

**Question:** can one owner's robust list contain locks with two different
link-to-futex offsets, and clean up both by changing `futex_offset`?

**Setup:** native C++17 in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0, QEMU 8.2.2.
Two explicit C++ layouts put the held word 8 or 16 bytes after the list link;
each also has a mapped, aligned unrelated field at the other offset.
A child owns two locks in one registered robust list and blocks in a pipe
read. `get_robust_list` and proc confirm registration and actual owner sleep.
The parent changes the head offset while the owner is blocked. Pending is null;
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
These wakes are diagnostic cleanup, not recovery. Raw wait returns were zero;
mutex acquisition and `EOWNERDEAD` recovery are outside the experiment.

The offset store plus two clock calls took 0.170–0.780 us, median 0.205 us;
this excludes quiescing, migration and publication. Natural candidate returns
took 0.039–5.145 ms after the timestamp immediately before owner exit, median
0.162 ms; references 0.040–7.360 ms, median 0.268 ms. Quiet observations took
5.15–14.91 ms; manual wake to return 46.48–482.57 us. Scheduling outliers are
retained. Boot reported TSC skew and selected `kvm-clock`; these are measurements,
not latency bounds.

**What it teaches:** a list-wide offset cannot describe mixed link-to-word
positions. Updating it can strand one lock, or alter an unrelated field that
happens to contain the dying owner ID. Per-object layout information alone
does not change this registration ABI.
[Lesson](../lessons/robust-futex-exit-state.md#px1-robust-futex-mixed-offsets).

**Limits:** constructed native robust ABI states, not valid mixed-layout
pthread mutexes or a Linux defect. No eBPF admission, BTF migration, concurrent
owner mutation, PI locking, code replacement or storage reclamation.

**Raw:** [compressed console/build/version logs, commands and checked analysis](../../results/px1-robust-futex-mixed-layouts-20261010a).
All 30 records parsed without repair. Results untracked; existing kernel image
read in place, temporary executable/initramfs removed. No whole-image batch.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --native \
  --probe experiments/proto/archive/process-versions/robust-futex-mixed-layouts \
  --out results/px1-robust-futex-mixed-layouts-REPEAT
```

**Next question:** does an inaccessible first robust node prevent owner-death
cleanup for later locks whose nodes and words are still accessible?
