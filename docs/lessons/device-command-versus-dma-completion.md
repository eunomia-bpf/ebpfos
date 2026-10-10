# A returned MMIO command did not complete its DMA transfer

CPU instruction completion, device command receipt and device operation
completion need separate source effects. A CPU fence or one register read
cannot replace a source device-completion wait in the measured control.

On 2026-10-10 PX3's
[native EDU DMA prototype](../../experiments/proto/device-doorbell-completion/README.md)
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

The compiler must retain the source device's completion protocol alongside
MMIO and CPU fence semantics. Treating a returned doorbell write, full CPU
fence or readback as completion would let the caller consume the old bytes
in this fixture. Preserving the wait costs the actual device delay; replacing
it changes the observed behavior. [Design P4/P8](../design.md) owns faithful
machine operations. No product rule changed, no BPF compiler/verifier/JIT ran,
and no streaming-store/DMA-cache/physical-posted-write or reclamation proof
follows. This extends [remote CPU completion](remote-tlb-request-completion.md)
and [multi-CPU collection](collecting-completion-versus-remote-store-order.md).

Raw `results/px3-device-doorbell-completion-20261010-01/` remains compressed;
the linked README and adjacent
[71-row CSV](../../experiments/proto/device-doorbell-completion/measurements.csv)
retain every case, actual device/DMA addresses, CPU identity, zero guest exit
and the original archive-decoder error. Exact shutdown-insertion removal
recovered a separate archive with full gzip checksum validation; original
console and recovery metadata remain. No guest was rerun. Native Linux #63,
GCC 13.3.0, QEMU 8.2.2 / AMD EPYC 7R12; [AGENTS.md](../../AGENTS.md)
owns execution evidence.
