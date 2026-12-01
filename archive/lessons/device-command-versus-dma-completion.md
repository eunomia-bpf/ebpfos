# A returned MMIO command did not complete its DMA transfer

CPU instruction completion, device command receipt and device operation
completion need separate source effects. A CPU fence or one register read
cannot replace a source device-completion wait in the measured control.

## What happened

On 2026-10-10, [d00f0aeb](https://github.com/eunomia-bpf/ebpfos/commit/d00f0aeb)
published PX3's
[native EDU DMA prototype](../../experiments/proto/archive/native-abi/device-doorbell-completion/analysis.md)
ran 64 cases / 128 DMA transfers in one four-vCPU KVM guest. Each case
first joined a transfer of its generation pattern into the device buffer,
then requested a transfer back to a separately poisoned destination in a
coherent DMA allocation. Every allocation stayed live until the actual
transfer finished; final destination and source/allocation guards were checked.

Immediate snapshots, MFENCE snapshots and command-readback snapshots each
retained all 1,024 old words across 16 cases. The command's RUN bit was still
set in all 48 post-snapshot reads; all 16 actual pre-snapshot readbacks also
returned RUN set. Polling RUN clear before the snapshot produced all 1,024
expected words. Every final destination word matched in all 64 cases, with
zero unexpected values, guard errors or slow waits. Native disassembly
retains the actual MMIO store, MFENCE, register-read and wait-call positions.

The emulated device intentionally schedules DMA 100 virtual milliseconds
later and clears RUN after copying; this is an asynchronous-operation control.
The measured final-check range of 99.338–102.153 ms includes that timer,
polling and scheduling. It supplies no physical device latency claim.
[QEMU 8.2.2 DMA implementation](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/hw/misc/edu.c),
[interface and completion bit](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/docs/specs/edu.rst).

## Root cause

The measured CPU-side actions completed while EDU's RUN bit still described
an active operation and the destination retained old data. The versioned
timer copies the data before clearing RUN; a register read observes that
state, rather than waiting for it to change. [Device source](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/hw/misc/edu.c),
[native observations](../../experiments/proto/archive/native-abi/device-doorbell-completion/analysis.md).
This is a device-specific completion distinction, not a failed BPF memory proof.

## Options and trade-offs

The compiler must retain the source device's completion protocol alongside
MMIO and CPU fence semantics. Treating a returned doorbell write, full CPU
fence or readback as completion would let the caller consume the old bytes
in this fixture. Preserving the wait costs the actual device delay; replacing
it changes the observed behavior. [Design P4/P8](../../docs/design.md) owns faithful
machine operations. No product rule changed, no BPF compiler/verifier/JIT ran,
and no streaming-store/DMA-cache/physical-posted-write or reclamation proof
follows. This extends [remote CPU completion](remote-tlb-request-completion.md)
and [multi-CPU collection](collecting-completion-versus-remote-store-order.md).

Keeping the driver's poll/wait preserves the observed bytes at the actual
device and scheduling cost. A fence or single readback is cheaper to express
but fails this fixture's completion obligation. Interrupt-driven completion
could avoid repeated polling if it were the actual source protocol, but would
need its handler, acknowledgment and lifetime closure; it was not tested
here. All faithful routes must fit [Design P4/P8](../../docs/design.md) and undergo
their own stock admission when compiled. No runtime-speed comparison or
physical-device claim follows from EDU's intentional timer.

## Decision and rule location

Retain source-defined device completion separately from MMIO and CPU fences.
[Design P4/P8](../../docs/design.md) owns faithful machine effects;
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns this native observation's
scope. No product/compiler/verifier change or buffer-retirement rule landed.

Raw `results/px3-device-doorbell-completion-20261010-01/` remains compressed;
the linked README and adjacent
[71-row CSV](../../experiments/proto/archive/native-abi/device-doorbell-completion/measurements.csv)
retain every case, actual device/DMA addresses, CPU identity, zero guest exit
and the original archive-decoder error. Exact shutdown-insertion removal
recovered a separate archive with full gzip checksum validation; original
console and recovery metadata remain. No guest was rerun. Native Linux #63,
GCC 13.3.0, QEMU 8.2.2 / AMD EPYC 7R12; [CONTRIBUTING.md](../../CONTRIBUTING.md)
owns execution evidence.

## Notice it early

Compare a poison-filled destination before and after the real completion
protocol, not only command-register values. Include immediate, fenced,
readback and joined observations; keep buffers alive until all submitted
operations finish. Check actual source acknowledgment semantics before
replacing a wait, and distinguish emulator delay from instruction cost.

## Related lessons

- [Device reprogramming retains the original transfer](device-reprogramming-kept-original-dma.md).
- [Remote TLB request versus completion](remote-tlb-request-completion.md).
- [Multi-CPU completion collection](collecting-completion-versus-remote-store-order.md).
- [Performance attribution](performance-attribution.md).
