# Constant-denominator scheduler proposal (RQ7,RQ5)

The retained libbpf build-window profile samples avg_vruntime once in1,244
observations. This establishes whole-guest original-function reach only;
there is no build-PID or candidate-branch witness yet. The frozen census
records the original verified. No producer,load or measurement has run for
this proposal when this plan is committed.

The proposal leaves the original signed rounding adjustment in place and
specializes its following division for weight==NICE_0_LOAD,using the identical
div64_long expression with a constant denominator. On that branch the
denominator equals the original nonzero long value. The generic branch,
all shared updates and existing rq serialization remain unchanged. This is
not a new scheduler policy,field check or boundary grant. Existing full
scheduler invariants still need their own evidence.

The keep rule is stated before any run:five alternating pairs,all five
faster,median delta <=-0.5% of control median,all original integrity and
publication/restoration checks successful,and positive exact candidate
execution evidence. Otherwise withdraw/not_measured. Neither a profile hit
nor constant-denominator source establishes a task-time gain. The changed
executable must differ; an optimized-away source change is not measured as
a candidate. Control and candidate explicitly use the same full build
cgroup path,case4-build/case4-build. No image/kernel/Native rebuild,micro,
noise rerun,trusted fallback or paper edit. Image CC/LD/AR=0/0/0.

1755 completes the single source-producer invocation rc0:one entry,original executable520B,candidate560B,executable_changed=True. Source production is separate from normal admission and execution. Image CC/LD/AR=0/0/0.

1756 finishes one normal verify-only replay rc0. Both original and candidate
are verified by the frozen verifier and its unchanged ordinary control
(load_error0;179/173 processed instructions). Standalone original-site review
accepts the identical original; candidate is OPEN with zero failures and20
pending rows:two stored-value/guard rows for existing cfs_rq.sum_w_vruntime
(+32,8B) and zero_vruntime (+48,8B) stores,and18 memory-source/path coverage
rows across original and candidate. Source inspection leaves both original
update expressions intact,with an equal denominator on the new branch; this
does not discharge the report's machine-value provenance gaps. No boundary
contract,verifier grant or integration is added. A normal verified verdict
and an open standalone premise report are reported separately.

1757/1758 host preparations finish rc0. Read actual control launch.sh and
candidate scoped-services.sh:both mkdir and move the build to the exact
same /sys/fs/cgroup/case4-build/case4-build path. All generated shell files
pass sh -n. The actual ten-arm dry-run retains that explicit option in both
variants. These are host preparation results,not guest scope evidence.
The candidate is now eligible for the one predeclared five-pair task cohort
in the verified tier. No trusted fallback is requested. Any missing positive
execution witness or incomplete arm precludes a kept-gain claim. Counters
of zero alone will not be interpreted as proof of absence. No extra micro
or diagnostic/timing repetition is introduced to obtain a favorable result.

The single five-pair cohort is submitted as1759/trial1795673351624331489
after both host scope checks and the real ten-arm dry-run. Every arm retains
its result; no quiet lock is taken. Guest remains2GiB/4vCPU with the existing
workloads/windows. The process address-space cap is12GiB (job memory reference
also12GiB); host MemAvailable26GiB at submission. No additional diagnostic,
micro or repeated timing cohort is submitted. Execution/integrity/task-time
results are not yet available in this submission record. No gain is claimed.

1759 finishes06:57:26 with queue rc0,but only8/10 arms export;cycle0 control
and candidate both stop at600s console inactivity. Their serial prefixes
show successful builds/ELFs (62.424685748s/70.778101678s) and nginx/PostgreSQL
client0,but no Redis completion/final export. Prefix times are not filled
into failed windows. The Redis stall's exact process/socket cause is absent.

|Cycle|Control s|Candidate label s|Delta s|Arm outcome|
|---|---:|---:|---:|---|
|0|missing|missing|missing|both guest incomplete|
|1|39.523059984|79.703132088|40.180072104000004|complete|
|2|46.579580301|44.247069546|-2.3325107550000013|complete|
|3|39.727644843|33.02677823|-6.700866613000002|complete|
|4|30.298937835|31.799637355|1.5006995200000013|complete|

The four completed pairs have two faster/two slower candidate labels,median
delta-0.415905617s:descriptive,not a version gain.
All eight completed arms have build/ELF/pg_amcheck0,four byte phases0,and
three client/worker statuses0. Four final candidate receipts each report1
verified/0 trusted,one linked/restored entry,and0 publication/restoration/
pipeline/refusal errors. Final receipt program5 has513 counter observations,
max0;including additional observed candidate program11 gives770,max0.
No positive candidate execution witness exists. Zero counters alone do not
prove absence of direct kernel calls. No untimed JIT observation was made.

