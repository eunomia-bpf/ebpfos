# HPET hard IRQ takeover (2026-10-01)

Raw KVM output: `results/m3-hpet-live-20261001T204457Z/`.

The unchanged `drivers/char/hpet.c` compiled under native x86 Kbuild. A
generated in-Kbuild route replaced its one `request_threaded_irq` callback
operand. Native BTF supplied the device, array, counter, wait queue, async,
flags, MMIO and status offsets. The active route covered periodic shared IRQ
mode (`hd_flags & 14 == 14`); other modes called native. The source-derived
provider ran as a non-sleepable raw tracepoint BPF program. Its private-image
adapter staged the counter, wake and MMIO effects. A generic pre-bytecode IR
lowering modeled five x86 MMIO read/write forms on that image. The IRQ context
filter rejected all unresolved imports: `imports=0 rejected=0`. The stock
verifier loaded both the source provider and the invalid-result fixture.
No verifier semantics, limits or bytecode structure were changed.

The guest kept one `/dev/hpet` fd open at 64 Hz. It read 64 native interrupts,
then loaded an invalid-result program: one fault disabled the route and 65
native entries served the next read. After attaching the source program, 64
interrupts completed in hard IRQ context, with native entries unchanged at 65
and zero faults. Switching off the route raised native entries to 130 and the
read still succeeded. The guest oracle printed `M3_HPET_PASS` and exited 0.
The raw log includes libbpf's optional BTF load warning for the fixture; both
program loads succeeded and the exercised route used their program FDs.

Incremental target cost: one generic IRQ event effect kind; zero new arch
headers and zero driver-source edits. The generic L1 service is 212 C lines,
plus 14 declaration and 22 UAPI lines. The generated route support is 104
LLVM-pass lines, 60 private-MMIO lowering lines and 133 builder lines; the
target contract is 19 JSON lines. The oracle and runner are 121 and 65 lines.
The guest image also contains unrelated concurrent work in the shared kernel
checkout; these measurements are limited to the HPET route above.
