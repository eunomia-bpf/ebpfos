# Timer aliases and old epoll registrations

**Native process diagnostic; zero eBPF admission credit.** C++17, four-vCPU KVM
Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build #63, GCC 13.3.0, QEMU 8.2.2.
Duplicate a monotonic timerfd; register original descriptor with level-triggered
`EPOLLIN`. Close original, replace at the same number and register replacement
with the same `data.u64` cookie. Eight sequential cases per removal policy.

| Old-watch removal | DEL result | Watches after new ADD | Old events before/after new DEL | New events |
|---|---|---:|---:|---:|
| Reused descriptor number | ENOENT | 2 | 1 / 1 | 1 |
| Old duplicate's number | ENOENT | 2 | 1 / 1 | 1 |
| Original descriptor before close | Success | 1 | 0 / 0 | 1 |
| Old file restored at original number | Success | 1 | 0 / 0 | 1 |

Restore-number policy retains replacement via another duplicate, uses `dup2`
to restore old file temporarily at the registered number, deletes old watch,
then restores replacement. Single-task descriptor manipulations are diagnostic,
not runtime design; no concurrent descriptor users.

All 32 cases pass, including 16 surviving-old-effect controls. Arm timers
separately 10 ms ahead: old, new, DEL new, old again. Poll without consuming;
immediate epoll wait checks events; reads yield exactly one expiry each.
Identical cookies have distinct known sources; every case reads three expiries,
including deliberately unwatched sources. Proc fdinfo checks watch counts.
Finally arm old, close its last reference, verify zero watches/no event in
30 ms and close all owned descriptors.

Replacement/removal/ADD medians (ranges), µs: reused DEL 2.12 (1.81–2.50);
duplicate DEL 3.315 (2.89–9.20); DEL before close 3.675 (2.19–62.20);
restore-number DEL 3.06 (2.71–65.92). Last close: 1.84–87.88 µs.
Event retrieval lag: 52.58–264.61 µs including polling/retrieval. Syscall/
scheduling costs and outliers retained; ranges establish no latency bound.

Closing a descriptor does not retire aliased file state. Current descriptor
alone cannot identify an old watch; even an old-file duplicate has the wrong
registered number. Deleting the new watch leaves the old source able to notify.

**Open:** code replacement/retirement, concurrent descriptor operations, inherited/
passed descriptors, sleeping consumers and edge-triggered/one-shot watches
are untested. Closing all aliases is not valid removal for a shared object.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Native epoll identity/alias control | 0 | Expected watches/events/expiry counts checked |

[Raw compressed console/build/identity logs, commands and analysis](../../../../../results/px1-epoll-timer-alias-20261010a).
Image read in place; temporary executable/initramfs removed; no whole-image batch.
[Full record, command and one-shot follow-up](../../../../../archive/history/2026-10-10-proto-epoll-timer-alias-rounds.md).
[Alias/watch lesson](../../../../../archive/lessons/px1-epoll-alias-watch-lifetime.md).
[Preservation audit](../../../../../results/docs-cleanup-epoll-timer-alias-20261010.tar.gz).
