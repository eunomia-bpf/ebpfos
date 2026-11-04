# Selective futex wakes across requeue and rollback

Native C++17; four-vCPU KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63;
GCC 13.3.0, QEMU 8.2.2. Two candidates sleep in
`FUTEX_WAIT_BITSET_PRIVATE`: disjoint masks 1/2, expected word 7, individual
absolute monotonic one-second deadlines. Mask 1 queues before creating mask 2.
Proc state/syscall arguments/wait channel confirm sleep and captured masks.
Each case has an untouched reference pair with masks 1/2.

Keep registrations; `FUTEX_CMP_REQUEUE_PRIVATE` moves both (wake zero, move two);
or move/reverse before any wake. Negative control: handled `SIGUSR1` interrupts
both waits; observe `EINTR`/empty original queue, explicitly retry at new word
with `FUTEX_BITSET_MATCH_ANY`, preserving original absolute deadlines. Three
words remain alive/value 7. Eight sequential cases/policy, 32 total.

**Result:** 32 cases pass; 128 waiter threads joined; final wakes find zero
registrations, no live waiter.

| Candidate policy | Wake with mask 4, 8/8 cases | Subsequent selective wakes |
|---|---:|---|
| Retain registrations | 0 | Mask 2 wakes only waiter 2; mask 1 then wakes waiter 1 |
| Requeue both | 0 | Same selection |
| Requeue and reverse | 0 | Same selection |
| Recreate with default mask | 2 | Both already returned from mask 4 |

Every reference rejects mask 4 and selects waiter 2 then 1. After first
selective wake, proc confirms mask-1 waiter asleep across deliberate 5 ms.
Woken calls return 0/read original 7: selection, not application predicate completion.

Forward requeue: move 2.24–2.96 us (median 2.66); rollback 1.76–36.24 us
(median 2.42). Reverse 0.51–1.27 us (median 0.57).
Signal/retry/proc checks 123.46–5878.65 us (median 133.65), long first case
retained. Mask-4 observation 5.20–5.76 ms; candidate selective sequences
5.42–7.95 ms, reference 5.37–8.01 ms, including deliberate 5 ms sleep,
proc reads/joins. Clock/scheduling/syscall/test costs, not switching bounds.
Guest uses `kvm-clock`; remote-CPU clocksource watchdog timeout retained.

**Finding/open:** word bytes/queue address omit each registration's wake mask.
Requeue/reversal preserve it with empty destination; default-mask recreation
changes selection despite equal values/deadlines.
[Lesson](../../../../../archive/lessons/futex-address-and-wait-state.md#px1-futex-wake-bitset-state).
Next: with existing destination waiters/partial source move, does reversal
restore the original next recipient?

Native diagnostic, zero eBPF admissions. No BTF migration, code replacement,
application progress, storage retirement, automatic restart, shared/PI futexes,
or concurrent rollback arrivals. Negative control explicitly retries after
EINTR; not transparent Linux restart.

[Compressed raw logs, commands and checked analysis](../../../../../results/px1-futex-requeue-bitset-20261010a).
Two input-device notices split record 4; watchdog splits record 27.
`analysis.json` records exact removal only from parsing view and checks all
32 complete records; raw/runner's partial summary unchanged. Results untracked;
image read in place; temporary executable/initramfs removed; no batch.
[Full report/reproduction](../../../../../archive/history/2026-10-10-proto-futex-requeue-bitset-rounds.md).
[Preservation audit](../../../../../results/docs-cleanup-futex-requeue-bitset-20261010.tar.gz).
