# PostgreSQL point-read Native profile

## Question and setup

Does a PostgreSQL-service-scoped socket receive, wakeup or reply function
offer an identifiable saving for primary-key SELECT transactions?

Reuse the completed Native profile job3139 (returncode0), submitted by VIEW
from runner commit213c89395b. This is the task's single profiling run; it was
not repeated. The runner and its plan remain at
../uc1-specialized/postgres-point-read-20261201/. This folder records its
previously uncommitted measurements, not another implementation of the runner.

Frozen Linux7.1.8, kernel checkout c6426300d8, existing edit-loop-native
inputs/native.bzImage, PostgreSQL16.4, scale1 (100000 accounts), seed42,
prepared SELECT-only over TCP127.0.0.1, clients16, threads4, warmup5s,
requested measurement30s, guest4vCPU/2048MiB, host CPUs0-3. Both warmup and
measurement use pgbench -S. PostgreSQL enters its cgroup before pg_ctl;
pgbench runs in the root cgroup. No image or kernel build occurred.
The existing shared applications/realtime harness supplies payloads,
execution, pinning, host observations and QMP RIP sampling.

Read the final-real-applications harness and case1 configuration pattern,
plus redis-tcp-20261127/run.py, tcp_recvmsg.c and r28-plan.md. Redis's retained
GET path uses a snapshot and receive callback to answer a bounded immutable
request before waking the service. That result does not establish that SQL
execution or PostgreSQL protocol state can be bypassed safely here.

## Results

| Observation | Native profile |
|---|---:|
| Transactions | 1753085 |
| TPS | 54756.885438 |
| Mean latency (ms) | 0.292 |
| p50 latency (ms) | 0.157 |
| p99 latency (ms) | 0.895 |
| Failed transactions | 0 |
| Successful latency rows | 1753085 |
| Malformed latency rows | 0 |
| Benchmark / launch returncode | 0 / 0 |
| RIP snapshots | 8532 |
| Snapshots in definition census | 4273 |
| Other image text snapshots | 396 |
| No text symbol snapshots | 3863 |
| Host load1 maximum | 18.04 |
| Aggregate vCPU runqueue wait (ms) | 243.85288 |

Nearest-rank p50/p99 use the same successful pgbench transaction log column.
Guest uptime markers span32.09s; the recorded host contention window spans
32.573605674s. These instrumented timings are diagnostic, not a Native
performance baseline for a later uninstrumented comparison.

| Function | Snapshots | Snapshots/transaction | All snapshots (%) |
|---|---:|---:|---:|
| __default_send_IPI_dest_field | 855 | 0.000487712 | 10.0211 |
| native_apic_mem_eoi | 466 | 0.000265817 | 5.4618 |
| ___slab_alloc | 256 | 0.000146028 | 3.0005 |
| clockevents_program_event | 181 | 0.000103247 | 2.1214 |
| default_idle | 172 | 0.000098113 | 2.0159 |
| queued_spin_lock_slowpath | 114 | 0.000065028 | 1.3361 |
| _raw_spin_lock_irqsave | 108 | 0.000061606 | 1.2658 |
| tcp_ack | 59 | 0.000033655 | 0.6915 |
| tcp_sendmsg_locked | 35 | 0.000019965 | 0.4102 |
| tcp_recvmsg_locked | 28 | 0.000015972 | 0.3282 |
| __wake_up_common | 22 | 0.000012549 | 0.2579 |

profile.csv preserves all268 observed definition rows and exact ratios.
Counts are all-vCPU snapshots, not invocation counts, cycles, time fractions
or saved work per transaction. They mix client/server, interrupts and idle
execution. The3863 unsymbolized snapshots cannot all be labeled userspace.
Low counts and absent functions do not prove a path unimportant.

## Selection and next candidate

No single function is demonstrated worth a scoped replacement by this
profile. This is an evidence limit, not a claim that PostgreSQL cannot gain.

The largest named function, __default_send_IPI_dest_field
(kernel/arch/x86/kernel/apic/ipi.c:174), waits for ICR availability and writes
the destination and interrupt command. Service identity does not justify
omitting interrupt delivery or its ordering. APIC EOI, allocator, timer and
locking snapshots likewise do not identify removable PostgreSQL-specific work.
The smaller receive/send/wakeup counts lack server attribution and a proven
specialization assumption. Frozen tcp_recvmsg retains socket locking,
receive/error and ancillary-data semantics; no observed condition authorizes
removing them. No component was produced or published, and no timing cohort
was run under an unsupported performance claim.

