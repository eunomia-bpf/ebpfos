# Interrupt acknowledgment versus ordinary bit-field updates

Question: can a device's acknowledgment register be updated like an ordinary
bit field while preserving an unrelated pending interrupt cause?

Setup: one native module in a four-vCPU, 512 MiB KVM guest with QEMU EDU.
The module owns BAR0 and keeps PCI INTx delivery masked (PCI command 0x503).
It writes 0x101 to EDU's interrupt-raise register at offset 0x60, setting
target cause 0x100 and unrelated cause 0x1, and reads status at 0x24.
Thirty-two trials per mode compare one selective acknowledgment with four
deliberately wrong ordinary-field sequences. All use 32-bit `readl()` /
`writel()`. Status and the acknowledgment register at 0x64 are distinct.
No factorial work, DMA, IRQ handler or actual handler delivery is involved;
the real device's pending-cause state is the observable result.

Each measured scope disables preemption and local IRQs, performs its chosen
sequence, reads resulting status, and restores both. Before/after reads of
the acknowledgment register are outside the scope. Every case begins with
empty status, raises both causes, and ends with an explicit 0x101
acknowledgment and zero-status check before reuse or module removal.

Result: **160 cases match their expected outcomes**, guest exit zero.
Only the direct selective acknowledgment achieves the intended operation.

| Mode | Sequence producing the acknowledgment write | Written value | Pending status afterward | Intended target-only acknowledgment |
|---|---|---|---|---|
| 0 | Write target mask directly | 0x100 | 0x1 | Correct in all 32 |
| 1 | Read status, clear target bit, write result | 0x1 | 0x100 | Clears other cause; target remains |
| 2 | Read status, set target bit, write result | 0x101 | 0 | Clears both causes |
| 3 | Write zero | 0 | 0x101 | Clears neither cause |
| 4 | Read acknowledgment register, clear target bit, write result | 0xfffffeff | 0x100 | Clears other cause; target remains |

Every initial pending status is 0x101. Acknowledgment reads return
0xffffffff before and after every sequence, independent of pending status.
There are 32 correct selective acknowledgments, 96 cases leaving the target
pending, and 96 cases losing the other cause; these overlapping counts are
expected negative-control outcomes. Fixture assertions and measured context
errors are zero. All 160 final cleanup reads are zero. Each scope has
preemption count 1, IRQs disabled and unchanged CPU 1. No compiler warning,
guest BUG/WARNING or clock-watchdog notice was found.

Scope medians for modes 0/1/2/3/4 are
35.865/53.730/53.875/35.855/53.745 µs, spanning 35.740–79.930 µs.
They include MMIO operations and clocks; the read-modify-write variants
perform an additional MMIO read. These KVM/emulator costs do not isolate
compiler overhead or physical-device latency.

What it teaches: an acknowledgment write supplies a clear mask; it does not
replace the stored status. Source inspection explains the observations:
EDU clears the written bits from pending status, and its read handler has
no acknowledgment-register case, returning its all-ones default there.
[QEMU 8.2.2 EDU source](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/hw/misc/edu.c).
The compiler must preserve source-defined MMIO reads, writes, widths and
ordering. Substituting ordinary RAM bit-field update assumptions can lose
another cause despite staying inside the same mapped register region.
[Lesson](../../../../../archive/lessons/mmio-acknowledgment-is-not-stored-bitfield.md).
This is a native register-semantics control, not BPF admission, concurrent
cause-arrival testing or a general interrupt-handler proof.

Identity: native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, built
2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42; guest `AuthenticAMD`, AMD
EPYC 7R12; QEMU 8.2.2 (Ubuntu package), KVM, host CPU, four vCPUs. Module GCC
13.3.0 uses frozen `b809cfaaf37b` headers and image-generated headers; the
carrier uses BusyBox 1.36.1. Existing image/build tools at
`.build/kvm-test-kernel-x86_64/` were read in place. No canonical IR/BTF/image
was copied; no BPF compiler/verifier/JIT or compiled component ran, and no
product/kernel path changed.

Raw: `results/px3-device-irq-ack-bitfields-20261010-01/`, retaining 12
compressed files: unchanged console, recovered complete kernel/CPU archive,
module, disassembly, build log, frozen headers, config/compiler header,
commands, summary and recovery metadata. The exact
`[    1.917971] reboot: Power down` insertion broke base64 decoding after
the zero guest exit; removing only that insertion recovered a separate
archive whose full gzip checksum passes. No original decoded archive was
saved and no guest was rerun. The original error and exact notice remain
in adjacent [measurements.csv](measurements.csv): **167 rows / 22,907 bytes**,
including all 160 cases, device/result, CPU/exit, transport notice, recovery
and decoder error. This README is the run's analysis; raw is retained.

Reproduce: `python3 experiments/proto/archive/native-abi/device-irq-ack-bitfields/run.py --out
results/px3-device-irq-ack-bitfields-<unique-run>`; `--extract-only` analyzes
existing raw without another guest. No whole-image batch ran.
