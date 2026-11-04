# Virtio-SCSI event hard IRQ takeover (2026-10-02)

The unchanged `drivers/scsi/virtio_scsi.c:virtscsi_event_done` compiled as a
non-sleepable BPF program from its x86 Kbuild command. It has zero unresolved
IRQ imports and passed the stock verifier in a real KVM guest; the 16-case
bounded provider test is in `virtio-scsi-event-drain-provider-summary.md`.
The generated in-Kbuild LLVM route pass found one callback store, one event
queue store, and two teardown paths. It routed both the control and event
callbacks in one unchanged driver object.

The shared L1 virtqueue drain gained one work-delivery kind. It reads the
source `stop_events` flag under the queue lock and queues each consumed
event's work once when enabled. If the BPF intent faults after a buffer is
consumed, the effect still delivers that buffer and returns the remaining
queue work to the native callback.

In a 2-vCPU KVM guest, one `/dev/sda` fd remained open. QMP added four
virtio-SCSI disks, one in each phase; the guest observed `/dev/sdb` through
`/dev/sde` and read the original fd after each addition. Route counters:

| Phase | Native | Component | Hard IRQ | Faults | Active |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 1 | 0 | 0 | 0 | 0 |
| Fault fallback | 2 | 0 | 0 | 1 | 0 |
| Source takeover | 2 | 1 | 1 | 1 | 1 |
| Return to native | 3 | 1 | 1 | 1 | 0 |

The final runs are `results/m3-vq-event-drain-20261002/live-final3/` and
`live-final4/`; each contains `guest.log` and QMP `hotplug.log`.
Route and image builds are in
`results/m3-vq-event-drain-20261002/{route-build,image-final}.log`.
One prior rebuilt-image attempt missed the phase-1 QMP action and timed out;
its raw guest and host logs remain under `live-final/`. The host QMP reader
now retains partial serial lines between reads, which could have caused that
miss; both reruns with the change passed.
The SCSI control and virtio-block request drain regressions also passed on
the combined image before the final formatting-only kernel rebuild:
`results/m3-vq-event-drain-20261002/` under
`scsi-control-regression/` and `vblk-regression/`. The guest used Ubuntu
Clang/LLD 18.1.3 and Linux `7.1.8-00203-g0e43466f034b`.

Per-target cost: one reusable work-delivery kind in the existing L1 effect
(39 net kernel lines, kernel `0e43466f0`); zero arch headers, zero driver
source edits and zero verifier changes. The parent adds a multi-rule route
pass extension, three contract fields, a live oracle and QMP runner. The
provider's private array image is not arena isolation.
