# An acknowledgment write was a clear mask, not a stored bit field

A bounded device-register write can have different effects from an ordinary
RAM store. Reading and preserving other set bits can acknowledge them instead.

## What happened

On 2026-10-10, the [native acknowledgment control](../../experiments/proto/archive/native-abi/device-irq-ack-bitfields/analysis.md)
ran 160 cases in four-vCPU KVM. EDU's interrupt-raise register set two real
pending bits, 0x100 and 0x1, with PCI INTx delivery masked. Directly writing
0x100 to its acknowledgment register cleared only the target in all 32
positive controls.

Reading status and clearing the target bit before writing acknowledged the
other cause and left the target pending. Reading status and setting the
target bit acknowledged both. Writing zero cleared neither. Reading the
acknowledgment register itself returned all ones; clearing the target bit
in that value again cleared the other cause and left the target pending.
Each variant repeated 32 times. All 160 expected-outcome assertions, cleanup
status reads and measured context checks passed; guest exit was zero.
These were deliberate negative controls, not product compiler failures.

## Root cause

EDU's write at offset 0x64 removes the written bits from pending status.
It does not store the new value there. Its read handler lacks a case for
that offset and returns the default all-ones value, while offset 0x24 reads
actual status. [Versioned QEMU source](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/hw/misc/edu.c).
This source inspection explains the observed effects and read values.
The ordinary-field sequences remain within the mapped region but select
different clear masks; memory bounds alone do not make them equivalent.

## Options and trade-offs

The direct source-defined mask preserves the other cause with one write.
Adding a read to construct an ordinary-field replacement incurs another
MMIO access and changes the acknowledgment effect. Clearing everything
also removes the other cause in every corresponding control. Preserving
Linux's actual register-access sequence retains its intended protocol;
inferring a replacement sequence from a RAM field model needs device
semantics that the pointer's bounds do not provide. Concurrent arrivals
and actual handler dispatch would require separate controls; neither was run.

## Decision and rule location

Preserve the source's MMIO access width, read/write effects and order.
[Design P4/P8](../../docs/design.md) owns faithful machine and device effects;
stock memory-safety admission is not a functional-equivalence proof. No
product rule, compiler pass, verifier change or kernel path was introduced.
This control is native only, with injected pending causes, no DMA and no
actual IRQ handler; it supplies no BPF admission or hardware-wide claim.

Raw `results/px3-device-irq-ack-bitfields-20261010-01/` remains compressed.
The linked README analyzes it and adjacent [167-row CSV](../../experiments/proto/archive/native-abi/device-irq-ack-bitfields/measurements.csv)
retains every case, expected negative outcome, timing and zero exit. An
exact shutdown insertion broke archive transport; the unchanged console,
original error and separately recovered archive remain, with full gzip
checksum validation. No guest rerun occurred. Native Linux #63, GCC 13.3.0,
QEMU 8.2.2 / AMD EPYC 7R12; timing is not physical-device latency.

## Notice it early

Set target and unrelated causes together, compare direct acknowledgment
against proposed read-modify-write transformations, and read the resulting
status separately. Compare reads of status and acknowledgment addresses.
Check cleanup and context boundaries without treating masked delivery as
absence of pending causes.

## Related lessons

- [Device status versus transfer identity](device-irq-status-versus-transfer-identity.md).
- [Disabled decoding returned false idle bits](disabled-bar-zero-versus-dma-completion.md).
- [Structured guest output was interrupted](interleaved-serial-records.md).
