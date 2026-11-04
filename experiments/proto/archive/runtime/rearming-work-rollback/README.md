# Rollback must restore pending callback progress

**Native diagnostic; zero eBPF admission credit.** Four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0, QEMU 8.2.2. One ordered
workqueue item performs 64 steps. Old `{next,count,flags}` and candidate
`{flags,next,count}` layouts both occupy 24 bytes. Each step records an effect
outside migrated/restored state, increments progress and queues its successor.

Save an early snapshot and hold the first callback before its effect. Observe
another task blocked in `disable_work_sync`, hold 5 ms, then release. Step zero
completes; tail enqueue rejects. Stage migration separately and inject `-EIO`
after one, two or three field writes, before publication. Validate partial
candidate and post-drain old bytes, discard candidate and compare abort policies.
All 11 cases produced expected results; the old binding remained and module
unload had no warnings.

| Abort policy | Final count | Recorded effects | Duplicated steps | Missing steps |
|---|---:|---:|---:|---:|
| Restore early snapshot | 64 | 65 | 1 | 0 |
| Omit resumption | 1 | 1 | 0 | 63 |
| Keep current state and resume, nine cases | 64 each | 64 each | 0 | 0 |

The early snapshot replays step zero; its final counter alone looks correct.
Omitting resumption preserves bytes/binding but leaves an idle queue with no
producer. Nine successful aborts preserve all post-drain bytes and flags, then
resume exactly once from retained `next`.

For those nine cases: disable/drain 5.09–5.34 ms (including the deliberate hold);
migration, validation, discard and inspection 0.45–2.86 microseconds; enable and
remaining 63 callbacks 57.82–166.60 microseconds. Single-run timings include
checks/scheduling and establish no latency bound. Cleanup disables/drains work,
clears entry/callback pointers, frees candidate storage and destroys the queue.

Rollback must retain completed ordinary effects and restore progress suppressed
by drain. A counter is insufficient to detect duplicated external effects.
These controls know one chain and one canceled successor; accounting for
coalesced enqueues and distinct arriving requests remains unanswered.

**Open:** manual migration and a separate in-memory effect record establish no
registration discovery, BTF migration, multiple-producer/new-arrival handling,
arbitrary I/O recovery, embedded-workqueue migration, individual-version unload,
switching proof or eBPF admission. Candidate code is never published/executed;
old code stays mapped until module unload. Switching obligations remain frozen.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Native abort-state/pending-progress controls | 0 | Expected counts/effects match; compiled eBPF untested |

[Raw console/build logs, identities, commands and analysis](../../../../../results/px1-rearming-rollback-20261010a).
Existing kernel image read in place; temporary module/initramfs removed.
[Full original and command](../../../../../archive/history/2026-10-10-proto-rearming-work-rollback-rounds.md).
[Pending-work lesson](../../../../../archive/lessons/px1-rollback-pending-work.md).
[Preservation evidence](../../../../../results/docs-cleanup-rearming-work-rollback-20261010.tar.gz).
