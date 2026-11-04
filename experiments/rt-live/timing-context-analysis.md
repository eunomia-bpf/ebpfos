# Pair locking calls across preemption-depth changes, 2026-10-15

**Functions active together:135; compiled functions observed/timed:22/22.**
This follows the [135-entry scheduler step](cohort-analysis.md) without changing
its component, field authority, entry plan, controller, manager, native image,
libbpf or workload. The [controlled inputs](../../archive/experiments/rt-live/timing-context-data/controlled-inputs.csv)
record the identical artifacts and changed removable observer. No new source
admission or installation growth is claimed; no per-function setup is added.
Raw: `results/rt-scheduler-timing-context-20261015-12/`.

## A source-mutated field was part of the timestamp key

The preceding run observes `double_rq_lock`370 times native and338 compiled,
with equal entry/exit counts but no paired span. Its locking operations can
change ordinary preemption depth between function entry and return. The
observer included those low eight `PREEMPT_MASK` bits in its task/function/
context key, so the return looked up another key.

The observer now keeps IRQ, softirq and NMI nesting, while excluding ordinary
preemption depth and the already-excluded inverted NEED_RESCHED flag. This is
one generic x86 context-key correction, with CPU-migration and task-switch
epoch exclusions retained. It changes no activation code, source body, kernel,
verifier contract or budget. Recursive/unmatched calls and bounded windows
still need their reported accounting; this is not a complete pairing proof.

Fresh separate-native/compiled KVM pairs315/315 native lock calls and360/360
compiled calls (244 first-copy,116 second-copy), all with zero unpaired returns
for that function. The complete [before/after pairing table](../../archive/experiments/rt-live/timing-context-data/pairing.csv)
retains every function and version, rather than replacing missing durations
with zero. No source test entry is called. This repairs the observed missing
measurement, not the source computation.

## Group protocol and workload remain verified

Both independent objects still check137 originals/18 support globals at18,001
instructions, with372 actual bound writer rows and the unchanged1,000,000
limit. All135 entries prepare as one set with zero per-entry probes and one
journal. Both complete copies switch, cancel, reactivate and roll back. The
forced workload failure restores the complete set before close. Normal arms
exit0/errors0; intentional failure exits1/errors2. No guest faults. All270
unobserved native direct-JMP targets and270 JIT prefixes match.
[Counts](../../archive/experiments/rt-live/timing-context-data/counts.csv), [binding/execution rows](../../archive/experiments/rt-live/timing-context-data/bindings.csv),
[admissions](../../archive/experiments/rt-live/timing-context-data/admission.csv), [actual authority](../../archive/experiments/rt-live/timing-context-data/bound-authority.csv),
[journal](../../archive/experiments/rt-live/timing-context-data/journal.csv), [entry bytes](../../archive/experiments/rt-live/timing-context-data/entry-code.csv).
The preceding malformed-member control and checked-dispatch failure remain
in the earlier report; they are not rerun or relabelled as new controls.

Native and compiled complete51/50 BusyBox blocks and CPU3 offline/online
cycles,408/400 RR workers and459/450 scheduler interval queries. The failure
arm completes14 blocks plus22 lines,120 workers/135 queries before group
cancellation. Both sides execute the same helper and script, including the
ordinary proc-stat read. Counts are asynchronous and do not prove throughput.
[Workload checks](../../archive/experiments/rt-live/timing-context-data/scheduler-workload.csv),
[block contents](../../archive/experiments/rt-live/timing-context-data/workloads.csv).

## Timing includes large tails and an explicit observation boundary

Both arms use four KVM CPUs/2GiB, read back `tsc` before and after, and use the
same `bpf_ktime_get_ns` observer. These are TSC-backed body spans, not raw TSC
cycles. The compiled observer attaches at the JIT entry after the binding
jump; it does not measure that jump or the full caller-to-caller interval.
Native and JIT frame/body work, observer effects, input/state and interruptions
remain in the measured regions. Ordinary unobserved entry binding still adds
no lock, atomic, lookup, ticket or counter. Its isolated cost and the target of
direct-call-equivalent performance remain unproved by these spans.

Median/p99, ns; independent copies are retained:

