# Virtio block config IRQ takeover (2026-10-01)

Unchanged `drivers/block/virtio_blk.c:virtblk_config_changed` compiled from
its saved x86 Kbuild command as a non-sleepable BPF program. The generic
direct-device owner binder matched one `virtio_device.priv` path. Native
DWARF supplied offsets 840 for `priv` and 264 for
`virtio_blk.config_work`. The source's `queue_work(virtblk_wq, ...)` became
a work-schedule intent; the IRQ compile-time filter found zero imports and
rejected zero. The stock verifier loaded the program in a real KVM guest.

The same generated device-table route pass handled virtio console and
virtio block in one Kbuild image. For the block driver it found one callback
slot, one successful-probe registration and one teardown. The generic L1
work effect now receives the original `virtblk_wq` pointer and calls
`queue_work_on(WORK_CPU_UNBOUND, workqueue, work)` for intent `1`. This
preserves the source workqueue choice. Kernel service commit: `2b1a4f66e`
on `ebpfos/v7.1.8`.

The KVM guest held `/dev/vda` open with direct I/O while QMP resized its
raw backend from 16 MiB to 20, 24, 28 and 32 MiB. After each resize,
`BLKGETSIZE64` reported the new capacity and a 4 KiB write/read at the
new end matched. Route 1 counters were:

| Phase | Native | Component | Hard IRQ | Faults | Active |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 1 | 0 | 0 | 0 | 0 |
| Executed fault fallback | 2 | 0 | 0 | 1 | 0 |
| Source takeover | 2 | 1 | 1 | 1 | 1 |
| Return to native | 3 | 1 | 1 | 1 | 0 |

The earlier virtio console control and config routes passed their full
native, fault, source and rollback oracles after the workqueue API change.
Raw provider and kernel build: `results/m3-workqueue-20261001/`; initial
stock-verifier load: `results/m3-virtblk-config-load-20261001/guest.log`;
live block guest and QMP output: `results/m3-vblk-config-live-20261001/`;
console regressions: `results/m3-workqueue-{control,config}-regression-20261001/`.

Per-target cost: **zero new effect kinds**, **zero arch headers**, **zero
driver-source edits**, and a 14-line target contract. The generic
workqueue argument added five kernel lines; the block oracle and KVM
harness are 144 and 66 test lines. No arena was used.
