# DMA interrupt status did not identify the current transfer

A pending device cause can describe an older completed operation while
the newly submitted operation still owns its destination. A sticky cause
also need not count every completion.

## What happened

On 2026-10-10, the [native EDU interrupt control](../../experiments/proto/archive/native-abi/device-irq-completion-identity/analysis.md)
ran 48 cases / 144 joined DMA transfers / 64 actual hard-IRQ entries in a
four-vCPU KVM guest. An original 256-byte destination transfer completed
with INTx delivery masked. Another interrupting transfer targeted a separate
live destination. All 16 cases that retained the old pending status first
entered the handler with status 0x100, command 7 (RUN set), and all 64 next
destination words still poison. Their later entries had the same status,
command 6 and completed data.

Acknowledging the old cause before the successor produced only the fresh
entry in all 16 controls. Keeping delivery masked across both completed
destination transfers produced one entry in each remaining case. Every
final destination and guard check passed, with zero timeouts or assertions.
All entries were actual hard IRQs on CPU 0, with IRQs disabled; native
context observations supply no BPF admission or context-type result.

## Root cause

EDU ORs completion causes into its status and acknowledgment clears the
selected bits. A second occurrence of the same cause does not increase
that status value. Its DMA timer writes the data, clears RUN and raises
the same 0x100 cause for each interrupting transfer.
[Versioned QEMU implementation](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/hw/misc/edu.c).
These source facts explain the measured stale and coalesced entries;
they describe this device rather than a universal interrupt interface.

## Options and trade-offs

Treating the first IRQ as acknowledgment of the newest request would
accept all 16 stale entries while their new buffers are untouched. Counting
entries would undercount the two masked completions in every coalescing
case. The measured sequential acknowledgment control costs an MMIO write
and distinguishes these transfers. Real concurrent drivers still require
their source-defined ownership, completion records and acknowledgment
ordering; this prototype did not establish those contracts or use freed
storage. Compiling that protocol requires the actual source closure and
stock verification rather than assigning extra meaning to an IRQ scalar.

## Decision and rule location

Preserve Linux's actual device completion and buffer-lifetime protocol.
[Design P4/P7/P8 and Safety](../../docs/design.md) owns faithful effects, entry
contexts and retirement; no product rule or kernel path changed.
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns execution evidence. Native Linux #63,
GCC 13.3.0, QEMU 8.2.2 / AMD EPYC 7R12; no BPF compiler/verifier/JIT ran.

Raw `results/px3-device-irq-completion-identity-20261010-01/` remains
compressed. The linked README and adjacent
[119-row CSV](../../experiments/proto/archive/native-abi/device-irq-completion-identity/measurements.csv)
retain every interrupt/case and the zero exit. Exact shutdown-insertion
removal recovered a separate archive with full gzip checksum validation;
the original console, decoder failure and recovery metadata remain.
No guest rerun occurred. Timings include the emulated device timer and
scheduling; no physical-device entry cost or universal completion proof follows.

## Notice it early

Keep an old cause pending while submitting a successor to a distinct live
destination. Capture RUN and destination bytes in the actual handler,
compare explicit acknowledgment, and mask delivery across two completions.
Join DMA and synchronize interrupt handling before reusing test state.

## Related lessons

- [Device command versus DMA completion](device-command-versus-dma-completion.md).
- [Reprogramming kept the original DMA](device-reprogramming-kept-original-dma.md).
- [Async call-record reuse](async-csd-reuse-overlaps-callbacks.md).