| Function | Native | First copy | Second copy |
|---|---:|---:|---:|
| `account_process_tick` | 110.0 / 2240 | 140.0 / 1150 | 160.0 / 1130 |
| `account_system_time` | 90 / 490 | 120 / 620 | 110 / 730 |
| `arch_cpu_idle_exit` | 50.0 / 220 | 90.0 / 440 | 90 / 430 |
| `arch_cpu_idle_prepare` | 230 / 490 | 430 / 885640 | 430.5 / 770 |
| `avg_vruntime` | 80.0 / 740 | 60 / 510 | 60.0 / 510 |
| `balance_push_set` | 450.0 / 790 | 1295.0 / 8360 | 1050.0 / 128932 |
| `balance_stop` | 360 / 640 | 360 / 710 | 335.0 / 810 |
| `calc_global_load` | 185.0 / 530 | 140.0 / 400 | 150.0 / 430 |
| `calc_global_load_tick` | 90.0 / 460 | 100.0 / 450 | 120.0 / 680 |
| `cputime_adjust` | 60.0 / 270 | 100.0 / 470 | 80.0 / 450 |
| `double_rq_lock` | 470 / 44401 | 640.0 / 197704 | 325.0 / 48421 |
| `get_rr_interval_fair` | 100.0 / 260 | 100.0 / 260 | 100.0 / 260 |
| `get_rr_interval_rt` | 90.0 / 700 | 90.0 / 480 | 90.0 / 440 |
| `place_entity` | 760.0 / 22790 | 740.0 / 4750 | 630 / 4070 |
| `post_init_entity_util_avg` | 90 / 200 | 100.0 / 380 | 90.0 / 330 |
| `prio_changed_stop` | 220.0 / 84952 | 450 / 51091 | 445.0 / 820 |
| `rq_offline_fair` | 30.0 / 530 | 30 / 670 | 30.0 / 660 |
| `rq_online_fair` | 30.0 / 600 | 30 / 510 | 30.0 / 520 |
| `sched_cpu_starting` | 280.0 / 430 | 510 / 360968 | 500.0 / 930 |
| `set_next_task_stop` | 420.0 / 700 | 260 / 17041 | 250.0 / 510 |
| `task_tick_stop` | 660 / 720 | 495.0 / 125803 | unavailable / unavailable |
| `vruntime_eligible` | 90.0 / 730 | 100.0 / 500 | 80 / 510 |

The [per-function table](../../archive/experiments/rt-live/timing-context-data/per-call.csv) includes explicit
missing cells for every unobserved entry. Matched medians differ by-170 to
+845ns. For the newly measurable lock function, native is470/44,401ns,
first copy640/197,704ns and second325/48,421ns. These include contention and
are not a binding-overhead estimate. `arch_cpu_idle_prepare` first-copy p99
is885,640ns from31 samples versus490ns native from49; `sched_cpu_starting`
first-copy p99 is360,968ns, and `balance_push_set` second-copy128,932ns.
The large tails remain visible. Their physical causes and source input/state
comparability are unresolved; no timing win or no-loss claim follows.

The first2,048 windows per CPU/function/version retain57,548 native and96,891
compiled spans, omitting295,985/216,748 later spans. Native has69 unpaired events;
compiled has zero and one task-switch exclusion. Neither records migration or
entry-map insertion loss. These are bounded observation windows, not complete
workload tails or proof of all-context execution.
[Sampling counters](../../archive/experiments/rt-live/timing-context-data/sampling.csv).

Two empty-input/no-effect hooks match in both versions: four comparisons,
zero failed functions among those checks. **133 active functions still lack a
function-level differential.** This observer fix adds timing coverage, not
source state/output comparisons. The earlier136-entry workload fault remains
separate from these limited [differentials](../../archive/experiments/rt-live/timing-context-data/differential.csv)
and [captured cases](../../archive/experiments/rt-live/timing-context-data/differential-cases.csv).

All [published protocol limits](cohort-analysis.md) remain: stock text-sync
followed by a stop-machine rendezvous, retained old graphs, binding-only
rollback and unchanged data layouts. This does not establish all-CPU stopped
text publication, NMI atomicity, suspended-frame retirement, arbitrary-version
migration or reversal of completed source effects.

Cleanup (2026-10-15): removed both cited/pushed raw runs and 73 inactive build outputs/intermediates (3190755328 allocated bytes); retained one active RT input tree, the current object/image/SDK and the native aggregate consumed by P's image; [exact paths](../../archive/experiments/rt-live/timing-context-data/cleanup.csv).
