# Virtio-net transmit IRQ takeover (2026-10-01)

Unchanged `drivers/net/virtio_net.c:skb_xmit_done` compiled from its saved
x86 Kbuild command as a non-sleepable BPF provider. The native-BTF owner
binder matched one path, the plain x86 `incq` lowered to visible volatile
IR, the IRQ filter found zero imports, and the stock verifier loaded it in
a real KVM guest. Its private image uses a per-CPU BPF array map to hold
fields beyond the 512-byte stack; this is not arena isolation.

The generic in-Kbuild LLVM route pass generated callback stores and live
queue registrations for both RX and TX from their contracts and native
DWARF. TX passes an unconditional-suppression mode to the reusable L1 NAPI
effect. The effect disables callbacks before the NAPI check and again before
scheduling when eligible, matching the source. If TX NAPI weight is zero,
it calls the unchanged native callback, preserving the source's stopped
queue wake path. Kernel effect commit: `860ca4a0b`.

The KVM guest held an `AF_INET` socket open and received all three ping
replies in each phase. TX route 2 counters were:

| Phase | Native | Component | Hard IRQ | Faults | Active |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 3 | 0 | 0 | 0 | 0 |
| Executed fault fallback | 4 | 0 | 0 | 1 | 0 |
| Source takeover | 4 | 2 | 2 | 1 | 1 |
| Return to native | 7 | 2 | 2 | 1 | 0 |

In a separate KVM boot with `virtio_net.napi_tx=0`, the route was attached
before the first TX completion. That completion ran natively with the route
still active: native 1, component 0, faults 0. An initial zero-weight test
sent traffic before attachment and consumed the only observed completion;
its failed raw run remains at `results/m3-vnet-tx-zero-weight-20261001/`.
The corrected run is `results/m3-vnet-tx-zero-weight-20261001b/`.

Raw provider and verifier load: `results/m3-vnet-tx-provider-20261001/`,
`results/m3-vnet-tx-provider-load-20261001/guest.log`; route IR, kernel build
and live guest: `results/m3-vnet-tx-live-20261001/`. RX and config IRQ
regressions passed in the same image at
`results/m3-vnet-rx-regress-20261001/` and
`results/m3-vnet-config-regress-tx-20261001/`.

Per-target cost: **zero new effect kinds**, **zero arch headers**, **zero
driver-source edits**, and a 29-line contract. The existing NAPI effect
gained an unconditional-suppression mode; the shared route pass now accepts
multiple rules and queue-index biases. Linux guest identity was
`7.1.8-00197-g860ca4a0b403`, built with Clang/LLD 18.1.3.
