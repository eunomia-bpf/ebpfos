# Robust futex pending — retained report

Commands retain their original repository working-directory context.

## Original README

# Pending robust operations across relocation

**Question:** is rebinding linked robust entries enough when `list_op_pending`
still names a relocated lock? What happens if migration clears that pointer?

**Setup:** native C++17 in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63; GCC 13.3.0, QEMU 8.2.2.
A child registers an explicit robust-list head in shared anonymous memory.
Construct either a held lock not yet linked, or one already linked but still
marked pending: snapshots after acquisition/before linking and after linking/
before clearing pending. These are constructed ABI states, not a pthread mutex
implementation. The word contains the owner TID and `FUTEX_WAITERS`.
`get_robust_list` confirms the head; proc confirms the owner blocked in a pipe
read before mutation. The node layout and head's futex offset stay unchanged.

A parent waiter sleeps on the original shared key in `FUTEX_WAIT_BITSET`, with
match-any mask and an absolute monotonic one-second deadline. Proc confirms
actual sleep and saved arguments. All relocation cases copy the held word,
requeue one waiter with zero wake count, and rebind a linked entry when present.
Keep, rebind or clear the pending pointer. Both allocations remain alive.
Each case has an untouched owner/waiter reference in the same initial protocol
stage. Six sequential repetitions/policy, 36 cases.

**Result:** the corrected run completed all 36 cases, reaped 72 normally exited
owners and joined 72 waiter threads. Final wakes found zero registrations.
Every reference woke naturally and read owner-death state. `H` means the held
word; `D` means `FUTEX_WAITERS | FUTEX_OWNER_DIED` with the owner TID cleared.

| Initial stage / action | Final pending pointer | Old / new word after owner exit, 6/6 | Exit wakes waiter |
|---|---|---|---|
| Unlinked; retain | Old | D / 0 | Yes |
| Unlinked; move, leave pending stale | Old | D / H | No |
| Unlinked; move, rebind pending | New | H / D | Yes |
| Unlinked; move, clear pending | Null | H / H | No |
| Linked; move list and waiter, leave pending stale | Old | D / D | Yes |
| Linked; move list, waiter and pending | New | H / D | Yes |

The two stranded policies remained asleep across a deliberate 5 ms observation;
a manual wake on the replacement then drained each without changing either
word. This is diagnostic cleanup, not a migration repair. The linked/stale case
delivered the replacement wake but also updated old storage. Its resumed frame
read H in four cases and D in two: wake delivery can precede old pending cleanup.
Rebinding pending leaves the old word H, which the saved old-address read sees.
Raw futex calls returned 0 on wake; mutex acquisition/recovery is not tested.

**Probe correction:** the first run stopped after 27 completed cases because
the probe compared that earlier read with the final post-reap word. The failing
read was not printed. The final probe accepts either valid intermediate read
in the linked/stale case, while still checking both final words. The failed
console, commands and exact pre-fix source are retained below; it was not a
Linux failure or a completed 36-case run.

Measured relocation setup medians were 8.16 us for unlinked/stale, 4.49 us for
unlinked/rebound, 3.21 us for unlinked/cleared, 2.64 us for linked/stale and
3.72 us for linked/rebound. Setup ranges across these policies were
2.55–473.89 us, including copying, list/pending stores, requeue, empty-source
wake check and clocks. Requeue alone took 1.87–472.05 us. Natural candidate
returns took 0.044–12.947 ms from immediately before owner exit; references
0.040–6.048 ms. Quiet observations took 5.16–12.95 ms; manual-wake-to-return
39.52–215.11 us. Large outliers retained. Both guests selected `kvm-clock` and
reported a remote-CPU watchdog timeout. These are noisy test costs, not bounds.

**What it teaches:** pending operations are a separate root outside the linked
list. Clearing one can drop required cleanup; leaving it stale can keep old
storage reachable even when the new word and wake appear correct.
[Lesson](../lessons/robust-futex-exit-state.md#px1-robust-futex-pending-state).

**Limits:** native diagnostic, zero eBPF admission; no BTF migration, code or
storage retirement, PI mutex, offset change, concurrent owner mutation,
zero-owner unlock window or pthread recovery algorithm.

**Raw:** [completed run and checked analysis](../../results/px1-robust-futex-pending-20261010b);
[failed run, analysis and compressed pre-fix source](../../results/px1-robust-futex-pending-20261010a).
One exact stack notice split record 26 in the failed run; its parsing view alone
is repaired. The completed run needs no record repair. Raw and runner summaries
unchanged; raw logs compressed and results untracked. Existing image read in
place, temporary executable/initramfs removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --native \
  --probe experiments/proto/archive/process-versions/robust-futex-pending \
  --out results/px1-robust-futex-pending-REPEAT
```

**Next question:** if one owner's robust list contains two node layouts, can
changing its single `futex_offset` clean up both correctly?
