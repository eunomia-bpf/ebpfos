# A timer alias kept its old epoll watch alive after replacement

Closing a watched descriptor does not retire its Linux file object while another descriptor retains it. Reusing the original number can leave an old registration alive beside a new one, and deleting the new watch does not remove the old effect.

## What happened

On 2026-10-10 [0bed4e4f](https://github.com/eunomia-bpf/ebpfos/commit/0bed4e4f), the native KVM [epoll-timer-alias prototype](../../experiments/proto/archive/process-versions/epoll-timer-alias/analysis.md)
kept a duplicate of a watched timerfd while closing its registered descriptor
and creating a new timer at that same number. The duplicate retained the old
file and registration. After adding the replacement, both watches existed and
could deliver the same logical event cookie. Evidence:
`results/px1-epoll-timer-alias-20261010a/console.log.gz`.

Deleting through the reused number before ADD returned `ENOENT` in eight
cases: it named the new file. Deleting through the old duplicate returned
`ENOENT` in eight more: it named the old file with a different descriptor number.
Each control delivered an old-timer event before and after successful deletion
of the new watch, 32 unwanted old notifications in total. The new watch's
successful inverse did not retire the old effect.

## Root cause

Linux's `ep_find` in [fs/eventpoll.c](../../kernel/fs/eventpoll.c) searches the
file-object/registered-descriptor pair. `eventpoll_release_file` removes the
old file's watches when that file is finally released. A retained alias postpones
that release; a duplicate descriptor is not interchangeable with the number
stored in the registration. This extends the
[replacement file-identity finding](px1-epoll-file-identity.md) to an old
registration that survives while its original number already names a new file.

## Options and trade-offs

Deleting before closing preserves a usable inverse with little work, but requires preparation to retain registration identity. Temporarily restoring the old file at the original number diagnoses that identity requirement; doing this in a shared live descriptor table would introduce races and alter other users. Closing every alias would remove the object but violate shared-file semantics. A compiled effect ledger must retain the source and registration relationship at additional lifetime-analysis effort. No eBPF code or admission was tested and the syscall/scheduling times are no performance bound. These choices fit [Design P4/P5 and Safety](../../docs/design.md).

Deleting before closing the registered descriptor removed the old watch in
eight cases while leaving the duplicate and old source usable. Restoring the
old file at the registered number temporarily with `dup2`, then deleting and
restoring the replacement, also removed it in eight cases. Both policies kept
replacement events and suppressed old ones. The second is a controlled identity
test, not a recommendation to change a live process's shared descriptor table.

All cases read exactly one expiry from each of three deliberately separate
source firings. Registration counts matched the expected old/new watch set.
Closing the last old alias after another arm removed any remaining old watch;
no notification arrived in the following 30 ms. All owned descriptors closed.
That bounded check does not prove arbitrary code retirement or in-flight
consumer cleanup, and destroying aliases would change behavior for a shared file.

## Decision and rule location

An effect ledger needs a usable inverse tied to the actual registration and
must account for aliases that retain an old source. The task's latest descriptor
value or the fact that one close returned cannot establish retirement.
[Design Safety](../../docs/design.md) owns effect rebinding and removal; this adds a
Linux lifetime trap, not a product runtime or admission rule. General compiled effect retirement remains open.

## Notice it early

Keep an old file alias alive while reusing its registered descriptor number. Count old and new watches separately, fire both sources, and verify which effect each DEL actually removes rather than identifying events by cookie alone.

## Related lessons

[Replacement file identity](px1-epoll-file-identity.md), [effect retirement](effect-ledger-retirement.md), [RCU publication retirement](px1-rcu-publication-retirement.md), [one-shot delivery state](px1-epoll-oneshot-rearm.md).
