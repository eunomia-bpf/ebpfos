# Reprogramming did not redirect the original DMA transfer

A returned device-register write can leave the earlier operation and its
original destination unchanged. The actual device protocol determines
whether reprogramming or a bit write stops anything.

On 2026-10-10 PX3's
[native in-flight EDU control](../../experiments/proto/device-inflight-reprogram/README.md)
ran 48 cases / 112 joined transfers in one four-vCPU KVM guest. Each case
first filled the device's buffer and joined that transfer, then requested
256 bytes into an allocated original destination. A proposed successor
changed source, destination and count to send the upper 128 bytes elsewhere.
An alternative wrote command 2 to clear RUN. Both destinations remained
allocated throughout, with source and surrounding guards checked.

All 16 early reprogramming cases retained their original source, destination,
256-byte count and command 3 on readback. All 16 early RUN-clear attempts
also retained command 3. Both destinations were still poison in those early
snapshots; every original transfer later filled the original destination,
while every next destination stayed poison. Sixteen joined controls accepted
the new parameters and transferred exactly the requested half-buffer, leaving
the unrequested half poisoned. Every final command is 2, with RUN clear.
All 6,144 combined final destination word checks, guards and measured context
boundaries pass. Short scopes stay on CPU 3 with preemption count 1 and IRQs
disabled; completion polling sleeps only after restoring that scope.

In QEMU 8.2.2, parameter/command writes are ignored while the DMA is active;
command writes without RUN are independently ignored by its command handler.
Its DMA timer uses the retained fields, copies bytes and clears RUN.
[Versioned device implementation](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/hw/misc/edu.c).
These device-specific facts explain the observed readbacks and destinations.
They establish no universal cancellation API or physical-device latency.

The compiler must preserve the source driver's completion, buffer-lifetime
and real stop protocol. Replacing that wait with field updates or a guessed
bit clear could retire storage while this original transfer still owns it.
Preserving the original completion wait carries the device delay; reprogramming
after joining is the measured way to submit the successor here. No freed-buffer
reuse was tested, no BPF compiler/verifier/JIT ran and no product rule changed.
[Design P4/P8](../design.md) owns faithful operations. This extends
[doorbell receipt versus completion](device-command-versus-dma-completion.md).

Raw `results/px3-device-inflight-reprogram-20261010-01/` remains compressed.
The linked README and adjacent
[55-row CSV](../../experiments/proto/device-inflight-reprogram/measurements.csv)
retain every case, register/DMA data, context counts, CPU identity, zero guest
exit and the original decoder error. Exact shutdown-insertion removal recovered
a separate archive with full gzip checksum validation; original console and
recovery metadata remain. No guest was rerun. Native Linux #63, GCC 13.3.0,
QEMU 8.2.2 / AMD EPYC 7R12. [AGENTS.md](../../AGENTS.md) owns execution evidence.
