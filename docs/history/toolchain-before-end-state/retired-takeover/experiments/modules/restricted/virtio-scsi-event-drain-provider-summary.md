# Virtio-SCSI event-drain provider (2026-10-02)

`build_vq_event_drain.py` compiled unchanged
`drivers/scsi/virtio_scsi.c:virtscsi_event_done` from its saved x86 Kbuild
command. Native DWARF located the virtqueue, `Scsi_Host` private state,
event queue, `stop_events` flag and event-node work item. The source closure
retains the locked virtqueue drain and conditional `queue_work_on()` call.
The private image uses a per-CPU BPF array, not an arena.

The IRQ import filter found zero unresolved imports. Linux
`7.1.8-00202-g9596e118e876` in a real KVM guest, built with Ubuntu
Clang/LLD 18.1.3, admitted the non-sleepable program on the stock verifier.
Sixteen `BPF_PROG_TEST_RUN` cases passed: 0–3 staged events, both stop states
and an explicit retry fallback. One-pass cases returned intent 1; retry
cases returned `UINT32_MAX`. Raw compiler, IR and filter output:
`results/m3-vq-event-drain-20261002/provider/`; guest output:
`results/m3-vq-event-drain-20261002/load1/guest.log`.

The private image stages at most three events and uses the callback's local
`len` slot as its ordinal. This is source compilation and verifier
admission, not live event-queue takeover. The next generic work-delivery
effect must queue each consumed event's work exactly once when events are
enabled, suppress it when `stop_events` is set, and handle a fault after
consumption before returning the remaining queue work to native.

Per-target cost so far: zero new kernel effects, zero arch headers, zero
driver-source edits; one reusable event-work drain builder, one target
layout contract and one guest oracle. No verifier semantics or limits changed.
