# A futex registration carries its own wake mask

Moving or recreating a sleeping operation must account for registration state
beyond the object's bytes. In this experiment, retaining values and deadlines
while dropping the captured futex bitset changed selective wake behavior.

## Evidence and cause

The native KVM [selective-wake prototype](../../experiments/proto/futex-requeue-bitset/README.md)
on 2026-10-10 ran 32 cases on Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63.
Raw evidence: `results/px1-futex-requeue-bitset-20261010a/console.log.gz`;
`analysis.json` checks every complete case record and reports timings.

Two candidates waited on a private word containing 7 with masks 1 and 2;
two untouched reference threads waited on another word with the same masks.
Proc confirmed actual sleep and syscall masks. Keeping registrations, requeueing
both with zero wake count, and requeueing then reversing before a wake each
rejected wake mask 4 in all eight cases. Mask 2 subsequently woke only waiter 2;
waiter 1 remained asleep across a 5 ms observation before its mask-1 wake.
The abandoned address had no queued waiter and all retained words remained 7.

The negative control delivered a handled signal, observed both original waits
return EINTR, and explicitly retried them at the replacement word using
`FUTEX_BITSET_MATCH_ANY`. It retained each absolute monotonic deadline and
confirmed both new registrations asleep with that mask. Mask 4 then woke both
in every case, while all references rejected it. Calls returned 0 without a
word change; a futex return is not evidence that an application predicate holds.
The observed difference is wake selection and count, not a Linux error.

The inspected [wait implementation](../../kernel/kernel/futex/waitwake.c)
assigns the caller's bitset to `futex_q.bitset`; the wake path selects a queued
task only when that mask intersects the requested wake mask. The inspected
[requeue implementation](../../kernel/kernel/futex/requeue.c) changes queue
membership, lock pointer and key while retaining the existing registration's
bitset. This explains the measured selection. The checkout source was inspected
for this mechanism; it is not an assertion that every current source file was
used to build the existing guest image.

## Options and trade-offs

Preserving the native registration retained its mask without waking either
task. Recreating the registration would require carrying the captured mask
alongside the address, expected value and deadline; using the ordinary default
changed behavior here. This alone would still not preserve signal return
semantics or a suspended caller's saved pointers. Original storage stayed live,
and explicit retry consumed an observable EINTR in the negative control.
An object-layout migration therefore needs an account of sleeping operations
and their registrations in addition to retained fields.

## Rule location and limits

[Design Safety and P4](../design.md) own abstract-state preservation and faithful
Linux behavior. This adds registration-mask evidence to the
[saved-pointer lesson](px1-futex-key-saved-pointer.md), without adding a product
rule or a transparent restart algorithm. It demonstrates neither eBPF admission
nor safe retirement. No shared/PI futex, automatic restart, application predicate
loop, concurrent queue arrival or nonempty migration destination was tested.
All 128 threads joined and final wakes found no registrations.

Requeue took 1.76–36.24 us; reversal 0.51–1.27 us. The full signal/retry setup
with proc checks took 123.46–5878.65 us. Timing includes clocks and scheduling,
retains outliers and is not a bound. The guest selected kvm-clock and reported
a watchdog timeout. Three exact serial notices split two case records; analysis
removes only those notices in its parsing view and leaves raw output unchanged.
