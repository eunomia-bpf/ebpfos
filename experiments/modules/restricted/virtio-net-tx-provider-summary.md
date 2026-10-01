# Virtio-net transmit IRQ provider (2026-10-01)

`build_vq_napi.py` compiled unchanged
`drivers/net/virtio_net.c:skb_xmit_done` from its saved x86 Kbuild command.
The generic owner binder matched one `virtqueue.vdev->virtio_device.priv`
path. Native DWARF located the send queue, NAPI, statistic and netdev queue
fields. The private image lives in a per-CPU BPF array map because the
unchanged callback needs fields beyond the 512-byte BPF stack. This map is
scratch state for intent extraction; no arena is used.

The full source closure includes its unconditional callback suppression,
conditional NAPI schedule and zero-weight transmit-queue wake branch. The
generic x86 port lowers the plain `incq` statistic update to visible volatile
load/increment/store IR. The IRQ import filter found zero unresolved imports.
On the stock verifier in a real KVM guest (Linux
`7.1.8-00196-g5c1d468362ee`, Clang/LLD 18.1.3), four
`BPF_PROG_TEST_RUN` cases returned NAPI intent 1 for both scheduling states
when NAPI weight was set, and invalid intent for both stopped-queue states
when weight was zero. The latter must execute the unchanged native callback
until a generic queue-wake effect is available.

Raw build, filter, IR and object: `results/m3-vnet-tx-provider-20261001/`;
stock-verifier and test-run output:
`results/m3-vnet-tx-provider-load-20261001/guest.log`.

This step adds no kernel effect, arch header or driver-source edit. Live TX
registration, callback execution, fault fallback and return to native remain
untested. The generic NAPI service still needs an unconditional-suppression
mode before this intent can be applied to a live TX queue.
