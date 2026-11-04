# Queued callbacks carry state layout and code

**Native diagnostic; zero eBPF admission credit.** Four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0, QEMU 8.2.2. An ordered work
queue is held behind a blocker. Each of 2,000 jobs retains a private old-layout
payload and implementation reference. Old `{id,count,flags}` and new
`{flags,id,count}` layouts both occupy 24 bytes. Publish code, wait for
`synchronize_rcu`, release the queue, then compare every callback's values.

| Policy | Publication | RCU wait | Queue drain | Bad jobs |
|---|---:|---:|---:|---:|
| Rebind code alone | 30 ns | 4.96 ms | 3.43 ms | 2,000 |
| Retain old registrations | 50 ns | 15.92 ms | 7.00 ms | 0 |
| Migrate payloads and registration references | 30 ns | 4.90 ms | 0.275 ms | 0 |

All 6,000 callbacks completed. Code-only rebinding caused 2,000 layout mismatches
and wrong results. Both other policies preserved every value. All three grace
periods ended before any callback executed. Retention still held 2,000 old
references and later executed 2,000 old callbacks; migration held zero old and
2,000 new references. Payload migration took 23.6 microseconds. After drain,
every job pointer and reference count was cleared, the queue destroyed, entry
cleared and module unloaded without warnings.

Queued work can outlive CPU quiescence before entering an RCU read section.
Retaining registrations preserves behavior while retaining old code until drain.
Rebinding also requires compatible state. Migration worked here because all
payloads/registrations were known and blocked together. These single-run timings
are descriptive; drain differences establish no policy performance advantage.

**Open:** manually written migration, explicit version tags and diagnostic
reference accounting establish neither BTF migration generation nor arbitrary
object discovery. Rearming, rollback, individual-version unloading and latency
bounds were not tested. Both implementations stayed allocated. Self-requeue
across a layout change remains unanswered. Switching obligations remain frozen.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Native queued-state retention/migration control | 0 | Expected values match both safe policies; eBPF untested |

[Raw console/build logs, identities, commands and analysis](../../../../../results/px1-queued-layout-20261010a).
The existing kernel image was read in place; temporary module/initramfs files
were removed. [Full record, mismatched values and command](../../../../../archive/history/2026-10-10-proto-queued-work-layout-rounds.md).
[Queued-state lesson](../../../../../archive/lessons/px1-queued-callback-state.md).
[Preservation evidence](../../../../../results/docs-cleanup-queued-work-layout-20261010.tar.gz).
