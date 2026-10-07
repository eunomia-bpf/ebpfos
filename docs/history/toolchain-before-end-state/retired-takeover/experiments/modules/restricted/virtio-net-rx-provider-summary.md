# Virtio-net receive IRQ provider (2026-10-01)

`build_vq_napi.py` compiled unchanged
`drivers/net/virtio_net.c:skb_recv_done` from the saved x86 Kbuild command.
The generic owner binder matched one `virtqueue.vdev->virtio_device.priv`
path. Native DWARF supplied the queue, owner and receive-queue offsets;
the private image stages the source's `rq.calls++` and the conditional
`napi_schedule_prep` / callback-disable / `__napi_schedule` sequence.

The non-sleepable IRQ import filter found **zero imports and zero rejections**.
The 29-instruction program loaded on the stock verifier in a real KVM guest
(Linux `7.1.8-00195-g2b1a4f66ec4a`, Clang/LLD 18.1.3). `BPF_PROG_TEST_RUN`
returned effect intent 1 for both already-scheduled and eligible private
images; the image checks that the call count increments once and callback
suppression follows eligibility. Raw build:
`results/m3-vnet-rx-provider-20261001/`; raw KVM output:
`results/m3-vnet-rx-provider-load-20261001/guest.log`.

This verifies source compilation, context filtering, stock-verifier load and
the two private-image branches. The native NAPI effect, generated live route,
traffic takeover, fault fallback and return to native remain pending. No
kernel effect, arch header or driver-source edit was added in this step.
