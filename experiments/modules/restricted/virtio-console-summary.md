# Virtio console output IRQ callback (2026-10-01)

Raw KVM output: `results/m3-vconsole-live-20261001T211758Z/`.

Unchanged `drivers/char/virtio_console.c` compiled under native x86 Kbuild.
The generated in-Kbuild LLVM pass routed both `out_intr` callback stores and
kept the native `find_port_by_vq` lookup callable. Native BTF generated the
virtqueue, device and port offsets. The source callback compiled against a
private port image with `find_port_by_vq` bound to its known present-port
result; the live route calls the native lookup and falls back to the native
callback if no port exists. The provider is a non-sleepable raw tracepoint
program. The IRQ context filter admitted zero unresolved imports, and the
stock verifier loaded both the provider and the invalid-result fixture. No
verifier semantics, limits or bytecode structure changed.
The native/BPF frontend was Ubuntu Clang 18.1.3 (1ubuntu1); the guest reported
Linux `7.1.8-00180-g2755084b08c5-dirty` built with that Clang and LLD 18.1.3.

The guest held one `/dev/vport0p1` fd while writing sixteen 4 KiB buffers per
phase. An invalid program caused one fault, deactivated the route and left 16
native completions. With the source provider active, 16 completions occurred
in hard IRQ context; native entries stayed at 16 and faults stayed zero.
Switching off the route raised native entries to 32. The guest printed
`M3_VQ_PASS` and exited 0. The same image reran the full HPET oracle after
the generic route-key extension; HPET also passed.

Incremental target cost: zero new effects, zero arch headers and zero driver
source edits. The existing L1 IRQ event service gained a separate route key
and optional counter/async effects (17 added and 11 removed kernel lines,
including its declaration). Generic build and routing support comprises a
128-line provider builder, 128-line LLVM route pass and a 5-line additive
frontend flag option. The target contract is 12 JSON lines; the oracle and
runner are 120 and 92 lines. Arena isolation was not used. The guest image
also contains unrelated concurrent work from the shared kernel checkout.
