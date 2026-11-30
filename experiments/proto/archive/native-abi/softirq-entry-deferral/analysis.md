# Bottom-half masking versus actual softirq entry

Question: does `in_softirq()` distinguish an actual softirq callback from a
task with bottom halves disabled?

Setup: a native module in a four-vCPU, 512 MiB KVM guest. One reader task on
CPU 1 disables preemption, arms a pinned hard hrtimer for 0.5 ms, then spins
for at least 3 ms. The timer records its actual context, schedules one owned
tasklet on that CPU and release-publishes `queued=1`. The tasklet records its
context and increments its callback count. Four variants, 32 trials each,
compare preemption disable alone, one or two `local_bh_disable()` scopes,
and preemption plus IRQ disable. In the nested variant the reader ends only
the inner bottom-half scope before taking another snapshot.

Every trial restores its scopes, joins the timer with `hrtimer_cancel()`,
waits for the tasklet's completion and joins the actual callback with
`tasklet_kill()` before resetting state. Bottom-half enable runs with IRQs
enabled, as the native API requires. No product code or kernel source changes.

Result: **128 trials, 128 actual hard-timer callbacks and 128 tasklet callbacks;
zero bad cases, timeouts or entry-state restoration failures.**

| CSV mode | Reader scope | Timer queued / tasklet called at inside snapshot | Reader preemption count | Median hold, ns |
|---|---|---|---:|---:|
| 0 | Preemption disabled | 32/32 / 32/32 | 1 | 3,000,135 |
| 1 | One bottom-half disable | 32/32 / 0/32 | 513 | 3,001,585 |
| 2 | Two disables, inner then ended | 32/32 / 0/32 | 1,025 → 513 | 3,001,525 |
| 3 | Preemption and IRQs disabled | 0/32 / 0/32 before IRQ restore | 1 | 3,032,205 |

All 64 bottom-half-disabled trials had the tasklet pending with `queued=1`
and callback count zero. All 32 inner-scope releases left it pending. In this
run all tasklets had incremented their count at the reader's snapshot after
the outer bottom-half enable or IRQ restoration; each was joined afterward.
Preemption disable alone allowed all 32 tasklets to run before scope release.

The masked readers had `in_softirq()=1`, `in_serving_softirq()=0`, `in_task()=1`
and `interrupt_context_level()=0`, with IRQs enabled. Every tasklet had
`in_softirq()=1`, `in_serving_softirq()=1`, `in_task()=0`, level 1 and IRQs
enabled. Thus the legacy predicate was true in both a masked task and a real
softirq callback. Every hard timer had hardirq state, level 2 and IRQs
disabled; one baseline timer also inherited the serving-softirq bit.
The full context counters are retained rather than reduced to exclusive labels.

What it teaches: bottom-half disable is a nestable deferral scope, distinct
from serving softirq work and from masking hardware interrupts. Its state
bits cannot independently identify entry, grant callback permissions or
complete a queued invocation. A compiler must preserve both the source
scope counts and its actual entry predicates. Native tasklet scheduling and
context transitions are the subject here; no BPF compiler, verifier or JIT
ran. No stock admission, PREEMPT_RT behavior, NMI behavior, arbitrary softirq
latency bound or safe component-retirement proof is established.

The guest reported `clocksource: Watchdog remote CPU 1 read timed out` during
mode 2; the notice remains in the full log and CSV. Hold times include
deliberate waiting, timer delivery and scope-release work, and compare no
instruction costs. There were no host compiler warnings or guest BUG/WARNING
records. The guest exited zero and the original archive's gzip checksum
passes; this run needed no transport recovery or guest rerun.

Image read in place: `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`,
Linux `7.1.8-00269-gb809cfaaf37b-dirty`, native #63, built 2026-10-03 23:25:12
UTC, GCC 13.3.0 / GNU ld 2.42, dynamic preemption `lazy`. The module uses
GCC 13.3.0, frozen `b809cfaaf37b` source headers and the image's generated
headers. QEMU 8.2.2 uses `-enable-kvm -cpu host -smp 4`. No canonical IR, BTF
or image was copied and no whole-image batch ran.

Raw: `results/px3-softirq-entry-deferral-20261010-01/`, including compressed
console, guest kernel log archive, build/disassembly, module, header source,
configuration and commands. Adjacent [measurements.csv](measurements.csv)
contains all 128 cases, 544 context snapshots, result, watchdog notice and
guest exit: **675 rows / 61,914 bytes**. Context stages are 0=start,
1=inside snapshot, 2=after inner enable (mode 2 only), 3=timer and 4=tasklet.
All raw is retained. [Lesson](../../../../../archive/lessons/bottom-half-disable-versus-softirq-entry.md).

Reproduce: `python3 experiments/proto/archive/native-abi/softirq-entry-deferral/run.py --out
results/px3-softirq-entry-deferral-<unique-run>`; `--extract-only` re-extracts
an existing run without booting a guest.
