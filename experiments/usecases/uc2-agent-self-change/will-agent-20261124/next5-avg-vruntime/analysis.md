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
