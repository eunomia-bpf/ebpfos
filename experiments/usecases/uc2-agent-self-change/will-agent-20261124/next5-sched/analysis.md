# Wake-placement candidate preparation (RQ7,RQ5)

The retained libbpf build profile observes select_task_rq_fair once in
1,244 RIP samples (175 distinct definitions). The Linux tools/lib/api
profile observes no hit in360 samples (63 definitions). reach.csv retains
those finite observations; a zero sample count is not proof of absence,
and the one positive hit establishes neither frequency nor that WF_SYNC
will take the proposed early return. No profiling guest is repeated.

The proposed single function returns the current CPU on a synchronous
wakeup when it differs from prev_cpu,is allowed by the task affinity,and
this runqueue has at most one runnable task. Matching wakes bypass the
original EAS test,domain walk,wake_affine and select_idle_sibling. The
remaining function text is retained. Existing reads occurring earlier or
under new guards require their own site comparison; source similarity alone
does not justify relaxation. No field,lock,allocation or runtime check is
added. The existing producer has emitted one entry/one object through its
recorded kernel/sched/.fair.o.cmd recipe. Image CC/LD/AR0/0/0.

The keep rule was committed before measurement in8e411252dc: five pairs,
faster in all five,median(candidate-control) <= -0.5% of the control
median,and all specified application/byte/build/ELF/database and
publication/restoration checks successful. Otherwise withdraw. No repeat
for noisy timing or host contention; a named bug is required for a rerun.

Before any candidate execution,the original/candidate verify-only site
replay1744 records its two verdicts. This standalone report stays outside
the producer and product loader. A refused candidate is reported and is
not measured under this experiment plan. The cohort runner uses the build
scope form with eb5c14d948: rule at case4-build,build child in its nested
case4-build group,controller moved to case4-controller; services are sibling
groups. Generated scripts and actual program counters remain to be read.
