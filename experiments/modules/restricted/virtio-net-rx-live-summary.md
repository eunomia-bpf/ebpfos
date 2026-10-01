# Virtio-net receive IRQ takeover (2026-10-01)

Unchanged `drivers/net/virtio_net.c:skb_recv_done` compiled from its saved
x86 Kbuild command as a non-sleepable BPF provider. The native-BTF owner
binder matched one path and the IRQ import filter found zero imports. The
stock verifier loaded the 29-instruction program in a real KVM guest.

An in-Kbuild LLVM pass generated one callback store route, one dynamic
receive-queue registration store and two teardown calls from the contract
and native DWARF offsets. The generic L1 NAPI effect increments the source's
receive-queue callback count, calls `napi_schedule_prep`, and suppresses
virtqueue callbacks before `__napi_schedule` when eligible. An invalid BPF
result disables the route and calls the unchanged native callback. Kernel
service commit: `5c1d46836` on `ebpfos/v7.1.8`.

The KVM guest held an `AF_INET` socket open on `eth0`; each phase sent three
ICMP echo requests through QEMU user networking and received all three
replies. Route 1 counters were:

| Phase | Native | Component | Hard IRQ | Faults | Active |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 4 | 0 | 0 | 0 | 0 |
| Executed fault fallback | 7 | 0 | 0 | 1 | 0 |
| Source takeover | 7 | 3 | 3 | 1 | 1 |
| Return to native | 10 | 3 | 3 | 1 | 0 |

The earlier virtio-net config IRQ takeover also passed all four phases in
this kernel build, confirming both generated routes coexist. Raw provider
and route IR: `results/m3-vnet-rx-provider-20261001/`; stock-verifier load:
`results/m3-vnet-rx-provider-load-20261001/guest.log`; live kernel build
and guest: `results/m3-vnet-rx-live-20261001/`; config regression:
`results/m3-vnet-config-regress-20261001/guest.log`.

Per-target cost: **one new reusable L1 NAPI effect kind**, **zero arch
headers**, **zero driver-source edits** and an 18-line target contract. The
reusable effect is 274 kernel lines including headers and Makefile entry;
the route pass is 169 lines. The verifier-strict provider uses no arena.
