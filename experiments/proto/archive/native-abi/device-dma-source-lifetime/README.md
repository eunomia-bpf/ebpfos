# DMA source contents from submission through completion

Question: does accepting a DMA command snapshot its source bytes, allowing
the submitting code to change the source before completion?

Setup: one native module in a four-vCPU, 512 MiB KVM guest with
`-device edu,dma_mask=0xffffffff`. A 1,024-byte coherent allocation holds a
256-byte source and destination at offset 512, with guards. Each case sends
64 distinct source words to EDU's internal buffer, waits for RUN to clear,
then sends that internal buffer back to the poisoned destination and joins
that command too. PCI memory decoding and bus mastering remain enabled;
INTx is masked and no IRQ handler is registered. Sixteen trials per mode
compare leaving the source alone, overwriting it immediately after command
readbacks, adding MFENCE and another readback before overwriting, and
waiting for completion before overwriting. Changed words have a distinct
pattern; all allocation storage remains live until both commands finish.

The short submission/readback/optional early overwrite scope disables
preemption and local IRQs, then restores both before the sleeping completion
poll. Source initialization and early/late overwrites use `dma_wmb()`.
The CSV's `command_before_mutation` / `command_after_mutation` are reads
around the optional **early** overwrite inside that scope; mode 3's actual
late overwrite occurs after the separate `command_completed` read.

Result: **64 cases / 128 joined DMA transfers**, guest exit zero.

| Mode | Source overwrite | Source at return submission, old/new words | Returned old/new words |
|---|---|---|---|
| 0 | None | 1,024 / 0 | 1,024 / 0 |
| 1 | After ordinary command readbacks, while RUN is set | 0 / 1,024 | 0 / 1,024 |
| 2 | After MFENCE and additional readback, while RUN is set | 0 / 1,024 | 0 / 1,024 |
| 3 | After source transfer completes | 0 / 1,024 | 1,024 / 0 |

Every command read in the short scope is 1 (RUN set); every source command
finishes at 0, every return command at 2. All 4,096 returned words match
the mode's expected pattern. Unexpected/poison values, guard errors, slow
waits and measured context errors are zero. Each scope has preemption
count 1, disabled IRQs and unchanged CPU 0. One CPU-3 clock-watchdog timeout
at guest time 8.082796 is retained in the CSV and raw; no compiler warning
or guest BUG/WARNING was found.

Scope medians for modes 0/1/2/3 are 122.665/117.125/143.690/129.810 µs,
spanning 80.730–251.760 µs. These include MMIO accesses, optional stores and
clocks; they are not isolated fence costs. Source completion-wait medians
are 100.259/100.739/100.948/100.394 ms; return-command medians are
100.519/100.700/100.600/100.724 ms. The roughly 100 ms transfer duration is
EDU's emulated timer. Host scheduling and the recorded clock notice limit
timing interpretation; no physical-device latency follows.

What it teaches: command acceptance retains a live source address rather
than necessarily copying its contents. CPU ordering and a readback leave
that device access outstanding. Source inspection explains this result:
EDU schedules its DMA timer at submission and invokes `pci_dma_read()`
when that timer fires, before clearing RUN.
[Versioned EDU source](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/hw/misc/edu.c).
The native measurements directly establish the changed versus original
payloads; the particular copy location comes from source inspection.
Compiled driver code must preserve the source's ownership interval,
including restrictions on overwriting bytes, as well as buffer lifetime.
The source can stay allocated and still supply the wrong payload if reused.
[Lesson](../../../../../archive/lessons/dma-source-mutation-before-completion.md).
This tests deliberate early overwrites, not concurrent partial copying,
physical hardware, streaming mappings or a general reclamation proof.

Identity: native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, built
2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42; guest `AuthenticAMD`, AMD
EPYC 7R12; QEMU 8.2.2 (Ubuntu package), KVM, host CPU, four vCPUs. The module
uses GCC 13.3.0 with frozen `b809cfaaf37b` headers and image-generated
headers. The carrier uses BusyBox 1.36.1 and reads the existing image/build
tools at `.build/kvm-test-kernel-x86_64/` in place. No canonical IR, BTF or
image was copied. No BPF compiler, verifier, JIT or compiled component ran;
no product or kernel path changed.

Raw: `results/px3-device-dma-source-lifetime-20261010-01/`, retaining 11
compressed files: console, complete kernel/CPU archive, module, disassembly,
build log, headers, config, compiler header and commands. The original
archive passes its full gzip checksum; no recovery or rerun was needed.
Adjacent [measurements.csv](measurements.csv) commits **69 rows / 9,939 bytes**:
all 64 cases, device/result, CPU/exit and the clock-watchdog notice. Raw is
retained; this README is the run's analysis.

Reproduce: `python3 experiments/proto/archive/native-abi/device-dma-source-lifetime/run.py --out
results/px3-device-dma-source-lifetime-<unique-run>`; `--extract-only` analyzes
existing raw without another guest. No whole-image batch ran.
