# Scoped ext4 cached overwrite repair

RQ2/RQ3/RQ7 and coordinator13:30UTC task1: an actual post-v7.1.8 regression repair is published to its affected running workload while network services retain the frozen image. This adds a real upstream repair beyond the earlier scheduler semantics comparison. The matched baseline is the same image function, followed by fixed component, followed by image again in one boot. All outcomes are reported;the question is the workload difference under scoped publication,not a general filesystem speedup.

Stable upstream [a11dedb18cd0c85c2b7a28d851b42d0ca6ee8e54](https://github.com/gregkh/linux/commit/a11dedb18cd0c85c2b7a28d851b42d0ca6ee8e54),2026-08-27,postdates v7.1.8's2026-08-09 tag. Mainline d09811183db2891776dbf0c0f1094540e29938f6:ext4:avoid tail write_begin walk for uptodate folios. Its named real workload is libMicro cached write/pwrite. Upstream reports full-series write_u1k1.418to.3405us/call and pwrite_u1k1.6775to.3390us/call. Those are upstream observations for a series,not our single-function result. The companion block_commit_write repair is not included here.

Take the complete stable ext4_block_write_begin definition through the existing producer against the frozen fs/ext4/inode.c recipe. Only uptodate-folio caching/loop termination differs. Kernel c6426300d8,image,Native and toolchain stay frozen. No per-site hook or verifier change. The earlier __release_sock investigation has setup results in backlog-regression-20261130;review found its cond_resched inactive in this image and no guest was run for it.

Use official [libMicro](https://github.com/rzezeski/libMicro) revision f5dbb6e036398048f079c989e214a6d72aaa9aba,its Linux make target pwrite and bench.sh case pwrite_u1k:-E -C200 -L -S -N pwrite_u1k -s1k -f VFILE. VFILE is a10MiB file on the existing ext4 data input via QEMU snapshot. Repeated official invocations continue across three30second image/fixed/image windows in /sys/fs/cgroup/libmicro. Keep full per-invocation us/call output and guest begin/end clocks. Assign only fully contained invocations to a window;retain crossing invocations separately with their overlaps. nginx and Redis remain original outside the scope,with existing network runner throughput/p99/error windows.4vCPU/2048MiB,normal shared host,one cohort. Finite preflight exercises the official workload andpublication path;actual folio participation is recorded as observed orunknown.

Plan review confirmed the stable ancestry and active fixed loop. Frozen !TRANSPARENT_HUGEPAGE does not disable large pagecache folios:ext4 enables the mapping order range up to8. Actual folio order must still be observed before claiming this large-folio regression was exercised. A positive,negative or mixed observation bounds this one repair/workload;Native-versus-BPF and host variation limit causal attribution. It does not change paper claims or create a new acceptance rule.

Final plan follow-up inspected actual adapter and official source:CLI,stdio,cgroup inheritance,snapshot ext4 and complete monotonic window assignment confirmed. Startup offset0 folio observation is bounded to that moment;masked PFN or nonpresent mapping gives unknown order,not order0. It does not prove full-run folio order stability. Host guest-launch shell syntax/pycompile and prepare-only0. At that checkpoint preparation2985/producer2986 were queued;the completed results appear below.

Finite preflight2988 returned0,three3second windows andpublish/restore1/1,1trusted/0verified,2updates0 anddetach0. OfficiallibMicro contained invocation counts1177/994/1043 andmedian usecs/call .273/.273/.273 (allrawincludingnegativeindividualtimer-adjustedmediansretained). Folio observer returnedFileNotFound because frozen PROC_PAGE_MONITOR interfaces are absent;orderunknown,not large-folio evidence. Named observer repair reuses tracefs native kprobe for one untimed official pwrite andreadsfolioflags plus second-pageflags at NativeBTF sizeof(page)=64;PG_head bit6 andlow8orderfollow frozen headers. Workload-ready now follows observation so probing ends before windows. No kernel/image/configchange.

Preflight2995 returned0 with3windows/publication1/1 andnormalworkload,folio stillunknown:tracefs returnedEINVAL. Host Native disassembly confirms both write_begin callers actually call ext4_block_write_begin. The observer now uses frozen x86-64's second argument register%si,removes unsupported optionaltrigger,andretains tracefs error_log onfailure;startup serializes its untimed native observation before the loader. No benchmark flags or component change. Original2988/2995 outputs remain.

Preflight2996 returned1:observer stillEINVAL andthe benchmark driver raisedNameError after observer simplification removed target;this local adapter error is repaired by4efe8368c1. No timed cohort had run. First two end-to-end preflights completed the official benchmark and3windows. Proceed with the one planned30s cohort,retaining observer stage/error diagnostics beside every metric. Unknown folio order bounds the regression-engagement claim rather than hiding or selecting results;do not claim upstream large-folio slowdown reproduction without evidence.


## One cohort2998:every observed window

Stable a11dedb18cd0c85c2b7a28d851b42d0ca6ee8e54,one complete ext4_block_write_begin in/libmicro;image/kernel/Native unchanged.4-vCPU/2GiB realKVM,three30s image/fixed/image windows,all retained.

|Metric|Image before|Scoped fixed|Image after|
|---|---:|---:|---:|
|libMicro median of invocation medians,usecs/call|0.253|0.263|0.253|
|Fully contained official invocations|9075|9942|9680|
|Minimum invocation median,usecs/call|-5.055|-2.388|-5.683|
|Maximum invocation median,usecs/call|0.793|0.573|0.563|

Fixed median is+.010usecs/call,+3.952569% versus each image window;lower is better. This observed cost is retained. No throughput is inferred by inverting this timing.28971official invocations,allreturncode0;225negative timer-adjusted vendor medians remain.268invocations lie outside measured windows;6cross a boundary andremain separately timed/overlapped rather than assigned wholly. Every command/stdout/stderr andinvocation row remains raw. Official protocol uses200samples anddefault batch;short per-invocation duration plusquantized/overhead-adjusted timings limits interpretation.

Original-policy network neighbours:

|Service|Before req/s|Fixed-window req/s|After req/s|Before p99 ms|Fixed p99 ms|After p99 ms|
|---|---:|---:|---:|---:|---:|---:|
|http/selected|774.313336|785.121934|790.363398|15.752054|15.350876|15.945498|
|http/peer|782.737416|792.700718|783.136524|15.644802|15.356816|16.416007|
|redis/selected|787.885465|840.644037|820.013845|18.808747|16.056220|17.951860|
|redis-get/selected|780.564539|829.559649|821.297122|18.561082|16.530530|17.668794|

Actual publication/restoration1/1,1trusted/0verified,2policyupdates0(.575652/.091762ms),finaldetach0. Scope record/libmicro;final androllback nginx/Redis cgroups root. Officialbenchmark loop andloader both0. Six missing /proc/*/task/*/children observer messages remain. Shared-host maximum load1 bywindow9.27/8.72/9.77;four-vCPU observed runqueuewait22.159198/21.192530/21.708660s. The host is not selected for quietness;all windows remain.

Folio order remains unknown:tracefs returnsEINVAL atnative probe definition. The component was loaded andthe scoped rule selected,but no per-entry hardware execution witness orlarge-folio participation was established. Consequently this is a source-pinned scoped repair comparison onthe named officialworkload,not evidence that the upstream large-folio regression was reproduced or eliminated. It does not support the upstream full-series79.8%gain,isolatedcausality orwholefilesystem equivalence. Trusted arena compat isolation is not verification or a safety proof. Independent result review completed below.

Fresh independent result review read all28971official stdout/stderr/200sample invocations andall16network latency arrays,recomputed12neighbourwindows andeveryinvocation clock/overlap:exactmatch.225negative and1zero vendor medians remain. Hypothesis about large-folio regression effect is inconclusive;the.010us difference is not isolatedrepair causality. Officialpwrite checks return1024only;nofile-content oracle exists.8000Rediskeys match,HTTPcontinuity/clienterrors0,kernelBUG/Oops/panic/WARNING0. Program6 observed87times withrun_cnt/run_time_ns0,which establishes neither execution nornonexecution. LibMicro actualselfcgroup was notexported whenprobe failed;startup echo0/exec/fork inheritance plusrulecgroup13 is the available scope evidence,while neighboursroot hasactualcgroupfiles. Whole-run hostcontention misses4finalvCPUsamples;71.369001swaitcovers105.561slast-readablespan rather than116.378sfullrun. Single-window snapshots4/4readable asreported. No result-direction rerun.
