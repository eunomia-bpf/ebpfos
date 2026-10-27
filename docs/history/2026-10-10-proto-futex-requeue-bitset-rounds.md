# Futex requeue bitset — retained report

Commands retain their original repository working-directory context.

## Original README

# Selective futex wakes across requeue and rollback

**Question:** does requeue preserve a waiter's selective wake mask, including
after rollback? Is copying the word and rebuilding the wait enough?

**Setup:** native C++17 in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63; GCC 13.3.0, QEMU 8.2.2.
Two candidate threads sleep in `FUTEX_WAIT_BITSET_PRIVATE`, with disjoint masks
1 and 2, expected word 7 and individual absolute monotonic one-second deadlines.
The mask-1 candidate is observed queued before creating mask 2. Proc state,
syscall arguments and wait channel confirm actual sleep and captured masks.
Each case also has an untouched reference pair with masks 1 and 2.

Keep the candidate registrations, move both with `FUTEX_CMP_REQUEUE_PRIVATE`
(wake zero, move two), or move and immediately reverse them before any wake.
A negative control interrupts both original waits with handled `SIGUSR1`,
observes `EINTR` and an empty original queue, then explicitly retries at the new
word with `FUTEX_BITSET_MATCH_ANY`, retaining each original absolute deadline.
All three words stay alive and contain 7. Eight sequential cases/policy, 32 total.

**Result:** all 32 cases passed, 128 waiter threads joined, final wakes found
zero registrations and no waiter remained live.

| Candidate policy | Wake with mask 4, 8/8 cases | Subsequent selective wakes |
|---|---:|---|
| Retain registrations | 0 | Mask 2 wakes only waiter 2; mask 1 then wakes waiter 1 |
| Requeue both | 0 | Same selection |
| Requeue and reverse | 0 | Same selection |
| Recreate with default mask | 2 | Both already returned from mask 4 |

Every reference rejected mask 4 and selected waiter 2 then waiter 1. After the
first selective wake, proc confirms the mask-1 waiter remains asleep across
a deliberate 5 ms observation. Woken calls returned 0 and read original value
7; this checks wake selection, not completion of an application predicate.

Forward requeue took 2.24–2.96 us in the move cases (median 2.66 us), and
1.76–36.24 us in rollback cases (median 2.42 us). Reverse took 0.51–1.27 us
(median 0.57 us). Signal/retry setup plus proc checks took 123.46–5878.65 us
(median 133.65 us); the long first case is retained. Mask-4 observation windows
took 5.20–5.76 ms. Candidate selective sequences took 5.42–7.95 ms and reference
sequences 5.37–8.01 ms, including the deliberate 5 ms sleep, proc reads and joins.
These are measured syscall/test costs with clocks and scheduling, not switch
latency bounds. The guest selected `kvm-clock` and reported one remote-CPU
clocksource watchdog timeout; it is retained in raw output.

**What it teaches:** the word's bytes and queue address omit each registration's
wake mask. Native requeue retained that state, and reversal preserved it in
this empty-destination setup. Recreating a wait with a default mask changed
observable wake selection despite unchanged values and deadlines.
[Lesson](../lessons/futex-address-and-wait-state.md#px1-futex-wake-bitset-state).

**Limits:** native diagnostic, zero eBPF admission; no BTF migration, code
replacement, application progress, storage retirement, automatic signal restart,
shared/PI futexes or concurrent arrivals during rollback. The negative control
uses an explicit user retry after EINTR; it is not transparent Linux restart.

**Raw:** [compressed console/build/identity logs, commands and checked analysis](../../results/px1-futex-requeue-bitset-20261010a).
Two input-device notices split record 4; a watchdog notice split record 27.
`analysis.json` records their exact removal only from the parsing view and
checks all 32 complete records; raw and the runner's partial summary are unchanged.
Results untracked; existing image read in place; temporary executable/initramfs
removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --native \
  --probe experiments/proto/archive/process-versions/futex-requeue-bitset \
  --out results/px1-futex-requeue-bitset-REPEAT
```

**Next question:** when the destination already has waiters and only some source
waiters move, does reversing requeue restore the original next wake recipient?