Actual per-arm scripts expose the named runner defect fixed in c6729a4fa5
while this job ran:control cycles0–2 call case4-hold twice;cycles3–4 once.
Candidate cycles0–3 invoke an outer startup loader and a nested loader with
the same publication output files;cycle4 has only the outer loader. Early
completed candidate counters show both program5 and11,and stdout records11
while the final outer receipt identifies5. That receipt is not a complete
journal of both publications. Only cycle4 has both arms generated with
single hold/publication;its label delta is slower (+1.500699520s). Every
build path is equal across labels:1741's placement confound is fixed,but
this independent defect and cross-arm source transition preclude treating
the cohort as uniform. No exact cause of the failed Redis wait is asserted.

Decision:not kept. The predeclared five-complete/all-five-faster rule fails,
and execution evidence is missing independently. First kept gain remains
unobserved. No timing rerun for noise is made. Raw serials,full guest archives,
inputs,receipts,counters and scripts stay in cohort-1759. Image CC/LD/AR=0/0/0;
this analysis compiles and runs no guest. No complete safety proof is claimed.

The named double-publication/double-hold defect is repaired by existing
c6729a4fa5. Before considering any corrected measurement,a single untimed
full libbpf build with the same services is planned through the existing
--jit-witness observer. It uses the unchanged normally verified candidate,
not a microbenchmark or new producer. Actual loaded JIT entry/task context
is needed because registered-program run_cnt may omit direct kernel calls.
All debugger-paused rates/times are diagnostic only. No timing cohort is
submitted by this functional plan;missing/negative reach remains explicit.
The original keep rule is unchanged. See next5-avg-vruntime-witness-plan.json,
stated before the diagnostic guest and its script preparation.

Side-service p99 and host context are retained per arm in windows.csv;the
mixed runner histories preclude pooling them into a candidate-effect claim.
For the only uniformly generated pair4,nginx p99 is202.05/493.26ms,
PostgreSQL125.082/111.861ms,and Redis GET2.847/2.783ms (control/candidate
labels). Its host load1 maxima6.47/5.57 and vCPU runqueue wait59.145/68.931ms
remain part of that observation. Pair1 candidate has host load1 max15.57
and summed vCPU runqueue wait241860.439ms,versus control7.26/136.944ms;
its +40.180072104s task delta is not attributed to the version. All eight
exported arms' individual client and worker status files were read as0,
including controls with no publication receipt;arms.csv retains those statuses.

1767 actual host preparation finishes0:outer image-link1,inner0,hold1;exact build child path unchanged;all three launch/scoped/hold scripts pass sh -n. The observer reads the candidate address from the actual outer publication stdout. These are host preparation facts,not an execution witness.

1768/trial1795676700461637260 is submitted once after real dry-run0 and1767 host preparation. It is the single untimed full-build execution diagnostic under the named c6729a4fa5 runner correction;no new producer,normal-load replay,timing cohort or micro is submitted. Guest2GiB/4CPU and prior full workload/windows remain. At submission no hit or performance result is claimed.

1768 finishes07:17:05 rc0. The actual publication receipt and JIT stdout
identify changed avg_vruntime program5,address0xffffffffa0000008,length293B.
All seven observed stops are T05 hardware-breakpoint stops exactly at this
address:make PID/TGID4801 once,cc1 PID4821 twice,gcc PID4986 once,and sh
PID4985 three times. RSP RIP/current_task/comm/PID/TGID and register layout
are retained. The final make stop matches the observer's expected comm;
the earlier compiler/shell hits remain distinct rather than relabelled make.
The generated build child is case4-build/case4-build and observer controller
reports case4-controller. This is a positive finite candidate-entry witness.
An independent stopped-PID cgroup/parent capture is absent;build attribution
uses the stopped names/PIDs and sole recorded make workload. No claim covers
every call,other-scope exclusion,the new constant-divide branch,or scheduler
invariants. In particular,seven entry hits are not seven optimized-branch hits.

The same actual program5 has615 registered-counter observations,all run_cnt0,
despite those seven hardware entry hits. Thus zero in this record cannot
establish absence of direct kernel execution. This result does not assert
why every other historical program's counter was zero.

One verified/zero trusted is published/restored1/1 with all transaction errors,
pipeline_bugs and refused0. Build/ELF/validation,all three service client and
worker statuses,pg_amcheck and all four byte phases are0. The observer detaches
OK,guest export completes,and no observer error is recorded. Complete kernel,
serial,guest archive and raw metrics remain in witness-1768. Debugger pauses
make all its task times/rates/p99 diagnostic only;no measured gain or first
kept-gain time is claimed. The standalone site report remains OPEN20.

