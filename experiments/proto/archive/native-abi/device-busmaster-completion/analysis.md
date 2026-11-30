# PCI bus-master permission and DMA completion

Question: does clearing PCI bus mastering cancel an accepted DMA command,
and does the device's completion cause establish successful destination writes?

Setup: one native module in a four-vCPU, 512 MiB KVM guest with
`-device edu,dma_mask=0xffffffff`. A 1,024-byte coherent allocation holds
a 256-byte source and destination at offset 512, with surrounding guards.
Each case seeds EDU's internal buffer with bus mastering enabled and joins
that transfer. It then requests an interrupting device-to-RAM DMA into a
poisoned destination. PCI INTx stays masked; this experiment reads the
device's interrupt status and registers no interrupt handler.

Sixteen cases per mode keep bus mastering enabled, clear it before submitting,
clear it after submitting, clear and restore it while the command is active,
or clear it after joining the command. The short register/configuration
scope disables preemption and local IRQs; blocking device polling runs after
restoring them. Each case snapshots destination bytes at command completion,
restores bus mastering and snapshots again after a requested 2–3 ms sleep,
then explicitly resubmits the transfer and joins it. All buffers remain
allocated until every command completes.

Result: **80 cases / 240 joined DMA commands**, guest exit zero. Of those
commands, 32 destination requests finish without changing destination bytes.
All 80 fresh-submission snapshots contain the expected data.

| Mode | Bus-master operation | RUN at operation snapshot | Master bit at stop → end of scope → join | Destination at first join | Destination after restoring permission |
|---|---|---|---|---|---|
| 0 | Keep enabled | Set | 1 → 1 → 1 | All 1,024 words match | All match |
| 1 | Clear before command | Set | 0 → 0 → 0 | All 1,024 words stay poison | All stay poison |
| 2 | Clear after command | Set | 0 → 0 → 0 | All 1,024 words stay poison | All stay poison |
| 3 | Clear, then restore while active | Set | 0 → 1 → 1 | All 1,024 words match | All match |
| 4 | Clear after joining command | Clear | 0 → 0 → 0 | All 1,024 words match | All match |

Each mode totals 16 cases × 64 words. Full PCI command readbacks are
1,287 / 0x507 with the master bit set and 1,283 / 0x503 with it clear.
The device's DMA command stays 7 throughout every early scope, including
the temporary clear/restore; the already-joined control stays 6.
All first joins have command 6 and completion cause 0x100, including the
32 requests that leave all 2,048 destination words poisoned. Restoring
permission after these commands have completed changes no words at the
later snapshot. Fresh submission with permission enabled yields all 5,120
expected destination words across the 80 cases; all retry commands are 6
and causes 0x100. The 32 previously untouched buffers provide the decisive
resubmission data controls. All unexpected values, source/guard errors,
configuration-read errors, slow waits and measured context errors are zero.

Every short scope observes preemption count 1, IRQs disabled and CPU 2
unchanged; four CPUs were online. Scope medians for modes 0/1/2/3/4 are
179.325/527.300/565.155/815.405/462.420 µs, spanning 155.590–1,053.680 µs
overall. These include emulated command/configuration accesses and readbacks,
not device completion polling or isolated instruction cost. Saved disassembly
retains `pci_clear_master`, `pci_set_master`, configuration reads and DMA
register stores. These are emulator/KVM observations, not physical-device
latency or a general PCI stop guarantee.

What it teaches: bus-master permission is distinct from the lifetime of the
accepted command. Here a temporary permission clear does not cancel it,
while a clear retained through completion prevents destination writes
without changing the visible completion cause. Source inspection explains
this result: QEMU gates the PCI DMA address space with the master bit;
EDU does not check the PCI DMA write's result before clearing RUN and raising
its cause. [QEMU PCI implementation](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/hw/pci/pci.c),
[EDU implementation](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/hw/misc/edu.c).
Preserve the source driver's actual permission, completion/error and buffer
ownership protocol. [Lesson](../../../../../archive/lessons/busmaster-permission-versus-dma-command.md).
This is bounded device-specific evidence: no transaction return code was
instrumented, no general replay/cancellation or buffer-reclamation proof
follows, and no freed destination was accessed.

Identity: native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, built
2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42. Guest `AuthenticAMD`,
AMD EPYC 7R12 48-Core Processor; QEMU 8.2.2 (Ubuntu package), KVM, host CPU,
four vCPUs. Module GCC 13.3.0 uses frozen `b809cfaaf37b` headers plus the
image's generated headers. Existing image/build tools at
`.build/kvm-test-kernel-x86_64/` were read in place. No canonical IR/BTF/image
was copied; no BPF compiler/verifier/JIT or compiled component ran and no
product/kernel path changed.

Raw: `results/px3-device-busmaster-completion-20261010-01/`, retaining
compressed console, complete original kernel/CPU log archive, module,
disassembly, build log, headers, config and commands. Original archive passes
its full gzip checksum; no extraction error, recovery or guest rerun occurred.
No host compiler warnings, guest BUG/WARNING or clock-watchdog notices were
found. Adjacent [measurements.csv](measurements.csv) commits
**84 rows / 12,241 bytes**: all 80 cases, device, result, CPU and exit.
All raw remains retained.

Reproduce: `python3 experiments/proto/archive/native-abi/device-busmaster-completion/run.py --out
results/px3-device-busmaster-completion-<unique-run>`; `--extract-only` analyzes
existing raw without booting. No whole-image batch ran.
