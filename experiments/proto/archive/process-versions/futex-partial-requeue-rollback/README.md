# Partial futex requeue is not undone by reversing its count

Native C++17; four-vCPU KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63;
GCC 13.3.0, QEMU 8.2.2. Waiters 1/2 enroll on source A in order, then 3 on B.
`FUTEX_WAIT_BITSET_PRIVATE`: respective masks 1/2/4, expected 7, absolute
monotonic one-second deadlines. Proc confirms sleep/captured arguments before
each enrollment. Untouched references enroll identically on their own A/B.

Keep registrations; move one A→B/reverse one; or reverse both destination
registrations. Empty-destination control parks waiter 3 on C before moving/reversing
one A↔B. `FUTEX_CMP_REQUEUE_PRIVATE`: wake zero, compare 7.
Eight B offsets in a page-aligned array (4, 512, 1020, 1528, 2036, 2544,
3052, 3560 bytes from A), same for every policy: 32 sequential cases,
not 32 identical repetitions. Words alive/unchanged; no migration arrivals.

After reversal, proc confirms all asleep across 5 ms; mask 8 wakes none.
One ordinary A wake selects first recipient; distinct masks identify remaining
keys during drain.

**Result:** 32 cases pass; 192 threads joined; final wakes find zero registrations.
Every reference selects waiter 1 first, membership `{1:A, 2:A, 3:B}`.

| Policy | Membership after operation, all 8 offsets | First A recipient |
|---|---|---:|
| Untouched | 1:A, 2:A, 3:B | 1 |
| Move one, reverse one from occupied B | 1:B, 2:A, 3:A | 2 |
| Move one, reverse both from occupied B | 1:A, 2:A, 3:A | 2 |
| Move one, reverse one from initially empty B | 1:A, 2:A, 3:C | 2 |

Reverse one preserved counts but exchanged moved waiter/resident; reverse both
captured the resident. Empty destination restored membership, changed next
recipient. No requeue woke tasks; all calls returned 0/read original 7.
Registration/selection diagnostic, not application progress or a Linux FIFO guarantee.

| Requeue policy | Forward min/median/max, us | Reverse min/median/max, us |
|---|---:|---:|
| Occupied B, reverse one | 1.66 / 3.16 / 4.33 | 0.41 / 0.60 / 0.81 |
| Occupied B, reverse both | 1.63 / 2.40 / 3.30 | 0.46 / 0.66 / 0.91 |
| Empty B | 1.99 / 2.74 / 3.99 | 0.46 / 0.74 / 0.93 |

Quiet observation: 5.24–5.36 ms including deliberate sleep/proc reads.
First-wake syscalls 14.26–85.91 us; candidate returns 30.21–200.02 us from
immediately before wake, references 4.95–130.17 us. Clocks/scheduling included;
outliers retained, `kvm-clock` selected. Test costs, not switch/wake latency bounds.

**Finding/open:** reversing queue direction/count does not restore waiter
identity/position; equal words/counts miss failed restoration.
[Lesson](../../../../../archive/lessons/futex-address-and-wait-state.md#px1-futex-requeue-not-inverse).
Next: does owner exit after relocating a held robust futex deliver owner-death
state/wake to the replacement or recorded old word?

Native diagnostic, zero eBPF admissions. No BTF migration, code replacement,
storage retirement, signals, shared/PI futexes, application predicate loops or
concurrent arrivals. Queue buckets untraced; recipient order not promised for
other addresses/priorities/images.

[Compressed raw logs, commands and checked analysis](../../../../../results/px1-futex-partial-requeue-rollback-20261010a).
One input-device notice split record 7; `analysis.json` records exact removal
only from parsing view and checks all records. Raw/runner's partial summary
unchanged; results untracked, image read in place, temporary executable/initramfs
removed; no batch.
[Full report/reproduction](../../../../../archive/history/2026-10-10-proto-futex-partial-requeue-rollback-rounds.md).
[Preservation audit](../../../../../results/docs-cleanup-futex-partial-requeue-rollback-20261010.tar.gz).
