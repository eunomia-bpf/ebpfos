# Automatic futex restart re-read an unmapped or reused word

A private wait registration can survive removal of its original mapping, but
automatic restart depends on that mapping again. Preserving the queued key and
deadline alone does not preserve the call's observable outcome.

## What happened

The native KVM [unmap/restart prototype](../../experiments/proto/archive/process-versions/futex-unmap-restart/README.md)
on 2026-10-10 ran 30 candidate/reference cases.
[8ac0566a](https://github.com/eunomia-bpf/ebpfos/commit/8ac0566a)
records native C++17/GCC 13.3.0 and four-vCPU KVM with Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63 and QEMU 8.2.2. Raw evidence:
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

All 60 children were reaped, 30 waiter threads joined and final wakes found
no registrations. Candidate/reference duration differences retain a +601.87 us
retained-case outlier; none is a general timing bound. One exact stack-depth
notice split the final serial record. Analysis reconstructs only its parsing
view and retains the notice text; raw output stays unchanged. The
[history report](../history/2026-10-10-proto-futex-unmap-restart-rounds.md)
retains reproduction and scope.

## Root cause

In [futex/waitwake.c](../../kernel/kernel/futex/waitwake.c), the interrupted
timed wait saves its original address, expected value and absolute expiry in
the restart block. `futex_wait_restart` calls `futex_wait` with those saved
arguments. `futex_wait_setup` reads the word again: inaccessible memory returns
an access error, and a different value returns `EWOULDBLOCK` (`EAGAIN`). The
private key can be derived without a VMA, as the
[queued-waiter prototype](px1-futex-unmap-registration.md) showed, but that
does not eliminate the restarted wait's word read. The causal explanation
is an inference from that source and the controlled outcomes, rather than
a direct trace of each fast restart failure.

## Options and trade-offs

Retaining the source mapping preserves this read until old calls and their
restart state drain, at a memory and potentially long quiescence cost.
A defined migration of restart arguments
would have to preserve both the original condition meaning and Linux's return
behavior; it was not implemented here. Recreating equal bytes at the same
address allowed restart to block again in this test, but does not prove that
the old caller belongs to the replacement object. Suppressing the error or
blindly retrying would change the measured Linux outcome.
This control performs no eBPF load: a future restart/migration implementation
must be compiled and stock-admitted independently. Source-faithful mapping
and restart handling fits [Design P4/P5](../design.md); designing and testing
that protocol is substantial work. The measured durations include scheduling
and syscall costs and supply no performance estimate for compiled switching.

## Decision and rule location

[Design Safety](../design.md) owns wait restart, quiescence and abstract-state
preservation; P4 owns faithful Linux behavior. This adds a mapping-dependence
observation to the [saved restart-address lesson](px1-futex-restart-address-deadline.md),
not a product rule, eBPF admission or transparent restart algorithm.
No requeue, wake delivery, handled signals, shared/PI futexes or code replacement
was tested. Retaining only a queue key and expiry is insufficient for the
source's automatic restart path; no transparent restart algorithm was delivered.

## Notice it early

Trace the saved restart arguments and every access made when wait setup
runs again. Compare unmap with and without automatic restart, and changed
with equal replacement values at the same address. Observe actual sleep
and stopped state before attributing errors to restart; keep user retries
and post-return stale accesses out of this particular control.

## Related lessons

[Saved restart address and deadline](px1-futex-restart-address-deadline.md),
[queued registration after unmap](px1-futex-unmap-registration.md),
[late waker and address reuse](px1-futex-address-reuse.md),
[relative timeout replay](futex-relative-timeout-replay.md),
[interleaved serial records](interleaved-serial-records.md).
