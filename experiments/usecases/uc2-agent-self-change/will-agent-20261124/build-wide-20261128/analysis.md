# Build memory-path proposal

The question is whether mapping the existing fault-around window after a successful cold file fault reduces full-kernel build time. The component replaces Native `handle_mm_fault`,including the proposed `do_read_fault` and original `do_fault_around` helpers. The image remains c642 Native;no kernel,image,backend,JIT,verifier or workload setting changes. Both arms place the same full build in `/sys/fs/cgroup/case4-build/case4-build`;nginx,Redis and PostgreSQL remain peer services. Five alternating pairs run once in2397/trial1795912306126658332,2026-11-29 00:31:46–01:27:39UTC. Collector2402 reads those same ten arms.

The prewritten rule keeps a proposal only when the median candidate-minus-control task time is below zero and the existing integrity/publication/restoration records pass. The measured median is **+32.286604292s**;the proposal is **WITHDRAW**. The median paired time ratio is1.132944195. Two faster pairs do not change that decision. No pair is excluded and no repetition is submitted.

|Pair|Control build,s|Candidate build,s|Candidate−control,s|Host load1 max,control/candidate|
|---|---:|---:|---:|---|
|0|242.858323235|275.144927527|+32.286604292|30.34/16.35|
|1|234.785484544|200.733228088|−34.052256456|14.09/12.63|
|2|268.608515731|230.752147435|−37.856368296|15.99/18.81|
|3|243.116355767|311.482185604|+68.365829837|19.46/22.09|
|4|227.612630049|302.820134875|+75.207504826|25.00/18.77|

All ten arms return0,including build,ELF validation,workload validation,six service workers/clients,five byte-integrity phases and PostgreSQL integrity. Each candidate loads trusted1/verified0 and publishes/restores1/1 with no publication/restoration error or pipeline bug. The original arms have no replacement publication. nginx reports62 control timeouts and0 candidate timeouts;all other retained nginx error categories are0. These observations stay beside the task-time decision.

`cohort/arms.csv` records every arm's task time,nginx/Redis SET/Redis GET/PostgreSQL p99,host load,vcpu runqueue wait and integrity. `cohort/pairs.csv` records the same-pair task differences. Each arm's compact `result.json` retains all sixteen status records,publication details and its raw path. Service p99 is reported per arm,without treating a whole-arm service quantile as a per-publication pause.

The retained2085 samples cover all guest vCPUs and concurrent services,not a build-only kernel-time breakdown;2049 is an incomplete prefix,and the retained LLVM/npm cohorts have CPU accounting but no symbol-level kernel profile. This proposal therefore tests a coherent fault path hypothesis without assigning the mixed interrupt/kernel samples to the compiler. Publication and successful build outputs do not establish execution of every new fault-around branch. The result does not support a larger gain or a safety proof.

Separate normal/site controls2401/2404 are recorded in `controls-summary.json`:both normal direct-syscall replays reject-22 with different `invalid func unknown` IDs,and both site reports reject with unresolved premises. Their Source-call/operation relocation correspondence needs diagnosis. They never decide publication;the measured component runs trusted. The original normal rejection prevents treating these diagnostics as a new candidate-only defect.

Full compressed arm outputs remain under `/workspaces/store/trees/edit-loop-native/raw/usecase-applications/20261128-usecase-build-cold-read-populate-five-pairs`;the repository contains compact observations only. The candidate is withdrawn after each arm and is not installed persistently. The frozen settings,paper and earlier cohorts remain unchanged.
