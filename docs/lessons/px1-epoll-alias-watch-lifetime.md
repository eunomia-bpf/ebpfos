# A timer alias kept its old epoll watch alive after replacement

The native KVM [epoll-timer-alias prototype](../../experiments/proto/epoll-timer-alias/README.md)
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

Linux's `ep_find` in [fs/eventpoll.c](../../kernel/fs/eventpoll.c) searches the
file-object/registered-descriptor pair. `eventpoll_release_file` removes the
old file's watches when that file is finally released. A retained alias postpones
that release; a duplicate descriptor is not interchangeable with the number
stored in the registration. This extends the
[replacement file-identity finding](px1-epoll-file-identity.md) to an old
registration that survives while its original number already names a new file.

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

An effect ledger needs a usable inverse tied to the actual registration and
must account for aliases that retain an old source. The task's latest descriptor
value or the fact that one close returned cannot establish retirement.
[Design Safety](../design.md) owns effect rebinding and removal; this adds a
Linux lifetime trap, not a product runtime or admission rule. LS owns the index.
