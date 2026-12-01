# IRQ synchronization did not finish the device's DMA

Finished interrupt handlers do not establish that an asynchronous device
has stopped writing its destination.

## What happened

On 2026-10-10, the [native EDU IRQ/DMA control](../../experiments/proto/archive/native-abi/device-irq-dma-quiescence/analysis.md)
ran 48 cases / 96 joined transfers / 48 actual hard IRQs in a four-vCPU KVM
guest. Each case submitted a 256-byte DMA into a live poisoned destination.
In all 16 PCI-mask-plus-synchronize cases and all 16 disable-IRQ-plus-synchronize
cases, the IRQ calls returned with command 7 (RUN set), no pending device
cause, no handler entry and all 64 destination words still poison.

All 32 destinations changed to the expected data during the later device
completion wait while handler entry remained blocked. Sixteen controls that
joined DMA before the IRQ calls already had completed data and command 6.
Each case later re-enabled delivery and received exactly one actual hard
IRQ with completed bytes. Every source/guard/final-data check passed, with
zero timeouts or assertions. The destination remained allocated throughout;
there was no handler active at the initial IRQ synchronization.

## Root cause

Linux documents `disable_irq()` and `synchronize_irq()` as waiting for
interrupt handlers. The image revision's implementation synchronizes IRQ
work, hard handlers and interrupt threads; it has no EDU transfer wait.
[Linux IRQ API](https://docs.kernel.org/core-api/genericirq.html#c.disable_irq),
[image-revision IRQ source](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/kernel/irq/manage.c).
EDU completes DMA through its separate timer, writes the bytes, clears RUN
and raises the status cause. Interrupt masking does not cancel that timer.
[Versioned device source](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/hw/misc/edu.c).
The source explains the measured later writes after the IRQ calls return;
the observation is bounded to this native KVM device and image.

## Options and trade-offs

Treating IRQ synchronization as a device join would retire all 32 early
buffers before their observed later writes. Preserving device completion
plus IRQ synchronization costs the real device delay and separately ends
handler access to its state. This prototype's RUN-bit wait supplies that
completion for EDU; other devices require their own source-defined stop,
completion and ownership protocol. Compiling both protocols costs their
actual closure and effect analysis and must meet stock checking. No generic
cancellation API, freed-buffer experiment or BPF admission was supplied.

## Decision and rule location

Keep Linux's device ownership and IRQ-handler synchronization conditions
distinct when preserving its source effects. [Design P4/P7/P8 and Safety](../../docs/design.md)
owns faithful effects, entry contexts and retirement; no product rule or
kernel path changed. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns execution evidence.

Raw `results/px3-device-irq-dma-quiescence-20261010-01/` remains compressed.
The linked README and adjacent
[100-row CSV](../../experiments/proto/archive/native-abi/device-irq-dma-quiescence/measurements.csv)
retain every case/interrupt, CPU identity and zero guest exit. The original
archive passes its full gzip checksum; no extraction recovery or rerun
occurred. Native Linux #63, GCC 13.3.0, QEMU 8.2.2 / AMD EPYC 7R12; no BPF
compiler/verifier/JIT ran. Timings include emulated device and IRQ control
costs; no active-handler wait-duration or physical-device latency claim follows.

## Notice it early

Submit asynchronous DMA to an allocated poisoned buffer, block interrupt
delivery, then inspect RUN and bytes immediately after the IRQ wait returns
and after the real device join. Count actual handler entries on both sides
of re-enabling, and synchronize the handler before reusing its test records.

## Related lessons

- [Device command versus DMA completion](device-command-versus-dma-completion.md).
- [Reprogramming kept the original DMA](device-reprogramming-kept-original-dma.md).
- [IRQ status versus transfer identity](device-irq-status-versus-transfer-identity.md).
