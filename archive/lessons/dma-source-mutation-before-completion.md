# DMA acceptance did not snapshot the source bytes

Keeping a source allocation alive does not preserve its submitted payload
if the CPU overwrites it before the device has finished reading.

## What happened

On 2026-10-10, the [native source-lifetime control](../../experiments/proto/archive/native-abi/device-dma-source-lifetime/analysis.md)
passed 64 cases / 128 joined transfers in a four-vCPU KVM guest. Each case
sent 256 coherent RAM bytes into QEMU EDU, waited for completion, and copied
the device buffer back to a separate poisoned destination.

All 16 unchanged controls returned the original 64 words. All 16 early
source overwrites returned the changed words instead. Adding MFENCE and an
extra command readback before the overwrite gave the same result in all
16 cases: the command remained active and every returned word had changed.
All 16 overwrites after completion left the device's original copy intact,
even though RAM then held the new pattern. Guards and measured IRQ/preemption
boundaries passed; guest exit was zero. No buffer was freed during DMA.

## Root cause

EDU records the submitted addresses and schedules a timer. It reads the
source with `pci_dma_read()` when that timer fires, then clears RUN.
This source inspection explains why early CPU writes changed the measured
payload without changing the DMA address or command.
[QEMU 8.2.2 EDU](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/hw/misc/edu.c).
Neither a CPU fence nor command-register readback waits for that deferred
read. The late-overwrite control distinguishes the actual source-copy
boundary from the later transfer back into RAM.

## Options and trade-offs

Reusing a still-live source after submission silently changes the payload
in these 32 early-overwrite cases. Retaining it unchanged until the driver's
completion condition preserves the requested bytes. A separate copy may
permit earlier reuse if the source protocol allows it, at the cost of that
copy and another owned buffer; this prototype does not test such a change.
Coherent allocation permits observation of both writers but does not assign
the source's ownership back to the CPU at command acceptance.

## Decision and rule location

Preserve the source-defined interval in which the device can read a buffer,
including its overwrite restrictions. [Design P4/P8 and Safety](../../docs/design.md)
owns faithful device effects and safe replacement. No new verifier rule,
product code or kernel path was introduced. This native control does not
establish BPF admission, physical-device behavior, concurrent partial-copy
semantics or a general reclamation proof.

Raw `results/px3-device-dma-source-lifetime-20261010-01/` remains compressed;
the linked README analyzes it and its adjacent [69-row CSV](../../experiments/proto/archive/native-abi/device-dma-source-lifetime/measurements.csv)
retains every case, verdict, timing and CPU-3 clock-watchdog timeout. The
original archive passes its full gzip checksum; no transport recovery or
rerun occurred. Native Linux #63, GCC 13.3.0, QEMU 8.2.2 / AMD EPYC 7R12;
timer and scheduling costs are not physical-device latency.

## Notice it early

Use distinct old and changed patterns, mutate the source while RUN is
observably set, then read the device's captured bytes back into another
live region. Include unchanged and post-completion overwrite controls;
check both source and returned contents, not only command status.

## Related lessons

- [Command submission versus device completion](device-command-versus-dma-completion.md).
- [IRQ synchronization versus DMA ownership](irq-synchronization-versus-dma-ownership.md).
- [In-flight parameter rewrites retained the original DMA](device-reprogramming-kept-original-dma.md).
