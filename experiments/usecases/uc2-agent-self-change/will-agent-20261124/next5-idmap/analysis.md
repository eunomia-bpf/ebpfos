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
