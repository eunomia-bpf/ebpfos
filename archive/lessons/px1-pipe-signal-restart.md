# Signal restart re-enters a method; it does not preserve the abandoned wait frame

Signal interruption can end an entered wait and either expose EINTR or cause a fresh method entry. Replacing every interrupted wait with an unconditional retry changes Linux's user-visible policy; retaining the abandoned frame as a permanently live old call also misstates the lifetime being replaced.

## What happened

On 2026-10-10 [32a674d6](https://github.com/eunomia-bpf/ebpfos/commit/32a674d6), [the native KVM prototype](../../experiments/proto/archive/process-versions/pipe-signal-restart/README.md)
interrupted inherited ring/linear readers after their creator changed its
creation selector. In all 24 cases the old wait returned kernel `-ERESTARTSYS`.
Without `SA_RESTART`, all 12 reads exposed EINTR and left no registered waiter
while explicit retry was held. With `SA_RESTART`, all 12 automatically entered
the read method again and installed one new waiter without exposing EINTR.
Both outcomes retained the inherited object's original file operations, layout
and wait queue, delivered matching payloads and then EOF. All 48 objects were
freed and native module unload succeeded.

The [analysis](../../experiments/proto/archive/process-versions/pipe-signal-restart/analysis.md) and [24-row CSV](../../experiments/proto/archive/process-versions/pipe-signal-restart/measurements.csv) identify four-vCPU/512-MB KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC/G++ 13.3.0 and QEMU 8.2.2. Raw: `results/px1-pipe-signal-restart-20261010a/`. Repeated module totals are not per-case counts; a zero userspace-EINTR time in restarted cases means no such observation, not zero-time interruption.

## Root cause

Linux's wait path removes an interrupted waiter before propagating the internal
restart error. The x86 signal path either converts that error to EINTR or arranges
another syscall entry according to the action's restart flag. Entry counters
show the old method returned before a second method entry; the restarted wait
is not the original kernel frame remaining active indefinitely.

Replacement/restart rules must preserve user-visible interruption policy.
Restarting every interrupted component entry would suppress observable EINTR.
Keeping every interrupted wait counted as an old live frame would also differ
from Linux's unwinding. Object/file lifetime remains separate: an unchanged
inherited fd still selects its old object's operations on the new entry even
when the task's creation selector has changed.

## Options and trade-offs

Always retrying simplifies runtime progress and suppresses the twelve measured user-visible EINTR outcomes. Pinning the abandoned frame avoids a version decision but retains a call Linux actually unwound. Re-entering according to the real signal/restart policy preserves both observed outcomes and requires entry/version selection distinct from object/file lifetime. Keeping the inherited fd unchanged selects its original operations again here; fd rebinding or partial I/O would need different controls. Compiled runtime integration adds effect/restart analysis; stock acceptance and ordinary-call/switch costs are unmeasured. The signal/gate/proc-sampling intervals include scheduling and cannot compare pure restart overhead. These choices fit [Design P4/P5 Safety](../../docs/design.md), without runtime checks as an admission path.

## Decision and rule location

[Design Safety](../../docs/design.md) owns defined wait restart points and whole-call epochs. The [native wait implementation](../../kernel/kernel/sched/wait.c) and [signal path](../../kernel/arch/x86/kernel/signal.c) supply the source behavior; this bounded control introduces no compiled replacement protocol. Object layout and code references must survive their actual separate lifetimes.

## Notice it early

Hold explicit retry until after the old waiter is inspected, and count method entries, internal errors and registered waiters separately. Check `SA_RESTART` and no-restart controls with the same inherited object. Do not infer an old live frame from a task that sleeps again, or compiled quiescence from body counters.

Task names are a native diagnostic selector, not a kernel-view runtime. No
signal handler rebound the fd, no partial I/O was committed before interruption,
and no actual code replacement, compiled eBPF or migration was tested. The
bounded device does not establish the entire Linux restart contract. Timing
outliers and unchanged compressed output remain available.

[Analysis and retained raw path](../../experiments/proto/archive/process-versions/pipe-signal-restart/analysis.md)
and [24-row CSV](../../experiments/proto/archive/process-versions/pipe-signal-restart/measurements.csv)
provide the evidence. Workstream LS maintains the lesson index.

## Related lessons

[Sleeping inherited objects](px1-sleeping-pipe-views.md), [futex restart mapping state](futex-address-and-wait-state.md#px1-futex-restart-mapping-state), [relative timeout replay](futex-address-and-wait-state.md#futex-relative-timeout-replay), [callback entry snapshots](px1-callback-entry-snapshot.md).

## A resolver pipe failure can kill its requester, 2026-10-16

The [PP resolver recovery experiment](../archive/experiments/pp-process-versions/recovery-analysis.md)
tests another distinction between a syscall error and signal delivery. A raw
write to a pipe whose reader has exited terminates the control child with
SIGPIPE; merely checking write's return value cannot recover that client.
This occurs on the private runtime protocol, independently of the verified
policy and its object leases. It does not justify changing Linux application
I/O or the compiled kernel's signal semantics.

RT's transport blocks SIGPIPE in the writing thread, remembers whether it was
already pending, and consumes a newly generated signal on EPIPE before restoring
the old mask. It preserves an earlier pending signal and the installed handler.
It also accepts one monotonic deadline for the full request/offer/ack exchange.
A partial message cannot restart that deadline. Transport failure marks the
connection unusable: a late offer cannot be consumed as a later request's reply.
The caller still owns its pipes and must supply a new connection. A completely
acknowledged verifier refusal does not invalidate that connection.

The process update owner is released on failure. No selector or object is
changed during preparation; an obtained descriptor is closed if acknowledgement
fails. Recovery needs its own permission/lifetime, partial-offer, pending-signal
and following-request controls, rather than an assumption that all failed reads
are ordinary admission refusals. This remains a cold userspace protocol with
the diagnostic native VMA owner; it adds no ordinary policy-call work or general
daemon supervision. Raw runs and exact counts are in the linked analysis.