Next candidate: sock_def_readable socket notification through scheduler
wakeup/remote-reschedule IPI. Establish caller/vector and PostgreSQL-backend
attribution before choosing a replacement: the855 IPI snapshots alone do not
identify reschedule IPIs. That investigation is a follow-up, not a second
profile queued by this task.

## Validation and retained data

Host preparation of the existing runner passes:726 payload files exist,
shell syntax returncode0, guest=false, image_build=false. No new test or
runner was added. Raw guest logs, exact commands, transaction logs, RIPs,
pinning and host observations remain under
/workspaces/store/trees/edit-loop-native/raw/postgres-point-read-20261201/profile/.
Queue receipt:
/workspaces/store/queue/job-3139/trials/1796085632216211512/receipt.json.
config.json records the command inputs and host-preparation output path.

## Coordinator follow-up: synchronous placement

The2026-12-01T01:05UTC task authorizes a wakeup-placement experiment after
the initial profile-only conclusion. This supersedes stopping at candidate
selection; the earlier measurements and limitations remain unchanged.

Retained job3139 has no scheduler trace. One1s Native trace diagnostic3150
(returncode0) uses existing sched_waking/sched_wakeup/ipi_send_cpu events.
It completed12876transactions,14921.101028TPS,p500.119ms,p9911.143ms,
failed0. These instrumented short-run values are not cohort performance.

The rounded uptime bounds19.25..20.40s contain15475sched_waking events and
4318IPI-send events. pgbench→postgres has9923waking events; postgres→pgbench
has5404. A preceding sched_waking on the same source CPU with the same waker
PID associates3183/1054ttwu_queue_wakelist IPIs with those two directions.
This is temporal context association, not a complete nested-stack proof.
The IPI event records destination CPU, callsite ttwu_queue_wakelist and
callback generic_smp_call_function_single_interrupt. Examples include
pgbench CPU2→postgres CPU3 and postgres CPU0→pgbench CPU2. Additional
wakeup_preempt/background IPIs remain in trace-summary.csv; association with
an earlier wake does not make on_each_cpu_cond_mask a wakeup IPI.
All four trace buffers report overrun0,commit-overrun0,dropped-events0.
Uptime endpoint rounding and setup events limit exact timed-edge assignment.

Choose select_task_rq_fair to keep a synchronous wakee on an affinity-allowed
waker CPU rather than merely exchange a wakelist CAL for a remote RES.
The7added C lines preserve record_wakee, explicit WF_CURRENT_CPU preference
and all remaining frozen fallback decisions. Core select_task_rq still owns
migration-disabled and is_cpu_allowed/fallback handling.
The existing current-cgroup selector changes PostgreSQL-origin decisions,
including backend→client, while client-origin backend wakeups stay Native.
This is waker-context policy, not wakee-cgroup selection.

Fresh plan review found no scientific/correctness blocker. Host trace
preparation passed726files/shell0; producer dry run passed with frozen
fair.c and existing source.py. Producer3151 is queued; no loaded-tier or
cohort performance claim exists yet. The existing runner's five-second
warmup is integrated preflight for each30-second window. Fixed order, shared
guest and all-guest CAL/RES accounting remain explicit limitations.

Producer3151 completed0: forward patch projection0, existing producer emits
one select_task_rq_fair entry. The frozen kernel/image were not rebuilt.
Actual-package cohort host preparation passes734files and shell0; both
per-arm scripts and outer script parse successfully. Formal cohort uses
one boot and two30s windows, without sampling/tracing. Actual runtime loading
and application results remain pending.

The single formal cohort is submitted as3155/trial1796087361266027171.
Implementation is published in1d091d3aa2; trace preparation in f1904eca6e,
placement/source review in e6e6bf7ae1. Host dry run preceded submission.
Next dependency is the3155 guest result: reparse each window's transaction
logs and CAL/RES endpoints, inspect actual tier/publication/restoration,
record all numbers and obtain the fresh result review. No second cohort
or timing claim is made while this job is pending.

## Completed cohort3155

