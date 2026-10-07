# Virtio RNG restricted provider (2026-10-01)

`build_vq_completion.py` compiled unchanged
`drivers/char/hw_random/virtio-rng.c:random_recv_done` from its saved x86
Kbuild command. The generic `vq_owner_bind_pass.cpp` matched exactly one
`virtqueue.vdev->virtio_device.priv` load using native DWARF offsets 32 and
840, then bound that foreign owner lookup to a private component image. The
original callback still supplies the buffer check, release store and
completion decision. The generated wrapper models `virtqueue_get_buf` and
`complete` as a consume-and-complete effect intent.

The LLVM 18.1.3 BPF backend emitted a 320-byte program. The compile-time IRQ
filter found zero imports and rejected zero. In a real 2-vCPU KVM guest,
Linux `7.1.8-00180-g2755084b08c5-dirty` loaded its non-sleepable raw
tracepoint program through the stock verifier (`fd=3`). Libbpf reported an
optional BTF metadata load error (`-EINVAL`, `No type found`) and loaded the
program without BTF. Raw build, filter and binding logs:
`results/m3-vq-rng-provider-20261001/`; guest output:
`results/m3-vq-rng-provider-load-20261001/guest.log`.

This records the provider load step. The subsequent live takeover, generic
terminal effect, owner route and final per-target cost are in
`virtio-rng-live-summary.md`.
