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
