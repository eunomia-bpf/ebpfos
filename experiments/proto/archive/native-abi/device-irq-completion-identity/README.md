# DMA interrupt status and transfer identity

Question: does a pending DMA interrupt identify completion of the newly
submitted transfer, and does it count completions while delivery is masked?

Setup: one native module in a four-vCPU, 512 MiB KVM guest with
`-device edu,dma_mask=0xffffffff`. A 2,048-byte coherent allocation holds a
256-byte source, original destination at offset 512 and next destination
at 1,024, separated by guards. Each case seeds EDU's internal buffer and
joins that transfer, then completes a DMA into the original destination
with interrupts requested but PCI INTx delivery disabled. Its status bit
0x100 remains pending. Sixteen cases per mode submit another interrupting
DMA into the next destination, initially filled with per-word poison.

Mode 0 retains the pending status and enables INTx immediately after the
new command. Mode 1 acknowledges the old status before submitting the new
transfer and enabling delivery. Mode 2 keeps delivery masked until both
destination transfers have completed, then enables it. The registered
native hard-IRQ handler captures command, status, both destinations and
entry state, acknowledges 0x100 and wakes the waiting task. Each case joins
all three transfers, masks delivery and synchronizes the handler before
changing its records. Both destinations remain allocated until all cases
and interrupt handling finish.

Result: **48 cases / 144 joined transfers / 64 actual interrupt entries**,
guest exit zero.

| Mode | Interrupt entries per case | First entry's status / command | First entry's next destination | Subsequent entry |
|---|---|---|---|---|
| 0: retain old pending status | 2 | 0x100 / 7, RUN set | All 64 words still poison | Status 0x100, command 6, all 64 words match |
| 1: acknowledge old status | 1 | 0x100 / 6, RUN clear | All 64 words match | None |
| 2: enable after both complete | 1 | 0x100 / 6, RUN clear | All 64 words match | None |

All 48 cases first observe old status 0x100. Prepared status is zero only
after the explicit acknowledgment in mode 1. Every issued command reads
back as 7. Every handler snapshot sees all 64 original-destination words
already matching. At final join, both destinations match in every case:
6,144 combined word comparisons; the result's `words=3072` counts positions
per destination. All final commands are 6 and statuses zero. There are no
timeouts, slow waits, unexpected destination values, source/guard errors
or failed assertions.

Every interrupt runs on CPU 0 with IRQs disabled, preemption count 65,537
and `in_hardirq()` value 65,536 (the raw nonzero mask, rather than a Boolean).
Four CPUs were online. New submission to first stale entry spans
266.060–381.010 µs, median 327.900 µs. Submission to its later fresh entry
has median 99.890 ms; mode 1's sole entry has median 99.931 ms. Mode 2's
sole entry has median 100.738 ms and includes waiting before enabling INTx.
These include emulated device and scheduling delay, not isolated entry
overhead or physical-device latency. Saved disassembly retains the native
handler, IRQ registration, PCI masking, synchronization and removal calls.

What it teaches: the same status value accompanies an old completion while
the successor remains active, a fresh completion, and two completed
transfers coalesced behind masking. It is neither a transfer identifier nor
a completion counter. QEMU's versioned EDU source ORs causes into a sticky
status and clears acknowledged bits; its DMA timer copies bytes, clears
RUN and raises 0x100. It schedules DMA 100 virtual milliseconds later.
[QEMU 8.2.2 implementation](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/hw/misc/edu.c).
Preserve the driver's actual acknowledgment, completion and buffer-ownership
protocol. [Lesson](../../../../../archive/lessons/device-irq-status-versus-transfer-identity.md).
The measured acknowledgment control distinguishes these sequential EDU
transfers; it establishes no general concurrent-device protocol, lost-IRQ
proof, BPF entry typing or freed-buffer reclamation result.

Identity: native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, built
2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42. Guest `AuthenticAMD`,
AMD EPYC 7R12 48-Core Processor; QEMU 8.2.2 (Ubuntu package), KVM, host CPU,
four vCPUs. Module GCC 13.3.0 uses frozen `b809cfaaf37b` headers plus the
image's generated headers. Existing image/build tools at
`.build/kvm-test-kernel-x86_64/` were read in place. No canonical IR/BTF/image
was copied; no BPF compiler/verifier/JIT or compiled component ran and no
product/kernel path changed.

Raw: `results/px3-device-irq-completion-identity-20261010-01/`, retaining
compressed console, recovered complete kernel/CPU logs, module, disassembly,
build log, headers, config and commands. The exact
`[   16.620004] reboot: Power down` insertion broke base64 decoding after
guest exit zero. Removing only that insertion recovered a separate archive
whose full gzip checksum passes; original console, decoder error and recovery
metadata remain. No original decoded archive existed and no guest rerun
occurred. No host compiler warnings, guest BUG/WARNING or clock-watchdog
notices were found. Adjacent [measurements.csv](measurements.csv) commits
**119 rows / 16,057 bytes**: every case, all 64 interrupt snapshots, device,
result, CPU/exit, exact transport notice, original error and recovery.
All raw remains retained.

Reproduce: `python3 experiments/proto/archive/native-abi/device-irq-completion-identity/run.py
--out results/px3-device-irq-completion-identity-<unique-run>`;
`--extract-only` analyzes existing raw without booting. No whole-image batch ran.
