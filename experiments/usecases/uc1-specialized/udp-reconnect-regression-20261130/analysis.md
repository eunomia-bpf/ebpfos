# Scoped UDP reconnect repair

Coordinator14:30UTC item3,RQ2/RQ3/RQ7:a second post-v7.1.8 regression repair,in networking rather than ext4,while neighbouring services keep the image. Upstream [5fd0783b99d4af98f65cd58b56ec203d1d426104](https://github.com/torvalds/linux/commit/5fd0783b99d4af98f65cd58b56ec203d1d426104) repairs udp_lib_hash4:a connected socket reconnecting to a new peer must move its four-tuple hash entry. Old code returns whenever already hashed. Upstream500socket benchmark reports522553pps before/2055078after;these are upstream observations,not ours. FrozenNative has oldearlyreturn and!CONFIG_BASE_SMALL,so hash4 path is built. No kernel/image/Native/configchange.

Take completefixedfunction through existing sourceproducer against frozen net/ipv4/udp.c. No lookupheuristic,newhook orverifierchange. Trusted arena compat provides isolation,not verification;actualtier/errors accompanyresults.

Reuse the [author-published benchmark](https://github.com/shardulsdk-mpiric/linux/blob/eb25ff37449b900473f2c1562e5271ccf4ae9f9f/tools/testing/selftests/net/udp_hash4_bench.c),singleoriginalCfile builtstatically in canonicalappbase. Command:udp-hash4-bench buggy500200000. Creates500specific-address/port reuseportsockets,connects todecoy/disconnects/connects torealpeer,andtimes20000064B sendattempts toonevictim. Receivequeue deliberatelynotdrained;reportedpps measures offered send/lookup cost including intendeddrops,not successfuldelivery throughput. ENOBUFS toleratedbyofficialcode;otherstderr/sendbreak diagnosticsremain. No customsubstitutebenchmark orsecondkerneltree.

One4-vCPU/2GiB boot,three30s image/fixed/image windows,officialinvocations continuously in/udp-hash4. nginx/Redis remainroot/image;report allwindowthroughput/p99/errors beside officialinvocationpps/elapsed. Eachinvocation recreates/tearsdown sockets. Fix acts atconnecttime andcorrectedhashstate survives rollback untilclose. Only fullinvocations whollyinside one window are assigned;crossing/outside keepcomplete timing/overlap separately. Allstdout/stderr/returncodes remain. Matchedimage+samebuggyprotocol is necessary;upstreamhealthycontrol isalreadyexplained anddoesnotadd competingbaseline.

Gain,cost,flat ormixed allreported. Strongeffect couldaddpracticalrepair evidence beyondext4 inconclusivetiming. Missingexecution/effect leavesattributionopen. Singlecohort/adjacentwindows/sharedhost/NativevsBPF limitcausality;noabstractkernelsafety/allUDPclaim. Hostdryrun beforeproducer/guest;finiteofficialbenchmark preflight confirmscommand/protocol/scope/publication. At that checkpoint planreview precededguest;completedcohortbelow.

Fresh plan review confirmedpost-v7.1.8date09-22,frozenactivehash4 path andNativeudp4_hash4 directjump tothisroot. Reconnectscope andfullinvocationwindowassignment hold. Metric is officialreported send-attemptpps:ENOBUFS is uncounted,andother senderrors break early yetreportdeclared200000/elapsed andrc0. Nonemptydiagnosticstderr therefore stays besideeachinvocation;rc0 alone is not proof of200000actualsends/lookups. No new baseline. The same benchmarkloop/segmentedcontroller andresultreader now support bothofficialworkloads;UDPcontext exports actualselfcgroup. Hostpycompile andgeneratedpreflightlaunchdryrun0.

Preparation3008 returned0 andstagedstaticofficialbinary;producer3009 returned0/1udp_lib_hash4entrywithpackage. Actualadapterfollowupreview confirmed generatedscope/publisher/controller/context-before-ready,officialCLI/staging,complete-subprocess clockassignment andvendorpps parsing;noimplementationblocker. summary.errors countsnonzeroreturncodes only,not absenceofstderr orprematurevendorbreak;allstderr remains. Hostdryrun refreshed0beforeguest.

FiniteKVMpreflight3012 returned0. Officialreportedpps image/fixed/image205673.5/668581/201920,contained2/6/2. Totalinvocations15,nonzeroexit0,nonemptystderr0. Actualcontext/udp-hash4;1trusted0verified,publishrestore1/1/errors0,loop0/controller0. Allneighbourpreflightnumbers inCSV;these are setup,not cohort.


## Cohort3015:all observed windows

One KVM4-vCPU/2GiB boot,three30second image/fixed/image windows,originalbuggy500200000 command. Source5fd0783b99d4af98f65cd58b56ec203d1d426104.

|Metric|Image before|Scoped fixed|Image after|
|---|---:|---:|---:|
|Median official reported send-attempt pps|123555|608958.5|171212|
|Fully contained invocations|13|72|24|
|Minimum invocation reported pps|62240|423508|124748|
|Maximum invocation reported pps|225237|744115|210448|

Fixed/image descriptive ratios4.928643x and3.556751x (+392.864311%/+255.675128%).113invocations,allrc0/stderr-empty.109fullycontained and4partial/crossing(inv0/14/87/112)separate;nonewhollyoutside. Officialreportedattempts,notdeliveredpackets orconfirmedlookups;ENOBUFSuncounted/receiverdeliberatelynotdrained. No all-packet-successclaimfromrc0.

Original-policy neighbours:

|Service|Before req/s|Fixed-window req/s|After req/s|Before p99 ms|Fixed p99 ms|After p99 ms|
|---|---:|---:|---:|---:|---:|---:|
|http/selected|754.539539|909.522197|943.752889|18.683994|14.950468|13.027698|
|http/peer|833.765521|913.921499|974.132894|17.597733|14.797125|12.602899|
|redis/selected|536.458719|893.691379|929.286220|33.019201|20.934891|20.393280|
|redis-get/selected|544.632562|887.692332|937.045615|32.308106|20.723107|19.893010|

Neighbours improve versusfirstimage buthave lowerthroughput/higherp99 versuslastimage;all comparisons remain. Actualbenchmarkcontext/udp-hash4,neighboursroot;1trusted0verified,publishrestore1/1/errors0,updates3.165147/1.137474ms/detach0. Six/proc/childrenmissing diagnostics andtail-before-log-exists retained;logsubsequentlyappears/isfollowed. Native/BPF/sharedhost/singlecohort limitcausality;nohardwareentrywitness orUDPdelivery-contentoracle. Arena compat isolation is not verification.

Hostmaxload1bywindow8.41/8.61/8.00;4-vCPU observedrunqueuewait44.022543/19.023994/20.422555s. Whole-runcontention lacks4finalsamples;97.590686swaitcoverslast-readable104.543166s,not full105.355044s. Firstimage hasmorewait,so neitherrawratio issolelyattributed torepair. Raw:results/udp-reconnect-regression-20261130/applications/cohort,allstdout/stderr/monotonicintervals/overlaps/latencyarraysretained.

Freshindependentresultreview recomputed113officialoutputs and16neighbourarrays(312794observations):allnumbers/clockassignmentsmatch.8000Rediskeys/HTTPcontinuity/clienterrors0;20339latecompletionsretained,kernelBUG/Oops/panic/WARNING0.93programobservations,82withid5,allrunstats0 prove neitherexecution nornonexecution. Supporting descriptiveevidence for scopedrepairuse;noextra baseline orresult-directionrerun.
