# Timed-loop support grows the scheduler journal to 118, 2026-10-15

**Functions active together: 118; compiled functions observed: 15.**
The same 193-source cohort as the [116-entry step](entry-types-analysis.md)
now links 121 originals and activates two more entries,
`dl_clear_root_domain` and `rto_next_cpu`. All previous 116 bindings remain.
The [complete binding delta](../../archive/experiments/rt-live/timed-group-data/binding-delta.csv) records no
loss or pooled historical count. There is no new own-body admission claim.

Two scoped native/compiled/failure KVM comparisons pass: BusyBox with CPU
offline/online cycles, then the same workload with ordinary round-robin
workers. Every non-native arm uses one group open, zero single-entry probes
and one journal. It switches both complete copies, cancels, reactivates and
rolls back. Injected workload failure restores all 118 bindings before close.
Normal controllers exit zero; intentional failures exit one with two errors.
No guest reports an Oops or panic. All 236 unobserved direct entry targets and
236 JIT prefixes match in each normal compiled arm.

Raw evidence: `results/rt-scheduler-timed-group-20261015-10/`. `paired/` is
CPU-hotplug only; `paired-scheduler/` adds round-robin workers. The primary
[counts](../../archive/experiments/rt-live/timed-group-data/counts.csv), [bindings](../../archive/experiments/rt-live/timed-group-data/bindings.csv),
[preparation](../../archive/experiments/rt-live/timed-group-data/preparation.csv), [journal](../../archive/experiments/rt-live/timed-group-data/journal.csv),
[entry bytes](../../archive/experiments/rt-live/timed-group-data/entry-code.csv), [admission](../../archive/experiments/rt-live/timed-group-data/admission.csv),
and [identities](../../archive/experiments/rt-live/timed-group-data/identity.csv) describe the latter run.
The first run's [separate counts](../../archive/experiments/rt-live/timed-group-data/hotplug-only/counts.csv),
[timings](../../archive/experiments/rt-live/timed-group-data/hotplug-only/per-call.csv),
[sampling](../../archive/experiments/rt-live/timed-group-data/hotplug-only/sampling.csv) and other adjacent
extracts retain that independent workload rather than mixing its samples.

## Adopt the cold substrate; retain every stock check

P's [timed-loop handoff](../p-asm-files/timed-entry-context-20261015.md)
provides the actual native image from pushed kernel `887801fc9`. Its change
recognizes the stock `arch_bpf_timed_may_goto` call in L1's cold bare-entry
context check. It changes no verifier, JIT, loop count, timeout or escape
semantics and adds no ordinary-call-path operation. P's separate 66 native/BPF
return/store/context checks do not become function differentials for this run.

RT relinks the same retained 193 original sources against that image with
`--without-timed-loops` removed. U's real Linux global/per-CPU lowering stays
enabled. The emitted-type plan, complete source authority and internal-call
ABI audit from the preceding step remain. The [193 requests](../../archive/experiments/rt-live/timed-group-data/requests.csv)
and [72 refused roots/causes](../../archive/experiments/rt-live/timed-group-data/selection-refusals.csv) retain
missing compiled bodies, the incompatible specialized caller, native ABI and
live-text limitations. There is no native inside-scheduler fallback, new
KOperation, source guard removal or per-function setup.

Both resident copies independently verify all **121 originals and 19 support
globals at 17,615 instructions**, under the unchanged 1,000,000 limit. All
**356 actual source-write rows** bind before each load, separately in both
versions and both non-native arms: [bound records](../../archive/experiments/rt-live/timed-group-data/bound-authority.csv).
Read-only attribution of actual translated bytecode resolves all 141 function
boundaries and finds two stock timed-helper call sites in every loaded copy,
one in each newly bound original: [all calls](../../archive/experiments/rt-live/timed-group-data/stock-timed-calls.csv).
These are resident instructions, not evidence that those functions executed.

The native image is borrowed in place from
`.build/p-native-binding-bulk-20261014/timed-context/image-02/`.
Its boot SHA256 is `4879593d883f7e11e2327e880774718405c65d583d0aa55c31f59b6aafc2d037`;
the actual ELF is `bcdbb14db4c1ae7d43182ca8e339e3c6a1b51275bd90ed45ad18ca476332b293`.
RT introduces no additional kernel change or verifier budget change.

## Workloads use ordinary Linux callers

`entry_run.py --cpu-hotplug` enables one BusyBox write/readback cycle taking
CPU3 offline and back online before each normal file/fork/signal block. Every
completed cycle asserts readbacks 0 and 1. `--scheduler-load BINARY` also runs
the generic `scheduler_load.c` workload. It releases twice the online CPU count
of workers together, applies/checks `SCHED_RR` through ordinary system calls,
and checks each worker's fixed integer computation before returning success.
It uses no kernel function address, BPF handle or synthetic source-function
entry. These are workload-wide options; every component entry uses the same
binding and observation framework.

The first native/compiled arms complete 51/52 BusyBox blocks and CPU cycles.
The second arms each complete 50 blocks/cycles and 400 checked RR workers.
Both injected-failure arms complete 15 blocks plus partial output and return
their expected errors after cancelling the complete group. All six final
CPU snapshots show CPUs0–3 online. This is observed workload state, not a
promise that version rollback reverses completed CPU or scheduling effects.
[Workload/readback counts](../../archive/experiments/rt-live/timed-group-data/scheduler-workload.csv) and
[actual guest workload identities](../../archive/experiments/rt-live/timed-group-data/workload-inputs.csv)
retain the two workloads independently. Asynchronous block counts do not
establish equal throughput.

