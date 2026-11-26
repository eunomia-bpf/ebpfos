# Counter sign-fold proposal (RQ7/RQ5)

The question was whether expressing `abs(count + amount)` with an unsigned
sign fold changes the generated implementation of a function reached by the
real libbpf build. It did not: job1896 produced exactly the same executable
BPF bytes as its C-recompiled original, both before and after binding.
The proposal was discarded before publication; no timing cohort was added.

The pinned kernel is c6426300d83284b1a41d6fc039ca20944912e017. The unchanged
Native guest uses2GiB/four CPUs and the existing Linux-source tools/lib/bpf
libbpf.so build with nginx, Redis and PostgreSQL beside it. Retained1449's two
mixed BUILD-window samples selected the target;1448 had none. Item6 service
samples were context only, not build-task attribution or an effect estimate.
Before candidate C commit c180162313, original witness1888 recorded make
PID/TGID22063 at the armed original JIT address, with observer removal/detachOK.
Its4710-hit prefix includes4532python and177busybox records and stops at the
first make. This is finite function-entry evidence, not whole-build frequency,
optimized-branch reach or full scope isolation. Original full service output
was still pending when this proposal was closed.

| Stage | Job | Result |
|---|---|---|
| Initial original report |1878|Outer0/inner1,zero selected counter entries;no admission verdict|
| Explicit original binding |1883|One counter target;shared default tcp_poll input unaffected|
| Repaired original report |1884|Normal verified0,original-site accepted0pending|
| Candidate producer |1896|One text target;C-original/candidate560B,exact executable byte equality prebinding and bound|
| Candidate ordinary/site report |1897|Original/candidate normal verified0;candidate site OPEN36,zero failures|
| Publication and measurement |None|Not published;discarded as codegen-identical,not a checker refusal|

1878 was invalidated by `shared-original-witness-package-target-clobber`:
another target rebound the mutable default package while the report queued.
The existing prepare path now accepts the explicit `--switch-package` parent
as its binding work. The counter uses its target-named input;default consumers
are unchanged.1884 is the single retry under that named defect. All failed
outputs remain in original-site-1878; no image/kernel/source tree was copied.

The C rewrite retains the per-attempt sum,original signed comparison including
the retained nonpoisoning abs(S64_MIN) bits and nonpositive batches,local CAS
retry/count update,and IRQ-safe slow-path re-read/subtract. Batch,barriers and
caller contracts stay unchanged. The compiler canonicalized the rewrite back
to the same code. Executable byte equality is not a source-equivalence or
site proof:36 original-site premises remain unresolved in1897.

Candidate task-time change,service p99 and data integrity are **unmeasured**:
there was no candidate execution. Original debugger measurements are not
substituted for them. First kept gain remains null. The unchanged keep rule
for other actual cohorts still requires all five pairs faster plus the0.5%
median threshold and all required completion/integrity/restoration checks.
Full reports and logs are in candidate-producer-1896,candidate-sites-1897 and
the original preparation/admission/witness directories alongside this file.


Original1888 finalized successfully at2026-11-26T19:16:33.150075619Z.
The full instrumented libbpf guest has build/ELF/validation0,all16 exported
scalar return codes0 (controller,clients/workers,five named byte phases,
pg_amcheck,publication,launch and stats setup),verified1/trusted0 and
publication/restoration1/1 with errors0. Nginx request errors are all0.
Debug task138.624377728s;p99ms nginx878.82,Redis SET466.431/GET129.407,
PostgreSQL9908.623;host load1 maximum33.13 is retained. The same original
make22063 hardware entry,breakpoint removal/detach and finite4710-hit prefix
remain the entry evidence. Full raw export,serial,metrics,observer data and
queue receipt are retained in original-witness-1888 alongside result.json
and results.csv. Initial prefix evidence is preserved separately.
These original-only debugger values do not measure the codegen-identical
candidate. Kept remains0,first kept-gain time null,N35/M29 unchanged.
The named after-withdraw snapshots still precede actual outer restoration;
restoration receipt1/1 supplies binding evidence,not physical retirement.
