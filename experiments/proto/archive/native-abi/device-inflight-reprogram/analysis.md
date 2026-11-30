# Reprogramming an in-flight device transfer

Question: can writing new DMA parameters or clearing RUN redirect or stop
an already submitted transfer, so that its original destination can retire?

Setup: one native module in a four-vCPU, 512 MiB KVM guest with EDU PCI
`-device edu,dma_mask=0xffffffff`. A 32-bit coherent DMA allocation contains
2,048 bytes: source at offset 0, original destination at 512 and proposed
next destination at 1,024, with guard bytes between and around them. Each
case transfers a 256-byte generation pattern into the device buffer and
joins that transfer. It then requests all 256 bytes back to the original
destination. Both destinations initially contain distinct per-word poison
values. Sixteen cases per mode compare early reprogramming, reprogramming
after RUN clears, and an early attempt to clear RUN.

The reprogramming request changes source from internal 0x40000 to 0x40080,
destination to the next buffer, count from 256 to 128, then writes command 3.
The stop attempt writes command 2, clearing only RUN. Preemption and local
IRQs are disabled during the short register-write/readback and poison-count
snapshot; blocking completion polling runs after restoring them. The joined
control waits for the original transfer before making its new request.
Every submitted transfer is joined before the allocation is freed. No DMA
interrupt is requested and no freed destination is accessed.

Result: **48 cases / 112 joined transfers**, guest exit zero.

| Mode | Attempt | Command before → after attempt | Retained DMA parameters | Final old destination | Final next destination |
|---|---|---|---|---|---|
| 0 | Reprogram while busy | 3 → 3 | Original source/destination, 256 bytes | All 1,024 words match | All 1,024 words stay poison |
| 1 | Reprogram after original completes | 2 → 3 | New source/destination, 128 bytes | All 1,024 words match | 512 requested words match; 512 unrequested words stay poison |
| 2 | Clear RUN while busy | 3 → 3 | Original source/destination, 256 bytes | All 1,024 words match | All 1,024 words stay poison |

Both destinations still contain all 64 poison words per case in each early
snapshot (modes 0/2). The joined control has no poison words in the original
destination at its snapshot; its next destination still contains all poison.
Every final command is 2, with RUN clear. Final comparisons check 64 positions
in **each** destination: the result record's `words=3072` is the position count
per destination, yielding 6,144 combined final word checks. All unexpected
final values, source/allocation guard errors, slow waits and measured context
errors are zero. Every short scope observes preemption count 1, IRQs disabled
and CPU 3 unchanged; four CPUs were online. Scope medians are
219.715/205.170/164.090 µs for modes 0/1/2, spanning 135.740–602.070 µs overall;
they include emulated MMIO, snapshots and clocks and are not instruction costs.

Saved disassembly retains source, destination, count and command stores at
`init_module+0x58b/+0x595/+0x5a8/+0x5bb`; the stop branch stores command 2
at `+0x953`. The joined branch calls the real polling function at `+0x984`
before entering its register-write scope. These are executed MMIO accesses,
not merely changed caller bookkeeping.

What it teaches: EDU ignores parameter writes while RUN is set. Its command
handler also ignores writes without RUN, so clearing that bit is not a stop
operation. In the versioned device source, accepted DMA completes on a timer
100 virtual milliseconds later; it still uses the original parameters after
these ignored writes. The measured readbacks and destination bytes expose
that behavior. [QEMU 8.2.2 implementation](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/hw/misc/edu.c).
The compiler must preserve the source driver's actual completion and stop
protocol; a returned MMIO store grants no retirement of its former buffer.
[Lesson](../../../../../archive/lessons/device-reprogramming-kept-original-dma.md).
No general device-cancellation, freed-buffer reuse, physical-device latency,
streaming-store ordering or reclamation proof follows.

Identity: native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, built
2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42. Guest `AuthenticAMD`,
AMD EPYC 7R12 48-Core Processor; QEMU 8.2.2, KVM, host CPU, four vCPUs.
Module GCC 13.3.0 uses frozen `b809cfaaf37b` headers plus the image's generated
headers. Native image/build tools at `.build/kvm-test-kernel-x86_64/` were read
in place. No canonical IR/BTF/image was copied; no BPF compiler/verifier/JIT
or compiled component ran and no product/kernel path changed.

Raw: `results/px3-device-inflight-reprogram-20261010-01/`, retaining compressed
console, recovered complete kernel/CPU logs, module, disassembly, build log,
headers, config and commands. The exact `[   13.218655] reboot: Power down`
insertion broke base64 decoding after guest exit zero. Removing only that
insertion recovered a separate archive whose full gzip checksum passes;
the original console, decoder error and recovery metadata remain. No original
decoded archive existed and no guest rerun occurred. There are no host compiler
warnings, guest BUG/WARNING or clock-watchdog notices. Adjacent
[measurements.csv](measurements.csv) commits **55 rows / 7,801 bytes**:
every case and register readback, device/result, CPU/exit, exact transport
notice, original error and recovery. All raw remains retained.

Reproduce: `python3 experiments/proto/archive/native-abi/device-inflight-reprogram/run.py --out
results/px3-device-inflight-reprogram-<unique-run>`; `--extract-only` analyzes
existing raw without booting. No whole-image batch ran.
