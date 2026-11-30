# Case5 post7.1.8 file-position regression, completed

RQ7:do the two unchanged upstream proposed memfd file-position selftests fail on the frozen image outside and inside the offered verified view?

Both original arms completed once.2306/trial1795881835271188147 ran16:03:55--16:04:59UTC;2307/trial1795881850967554490 ran16:04:59--16:09:18UTC. Each launcher/queue receipt is0;each selftest executable is1 with TAP0pass/2fail/0skip. A successful launcher does not erase an expected test failure. No retry occurred.

Both use the same frozen AOT image,4096MiB,fourvCPU,existing e4 service-data snapshot,overlay/container hook and concurrent nginx/peer/PostgreSQL setup. Userland build2305 succeeded with ELF validation0. No kernel/image/Native/component/compiler/verifier/JIT was rebuilt. The original136-line fourthread/16384records-per-thread source is unchanged. The[upstream posting](https://lists.openwall.net/linux-kernel/2026/10/27/275) and later[reviewed fix](https://lists.openwall.net/linux-kernel/2026/10/31/492) postdate7.1.8;the underlying correctness bug predates that release. This is a posted upstream selftest,not a claimed merged mainline file. No fix was installed.

|Original subcase|Expected bytes|Outside2306|Inside2307|Result outside / inside|
|---|---:|---:|---:|---|
|shared_write,file size|262144|98836|116828|FAIL / FAIL|
|shared_read,final offset|262144|165200|205348|FAIL / FAIL|

The assertions demonstrate incorrect shared open-file-position behavior in both executions. Source inspection shows memfd_alloc_file sets LSEEK/PREAD/PWRITE without FMODE_ATOMIC_POS at frozen memfd.c:485,consistent with the upstream repair rationale. There is no instruction trace assigning each overlapping operation to a particular compiled implementation;different byte losses are race outcomes,not a view-benefit metric. No performance or security-prevention result follows from the difference in these values.

## Actual view and application outcomes

The inside loader publishes before scoped service creation and stays alive through the child hook. The hook records0::/case4-nginx before invoking memfd_pos with no intervening cgroup change. Actual loading is1368verified/0trusted/0refused;publication/restoration1334/1334,operations0/0,publication/restoration errors0,pipeline findings0,return0.34 loaded rows are not counted as bound entries. The publication functions contain no memfd,shmem,ksys_read or ksys_write target. Those labels cover offered replacements,not every function the test can reach. The control has no publication.

Root/overlay/server/file operations and before-publication/midrun/after-withdraw byte integrity,pg_amcheck all return0 in both arms. Every client and worker return code is0;three clients are active in all three snapshots with none missing. HTTP error fields are0. The inside dmesg contains0 warning/BUG/Oops/panic headers. These observations preserve concurrent service behavior;they do not make the two failed file-position tests pass.

|Single-arm observation|Outside2306|Inside2307|
|---|---:|---:|
|nginx requests/s|11433.44|8288.99|
|nginx p99 ms|10.00|17.28|
|trusted peer requests/s|12494.65|9951.83|
|trusted peer p99 ms|9.73|13.38|
|PostgreSQL TPS|762.466072|695.783540|
|PostgreSQL p99 ms|83.291|101.061|
|host max load1|8.46|10.88|
|summed vCPU runqueue wait ms|32.97573|422.37935|

Both host sampling endpoints are readable. Service values are absolute observations from one boot per arm,not a new paired throughput or overhead experiment. Inside observed peakRSS2767384576B/peakPSS2746306560B with6 PSS fallbacks,below its8GiB observation reference;no budget or settings changed.

## Conclusion and retained evidence

The requested inside/outside regression comparison is complete. Both original correctness failures persist in this offered verified subset. It does not repair missing POSIX serialization and does not establish isolation escape,prevention,complete verified reachability or a causal service-performance change. No new runtime check,gate,admission rule,test variant,parameter tuning or cohort repeat was added. Paper/design/six numbers remain unchanged.

comparison.csv retains the two original assertions;services.csv retains the single-arm/host observations. outside-2306 and inside-2307 hold original raw archives,actual selected requests/receipts/resources and unmodified TAP. The inside archive contains168 files. jobs.json now records both terminal states;build-2305 retains the userland build. Raw Workspace data remains in place.

## Queue record location

The submission and completion records are retained under `/workspaces/store/trees/edit-loop-native/raw/orchestration-records-20261130/experiments/case5-verified-view/post718-20261128`, mirroring their original relative paths. This set contains 2 requests and 2 receipts; recorded return codes: 0 = 2. Their original local reader paths remain aliases. These are queue outcomes, with the workload evidence and reported numbers retained separately; this move adds no execution.

## Recorded execution inputs

[config-01.json.gz](config-01.json.gz) from `/workspaces/store/trees/edit-loop-native/raw/orchestration-records-20261130/experiments/case5-verified-view/post718-20261128/build-2305/request.json`; [config-02.json.gz](config-02.json.gz) from `/workspaces/store/trees/edit-loop-native/raw/orchestration-records-20261130/experiments/case5-verified-view/post718-20261128/inside-2307/request.json`. These snapshots retain the original command arguments, working directory and declared queue resources. Queue bookkeeping remains in the raw record locations above. They document the retained inputs; no command or cohort is executed by this packaging step.
