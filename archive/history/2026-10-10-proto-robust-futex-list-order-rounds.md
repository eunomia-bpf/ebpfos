# Robust futex list order — retained report

Commands retain their original repository working-directory context.

## Original README

# List order at the robust owner-death traversal limit

**Question:** can retaining every word and list member while reordering nodes
change owner-death cleanup beyond Linux's traversal limit?

**Setup:** native C++17 in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0, QEMU 8.2.2.
A child registers an explicit robust list of 2,048 or 2,049 held nodes and
blocks in a pipe read. All words contain its TID plus `FUTEX_WAITERS`; all
nodes stay writable and at the same addresses. Proc confirms owner sleep;
`get_robust_list` confirms the registered head. Two parent waiters sleep on
the original last two words with shared-key `FUTEX_WAIT_BITSET`, match-any
mask and a one-second absolute monotonic deadline. Proc confirms actual sleep.

Swap the last two list positions using three pointer assignments, optionally
restore them before owner exit, or retain the order. Check every live word
unchanged and every link in the final order before exit; check every word's
cleanup state after reaping the owner. Pending cases keep the original last
node B as `list_op_pending`. Each case has a separate untouched owner/list and
two reference waiters with the same initial count and pending state. Six
sequential repetitions per policy; both forks precede all four threads.

**Result:** all 36 cases completed, 72 owners reaped, 144 waiters joined;
final wakes on all four sampled words found no registrations. A and B name
the original last two nodes; in the 2,049-node cases they initially occupy
positions 2,048 and 2,049. `H` is the original held word; `D` is
`FUTEX_WAITERS | FUTEX_OWNER_DIED`, with the owner TID cleared.

| Nodes / action | Pending | Final A / B, 6/6 | Words changed to D |
|---|---|---|---|
| 2,048; retain | Null | D / D | 2,048 |
| 2,049; retain | Null | D / H | 2,048 |
| 2,049; swap A and B | Null | H / D | 2,048 |
| 2,049; swap, then restore | Null | D / H | 2,048 |
| 2,049; retain | B | D / D | 2,049 |
| 2,049; swap A and B | B unchanged | H / D | 2,048 |

References kept the original-order outcome, including the native omission
beyond the limit. All 24 omitted candidate waiters and 18 omitted reference
waiters stayed asleep across a deliberate 5 ms observation; manual wakes
drained them without changing their held words. Raw waits returned zero on
wake; mutex acquisition and recovery were not implemented.

Relinking plus two clock calls took 0.320–0.700 us, median 0.405 us; restoring
the three pointers took 0.160–0.190 us, median 0.170 us. Timing excludes owner
quiescence and full-list checks. Natural candidate returns took 0.421–1.297 ms
from the timestamp just before owner exit, median 0.834 ms; references
0.499–1.162 ms. Quiet observations took 5.13–7.19 ms; manual wake to return
34.63–155.45 us. The guest selected `kvm-clock`; all outliers are retained.
These costs do not establish complete migration pauses or latency bounds.

**What it teaches:** bounded traversal makes list order observable. A pending
node still consumes a traversal slot when its regular cleanup is skipped;
handling it afterward cannot recover the displaced node. Exact counts and
retained values alone miss the change in lock identity and wake delivery.
[Lesson](../lessons/robust-futex-exit-state.md#px1-robust-futex-bounded-order).

**Raw:** [compressed console/build/version logs, commands and checked analysis](../../results/px1-robust-futex-list-order-20261010a).
All records parsed without repair; `omitted_index == count` means none.
Results untracked; image read in place; temporary executable/initramfs removed.
No whole-image batch, BTF migration, PI lock, compiled component, concurrent
owner mutation or memory reclamation.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --native \
  --probe experiments/proto/archive/process-versions/robust-futex-list-order \
  --out results/px1-robust-futex-list-order-REPEAT
```

**Next question:** when a component owns a POSIX timer, can deleting that timer
remove a signal notification already pending, or must that notification keep
its original data and lifetime through retirement?
