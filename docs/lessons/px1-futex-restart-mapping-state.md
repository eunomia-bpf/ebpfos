# Automatic futex restart re-read an unmapped or reused word

A private wait registration can survive removal of its original mapping, but
automatic restart depends on that mapping again. Preserving the queued key and
deadline alone does not preserve the call's observable outcome.

## Evidence and cause

The native KVM [unmap/restart prototype](../../experiments/proto/futex-unmap-restart/README.md)
on 2026-10-10 ran 30 candidate/reference cases. Raw evidence:
`results/px1-futex-unmap-restart-20261010a/console.log.gz`; all case fields and
timings are checked in that directory's `analysis.json`.

The candidate waiter made exactly one user invocation of `FUTEX_WAIT_PRIVATE`
with a 200 ms timeout. Its controller removed or replaced the private mapping
after observing actual sleep. Proc confirmed the old syscall still slept after
unmap; `mincore` confirmed the address had no mapping. The parent then either
left the child running or stopped it around 60 ms, observed the stop, held it
for 20 ms and continued it. No old code dereferenced the word after return.

All six unmapped/no-stop calls expired with `ETIMEDOUT` at 200.12–200.19 ms.
All six unmapped/stop-continue calls instead returned `EFAULT` at 80.60–80.73 ms,
97.77–148.77 us after sending continue. Replacing the word at its original
address with value 8 produced `EAGAIN` in all six cases at 80.54–80.88 ms.
Retaining the original mapping or replacing it with another word containing 7
preserved timeout in twelve cases; those waits were observed in `restart_syscall`.
The fast error path was not directly traced; its cause below follows from the
source and controlled stop/continue outcomes.

In [futex/waitwake.c](../../kernel/kernel/futex/waitwake.c), the interrupted
timed wait saves its original address, expected value and absolute expiry in
the restart block. `futex_wait_restart` calls `futex_wait` with those saved
arguments. `futex_wait_setup` reads the word again: inaccessible memory returns
an access error, and a different value returns `EWOULDBLOCK` (`EAGAIN`). The
private key can be derived without a VMA, as the
[queued-waiter prototype](px1-futex-unmap-registration.md) showed, but that
does not eliminate the restarted wait's word read.

## Options and trade-offs

Retaining the source mapping preserves this read until old calls and their
restart state drain, at a memory cost. A defined migration of restart arguments
would have to preserve both the original condition meaning and Linux's return
behavior; it was not implemented here. Recreating equal bytes at the same
address allowed restart to block again in this test, but does not prove that
the old caller belongs to the replacement object. Suppressing the error or
blindly retrying would change the measured Linux outcome.

## Rule location and limits

[Design Safety](../design.md) owns wait restart, quiescence and abstract-state
preservation; P4 owns faithful Linux behavior. This adds a mapping-dependence
observation to the [saved restart-address lesson](px1-futex-restart-address-deadline.md),
not a product rule, eBPF admission or transparent restart algorithm.
No requeue, wake delivery, handled signals, shared/PI futexes or code replacement
was tested. All 60 children were reaped, 30 waiter threads joined and final wakes
found no registrations. Candidate/reference duration differences include a
retained-case +601.87 us outlier; none is a general timing bound.

One exact stack-depth notice split the final serial record. Analysis reconstructs
only its parsing view and retains the notice text; raw output stays unchanged.
