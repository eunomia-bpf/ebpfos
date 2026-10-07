# Next restricted callbacks: source IR boundary (2026-10-02)

This is a compile-time triage, not a verifier load or live takeover. The
unchanged x86 Kbuild IR for `drivers/scsi/virtio_scsi.c:virtscsi_req_done`
was extracted with LLVM 18. Its direct closure calls the shared virtqueue
drain, but passes `virtscsi_complete_cmd` as a function pointer. Linking that
completion closure reveals `scsi_done` and `scmd_printk` as unresolved calls,
besides the generic lock and virtqueue operations. A request completion
cannot be delivered safely by the existing block-request or event-work
effects. The uniform import mechanism must bind its actual semantics before
a live request-queue cutover.

The saved unchanged x86 Kbuild IR for
`drivers/char/virtio_console.c:in_intr` has a larger closure: it reaches
`__folio_put`, `kfree`, `virtqueue_add_inbuf`, `virtqueue_kick`, `__wake_up`,
`kill_fasync`, `hvc_poll` and `hvc_kick` in addition to lock and dequeue
operations. Those branches need context-safe imports and effect ownership;
the existing output IRQ's wake route does not cover input-buffer recycling.

Raw extracted bitcode, `llvm-nm` output and the IRQ import-filter reports
are in `results/m3-vq-scsi-request-20261002/`. The filter reports 11
unresolved symbols for the linked request source closure and 14 for the
console input source closure; these include compiler string symbols and
unbound generic operations, so these counts are only first-failure
diagnostics, not final BPF import counts. Neither closure was loaded in KVM.
