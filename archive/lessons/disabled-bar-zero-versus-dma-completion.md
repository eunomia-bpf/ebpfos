# Disabled device decoding returned false idle bits while DMA continued

A CPU mapping can remain usable after the device stops decoding its register
window. The returned bits need not describe the device's active operation.

## What happened

On 2026-10-10, the [native BAR/DMA control](../../experiments/proto/archive/native-abi/device-bar-decoding-dma/analysis.md)
passed 48 cases / 96 joined transfers in its corrected four-vCPU KVM run.
All 16 cases that cleared PCI memory decoding while an EDU command was
active first read command 7, then read identity, command and interrupt status
as zero. Their 64-word destinations were still entirely poisoned. Without
restoring decoding, every destination later received the full expected DMA
write. Bus mastering remained enabled throughout. Restoring decoding recovered
the real identity, command 6 and pending completion cause 0x100.

Sixteen enabled-window controls completed normally; sixteen controls that
disabled decoding after joining also returned zero register bits over
completed data. All final bytes, guards and measured context checks passed.
An earlier run expected all-ones disabled reads and failed 32 assertions in
each of two initializations; both showed the same zero readbacks and valid
data. The failure and CPU-3 watchdog notice remain recorded.

## Root cause

Source inspection explains the result: QEMU's PCI memory bit governs BAR
decoding separately from its bus-master DMA mapping; EDU's DMA timer remains
scheduled. QEMU supplies zero for unassigned-memory reads. The guest retained
its original `pci_iomap()` virtual mapping, so this was device decoding removal,
not a CPU page-unmapping experiment. [PCI source](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/hw/pci/pci.c),
[EDU source](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/hw/misc/edu.c),
[memory source](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/system/memory.c).
The measured registers and RAM bytes support this explanation; no internal
emulator transaction return or physical device was instrumented.

## Options and trade-offs

Interpreting zero RUN as completion after disabling decode would retire all
16 early buffers before their measured later DMA writes. Restoring the
register window permits the actual completion read; separately observing
RAM answers this experiment's question without making RAM polling a general
driver protocol. Preserving source-defined access, completion and stop
operations costs their actual closure and delay and must meet stock checking.
Neither CPU mapping validity nor a guessed disabled-bus fill value establishes
device ownership or successful cancellation.

## Decision and rule location

Preserve the source's CPU-register and DMA ownership conditions separately.
[Design P4/P8 and Safety](../../docs/design.md) owns faithful effects and retirement;
no product rule or kernel path changed. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns
execution evidence. No BPF compiler/verifier/JIT ran and no freed buffer was used.

Raw `results/px3-device-bar-decoding-dma-20261010-01/` and
`results/px3-device-bar-decoding-dma-20261010-02/` remain compressed. The linked
README and adjacent [156-row CSV](../../experiments/proto/archive/native-abi/device-bar-decoding-dma/measurements.csv)
retain every case and initialization, original assertion failure, zero final
exit and first-run watchdog notice. Both original archives pass their full
gzip checksums; no transport recovery occurred. Native Linux #63, GCC 13.3.0,
QEMU 8.2.2 / AMD EPYC 7R12. No physical-device latency or reclamation proof follows.

## Notice it early

Capture identity and command before and after changing decode, along with
the master bit and destination bytes. Observe the buffer while the register
window is still disabled, restore decoding and separately join the real
command. Keep all storage alive and include an already-completed control.

## Related lessons

- [PCI DMA permission versus command completion](busmaster-permission-versus-dma-command.md).
- [IRQ synchronization versus DMA ownership](irq-synchronization-versus-dma-ownership.md).
- [BusyBox retries failed module initialization](busybox-insmod-retries-failed-module-init.md).
