# CPU register decoding and device DMA

Question: does disabling a device's CPU register window stop its outstanding
DMA, and can a zero command readback then establish that the device is idle?

Setup: one native module in a four-vCPU, 512 MiB KVM guest with
`-device edu,dma_mask=0xffffffff`. A 1,024-byte coherent allocation holds a
256-byte source and destination at offset 512, with guards. Each case seeds
EDU's buffer and joins that transfer, then submits a device-to-RAM DMA into
a poisoned destination. Bus mastering remains enabled and INTx delivery
masked. Sixteen cases per mode retain PCI memory decoding, clear only the
PCI memory-decode bit while RUN is set, or clear it after joining DMA.
The same `pci_iomap()` virtual mapping remains throughout.

The short command/configuration/readback scope disables preemption and local
IRQs, then restores them. With decoding disabled during DMA, the task polls
the destination's first word rather than its inaccessible command register;
it then checks all 64 words while decoding is still off. It restores the
original PCI configuration and separately joins the device command through
the restored BAR before freeing any storage. No IRQ handler is registered.

Result: final run `-02` passes **48 cases / 96 joined transfers**, guest exit zero.

| Mode | PCI command | Command before disabling → register readback | Early destination | Destination after waiting, before restoring decoding |
|---|---|---|---|---|
| 0: decoding stays enabled | 0x507 / 1,287 | 7 → 7 | All 1,024 words stay poison | All 1,024 words match |
| 1: disable while DMA active | 0x505 / 1,285 | 7 → 0 | All 1,024 words stay poison | All 1,024 words match |
| 2: disable after joining DMA | 0x505 / 1,285 | 6 → 0 | All 1,024 words match | All 1,024 words match |

Identity, command and interrupt-status reads all return zero with decoding
disabled, both before and after the RAM observation. Thus all 16 early
disabled-window cases report RUN clear while their destination is untouched,
then receive the full DMA write without restoring decoding. Bus mastering
stays set in every configuration readback. Restoration recovers identity
0x010000ed, command 6 and cause 0x100 in every case. All 3,072 final words
match; timeouts, slow waits, unexpected values, guard/configuration errors
and measured context errors are zero. Scope preemption count is 1, IRQs
are disabled and its CPU is unchanged; across cases the task uses CPUs 1/2.

Scope medians for modes 0/1/2 are 173.170/429.260/393.095 µs, spanning
133.780–636.100 µs. They include command/configuration accesses, readbacks,
snapshots and clocks. The subsequent DMA/RAM wait medians are
100.267/100.844 ms; mode 2 had already joined before its scope. These are
KVM/emulated-device costs, not instruction or physical-device latency.

Initial run `-01` retained a wrong fixture assumption that disabled reads
would be all ones. One BusyBox `insmod` invocation produced **two** module
initializations, each completing 48 cases / 96 joins and reporting 32 failed
assertions. Both already observed the same zero readbacks and successful
DMA; there were no data, guard, configuration or context errors. Guest exit
was 1. The corrected run changes only those readback expectations. The CSV
records run plus initialization ordinal so the first run's 96 cases and
64 assertion failures remain distinct. Its CPU-3 clock-watchdog notice is
retained; the final run has none. No host compiler or guest BUG/WARNING was found.

What it teaches: CPU register decoding and DMA permission are separate.
QEMU removes BAR decoding when the PCI memory bit clears, independently of
the master bit; EDU's accepted DMA timer continues. Its unassigned-memory
read supplies zero, explaining the false idle value by source inspection.
[PCI](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/hw/pci/pci.c),
[EDU](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/hw/misc/edu.c),
[memory implementation](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/system/memory.c).
This was PCI decoding removal, with the CPU mapping retained, not a CPU
page-unmapping experiment. Preserve the driver's actual device-completion
and register-access protocol; zero bits alone establish neither device
quiescence nor buffer retirement. [Device lesson](../../../../../archive/lessons/disabled-bar-zero-versus-dma-completion.md).
BusyBox 1.36.1's failure fallback explains the two initializations; exact
syscall identities were not traced. [Loader lesson](../../../../../archive/lessons/busybox-insmod-retries-failed-module-init.md).
No general device-stop, fault-recovery, physical-device or reclamation proof follows.

Identity: native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, built
2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42; guest `AuthenticAMD`, AMD
EPYC 7R12; QEMU 8.2.2 (Ubuntu package), KVM, host CPU, four vCPUs. Module GCC
13.3.0 uses frozen `b809cfaaf37b` headers and image-generated headers. The
carrier copies host BusyBox 1.36.1. Existing image/build tools at
`.build/kvm-test-kernel-x86_64/` were read in place. No canonical IR/BTF/image
was copied; no BPF compiler/verifier/JIT or compiled component ran and no
product/kernel path changed.

Raw: `results/px3-device-bar-decoding-dma-20261010-01/` and
`results/px3-device-bar-decoding-dma-20261010-02/`, retaining compressed
console, original complete kernel/CPU archives, modules, disassembly, build
logs, headers, config and commands. The first also retains its failed source,
runner, BusyBox version and versioned loader source. Both original archives
pass full gzip checksums; neither needed transport recovery. Adjacent
[measurements.csv](measurements.csv) commits **156 rows / 24,681 bytes**:
all 144 cases / 288 joins across three initializations in two boots,
device/results, CPU/exit, original failure and watchdog notice. Raw is retained.

Reproduce: `python3 experiments/proto/archive/native-abi/device-bar-decoding-dma/run.py --out
results/px3-device-bar-decoding-dma-<unique-run>`; `--extract-only` analyzes
existing raw without booting. No whole-image batch ran.
