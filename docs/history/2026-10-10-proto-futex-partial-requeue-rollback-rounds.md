# Futex partial requeue rollback — retained report

Commands retain their original repository working-directory context.

## Original README

# Partial futex requeue is not undone by reversing its count

**Question:** with a nonempty destination, does reversing a partial requeue
restore the original registrations and next wake recipient?

**Setup:** native C++17 in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63; GCC 13.3.0, QEMU 8.2.2.
Waiters 1 and 2 enroll on source A in that order; waiter 3 then enrolls on B.
Each sleeps in `FUTEX_WAIT_BITSET_PRIVATE`, with mask 1, 2 or 4 respectively,
expected value 7 and an absolute monotonic one-second deadline. Proc confirms
actual sleep and captured arguments before enrolling the next waiter.
An untouched reference group enrolls in the same order on its own A and B.

Keep registrations, requeue one from A to B and reverse one, or reverse both
destination registrations. All requeues use `FUTEX_CMP_REQUEUE_PRIVATE`, wake
zero and compare 7. An empty-destination control parks waiter 3 on C before
moving/reversing one between A and B. The same eight B offsets within a
page-aligned array (4, 512, 1020, 1528, 2036, 2544, 3052, 3560 bytes from A)
are used for every policy: 32 sequential cases, not 32 identical repetitions.
All words stay alive and unchanged. No new waiter arrives during migration.

After reversal, proc confirms all candidates remain asleep across 5 ms and
mask 8 wakes none. One ordinary wake on A selects the first recipient. Distinct
masks then identify each remaining registration's key while draining it.

**Result:** all 32 diagnostic cases passed; all 192 threads joined and final
wakes found zero registrations. Every reference selected waiter 1 first and
retained membership `{1:A, 2:A, 3:B}`.

| Policy | Membership after operation, all 8 offsets | First A recipient |
|---|---|---:|
| Untouched | 1:A, 2:A, 3:B | 1 |
| Move one, reverse one from occupied B | 1:B, 2:A, 3:A | 2 |
| Move one, reverse both from occupied B | 1:A, 2:A, 3:A | 2 |
| Move one, reverse one from initially empty B | 1:A, 2:A, 3:C | 2 |

Reversing one preserved source/destination counts but exchanged the moved
waiter with the destination's resident. Reversing both also captured that
resident. An empty destination restored membership while changing the measured
next recipient. No task woke during either requeue, and all calls eventually
returned 0 and read original value 7; this measures registration state and wake
selection, not application progress or a Linux FIFO guarantee.

| Requeue policy | Forward min/median/max, us | Reverse min/median/max, us |
|---|---:|---:|
| Occupied B, reverse one | 1.66 / 3.16 / 4.33 | 0.41 / 0.60 / 0.81 |
| Occupied B, reverse both | 1.63 / 2.40 / 3.30 | 0.46 / 0.66 / 0.91 |
| Empty B | 1.99 / 2.74 / 3.99 | 0.46 / 0.74 / 0.93 |

The quiet observation took 5.24–5.36 ms including its deliberate sleep and
proc reads. First-wake syscalls took 14.26–85.91 us; candidate returns took
30.21–200.02 us from immediately before that wake, references 4.95–130.17 us.
Costs include clocks and scheduling; outliers retained, selected clocksource
`kvm-clock`. These are measured test costs, not switch or wake latency bounds.

**What it teaches:** reversing queue direction and count is not an inverse
over waiter identities or queue position. Checking copied words or queue
counts would miss this failed restoration.
[Lesson](../lessons/futex-address-and-wait-state.md#px1-futex-requeue-not-inverse).

**Limits:** native diagnostic, zero eBPF admission; no BTF migration, code
replacement, storage retirement, signals, shared/PI futexes, application
predicate loop or concurrent arrivals. Kernel queue buckets were not traced;
the measured order is not promised for other addresses, priorities or images.

**Raw:** [compressed console/build/identity logs, commands and checked analysis](../../results/px1-futex-partial-requeue-rollback-20261010a).
One input-device notice split record 7. `analysis.json` records its exact removal
only from the parsing view and checks all complete records; raw and the runner's
partial summary are unchanged. Results untracked; existing image read in place;
temporary executable/initramfs removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --native \
  --probe experiments/proto/archive/process-versions/futex-partial-requeue-rollback \
  --out results/px1-futex-partial-requeue-rollback-REPEAT
```

**Next question:** after relocating a held robust futex, does owner exit deliver
the owner-death state and wake to the replacement word or the recorded old one?
