# Epoll timer alias — retained report

Commands retain their original repository working-directory context.

## Original README

# Timer aliases and old epoll registrations

**Question:** does a duplicated timer descriptor keep the old epoll watch alive
after replacement reuses its registered descriptor number, and can either
current descriptor remove that old registration?

**Setup:** native C++17 process in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63; GCC 13.3.0, QEMU 8.2.2.
Duplicate a monotonic timerfd and register its original descriptor with
level-triggered `EPOLLIN`. Close that descriptor and create a replacement at that
same number. Register the replacement with the same logical `data.u64` cookie.
Compare four removal policies, eight sequential repetitions each.

Two policies attempt old-watch DEL through the reused number or old duplicate.
One removes the old watch before closing its registered descriptor. The last
retains the replacement through another duplicate, uses `dup2` to restore the
old file temporarily at its registered number, removes its watch, and restores
the replacement. These manipulations occur in a single task with no concurrent
descriptor users; temporary descriptor-table changes are not a runtime design.

**Result:** all 32 cases passed, including 16 controls with surviving old effects.

| Old-watch removal | DEL result | Watches after new ADD | Old events before/after new DEL | New events |
|---|---|---:|---:|---:|
| Reused descriptor number | ENOENT | 2 | 1 / 1 | 1 |
| Old duplicate's number | ENOENT | 2 | 1 / 1 | 1 |
| Original descriptor before close | Success | 1 | 0 / 0 | 1 |
| Old file restored at original number | Success | 1 | 0 / 0 | 1 |

Arm and observe each timer separately, 10 ms ahead: old, new, DEL new, then old
again. Poll confirms readiness without consuming it; an immediate epoll wait
checks events, then reading must yield exactly one expiry. Thus old and new
events have identical cookies but known distinct sources; every case reads
three expiries, even when the old source is deliberately unwatched. Proc fdinfo
checks registration counts. Finally arm old again, close its last reference,
check zero watches and no event in a 30 ms wait; close all owned descriptors.

Replacement/removal/new ADD medians (ranges), including syscall/scheduling cost:
reused-number DEL 2.12 us (1.81–2.50), duplicate DEL 3.315 us (2.89–9.20),
DEL before close 3.675 us (2.19–62.20), restore-number DEL 3.06 us (2.71–65.92).
Last old-file close took 1.84–87.88 us across policies. Observed timer-event
retrieval lag was 52.58–264.61 us; polling and retrieval are included.
The outliers are retained; these ranges do not establish latency bounds.

**What it teaches:** closing a descriptor does not retire a file still held by
an alias. An inverse recorded only as the current descriptor cannot identify
an old watch. Even the old file's duplicate has the wrong registered number.
Deleting the new watch succeeds while the old source can still notify.
[Alias lifetime lesson](../lessons/px1-epoll-alias-watch-lifetime.md).

**Limits:** native Linux diagnostic; zero eBPF functions admitted. No code
replacement, code-pointer retirement proof, concurrent descriptor operations,
inherited/passed descriptors, sleeping consumer or edge-triggered/one-shot
watch is tested. Closing all aliases is not valid removal for a shared object.

**Raw:** [compressed console/build/identity logs, commands and analysis](../../results/px1-epoll-timer-alias-20261010a).
Raw results are untracked; existing image read in place; temporary executable
and initramfs removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --native \
  --probe experiments/proto/archive/process-versions/epoll-timer-alias \
  --out results/px1-epoll-timer-alias-REPEAT
```

**Next question:** does recreating an `EPOLLONESHOT` watch preserve its disabled
state after delivery, or deliver the same unread source progress again?
