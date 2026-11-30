# Interrupt synchronization and DMA completion

Question: does disabling or synchronizing an interrupt also finish the
device's outstanding writes, allowing its destination buffer to retire?

Setup: one native module in a four-vCPU, 512 MiB KVM guest with
`-device edu,dma_mask=0xffffffff`. A 1,024-byte coherent allocation holds
a 256-byte source and destination at offset 512, with surrounding guards.
Each case seeds EDU's internal buffer and joins that transfer, then submits
an interrupting DMA into the poisoned destination. Sixteen cases per mode
compare PCI INTx masking plus `synchronize_irq()`, `disable_irq()` plus an
explicit `synchronize_irq()`, and waiting for DMA's RUN bit to clear before
the latter IRQ calls. The positive control keeps PCI INTx masked during
its initial DMA wait. All IRQ calls run in the module's normal task context.

Immediately after the IRQ calls return, the task captures command, status,
handler count and destination bytes. It then joins DMA separately and takes
another snapshot while interrupt delivery remains blocked. Finally it
re-enables delivery, waits for an actual registered hard-IRQ handler, masks
the device and synchronizes that handler before reusing the case records.
Every submitted transfer is joined and the handler is removed before the
allocation is freed. No freed destination or cancellation was tested.

Result: **48 cases / 96 joined DMA transfers / 48 actual hard IRQs**,
guest exit zero.

| Mode | IRQ operation | Command / status after IRQ operation | Destination after IRQ operation | Handler entries before re-enabling |
|---|---|---|---|---|
| 0 | PCI INTx mask, synchronize | 7 (RUN set) / 0 | All 1,024 words stay poison | 0 |
| 1 | Disable IRQ, synchronize | 7 (RUN set) / 0 | All 1,024 words stay poison | 0 |
| 2 | Join DMA, disable IRQ, synchronize | 6 (RUN clear) / 0x100 | All 1,024 words match | 0 |

Each mode totals 16 cases × 64 words. After the separate DMA join, all
3,072 destination words match, all commands are 6 and all statuses are
0x100, with zero handler entries. Thus all 32 early cases change from
poison to completed data after their IRQ waits have already returned.
After re-enabling, every case delivers exactly one actual interrupt with
status 0x100, command 6 and all 64 words matching. All final statuses are
zero following handler acknowledgment. Timeouts, slow waits, unexpected
destination values, source/guard errors and failed assertions are zero.

All 48 entries run on CPU 0 with IRQs disabled, preemption count 65,537 and
raw `in_hardirq()` mask 65,536; four CPUs were online. IRQ-call scope medians
for modes 0/1/2 are 171.520/105.515/106.875 µs, spanning 101.170–248.930 µs
overall. The scope includes the mask/disable and synchronization calls, but
excludes destination snapshots and DMA polling. Submission-to-handler
medians are 101.003/101.489/101.374 ms, including DMA delay, polling and
re-enabling. These are KVM/emulated-device observations, not isolated
instruction costs or physical-device latency. Saved disassembly retains
the native handler, `disable_irq`, `synchronize_irq`, masking, re-enabling
and handler-removal calls.

What it teaches: IRQ synchronization finishes the IRQ work it governs;
the device can still own and later write its DMA destination. Linux
documents these APIs as waiting for interrupt handlers; the image revision's
IRQ source waits for IRQ work, hard handlers and interrupt threads.
[Linux IRQ API](https://docs.kernel.org/core-api/genericirq.html#c.synchronize_irq),
[image-revision source](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/kernel/irq/manage.c).
EDU separately completes DMA on a timer, writes the bytes, clears RUN and
raises the cause; masking delivery does not remove that timer.
[QEMU 8.2.2 implementation](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/hw/misc/edu.c).
The measured early and joined controls distinguish those two completion
conditions. Preserve the driver's actual device completion/stop protocol
as well as handler synchronization. [Lesson](../../../../../archive/lessons/irq-synchronization-versus-dma-ownership.md).
This establishes no generic device-stop, buffer-reclamation or active-handler
wait-duration proof; no handler was active at the initial IRQ calls.

Identity: native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, built
2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42. Guest `AuthenticAMD`,
AMD EPYC 7R12 48-Core Processor; QEMU 8.2.2 (Ubuntu package), KVM, host CPU,
four vCPUs. Module GCC 13.3.0 uses frozen `b809cfaaf37b` headers plus the
image's generated headers. Existing image/build tools at
`.build/kvm-test-kernel-x86_64/` were read in place. No canonical IR/BTF/image
was copied; no BPF compiler/verifier/JIT or compiled component ran and no
product/kernel path changed.

Raw: `results/px3-device-irq-dma-quiescence-20261010-01/`, retaining compressed
console, complete original kernel/CPU log archive, module, disassembly, build
log, headers, config and commands. Original archive passes its full gzip
checksum; no archive extraction error, recovery or guest rerun occurred.
No host compiler warnings, guest BUG/WARNING or clock-watchdog notices were
found. Adjacent [measurements.csv](measurements.csv) commits
**100 rows / 13,385 bytes**: all cases, all 48 interrupt snapshots, device,
result, CPU and exit. All raw remains retained.

Reproduce: `python3 experiments/proto/archive/native-abi/device-irq-dma-quiescence/run.py --out
results/px3-device-irq-dma-quiescence-<unique-run>`; `--extract-only` analyzes
existing raw without booting. No whole-image batch ran.
