# Scoped sleeper expiry

Question: can a scoped timer-start version reduce delayed control-loop
completion without changing ROS2 commands, timing definitions or the image?
The 2026-11-29 11:05 maintainer assignment authorizes one scoped cohort
using the original1640 set after a host dry run.

Selection and expected effect: when a user sleeper's deadline is already
past, complete it synchronously instead of programming a minimum-delay
clock event and waiting for interrupt/wakeup/scheduling. The expected effect
is shorter recovery from a late absolute sleep and fewer unnecessary timer
interrupts. The primary expectation concerns observed completion intervals;
controller read/update/write execution p99 excludes sleep, so an improvement
in that value, observed execution-over-period count or pgbench TPS is not
assumed. Outcomes are recorded even if they worsen.

The implementation adapts Thomas Gleixner's
[expired-user-timer work](https://lore-kernel.gnuweeb.org/lkml/20260408114952.604232981@kernel.org/T/)
(bd5956166d20 and b40c927345a9). It uses the frozen boolean start interface's
ordinary reprogram request; active-timer forced reprogram and deferred/remote
cases retain their existing behavior. A comparison under the existing timer
base lock makes the expiry scheduling decision before device programming.
The existing sleeper task state then avoids schedule. There is no added
diagnostic, admission predicate, tracepoint, busy wait or new clock source.

Alternatives considered: PREEMPT_RT's
[hard-expiry sleeper policy](https://docs.kernel.org/core-api/real-time/differences.html)
does not improve this non-RT image's already-hard ordinary sleeper delivery.
Threaded IRQs/priority-inheritance locks require changes to the frozen image.
[Remote wake-list bypass](https://lkml.iu.edu/2109.3/04428.html) targets
RT wakeup delay, but interrupt-origin wakeups do not reliably execute in the
sleeping loop's selected mm. It is not selected for this scoped experiment.
[The ECRTS2020 latency analysis](https://retis.santannapisa.it/~tommaso/publications/ECRTS-2020.pdf)
also motivates retaining IRQ and host delays separately from scheduler cost.

Frozen hostability: kernel c6426300d832 has HIGH_RES_TIMERS, SMP and
PREEMPT_LAZY, without PREEMPT_RT/NO_HZ. Actual Native machine code has
common_nsleep tail-call hrtimer_nanosleep; that function and its restart
call do_nanosleep, which inlines the old sleeper-start code. Therefore the
one component publishes hrtimer_nanosleep and do_nanosleep and carries the
proposed sleeper helper in their compiled closure. Existing timer structs,
locks, native helpers and callback remain. No image, kernel, Native,
compiler, verifier or JIT rebuild is part of the experiment. The global
ten-root publication repair is reused unchanged through each guest's lifetime.

The existing producer replaces those two entries in the retained1026-entry
code-generation control package and reuses every other entry. Its new
base-package option feeds the same package generator; no second producer or
whole-image Source build is introduced. The single persistent output for
this component is raw/case3-sleeper-expiry in the shared tree. The previous
control is an existing input and retained evidence, not another new build.

Setup: original1640 forty-arm alternating Native/AOT and workloads/process
scopes, period1000us, four vCPUs/4096MiB, same commands and normal host
contention. ROS2 uses the unchanged10s pgbench/15s stress commands and the
existing signalled statistics window; the generic60s cyclic duration is
not relabelled as a ROS2 duration. One cohort, no quiet-host timing, tuning,
new publication gate or arm replay. Verifier/site results stay diagnostic;
the proposed component is published in the trusted tier. Host prepare and
the actual generated shell parse precede the guest job.

| Observation | Result |
|---|---|
| Producer / emitted closure | 2643 completes0; two text roots with proposed sleeper helper |
| Host preparation | original40 plans match; four previews/14shells parse0 |
| Scoped cohort / publication | 2650: all40attempted;36exports; both proposed roots trusted/published; OOM in all36 |
| Execution >1000us / observed samples | 464/270671 across18process arms; workloads timing absent |
| Execution p99; completion p99/max | descriptive values below; interference was killed |
| pgbench TPS | descriptive values below; no established benefit |

Limits: the first cohort does not establish a gain. A synchronous-expiry decision does not change
CPU priority, period or affinity and cannot eliminate unrelated interrupts,
host scheduling, statistics loss or slow application callbacks. The missing
and nonzero-status arms remain beside results, including the control
cohort's findings and position observations. No complete-kernel RT bound is
inferred from the component. Results will be reported beside1725 and2009,
with33940da22a's code-generation control kept separately.

2643/trial1795952464380528905 on de59e3866b completes11:41:19UTC,
return0/14.603s,peakPSS876,554,240B;23GiB was available before submission.
Actual emitted roots are hrtimer_nanosleep135 and do_nanosleep80BPF
instructions. Both contain the proposed876-instruction sleeper helper;
the root-to-helper call relocations are0x1d0 and0xa0 respectively, and its
expiry-time ktime_get relocation is0xa48. Both selected targets remain
text_target=true. The merged package has1026entries, with all other target,
program and tier plan fields equal to the existing control. Actual guest
loading and the proposed branch's execution remain unobserved.

The actual original40-arm command with the new package passes host prepare,
four previews and all14staged shell parses. Its plan is identical to the
previous cohort after normalizing only the output directory. The runner,
commands, map-create holders and global ten-root bootstrap are reused.
No standalone observation guest or extra pilot is added.

The ROS2 [periodic sleep implementation](https://raw.githubusercontent.com/ros-controls/ros2_control/5.18.1/controller_manager/src/sleeping_policies.cpp)
manages overruns before calling sleep_until. Consequently a late loop does
not imply an already-expired kernel timer: deadlines can expire during
entry/enqueue, but the frequency is unknown. The new helper also costs more
instructions than the old Native start boundary. Both facts can erase the
expected benefit; no new timing-path counter is added to resolve them.
Retained00-native-process/00-aot-process logs each record one successful
FIFO setup and no failure, not a new branch-execution witness. Compilation
and preparation receipts are retained beside producer-summary-2643.json.

2650/trial1795952692252903383 starts11:44:52UTC on2a2e0910a8,
VERIFY/kvm8GiB reference with12GiB address-space limit;26GiB is available
before submission. The actual Running task command names that exact request,
workstream,group and working directory. This is the sole new implementation
cohort: the same original40plans and commands, new two-root loop version,
and unchanged bootstrap/map-create holders. Both packages stay fixed until
the job ends. No guest result, branch hit or performance improvement is
claimed from selection. The selected request is retained beside
scoped-selection-2650.json. Terminal collection will retain all40rows,
missing observations, loop findings, positions, controller statuses and host
contention before comparing the requested metrics with1725 and2009.

2650 ends17:38:34UTC,return1/21,221.400s,peakPSS5,529,851,904B without
exceeding the host8GiB reference. All40original arms were attempted once;
40window rows and20pair rows were written before the expected retained-
infrastructure-failure exception. Four QMP reply timeouts have no final
metrics:00-aot-workloads,03-native-process,03-native-workloads and
08-aot-process.36guest exports complete0; only18process arms have timed
controller statistics. No arm is repeated to obtain a successful exit.

Both proposed roots actually load trusted and publish in all36exports.
The ten-root bootstrap also publishes10/0restored with errors0/findings0
and its ready marker. Loop receipts record1019trusted,852entries/52tables,
zero restored,errors0,return0 and152findings. These are retained publication-
stage receipts; interrupted/killed commands and zero restoration do not
establish a completed successful transaction. All18process manager wrappers
return137; their other command statuses are0 and positions[1.0]. The18
workloads arms have missing command/timing/TPS observations, with only15
spawner0statuses retained. Every retained timing is reported independently of statuses and findings.

All36kernel logs have OOM evidence:18workloads logs identify image-link as
the killed process before any timed-start marker;18process logs identify
1,732stress-ng-vm kills. Their2,424,275B/28,037lines have zero WARNING,
BUG,Oops or CPA headers. The stress victims reduce the requested interfering
load, so the lower process timings cannot establish a timer improvement.
The recorded stress victims alone do not identify why manager returned137.

| Observation | timed arms | execution >1000us / samples | execution p99 us | completion p99 / max us | pgbench TPS |
|---|---:|---:|---:|---:|---:|
|1725 Native control|1|143/18849|873.789|3781.700/896456.400|265.190000|
|2009 Debian PREEMPT_RT|1|20/18555|189.990|1244.530/130784.665|962.421830|
|2650 Native process,OOM affected|9|397/133654|231.698|3213.426/14336.779|699.112896|
|2650 AOT process,OOM affected|9|67/137017|175.294|1230.295/7339.884|695.418576|
|2650 Native/AOT workloads|0/18exports|missing|missing|missing|missing|

Counts are summed; new p99/TPS values are per-arm medians and completion
max is the group maximum, not pooled percentiles. The old rows are retained
individual runs. Statistics report4,470missing attempts and269,533observed
completion intervals. Host load1 maxima range4.27–14.05 and summed vCPU
runnable wait1,646.355–42,362.839ms; neither is subtracted or filtered.

Named producer defect: --base-package called image.prepare with its default
unpacked transport and without the Native-BTF metadata used by the control's
existing pack_runtime. The740actual control objects total44,128,807stored
bytes/159,354,752decoded bytes after that packer's stripping/coalescing/gzip.
The new package instead staged2,543,714,376unstripped/uncompressed object
bytes into the unchanged4GiB guest. This is a concrete input-packaging
regression, not permission to increase memory, reduce stress or tune timing.
The original package also uses aot.vmlinux to resolve named operation
providers; omitting it can change those descriptors, independently of the
two replaced timer bodies. The corrective preparation must reuse these
existing packing steps and retain every other runtime input representation.

The complete failed-group tables,queue receipt,observations and before-repair
package metadata are retained in [cohort-2650](cohort-2650/summary.json).
Raw guest outputs remain in the original store. No gain is claimed and no
conclusion about expiry-branch hit frequency follows. A correction of this
named producer regression can reuse the existing compiled timer objects;
it requires no image/compiler build or benchmark change.

Corrective preparation reuses the already bound two-root objects via
component/prepare.py --package-only. Base-package assembly now invokes the
same compact runtime packing and aot.vmlinux metadata path as the original
control's pack_runtime. Its existing object stripper/coalescer/gzip writer
is reused; no parallel compressor, new loader or diagnostic gate is added.
The timer source and compiled closure stay fixed. After checking the actual
packed artifacts and host-dry-running all40plans/14scripts again, the
named-defect corrective cohort uses a fresh raw destination,
20261129-verify-ros2-scopes-sleeper-packed. The original2650 data remains
separate and is not pooled into the corrected measurements. This correction
addresses a demonstrated input regression, not host noise or an unfavorable
timing result.

2776/trial1795974377082248317 on de05e72dd1 completes17:46:43UTC,
return0/25.323s,peakPSS292,354,048B;25GiB was available before submission.
This is package-only: no source or image compilation. The740runtime
objects now total43,951,422stored bytes/158,754,888decoded bytes, close to
the control's44,128,807/159,354,752. All738unchanged source-object paths
map to runtime objects whose decoded bytes equal the actual control bytes.
The two new roots' executable sections equal their original bound objects;
no timer code was rebuilt or changed. All527operation descriptors equal
the control after normalizing only object names, and1026plan rows retain
the other target/program/tier fields. The corrected package's two roots
still request trusted loading.

Actual host prepare again passes:40original plans match after output-path
normalization,four previews and all14generated shells parse0. The compact
packing record and actual queue request/receipt are retained in
[packing-summary-2776.json](packing-summary-2776.json). Guest evidence of
OOM recovery and the timer's benefit is still required; the payload result
alone is not such evidence. The old group's additional failed definition
is watchdog_check_skew_remote/load_error-2, compared with its retained
control load; old/new loop findings remain explicit rather than removed.

The named-defect corrective cohort2780/trial1795974956486205983 starts
17:55:58UTC on adeef425d4,VERIFY/kvm8GiB reference and12GiB address-space
limit;26GiB is available before submission. Actual selected command,
request,workstream,group and cwd match. It runs the original40plans with the
corrected compact package and unchanged timer code,global bootstrap,
map-create holders,4vCPU4096MiB guest,commands and timing definitions.
There is no quiet-host condition or workload reduction. Both packages stay
fixed until this reader finishes. This is a repair of the demonstrated
packing regression;2650's data stays separate. No guest recovery or timing
benefit follows from selection. The request and
[selection record](corrective-selection-2780.json) are retained here.

At22:55UTC job2780 is observed running a new host invocation of the same
request. Its process and live queue start are22:55:27, whereas the original
selection is17:55:58. Why it was invoked again is not established. The
original28completed metric/export records remain, followed by an incomplete
07-aot-process attempt:inputs21:00:44,guest command21:00:57,pinning21:17:21,
without metrics/export/retained serial. This is an attempted guest with
unknown final progress, not an unattempted arm or a zero-cost observation.

The restarted driver hits FileExistsError in the exclusive pre-launch
inputs.json write for completed directories, then rewrites scope-windows
with missing observations. Ten such host failures are retained in its
append-only worker log beside the original28completed rows; they launch no
guest. The replaying host invocation is stopped22:57:43 while only its
Python driver remains in its process session. The resulting killed receipt
belongs to that22:55invocation, not to the original17:55cohort. All raw
metrics,input records and host tracebacks stay; no completed arm is rerun.

All28retained guests export0 and have controller statistics/position[1.0].
Their394,059B/7,103-line kernel logs have zero OOM,killed-process,WARNING,
BUG,Oops or CPA records. All receipts restore853entries/53tables with
publication/restoration errors0,retaining outer-2/150findings. Fourteen
workloads arms have all command statuses0;fourteen process arms retain
manager1 and other statuses0. These finite results show removal of2650's
packaging OOM, but the original cohort still has11unattempted arms and one
attempted incomplete arm. No final timing conclusion follows yet.

The existing scope runner now reuses an available metrics.json on any
invocation. Without metrics, an existing pre-launch inputs.json (or the
explicit resume prefix) retains the attempt as incomplete. This corrects
the generic restart/replay defect and does not change guest commands,
timing definitions or publication. The continuation uses the existing
--resume-after-arm07-aot-process:reuse28completed metrics,retain the failed
29th slot,and run only the11remaining original arms starting07-aot-workloads.
Its host dry run precedes submission. The
[checkpoint](continuation-checkpoint-2780.json) and separately retained
restart receipt document the two invocations without mixing their claims.

On5740a516ca the continuation host prepare passes:40plans match the
original,four previews/14generated shells parse0,28completed metrics are
available in the29-slot prefix,and11remaining plans start07-aot-workloads.
The retained07-aot-process inputs record remains without final metrics.
This is preparation evidence only; actual continuation must demonstrate
reuse of the28completed rows before executing the original remaining arms.

2905/trial1795993461112521546 starts23:04:21UTC,VERIFY/kvm8GiB reference
and12GiB address-space limit;27GiB was available before submission. The
actual selected request,command,workstream,group and cwd match. It resumes the
same original cohort after07-aot-process with the unchanged packed timer
component,bootstrap,images and commands. Before any new result the runner
has restored29CSV rows:all28completed rows match every field of the
original worker-log rows,and the29th is retained_incomplete. The first new
input record belongs to07-aot-workloads. This is actual recovery of the
retained prefix,not another execution of it. The remaining11arms and final
timing comparison are pending. Its request and
[selection](continuation-selection-2905.json) are retained here.

The maintainer's23:21/23:25notification identifies node DiskPressure and
kubelet eviction at21:17UTC,pod recovery22:39. This supplies the named
infrastructure cause of the interruption; the observed new task invocation
starts22:55. Its reference to2650does not match that job's retained17:38
terminal receipt:the interrupted packed cohort is2780,whose continuation
2905 is already running. At the23:23:31local reading it has31metrics and
32window rows including the retained incomplete arm. Original receipts,
job numbers and observations remain unchanged; the notification is recorded
verbatim in docs/user-instruction.md rather than used to replace them.

At that reading /workspaces has20GiB available and the host overlay67GiB;
the active cohort directory occupies1.8GiB. Its guest path directly creates
compressed serial,archive and member outputs. Only the same remaining-arm
continuation and small record updates proceed:there is no new packing,
in-place compression on the volume,source build or diagnostic guest. No
existing raw data is removed. Final metrics will be reported beside1725,
2009 and the2492+2508code-generation control after the original group ends.


2026-11-30 retained-row recomputation: all 40 arms and 20 pair rows of
2650 remain, with every available miss count, execution/completion p99,
maximum and TPS in cohort-2650/scope-windows.csv. Native process records
397/133654 misses, 231.698 us execution p99, 3213.426/14336.779 us
completion p99/max and 699.112896 TPS. AOT process records 67/137017,
175.294 us, 1230.295/7339.884 us and 695.418576 TPS. Each is a nine-arm
summary (misses/samples summed, p99/TPS medians, maximum observed).
Both workload-scope groups have nine exports and zero timed observations:
there are zero observed scoped/shared ratios. Those ratios remain missing
because their denominators were not measured. The 1750 OOM victim records
and killed interference remain beside these numbers. This recomputation
runs on the host and launches no guest; it adds no result-selection rule.


2026-11-30 closure of the original packed cohort (2780 + continuation
2905): 40 retained arm rows, 39 metrics files, and 20 pair rows. The
07-aot-process attempt remains missing; it is not run again. Every
available timing is reported in packed-scope-windows.csv; paired ratios
are in packed-scope-pairs.csv and the numeric summary is packed-summary.json.
No new guest runs for this closure.

| Image/scope | timed arms | misses/samples | execution p99 us | completion p99/max us | TPS |
|---|---:|---:|---:|---:|---:|
|native/workloads|10|435/180873|479.796|2788.043/862140.490|449.612316|
|native/process|10|503/174302|480.716|2709.462/1461105.933|447.370303|
|aot/workloads|10|550/169913|473.295|3640.959/1205104.898|376.997576|
|aot/process|9|408/150880|514.141|2681.387/1740631.841|343.253434|

Counts are sums, p99/TPS are medians of per-arm values, and maxima
are observed maxima. Earlier 2650 OOM and interrupted/restarted 2780
records remain separate. Historical 1725 and 2009 values in the earlier
table remain comparisons, without a claim that these separate cohorts
establish a host-independent causal gain. Case 3 closes on these numbers.
