# Single-extent ID mapping proposal (RQ7,RQ5)

The retained libbpf build-window profile has one map_id_range_up RIP
sample in1,244 observations. This is whole-guest sampling,not proof of
build-task execution or substantial cost. The original's retained frozen
census verdict is verified; the candidate still needs its own normal load.

The candidate specializes the single-extent case with the same u32
id/id2/first/last comparisons and translation as map_id_range_up_base.
It preserves the existing smp_rmb and generic helpers for every other
extent count. It writes no shared state and adds no field,lock,allocation
or safety gate. Unsigned overflow and count0 retain the original expressions.
The producer will compile this one function through its existing source
overlay and Native ABI route; the image and kernel remain frozen.

Before any producer or guest,the plan fixes five alternating pairs,all
five faster and median delta<=-0.5% of control median,with every declared
integrity/publication check successful and positive candidate execution
evidence. Otherwise no kept gain. No repeat for contention or noise.
Both variants explicitly name the same full build cgroup path
/sys/fs/cgroup/case4-build/case4-build; PostgreSQL stays in its sibling
group. Generated scripts and exact-ID counters remain to be read before
any measurement is attributed. There is no normal-load/site/cohort result
at the time this plan is committed. No readahead experiment is repeated.

1751 completes the single existing source-producer invocation:one entry,
original executable328B,candidate448B. The added specialization survives
codegen; larger code is not evidence of lower task time. Metadata/runtime
objects and complete producer receipt/log are saved in producer-1751.
Normal/site replay1752 is queued after its real dry-run; no publication or
measurement guest has run. The temporary original-only scope-fixture
request remains as unused preparation data because actual production
finished first; it is never used as a candidate or submitted to a guest.

1752 completes one original/candidate normal verify-only replay. The retained
original is verified (662 processed instructions); the newly source-produced
candidate stops at ldimm64 resolution with -ENOENT, before processing any
instruction: kernel symbol cmp_map_id cannot be found. The frozen Native ELF
has map_id_range_up and bsearch, but no exact cmp_map_id symbol. The source
producer's original and changed extraction both list bsearch,cmp_map_id as
dependencies; the original census object and newly source-produced original
are different artifacts. The retained original's success therefore does not
establish that this source-producer route can bind its callback. No claim is
made about optimized equivalent implementations or the safety of unprocessed
candidate instructions. The standalone reader labels the candidate rejected
because its normal control returns -2; this is an unresolved native callback
dependency, not an instruction-level verifier refutation. Complete normal,
control, submitted input, BTF and serial records are retained in sites-1752.

Decision: unavailable_native_callback_dependency_before_measurement. No
publication, no task-time cohort, no trusted fallback and no repeated load.
The branch is not changed to avoid the refusal. First kept gain remains
unobserved. Image CC/LD/AR=0/0/0; the only compilation was producer1751's
single component. Normal/site data do not prove semantic equivalence.

Focused host checks1753/1754 both finish rc0 using the actual two variant
commands from the ten-arm dry-run. The generated control launch.sh and
candidate scoped-services.sh both mkdir and move the build into exactly
/sys/fs/cgroup/case4-build/case4-build. Candidate rule parent is
/sys/fs/cgroup/case4-build; its controller moves into case4-controller and
service groups remain siblings. All generated shell files pass sh -n. This
validates the opt-in equal-path preparation in1d30230ab3; it is not a guest
scope proof and does not authorize this unavailable candidate to run. No
guest/compiler is invoked by these host preparations. scope-preview keeps
the actual scripts and job receipts. The dry-run's ten arms remain unrun.
