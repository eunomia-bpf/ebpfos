# Virtio RNG callback selection (2026-10-01)

In an isolated x86 Kbuild output copied from the M3 config, enabling
`CONFIG_HW_RANDOM_VIRTIO=y` compiled unchanged
`drivers/char/hw_random/virtio-rng.c`. The generic inventory selected
`random_recv_done` from its `virtio_find_single_vq` call. Clang inlined the
registration helper into one LLVM callback store, usable by the generated
store route. Its recursive raw closure imports only `virtqueue_get_buf` and
`complete`.

Raw IR, saved command, closure and imports:
`results/m3-vq-rng-20261001/inventory/`. This step adds zero effects,
arch headers or driver edits. No BPF load or KVM takeover has been attempted
for RNG; the missing generic effect is completion of a `struct completion`
after consuming a virtqueue buffer. `/dev/hwrng` also has no device owner in
its file private data, so a live route needs a generic owner selection method.
