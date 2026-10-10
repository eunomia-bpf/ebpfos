# Futex restart retained the deadline but returned to the old address

The native KVM [futex-signal-restart prototype](../../experiments/proto/futex-signal-restart/README.md)
moved a sleeping shared-futex waiter from an original word to a replacement,
then interrupted it about 80 ms into a 200 ms timed wait. Eight cases of
stop/continue resumed through `restart_syscall` at the original key, despite
the successful initial requeue. They timed out after 200.11–200.25 ms, including
the 20.34–21.55 ms stopped interval. Evidence:
`results/px1-futex-signal-restart-20261010a/console.log.gz`.

In [futex/waitwake.c](../../kernel/kernel/futex/waitwake.c), interrupted timed
`futex_wait` builds its restart record from the call's `uaddr`, value and absolute
timeout. `futex_wait_restart` uses those recorded arguments. Requeue updates
the queued waiter's key, not that saved call address; restart can reconstruct
an old-key registration. This adds a concrete restart path to the
[saved-pointer finding](px1-futex-key-saved-pointer.md).

Handled `SIGUSR1` with `SA_RESTART` returned `EINTR` in all 24 handled cases.
The eight without explicit retry completed at 80.30–80.46 ms and retained no
wait registration. On x86, [signal handling](../../kernel/arch/x86/kernel/signal.c)
converts `ERESTART_RESTARTBLOCK` to `EINTR` for a delivered handler; it does not
apply the same `SA_RESTART` decision as the `ERESTARTSYS` case.

Explicitly retrying the old address with the full relative timeout recreated
the old queue and finished at 280.40–280.71 ms, 80.20–80.49 ms later than the
reference duration. Explicitly retrying the replacement with the original
monotonic deadline began at the new key and finished at 200.13–200.40 ms.
That second policy preserves address/deadline in this control but turns an
observable handled interruption into a continuing wait. It therefore does
not establish transparent Linux behavior for an arbitrary restart point.

Non-waking requeue probes identify the key after each restart/retry and move
it again before timeout. Separate untouched child waiters provide the native
duration references. Each policy has eight repetitions; all 64 children exit
normally and are reaped, words remain 7, and final wakes find no waiters.
Original storage is retained throughout. Private/PI futexes, new arrivals,
multiple signals and component-code or storage retirement remain untested.

A restart obligation includes queue identity, deadline and interruption
semantics. Repairing the queued effect once cannot establish that every later
restart keeps it repaired. [Design Safety](../design.md) owns wait restart,
abstract-state preservation and effect rebinding. This is a measured Linux
restart trap, not a product runtime or admission rule. LS owns the index.
