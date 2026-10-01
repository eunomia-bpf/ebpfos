# Virtio-net transmit IRQ compiler boundary (2026-10-01)

The unchanged `drivers/net/virtio_net.c:skb_xmit_done` closure bound one
virtqueue owner path, but its zero-NAPI-weight branch contains the x86
`incq $0` statistic update. The existing x86 port reported
`P_X86_LOWER changed=0 unmapped=1` on that closure.

The generic x86 port now lowers this plain, two-pointer `incq` form to a
volatile 64-bit load, increment and store. It leaves the increment visible
to the normal BPF verifier and does not change verifier semantics or limits.
The rule applies to the same asm form in three sites across two kernel
sources, independent of the virtio-net driver.

With the rule, the source closure reports `changed=1 unmapped=0`; LLVM IR
shows the volatile load/store and `llc -march=bpf` emits an ELF object.
Raw original and revised lowering, plugin build, IR and codegen:
`results/m3-vnet-tx-frontier-20261001/`. This is a compiler check only;
the non-sleepable import filter, stock-verifier load, live TX takeover,
fault fallback and native return remain untested for this callback.
