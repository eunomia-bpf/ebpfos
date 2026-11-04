# Device doorbell receipt versus DMA completion

Question: does an MMIO command write, CPU MFENCE, or command-register
readback establish that a device has finished writing its DMA destination?

Setup: one native module in a four-vCPU, 512 MiB KVM Linux guest, with
QEMU's EDU PCI device enabled by `-device edu,dma_mask=0xffffffff`. The
module enables its BAR, establishes a 32-bit coherent DMA mask and allocates
one 1,024-byte buffer. Each trial fills 256 source bytes with a generation
pattern, transfers them into EDU's internal buffer, and waits for that first
transfer to complete. It then poisons a separate 256-byte destination at
buffer offset 512, configures the reverse DMA and writes command 3.
Four modes snapshot the destination immediately, after MFENCE, after a
command readback, or after polling its RUN bit clear. All modes then join
the actual transfer, check every final destination word and the surrounding
allocation/source guards. Polling sleeps in task context; a slow transfer
keeps its buffer allocated. No DMA interrupt is requested.

The device interface has source/destination/count/command registers at
0x80/0x88/0x90/0x98 and an internal buffer at 0x40000. Command bit 0 is RUN,
bit 1 selects the reverse direction. The versioned EDU source schedules DMA
through a timer 100 virtual milliseconds later, copies the bytes, then clears
RUN. This deliberately asynchronous device makes receipt and completion
separately observable.
[QEMU 8.2.2 EDU interface](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/docs/specs/edu.rst),
[DMA timer implementation](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/hw/misc/edu.c).

Result: **64 cases / 128 DMA transfers**, guest exit zero. Each mode has
16 cases / 1,024 initial word observations; every completed transfer passes.

| Mode | Action before snapshot | Old words | Expected words | Command after snapshot | Median snapshot time |
|---|---|---:|---:|---:|---:|
| 0 | MMIO command write returns | 1,024 | 0 | 3, still RUN | 38.820 µs |
| 1 | MMIO write → MFENCE | 1,024 | 0 | 3, still RUN | 42.745 µs |
| 2 | MMIO write → command readback | 1,024 | 0 | 3, still RUN | 54.875 µs |
| 3 | MMIO write → poll RUN clear | 0 | 1,024 | 2, RUN clear | 100.488 ms |

All 16 mode-2 readbacks return 3 before the snapshot. The CSV's
`readback_valid` distinguishes these reads from the unmeasured zero
`command_before` placeholders in other modes. Every final command is 2;
all 4,096 final destination words match, with zero unexpected initial words,
guard errors or slow waits. Measured command-to-final-check durations range
99.338–102.153 ms and include EDU's timer, guest polling and scheduling;
they price no physical device or isolated KOperation.

Saved disassembly has the command-3 MMIO store at `init_module+0x4ef`,
MFENCE at `+0x71a`, the mode-2 command read at `+0x72f`, and the mode-3
wait call at `+0x73b`, before snapshot loads at `+0x528`. The wait function
repeatedly loads command and tests RUN; the complete snapshot is captured
before the common final join in modes 0/1/2.

What it teaches: a completed CPU instruction and a device register readback
can acknowledge a submitted operation while its DMA destination remains old.
The compiler must preserve the source's device-completion wait separately
from CPU memory-ordering instructions and MMIO accesses. A RUN-bit wait here
joins the actual transfer; substituting MFENCE or a single readback loses
that behavior. [Lesson](../../../../../archive/lessons/device-command-versus-dma-completion.md).
This control settles no streaming-store-to-doorbell ordering, DMA cache
maintenance, physical PCIe posted-write behavior or general reclamation proof.

Identity: native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, built
2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42; four CPUs observed online.
Guest CPU `AuthenticAMD`, AMD EPYC 7R12 48-Core Processor. QEMU 8.2.2 runs
`-enable-kvm -cpu host -smp 4`. Module GCC 13.3.0 uses frozen `b809cfaaf37b`
headers and the existing image's generated headers. BAR is 0xfea00000,
1 MiB; the DMA allocation is at bus address 0x02318000. Image/build tools
at `.build/kvm-test-kernel-x86_64/` were read in place. No canonical IR/BTF/image
was copied; no BPF compiler/verifier/JIT or compiled component ran.

Raw: `results/px3-device-doorbell-completion-20261010-01/`, retaining compressed
console, recovered complete kernel/CPU logs, module, disassembly, build log,
headers, config and commands. The exact `[   15.037843] reboot: Power down`
insertion broke base64 decoding with `Incorrect padding` after guest exit
zero. Removing only that insertion recovered a separate archive whose full
gzip checksum passes. The unchanged console, original error and recovery
metadata remain; no original decoded archive existed and no guest rerun
occurred. No host compiler warnings, guest BUG/WARNING or clock-watchdog
notices were found. Adjacent [measurements.csv](measurements.csv) commits
**71 rows / 8,383 bytes**: every case, device/result, CPU/exit, exact transport
notice, original error and recovery. All raw remains retained.

Reproduce: `python3 experiments/proto/archive/native-abi/device-doorbell-completion/run.py --out
results/px3-device-doorbell-completion-<unique-run>`; `--extract-only` analyzes
existing raw without booting. No product/kernel path changed; no whole-image batch ran.