A single corrected timing cohort is now predeclared under the maintainer's
named-bug exception,not a noise repeat. The specific original1759 defect is
the generic double publication/shared receipt paths and double hold fixed
byc6729a4fa5. Actual scripts document the mixed original cohort;1767 and1768
confirm the corrected single-publication path and positive candidate entry.
The candidate remains exactly1755's normally verified version;no C source,
producer,contract,normal-verifier replay,benchmark window or memory/CPU
setting changes. The original five-pair/all-five-faster/0.5%-median/integrity
keep rule remains. The full-build diagnostic satisfies only finite actual
version reach;it does not prove all timing-arm executions or branch coverage.

The correction uses the same full build path for both labels. Host preparation
of both actual arms precedes submission;the measurement includes no debugger.
All ten arms,host contention,errors and missing records are retained. No third
cohort is planned for noise or a failed keep criterion. This plan precedes any
corrected-cohort preparation or guest;next5-avg-vruntime-corrected-plan.json.

Corrected-cohort host preparations1769/1770 both finish rc0. Actual control launch has0 loaders/1 hold;candidate launch+scoped-services has1 outer/0 inner loaders and1 hold. Both move the build into identical case4-build/case4-build. All generated shell files pass sh -n;no JIT handshake is present. These facts are preserved with the actual scripts and receipts before any corrected timing submission.

The single named-defect corrected timing cohort1771/trial1795677677888174847 is submitted after its real ten-arm dry-run0 and1769/1770 host preparation. It reuses the same candidate and original keep rule;no debugger or new producer/normal load is introduced. Guest2GiB/4CPU,existing workload/windows,process-AS cap12GiB and memory reference12GiB;host available27GiB. Every arm and host-context record is kept. At submission no task-time gain or integrity result is claimed.

## Corrected cohort1771:final result (RQ7,RQ5)

The one authorized correction finishes10:01:14 UTC with queue rc0. Seven
of ten arms export;three fail with run guest incomplete/console idle600s.
All10 actual scripts retain the corrected protocol:control loader0/hold1,
candidate outer1/inner0/hold1,identical full build child path,and no debugger.
Each control launch,candidate launch and candidate scoped-services script is
byte-identical across its five cycles. Thus the observed double-publication/
double-hold defect is absent from these generated arms,despite other shared
source work during the job. Image/package/workload/windows stay unchanged.

|Cycle|Control s|Candidate s|Delta s|Outcome|
|---|---:|---:|---:|---|
|0|31.674674943|32.598985385|0.9243104419999995|complete|
|1|missing|missing|missing|incomplete pair|
|2|43.004731834|missing|missing|incomplete pair|
|3|44.390153965|106.208321137|61.818167171999995|complete|
|4|44.887350797|83.221835934|38.334485136999994|complete|

The three complete pairs all have longer candidate-labelled task times.
Median paired delta is+38.334485137s;
median paired ratio1.854015317. These are
observations under recorded host contention,not a causal slowdown claim.
Host load1 maxima for complete pairs0/3/4(control,candidate) are4.98/5.05,
9.33/22.56 and17.34/17.86. Corresponding summed vCPU runqueue wait is
67.139/65.802ms,1292228.601/7389968.604ms,and2709465.108/5476271.865ms.
No arm is dropped or repeated for that contention.

All seven exported arms have build/ELF/validation,pg_amcheck,four byte phases
and three client/worker status files0. Each of three completed candidate
receipts reports verified1/trusted0,linked/restored1/1 and0 transaction errors,
pipeline_bugs and refused. Client status0 does not imply error-free HTTP:
cycle3 candidate has6 nginx socket timeouts. The failed cycle2 candidate's
serial prefix also reports7 nginx timeouts. Per-arm service p99 and errors
remain in windows.csv and the raw metrics/guest archive;they are not hidden
by the status codes.

Failed arms are cycle1 both labels and cycle2 candidate. Each serial prefix
records a successful build/ELF and nginx/PostgreSQL client0,but Redis CSV
remains at its header without Redis completion or final guest export.
Serial-only build times104.760173628(control1),41.876150407(candidate1),
and45.343335983(candidate2) stay separate from completed-window metrics.
Final kernel/process/socket state,Redis wait cause,final integrity statuses,
and candidate restoration receipts are missing. No particular host or kernel
cause is inferred from the lack of a fault line in these prefixes.

Actual changed-version entry was independently witnessed in1768(seven T05
hits including make),not by the counters. The three complete timing candidate
arms have3637 program5 counter observations,max0;
these do not prove absence of direct execution. No timing-arm entry or new
constant-divide branch observation was captured.1768 timings are excluded.

Decision:not kept under the unchanged original rule:only3/5 complete pairs,
0/3 faster,plus incomplete arms and recorded HTTP timeouts. No corrected
cohort repetition follows. First kept gain remains unobserved. Standalone
site OPEN20 is unchanged;this is no complete composition/safety proof.
All raw inputs/scripts/serials/guest archives/statuses/metrics and exact missing
records are retained in corrected-cohort/job-1771. No new producer,normal-load
replay or guest is launched by this analysis. Image CC/LD/AR=0/0/0.
