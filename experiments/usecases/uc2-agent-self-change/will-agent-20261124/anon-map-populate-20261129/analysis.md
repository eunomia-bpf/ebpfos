# Private anonymous mapping population

The question is whether batching ordinary writable private anonymous mappings through the existing populate path reduces full-kernel build time. The real six-argument `vm_mmap_pgoff` component changes the internal mapping flags while preserving original security/fsnotify arguments,validation,locking,userfaultfd completion and return values. Explicit nonblocking and no-reserve mappings retain their policy. Both arms run the same full Linux build in `/sys/fs/cgroup/case4-build/case4-build`,with peer nginx,Redis and PostgreSQL services on the frozen c642 Native image. No kernel,image,verifier,backend,JIT or benchmark setting changes.

The prewritten rule requires median(candidate-minus-same-pair-control build seconds)<0 and passing existing integrity/publication/restoration records. The unique five-pair cohort2443/trial1795917707541631684 runs2026-11-29 02:01:48–02:56:33UTC;collector2445 completes0. The median difference is **+32.878661572s**,and the median paired ratio is1.174666882. The proposal is **WITHDRAW**. All ten arms and five pairs are retained;no exclusion or repetition is submitted.

|Pair|Control build,s|Candidate build,s|Candidate−control,s|Host load1 max,control/candidate|
|---|---:|---:|---:|---|
|0|392.283464982|281.216456255|−111.067008727|20.08/32.32|
|1|236.716801123|246.672206032|+9.955404909|42.05/40.06|
|2|221.691295168|360.749400433|+139.058105265|24.69/29.11|
|3|235.037306664|322.456923374|+87.419616710|24.95/35.13|
|4|188.236379791|221.115041363|+32.878661572|23.39/17.19|

All ten arms return0 for build,ELF validation,workload validation and all sixteen retained status records,including five integrity phases,PostgreSQL integrity and service workers/clients. All five candidates load trusted1/verified0,publish/restore1/1,and record zero publication/restoration errors or pipeline bugs. nginx reports32 control timeouts and47 candidate timeouts;all other retained nginx error categories are0. These service outcomes remain beside the task-time decision.

`cohort/arms.csv` reports all ten build times,nginx/Redis SET/Redis GET/PostgreSQL p99,host load,vcpu runqueue wait and integrity/publication fields. Each compact arm `result.json` preserves the full status map and raw path. Candidate nginx p99 spans136.6–1350ms;control p99 spans24.54–318.03ms. These are whole-arm service quantiles,not publication-pause measurements. `cohort/pairs.csv` and `decision.json` retain the same-pair calculation and unchanged median rule.

The same retained build metrics also supply child user/system CPU seconds and maximum child RSS,now included per arm in the compact records and CSV. Control/candidate median maximum child RSS is168808/172888KiB;median child system CPU is63.422477/80.801910s and median child user CPU is243.044216/281.646339s. These are descriptive per-variant medians,not the paired decision metric or a causal decomposition of elapsed time. Completing these fields rereads the retained compressed evidence only;it does not rerun a workload or change the verdict.

Untimed task-associated profile2434 motivated the memory/fault orchestration hypothesis,but did not establish how much compiler allocation uses mmap rather than brk or how many eagerly allocated pages are subsequently touched. The proposal can allocate and clear unused pages and charge memory earlier. Publication and successful output validation do not prove execution of every new branch;the observed cohort does not support a larger gain or a general causal slowdown under differing host contention. The earlier cold-file-fault proposal2397 remains separately withdrawn.

Ordinary/site replay2444/2446 is reported in `controls-summary.json`:the original verifies,the candidate rejects-13 with `R2 invalid mem access 'ptr_or_null_'`,and the candidate site report has one failure and83 pending correspondences. These results do not decide publication;the measured candidate runs trusted. They are not a complete source-equivalence proof.

Full compressed arm evidence stays under `/workspaces/store/trees/edit-loop-native/raw/usecase-applications/20261129-usecase-anon-map-populate-five-pairs`. Only compact observations and small CSVs are committed. The candidate is restored after each arm and is not left installed. The existing report helper finalizes the already retained snapshot;no workload executes during report generation.