Job3155/trial1796087361266027171 completed0. Reparse of every successful
transaction log and both four-CPU interrupt snapshots matches the runner.
The same frozen4vCPU/2048MiB Native guest ran both windows, in the planned
Native→PostgreSQL-context component order, without RIP sampling or tracefs.
Both windows retain scale1/seed42/prepared SELECT/c16/j4/TCP and5s warmups.

| Metric | Native | Native + scoped placement |
|---|---:|---:|
| TPS | 43285.866225 | 43282.422337 |
| Completed transactions / latency rows | 1299336 / 1299336 | 1368489 / 1368489 |
| Failed transactions | 0 | 0 |
| Mean latency (ms) | 0.370 | 0.370 |
| p50 latency (ms) | 0.089 | 0.122 |
| p99 latency (ms) | 4.039 | 3.266 |
| CAL before / after | 71164 / 178088 | 210428 / 254940 |
| CAL delta | 106924 | 44512 |
| RES before / after | 127 / 148 | 175 / 202 |
| RES delta | 21 | 27 |
| CAL / transaction | 0.08229126261413522 | 0.03252638493988626 |
| RES / transaction | 0.000016162101257873253 | 0.000019729789570833232 |
| CAL+RES delta | 106945 | 44539 |
| CAL+RES / transaction | 0.0823074247153931 | 0.032546114729457086 |
| Initial connection (ms) | 19.593 | 51.170 |
| Warmup transactions / failures | 243004 / 0 | 142438 / 0 |
| Warmup TPS | 48718.562509 | 28685.177767 |
| Guest uptime measurement bounds (s) | 8.63..38.69 | 48.17..79.85 |
| Guest uptime span (s) | 30.06 | 31.68 |

All successful log rows match the completed counts; malformed rows0/0.
The longer second window is preserved. TPS is pgbench's reported rate
excluding initial connection time; the interrupt denominator is that
window's completed transactions, not requested duration times TPS.

Component-minus-Native TPS is−3.443888/s (−0.007956%), p50+0.033ms
(+37.078652%), p99−0.773ms (−19.138401%). CAL/transaction−60.474072%,
RES/transaction+22.074409% from a very small count, totalIPI/transaction
−60.457863%. Thus throughput has no demonstrated gain and latency is mixed,
despite materially fewer measured IPIs. Do not present this as a TPS gain.

### Actual load, publication and rollback

publication.json and loader stdout agree: one entry linked/restored1/1,
publication/restoration/load/target-binding errors0, loader/guest returncode0.
Actual loaded_programs is0verified/1trusted; program5 reports execution_tier
trusted and10391JIT bytes. Source accounting labels one function verified,
but its actual load is trusted: the log explicitly says safety proof skipped,
processed0instructions and stack depth320. Trusted compat provides isolation,
not verification; no verifier semantics or budgets were changed by this task.

The kernel_rule receipt reports published=true/restored=true.
Publish53.635584ms, detach0.107762ms. Six retained server cgroup records are
0::/postgres-point-read. The client controller remains outside by the
committed launch path. This selects current/waker context, not wakee ownership.
Rollback here means the entry selection was restored; there is no additional
post-rollback timing window or claim of pristine private runqueue state.
No per-body instruction/hit counter was captured; publication and the observed
IPI difference are not a complete per-call engagement proof.

The PostgreSQL server logs normal fast shutdown and no ERROR/FATAL entries.
Publication stderr has ELF-section/legacy-frame notices, not a failed load.
Host load1 maximum14.21; aggregate four-vCPU runqueue wait80145.639379ms over
the78.189722933s observation window, with all four endpoint reads available.
Guest steal0 is not absence of host contention. Fixed order, shared database
state, unequal actual elapsed windows and contention prevent a causal or
replicated significance claim. All raw output stays in the named cohort
directory; cohort.csv contains both full metric rows, including negative
and mixed changes. This is a valid descriptive supporting comparison of this
policy, not proof that IPI reduction necessarily increases application TPS.

## Next source preparation

Select the second queueing decision ttwu_queue_wakelist after the mixed3155
result. Returning false retains the frozen direct activation/on_cpu wait
alternative; it may remove queued wakeups that bypass the first placement
decision, while potentially adding spin/lock cost. This is a hypothesis.
Native try_to_wake_up calls the real wakelist entry at0xffffffff8128f077
and0xffffffff8128f0f3, with select_task_rq at0xffffffff8128f097 between them.
The five-line replacement preserves its exact signature, found once.
Existing source.py host dry run0 selects core.c/core.o.cmd with image_build,
guest and publication allfalse. The next queued step is producer preparation;
actual package/runtime/cohort results remain to be obtained.

