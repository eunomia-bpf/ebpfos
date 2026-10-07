# Virtio console control IRQ provider (2026-10-01)

`build_vq_work.py` compiled unchanged
`drivers/char/virtio_console.c:control_intr` from the saved x86 Kbuild
command. The generic owner binder matched the sole
`virtqueue.vdev->virtio_device.priv` path (native offsets 32 and 840).
Native DWARF locates `ports_device.control_work` at offset 16. The
generated private image records the `queue_work_on` call as a work-schedule
intent; the kernel must execute the effect at takeover time.

The callback has no branch: it always schedules that work. Ordinary LLVM
optimization therefore reduced the provider to six BPF instructions that
return the one valid intent. The IRQ import filter reported zero imports and
zero rejections. In a real two-vCPU KVM guest, the stock Linux verifier
loaded the non-sleepable program (`fd=3`, one program). Raw build and filter:
`results/m3-vq-control-20261001/provider/`; KVM load:
`results/m3-vq-control-load-20261001b/guest.log`. The first KVM load attempt
exited before the serial pass marker was flushed; its raw log remains at
`results/m3-vq-control-load-20261001/guest.log`.

This verifies compilation and load. Live callback registration, actual work
scheduling, executed fault fallback, and return to native remain untested.
