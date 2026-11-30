# Migrating a self-rearming work item

**Native diagnostic; zero eBPF admission credit.** Four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0, QEMU 8.2.2. One private ordered
workqueue item holds 24-byte state: old `{id,count,flags}`, new
`{flags,id,count}`. Each callback increments count.

Hold the first old callback before tail enqueue. A separate task enters
`flush_workqueue` or `disable_work_sync`; observe it blocked, hold another
10 ms, then release. Completions coordinate the test, without assuming that
flushing started from a timeout. The flush control holds the second invocation
while inspecting results. Eight positive cases disable, attempt external
enqueue, migrate completed fields, replace the entry, enable and run 64 new
callbacks. All nine cases passed; module unload had no warnings.

| Observation | Flush control | Disable and migrate, all eight cases |
|---|---:|---:|
| Old body's tail enqueue accepted | Yes | No |
| Old invocations | 2 | 1 |
| Work busy after operation returns | Running (`2`) | Idle (`0`) |
| External enqueue while disabled | Not attempted | Rejected |
| New invocations after resuming | 0 | 64 each |
| Final retained count | 2 | 65 each |
| Retained id and flags | Original layout | Both correct in new layout |

Flush returned in 13.48 ms with the next old invocation active. Disable/drain
took 11.14–24.24 ms, including the imposed hold and scheduling. One-object
migration plus entry assignment took 30–40 ns without subtracting timing
overhead; the resumed chain took 0.092–10.313 ms. These single-run figures prove
neither stable migration cost, latency bounds nor comparative throughput.
Cleanup disabled/drained each item, cleared entry/callback pointers and
destroyed the queue.

Flushing waits for the generation present at its start. Self-rearming creates
later work that can retain old code/state beyond the flush. Disabling closes
that enqueue path and drains the body; retaining its completed increment permits
migration/resumption. Canceled tail enqueue still represents pending progress.

**Open:** callback ownership, migration and runtime adapter are explicit and
manual. Both versions remain mapped until module unload. Arbitrary registration
discovery, BTF migration, callback replay, timers/delayed work, embedded workqueue
fields, individual-version unloading and eBPF admission are untested. Rollback
without losing or duplicating a completed increment remains unanswered.
Switching obligations remain frozen.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Native flush versus disable/migrate control | 0 | Expected values/counts match; compiled eBPF untested |

[Raw console/build logs, identities, commands and analysis](../../../../../results/px1-rearming-work-20261010a).
The existing kernel image was read in place; temporary module/initramfs files
were removed. [Full original and command](../../../../../archive/history/2026-10-10-proto-rearming-work-migration-rounds.md).
[Workqueue-generation lesson](../../../../../archive/lessons/px1-work-flush-generations.md).
[Preservation evidence](../../../../../results/docs-cleanup-rearming-work-migration-20261010.tar.gz).
