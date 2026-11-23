# Current-component PostgreSQL arm

Question: can the saved process-bound throughput arm start and finish on the final isolation image after regenerating its required component from that image's retained IR?

Preparation1980 replaces only the specialized `sk_alloc` component through the existing producer. Native2023 and AOT2030 each use three boots,10s warmup,30s measurement and6144MiB guest, with the unchanged saved throughput configuration. Reader2033 consumes their raw results. Kernel c6426300d8, Native, AOT, tools and PostgreSQL remain the kept builds.

|Image|Measured TPS, three boots|Median TPS|Published/restored entries|Actual load tier|
|---|---|---:|---|---|
|Native|1414.718661;1207.107806;1703.980046|1414.718661|1/1 each boot|trusted|
|AOT|1718.222051;1642.116313;1669.156579|1669.156579|1/1 each boot|trusted|

All six windows last the full30s, all publication/restoration errors are0, and each receipt records verified0/trusted1. Producer workers2023/2030 and reader2033 each contain CC/LD/AR0/0/0. CLI previews returned0. [throughput.csv](throughput.csv) retains each observation and its raw path; [jobs.csv](jobs.csv) retains completed worker outcomes.

The original six failed bound windows remain in [the first cohort](../final-20261122/analysis.md). Native2023 starts after component replacement. AOT2024's three additional attempts time out the runner's 90s readiness poll while the loader still starts the server. The corrected runner waits for the existing loader process or the PostgreSQL socket, within the unchanged600s guest limit; AOT2030 then completes all windows. This repairs startup coordination, with the same workload, warmup and measurement duration.

The machine-arm medians1417.976713 Native and1521.628549 AOT come from earlier, separate shared-host windows. These observations support successful bound application execution, not a paired causal speedup. This saved arm specializes `sk_alloc` on the socket allocation path; it does not measure page-cache allocation policy or every PostgreSQL allocation. Wine and the debugging arm remain unexecuted. The finite mapping-scope observations remain in the first cohort.
