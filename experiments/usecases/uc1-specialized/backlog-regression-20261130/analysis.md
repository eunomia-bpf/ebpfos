# Pin an upstream socket-backlog fix to one workload

RQ2/RQ3/RQ7: can an actual upstream regression fix be used by one running workload while neighbours retain the frozen image, and what does each workload observe? Coordinator13:30UTC task1. This comparison adds a real post-baseline repair to the earlier semantic preemption change;it does not replay any earlier cohort.

Chosen upstream commit c4e4056b21355356f6a95bcdf03a850edd9f49e7 (2026-11-05), net: count last skb of each sk_backlog pass in __release_sock(). It postdates v7.1.8's2026-08-09 tag. Its named workload is Neper tcp_stream -6 -T1 -F500 on2-core CortexA53/PREEMPT_NONE;it reports >100006892ns without schedule and repeated1-skb backlog passes,with293/275 latency-warning hits before and0/0after on two hosts. It also names super_netperf as its no-regression workload. These are upstream observations,not our result.

The frozen complete __release_sock body differs from the fixed complete body only in that upstream do-while/last-skb counter repair. Compile the full upstream function through existing tools/eval/composition/source.py,against frozen net/core/sock.c headers,then package/bind with that producer. No kernel/image build,new hook or tuning.

One4-vCPU/2048MiB guest runs official Neper tcp_stream with1thread/500flows across three30s image/fixed/image windows. Both endpoints belong to/regression;nginx/Redis neighbours remain root. Existing network.py segmented publication and client sampling provide window boundaries and neighbour throughput/p99. Official Neper interval CSV provides byte counters and guest-monotonic timestamps for its window throughput. Keep traffic running across publication/rollback. Report every window,load/bind/restore error,client error,host observation and actual metric,without a result-selection rule.

Frozen image has PREEMPT_LAZY and IPv4,not the original report's PREEMPT_NONE/IPv6/ARM platform. We therefore test the actual fix under the runnable frozen workload and report whether its performance changes;we do not claim original100ms stall reproduction or its elimination. A gain,same performance or cost bounds this workload/configuration. Missing engagement or incomplete traffic leaves the relevant conclusion open. Shared-host variation and native-versus-eBPF substitution limit causal attribution.

Neper c1419ebdd26ab934e2391da6a89c7323adb4b4fb is built with its original make target tcp_stream,in the one canonical appstore/_build/neper;no clone,second kernel or private pipeline. Host dry runs precede producer and guest jobs. Protocol/setup dependencies stay within this one comparison. Plan review pending;no guest run yet.

Primary source: https://github.com/torvalds/linux/commit/c4e4056b21355356f6a95bcdf03a850edd9f49e7 ;official workload https://github.com/google/neper . Discovery responses and selected commit/patch stay compressed under tree/raw/upstream-regression-20261130.
