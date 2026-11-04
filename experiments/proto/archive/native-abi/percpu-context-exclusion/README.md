# Per-CPU pinning versus task and interrupt exclusion

Question: does keeping the current CPU fixed also keep a per-CPU value stable
across another task or an interrupt?

Setup: one native module in a four-vCPU, 512 MiB KVM Linux guest. It owns a
per-CPU `u64`. A reader on CPU 1 captures `this_cpu_ptr()`, stores `1000 + round`,
and retains the pointer through one context scope. A second task or a pinned
hard hrtimer writes `2000 + round` to that same CPU's slot. Every variant runs
64 times. The task writer is pinned to CPU 1; in its migration-disabled
variant it waits until the reader is blocked on a completion. The reader's
ordinary affinity permits CPUs 1 and 2 inside migration-disabled scopes.
Preemption-disabled variants retain affinity to CPU 1.

The task-exclusion control wakes the writer then spins for at least 3 ms
before enabling preemption. The IRQ-exclusion control arms the 0.5 ms timer
with IRQs disabled, spins for at least 3 ms, captures its unchanged slot, then
restores IRQs while preemption remains disabled. Both join the writer before
advancing to the next trial. The other timer variants spin with IRQs enabled.
The timer callback must have actual hardirq state, allowing other nested
context bits. There is no remote access to the slot being tested.

Result: **320 trials, 128 task writes, 192 hard-timer writes, zero reported
bad cases, timeouts, affinity failures or entry-state restoration failures.**
All retained pointers matched a fresh selection on CPU 1 at the guarded end.

| CSV mode | Reader scope and writer | Changes before scope release | Median guarded hold, ns |
|---|---|---:|---:|
| 0 | `migrate_disable()`, another task | 64/64 | 2,740 |
| 1 | `preempt_disable()`, hard timer | 64/64 | 527,095 |
| 2 | `migrate_disable()`, hard timer | 64/64 | 526,915 |
| 3 | Preemption and IRQs disabled, hard timer | 0/64 before IRQ restore; 64/64 after | 3,040,890 |
| 4 | `preempt_disable()`, another task | 0/64 before preemption enable; 64/64 after | 3,001,135 |

In mode 0 every reader had exactly one voluntary context switch; the writer
observed the reader in `TASK_UNINTERRUPTIBLE` (state 2). Its pointer stayed the
same while its value changed. Migration-disabled reader snapshots had
preemption count 0, migration count 1 and IRQs enabled. Preemption-disabled
snapshots had count 1, migration count 0; only mode 3 also disabled IRQs.
All 192 timer writers ran on CPU 1 with IRQs disabled and hardirq state. Their
full preemption counts vary with inherited context and remain in the CSV.

The guest reported `clocksource: Watchdog remote CPU 1 read timed out` during
the IRQ-disabled controls. This notice is retained in the full kernel log
and extracted as a CSV notice row. Hold times include deliberately paced
waits, scheduling and timer delivery; they are not instruction costs or a
native-versus-BPF performance comparison.

What it teaches: CPU identity, exclusion of another task, and exclusion of
hard interrupts are separate properties. A stable per-CPU address can have
changing contents even without migration. A compiler must retain the source's
actual migration, preemption, IRQ and synchronization effects; treating any
one of these scopes as exclusive ownership would lose these observed
interleavings. This native control invokes no BPF compiler, verifier or JIT.
It establishes no stock admission, NMI exclusion, remote-writer exclusion,
PREEMPT_RT behavior, scheduling proof or safe component retirement.

Image read in place: `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`,
Linux `7.1.8-00269-gb809cfaaf37b-dirty`, native #63, built 2026-10-03 23:25:12
UTC with GCC 13.3.0 / GNU ld 2.42. Dynamic preemption was `lazy`. Module:
GCC 13.3.0, frozen `b809cfaaf37b` headers and the image's generated headers;
QEMU 8.2.2, `-enable-kvm -cpu host -smp 4`. No image, canonical IR or BTF was
copied and no kernel source was changed.

Raw: `results/px3-percpu-context-exclusion-20261010-01/`, including compressed
console, module, build/disassembly, source headers, commands and configuration.
The guest exited zero. The initial host extraction failed with `EOFError`:
the exact `[    2.056070] reboot: Power down` notice interrupted its base64
archive. The original console, decoded damaged `guest-logs.tar.gz` and host
traceback remain unchanged. Removing only that insertion recovers a separate
`guest-logs-recovered.tar.gz` with its complete gzip checksum passing;
`archive-recovery.json.gz` records the original error and one removed notice.
This is recovery of the same execution, with no second guest run.

Adjacent [measurements.csv](measurements.csv) is the committed key extract:
320 complete cases, one result, exit, watchdog notice, recovery and original
host error, 325 rows / 44,230 bytes. All raw is retained. See the
[context lesson](../../../../../archive/lessons/percpu-pinning-versus-exclusion.md) and
[transport lesson](../../../../../archive/lessons/interleaved-serial-records.md).

Reproduce: `python3 experiments/proto/archive/native-abi/percpu-context-exclusion/run.py --out
results/px3-percpu-context-exclusion-<unique-run>`. Re-extract the retained run
with `--extract-only`; this option boots no guest.