## Direct queueing entry retention

Producer3157 returned0 but emitted0entries: bound entries and image.tsv are
empty. This is retained as a preparation failure, not a runnable component.
The constant-false static definition did not survive source compilation.
Keep the same function body and add standard noinline/used attributes so the
requested out-of-line publication root is retained. No runtime condition,
kernel/image change, ABI change or verifier change is introduced.
Preserve3157 output; repaired preparation uses producer-direct-queue-entry.
The coordinator's direct-queueing cohort will compare this one entry against
Native with the3155 runner/load. The3155 placement results stay unchanged.

Retained-entry producer3160 completed0 and generated exactly1bound entry,
ttwu_queue_wakelist. Actual BPF disassembly is w0=0 followed by exit
(2instructions). Actual-package cohort host dry run passes734files,
shell0,guest=false,sampling=false. This confirms a usable producer artifact,
not guest load/execution or verifier acceptance.

The direct-queueing cohort uses only that root, selected for PostgreSQL
current/waker cgroup, against Native in one boot with the3155 load and
two30s windows/five-second warmups. Existing run.py reports both TPS,
p50/p99,failed transactions,CAL/RES deltas and per-transaction rates,
publication/restoration and actual tier. Output is cohort-direct-queue.
The3155 placement result and cohort.csv are unchanged, including
IPI/transaction−60.457863%,TPS43285.866225/43282.422337,
p500.089/0.122ms and p994.039/3.266ms.
No direct-queueing performance number exists before its guest run.

## Native, placement and direct queueing

Cohort3161 completed0. Independent reparse matches all2096781/2419274
successful transaction logs, malformed0/0, and four-CPU interrupt endpoints.
cohort.csv preserves3155's two rows and adds3161's two complete rows.

| Cohort / arm | TPS | p50 ms | p99 ms | Failed | CAL / transaction | RES / transaction | CAL+RES / transaction |
|---|---:|---:|---:|---:|---:|---:|---:|
|3155 Native|43285.866225|0.089|4.039|0|0.08229126261413522|0.000016162101257873253|0.0823074247153931|
|3155 placement|43282.422337|0.122|3.266|0|0.03252638493988626|0.000019729789570833232|0.032546114729457086|
|3161 Native|69906.080024|0.137|0.739|0|0.11223298952060325|0.000012876881276585395|0.11224586640187983|
|3161 direct queueing|80782.934726|0.126|0.581|0|0.033593135791977265|0.000012813761483817046|0.03360594955346108|

For3161,CAL deltas235328/81271 and RES27/31 give total235355/81302.
Both guest marker spans are30.02s. Actual load is1trusted/0verified,
program5/16JIT bytes; kernel_rule published/restored1/1, all load/binding/
publication/restoration errors0,loader/guest returncode0. Publish70.924539ms,
detach0.043301ms. Trusted compat provides isolation,not verification: the
log says safety proof skipped/processed0instructions. Six server cgroups
match /postgres-point-read; selection is current/waker context. There is no
post-rollback timing or per-body hit-count claim. Kernel/serial/server/
controller logs contain no WARNING/BUG/Oops/panic or PostgreSQL FATAL/PANIC.

Against its own Native, direct queueing improves TPS15.559240%,p508.029197%,
p9921.380244% and IPI/transaction70.060412%. Placement stays mixed:
TPS−0.007956%,p50+37.078652%,p99−19.138401%,IPI/transaction−60.457863%.
Fewer IPIs alone did not ensure throughput gain; direct activation has the
stronger observed same-cohort application result.

Both cohorts use the same frozen Native image and load. However,host
load1max is14.21/4.76 and aggregate vCPU wait80145.639379/50.248650ms over
78.189722933/73.150061460s. Use each matched Native baseline: these separate,
fixed-order single cohorts do not establish direct queueing's superiority
over placement under matched host conditions. All-guest CAL/RES includes
background work; no runs are pooled or repeated.
Raw3161: /workspaces/store/trees/edit-loop-native/raw/pg-point-read/cohort-direct-queue;
receipt: /workspaces/store/queue/job-3161/trials/1796088643589777298/receipt.json.