Fifteen compiled functions are observed in the first workload, in each copy.
The RR workload observes 15 across the copies: 15 in the first, 14 in the
second. `task_tick_stop` has only three first-copy samples in the latter and
no native comparison; publication's stop-machine work can invoke it. It adds
no inferred BusyBox-path coverage. Fourteen other observed entries have native
timing samples. The new timed-loop entries have **no observed calls in either
workload**, so their per-call cost remains unavailable.

This limitation has concrete configuration causes. The executed image has
`CONFIG_CGROUPS=n`, `CONFIG_PREEMPT_RT=n`, `CONFIG_DEBUG_FS=n`, with SMP and
IRQ work enabled: [configuration extract](../../archive/experiments/rt-live/timed-group-data/native-configuration.csv).
`dl_clear_root_domain_cpu`'s caller is the cgroup cpuset accounting rebuild;
that path is omitted here. In `kernel/kernel/sched/features.h`, non-RT kernels
default RT_PUSH_IPI off; this image lacks the debugfs feature-control path.
RR worker success therefore supplies no execution evidence for that retained
IPI iterator. Activation at a real entry is distinct from an existing caller
actually reaching it in this native image. No forced test-entry timing is
substituted for the missing calls.

## Same-clock cost distributions and limited differential coverage

Every guest uses four KVM CPUs, 2 GiB, and actual `tsc` readbacks before and
after the workload. Both sides use the same removable `bpf_ktime_get_ns`
observers. These are TSC-backed spans, not raw TSC cycles or isolated binding
costs. Normal binding still adds one direct entry jump without an activation
lock, atomic, lookup, ticket or counter. The JIT body, source helpers, observer
effects and workload state contribute to the measured spans.

Primary CPU-hotplug/RR workload, ns; both identical loaded copies are retained:

| Function | Native median / p99 | First median / p99 | Second median / p99 |
|---|---:|---:|---:|
| `account_system_time` | 100 / 620 | 140 / 500 | 240 / 800 |
| `arch_cpu_idle_exit` | 70 / 360 | 140 / 670 | 150 / 910 |
| `arch_cpu_idle_prepare` | 660 / 910 | 510 / 1240 | 495.5 / 700 |
| `avg_vruntime` | 70 / 800 | 70 / 690 | 60 / 510 |
| `balance_push_set` | 440 / 790 | 905 / 48341 | 1160 / 56381 |
| `calc_global_load` | 250 / 510 | 280 / 510 | 270 / 470 |
| `cputime_adjust` | 80 / 340 | 100 / 520 | 80 / 280 |
| `place_entity` | 820 / 5880 | 840 / 5870 | 660 / 4680 |
| `post_init_entity_util_avg` | 60 / 221 | 150 / 680 | 110 / 280 |
| `rq_offline_fair` | 30 / 510 | 30 / 600 | 30 / 671 |
| `rq_online_fair` | 30 / 550 | 30 / 500 | 30 / 550 |
| `sched_cpu_starting` | 490 / 810 | 500 / 860 | 540 / 730 |
| `sd_degenerate` | 30 / 280 | 40 / 610 | 40 / 770 |
| `task_tick_stop` | unavailable | 340 / 370 | unavailable |
| `vruntime_eligible` | 80 / 530 | 130 / 900 | 70 / 890 |

The [complete per-function table](../../archive/experiments/rt-live/timed-group-data/per-call.csv) contains
explicit missing cells for every unobserved original, including both new
timed-loop bindings. Matched-row medians differ by -164.5 to +720 ns. The
`balance_push_set` second-copy tail is 56,381 ns against 790 ns native;
the preceding hotplug-only run also recorded a 236,195-ns first-copy
`sched_cpu_starting` p99 from 32 samples, against 2,850 ns native. Both tails
remain visible. Different input/state, code placement, observer contention and
vCPU interruption remain unresolved. Neither direct-call-equivalent performance
nor the isolated price of the binding is established.

The primary first-2,048-per-CPU/function/version windows retain 38,370 native
and 58,531 compiled spans, omitting 243,716/194,237 later spans. Native has
78 unpaired events; compiled has none and excludes two task-switch spans.
Neither records migration or entry-map insertion loss. These quantiles are
bounded windows, not complete workload tails. [Both sampling arms](../../archive/experiments/rt-live/timed-group-data/sampling.csv)
and the independent earlier windows preserve their counts.

Two empty-input, no-memory-effect architecture hooks match in both versions:
two checked functions, four versioned comparisons, zero failed functions.
**116 active functions lack a function-level differential.**
[Differentials](../../archive/experiments/rt-live/timed-group-data/differential.csv) and
[captured same-input cases](../../archive/experiments/rt-live/timed-group-data/differential-cases.csv) do not
promote worker checksums, CPU readbacks or BusyBox completion to a whole-kernel
or stateful function proof.

The [existing publication limits](entry-types-analysis.md) remain: stock batch
text synchronization followed by a stop-machine rendezvous; no all-CPU stop
covering every text store, simultaneous NMI publication or all-task old-frame
drain. Published graphs remain resident, and physical retirement is open.
Rollback restores bindings, not completed scheduling effects. Layouts stay
unchanged; both compiled versions are copies of the same object.

Cleanup (2026-10-15): removed one cited, pushed raw run and 28 inactive build outputs/intermediates (598654976 allocated bytes); retained one active RT input tree, including the native aggregate consumed by P's image archive; [exact paths](../../archive/experiments/rt-live/timed-group-data/cleanup.csv).
