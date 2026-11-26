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

1744 completes one Native verify-only guest using the retained original
and the single produced candidate, log15, 6GiB/four vCPUs/four load workers/
60 CPU seconds. Both normal loads reject with -13; neither executes or
attaches. The standalone site review also reports rejected for each.

| Version | Normal instruction | Typed access at refusal | Emitted B notes |
|---|---:|---|---:|
| Original | 51 | R1 rcu_ptr_or_null_cpumask, bits[word(cpu)] | 1 |
| sync-stay | 48 | R1 trusted_ptr_or_null_task_struct, load at +792 | 0 |

The original refusal follows loading p->cpus_ptr at instruction46 and
indexing its cpumask in the original WF_CURRENT_CPU branch (fair.c:8850).
The candidate fails one pointer level earlier at p->cpus_ptr in the same
branch (mapped source line8858), after reloading p from stack slot -184.
Frozen BTF independently places task_struct.cpus_ptr at792 and cpumask.bits
at0. Both logs are complete through their refusal and carry the submitted
bytecode/BTF/line-info buffers. Distinct pointer levels are kept separate;
this is not a finding that the new placement policy violates Linux's
scheduler invariant. No behavior past either refusal is verified.

The original emits one B reliance event at instruction46; the candidate
reaches no reliance event before its earlier refusal. Zero emitted events
is not proof that it needs no relaxation. Additional write/path comparison
rows remain unresolved in review.json and are retained without new grants.
There is no boundary contract added and no trusted-tier execution fallback.

The predeclared decision is refused_before_measurement: zero publication
guests, zero five-pair measurement cohorts, no task-time change, service p99
or first kept gain. No second replay or measurement is run. The runtime
runner remains prepared but unexecuted; its scope and exit changes therefore
claim no KVM validation. The retained profile, actual producer metadata,
normal-load buffers, complete guest captures and site reports are saved
here. Image CC/LD/AR0/0/0; no image/kernel/Native rebuild.
