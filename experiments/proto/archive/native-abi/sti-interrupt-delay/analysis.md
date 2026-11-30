# Pending interrupts after STI and POPFQ

Question: does setting x86 IF immediately permit a pending maskable
interrupt, or is STI's following-instruction delay part of its semantics?

Setup: one native module in the existing four-vCPU, 512 MiB KVM guest.
The final worker uses `kthread_bind(..., 1)` before its first wake-up.
Each trial disables preemption and IRQs, arms a 500 µs pinned hard timer,
waits at least 1 ms and observes the real local timer vector's pending bit
in the local APIC interrupt-request register. A 100 ms bound reports setup
failure. The vector is 236 (`0xec`); the exported APIC driver's read method
avoids the inline convenience API's unexported static-call sites.

With IF initially clear, four short assembly windows compare `STI; CLI`,
`STI; store; CLI`, `POPFQ; store; CLI` and `STI; STI; store; CLI`.
The store sets a marker to 1; POPFQ receives the current flags with IF set.
The actual hard-timer callback records phase, marker, CPU, hardirq/preemption
state, live IF and the interrupted frame's IF. After the first window, IF is
clear and the worker records delivery and the pending bit. An undelivered
callback gets a separate bounded STI polling window with phase=2 and
marker=2. That later callback is explicitly distinguished from first-window
entry. Each trial restores its original context and joins/cancels the timer
before storage reuse. Init joins the worker before module removal.

Result: **two runs, each 256 cases / 256 actual hard interrupts**, 64 per
mode. Every row has a pending timer before the pulse. Both runs produce the
same table; final run `-02` stays on CPU 1 for every case.

| First assembly window, 64 trials per run | Callbacks in first window | Marker seen by callback | Pending bit after first window |
|---|---|---|---|
| STI; CLI | 0 | 2 in the later join window | 1 |
| STI; store; CLI | 64 | 1, after the store | 0 |
| POPFQ; store; CLI | 64 | 0, before the store | 0 |
| STI; STI; store; CLI | 64 | 0, before the store | 0 |

Each run has 192 first-window callbacks (128 before the store, 64 after)
and 64 later-window callbacks. `first_marker` is the worker's snapshot after
the pulse: it is 1 for every store mode, even when `callback_marker` was 0.
All callbacks have saved frames with IF=1 and live IF=0, hardirq mask 65,536
and preemption count 65,537. Task scopes have preemption count 1. Timer setup,
join and context checks have no timeout/error; original and restored ambient
IF are 1. Both guests exit zero. CSV fields ending `*_irq` contain IF-bit
values, with 1 meaning enabled.

The initial run `-01` exposed a setup defect: a successful pre-wake
`set_cpus_allowed_ptr(worker, cpumask_of(1))` did not keep the worker on CPU 1.
Its first 169 cases ran on CPU 1; mode 2, trial 41 and the remaining 87 cases
ran on CPU 2. Every trial still stayed on one CPU while preemption was
blocked, and its callback matched that CPU. Its guest failure counter was
zero because it checked only within-trial CPU agreement. The CSV audit caught
the missing global CPU-1 constraint. The initial source is retained compressed;
the final source uses `kthread_bind` and explicitly checks CPU 1 in each trial.
The image-revision [kernel thread startup](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/kernel/kthread.c)
applies default affinity after first wake unless binding/preferred-affinity
state suppresses it. This explains the observed migration by source
inspection; the fixture does not trace the affinity-reset instruction.
[Affinity lesson](../../../../../archive/lessons/kthread-startup-overwrites-generic-affinity.md).

Final total-wait medians by mode are **1,043.640 / 1,043.570 / 1,044.155 /
1,042.550 µs**, spanning 1,040.730–1,101.810 µs. Initial medians are
1,043.270 / 1,043.345 / 1,044.185 / 1,044.345 µs, spanning
1,041.780–1,105.900 µs. Preparation medians are about 1,009.5–1,009.7 µs;
these measurements include the deliberately delayed timer, APIC reads,
callback, polling and clocks. They measure neither isolated instruction
cycles nor entry overhead. Neither run has build warning/error, guest
BUG/WARNING or clock-watchdog records.

What it teaches: an enabled IF bit and permission to recognize an interrupt
at the next instruction boundary differ. The [Intel STI reference, page 647](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=647)
describes the delay through the next instruction when STI changes IF from
zero. CLI can occupy that protected instruction; another STI executed with
IF already set does not guarantee a fresh delay. The measured POPFQ and
repeated-STI windows admitted the timer before the marker store.
Generated code between STI and the following source effect could consume
the protected instruction and change allowed interrupt interleavings. An IF
boolean alone therefore cannot describe this instruction's complete effect.
[Instruction lesson](../../../../../archive/lessons/sti-delay-versus-enabled-if.md).

This is a native instruction-order control. No compiler lowering, BPF
program, verifier, JIT or compiled component ran; no verifier rule or product
code changed. The APIC bit is a real pending local-timer request, while the
observed callback is the armed hrtimer. This does not prove that every
pending request immediately dispatches in the unprotected modes, or cover
NMI, faults, MOV/POP SS inhibition, CPU hotplug or another processor's timing.

Identity: native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, built
2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42; guest `AuthenticAMD`, AMD
EPYC 7R12; QEMU 8.2.2 (Ubuntu package), KVM, host CPU, four vCPUs. Native
module GCC 13.3.0 uses frozen `b809cfaaf37b` headers and image-generated
headers; BusyBox 1.36.1 carries the module, with `log_buf_len=1M`. The existing
image and build tools at `.build/kvm-test-kernel-x86_64/` are read in place.
No canonical IR/BTF/image was copied; product and kernel paths are unchanged.
Both retained disassemblies contain the four exact adjacent instruction windows.

Raw analyzed here: `results/px3-sti-interrupt-delay-20261010-01/` retains
12 compressed files, including `initial-probe.c.gz`; `results/px3-sti-interrupt-delay-20261010-02/`
retains 11. Both preserve unchanged console, kernel/CPU archive, native module,
disassembly, build log, frozen headers, config/compiler headers, commands
and summary. Both original archives pass complete gzip checksums; no archive
recovery or log loss occurred. All 516 kernel setup/case/result records match
their CSV values. Adjacent [measurements.csv](measurements.csv) commits **520
rows / 68,300 bytes**: all 512 cases plus each run's setup/result and CPU/exit
records. This README analyzes both raw directories; raw remains compressed.

Reproduce: `python3 experiments/proto/archive/native-abi/sti-interrupt-delay/run.py --out
results/px3-sti-interrupt-delay-<unique-run>`; `--extract-only` reads existing
raw without another guest. No whole-image batch ran.
