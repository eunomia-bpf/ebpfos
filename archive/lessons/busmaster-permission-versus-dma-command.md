# PCI bus-master permission did not describe DMA command completion

A permission change can prevent data writes while an accepted device
command still finishes and reports its ordinary completion cause.

## What happened

On 2026-10-10, the [native bus-master control](../../experiments/proto/archive/native-abi/device-busmaster-completion/analysis.md)
ran 80 cases / 240 joined DMA commands in a four-vCPU KVM guest. A coherent
allocation held a seeded source and a poisoned 256-byte destination. All
16 requests submitted with PCI bus mastering disabled and all 16 disabled
immediately after submission kept their destination entirely poisoned at
command completion. Nevertheless every command cleared RUN and set the
same completion cause 0x100 seen in the successful controls.

All 16 controls that briefly cleared and restored permission while RUN
remained set later wrote the expected data. Keeping permission enabled or
clearing it only after command completion also preserved successful data.
Restoring permission after the 32 unwritten commands finished left their
buffers unchanged at the later snapshot; fresh submission filled them all.
There were zero unexpected values, guard/configuration errors or context
changes. Every command was joined before freeing the allocation; interrupt
delivery stayed masked and no actual IRQ handler was registered.

## Root cause

Source inspection explains the measured split: QEMU enables the PCI DMA
address-space mapping according to the bus-master bit. EDU's independent
timer calls the PCI write without checking its transaction result, then
clears RUN and raises its usual cause. Clearing permission does not remove
that command timer. [Versioned PCI source](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/hw/pci/pci.c),
[versioned EDU source](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/hw/misc/edu.c).
The actual transaction return code was not instrumented; this source-based
explanation is distinct from the observed register readbacks and bytes.

## Options and trade-offs

Treating permission clear as cancellation would miss all 16 later writes
after permission was restored during the active command. Treating RUN-clear
plus the completion cause as successful delivery would accept all 32
unwritten destinations. The fresh-submission control costs another device
delay and confirms that restoring permission alone did not produce the
missing data at the observed snapshot. A real driver still needs its own
completion/error, stop and ownership protocol, compiled with its source
closure and stock checking. This prototype supplies no generic PCI stop
procedure, physical-device guarantee or freed-buffer reclamation result.

## Decision and rule location

Preserve device permission and command/result semantics independently.
[Design P4/P8 and Safety](../../docs/design.md) owns faithful machine/device effects
and retirement; no product rule or kernel path changed.
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns execution evidence.

Raw `results/px3-device-busmaster-completion-20261010-01/` remains compressed.
The linked README and adjacent
[84-row CSV](../../experiments/proto/archive/native-abi/device-busmaster-completion/measurements.csv)
retain every case, complete command/configuration readbacks, destination
counts, CPU identity and zero guest exit. The original archive passes its
full gzip checksum; no extraction recovery or rerun occurred. Native Linux
#63, GCC 13.3.0, QEMU 8.2.2 / AMD EPYC 7R12; no BPF compiler/verifier/JIT ran.

## Notice it early

Compare permission changes before submission, during an accepted command,
temporary clear/restore and after joining. Read back the configuration and
RUN bit, inspect destination bytes separately from the completion cause,
and include a fresh-submission data control. Keep every buffer live.

## Related lessons

- [Reprogramming kept the original DMA](device-reprogramming-kept-original-dma.md).
- [IRQ status versus transfer identity](device-irq-status-versus-transfer-identity.md).
- [IRQ synchronization versus DMA ownership](irq-synchronization-versus-dma-ownership.md).
