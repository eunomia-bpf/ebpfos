# Case4 mixed HTTP request classes, unique cohort2303

RQ2/RQ7:the retained component serves exact immutable GET / in the kernel while other.dat delegates to the same nginx. The rule and primary-source rationale were committed in case4-plan-20261128.md before this cohort. No component or image was rebuilt. Native2GiB/fourvCPU/host0--3,nginx1.27.0,wrk4.2.0,5s warmup/30s measurement;each concurrent class uses2threads/16connections,total4/32. Selected file4096B;other file8192B.

|pair|selected control req/s|selected candidate|difference|other control req/s|other candidate|difference|
|---:|---:|---:|---:|---:|---:|---:|
|0|19606.99|75738.55|56131.56|19592.37|31944.82|12352.45|
|1|19762.56|78378.66|58616.10|19789.85|32439.50|12649.65|
|2|20248.99|75375.49|55126.50|19546.63|32192.54|12645.91|
|3|19654.23|80748.75|61094.52|19954.43|31707.30|11752.87|
|4|20295.43|82507.75|62212.32|20012.32|32778.53|12766.21|

All ten arms completed and passed the original integrity/publication/restoration/lifecycle outcomes. Median paired selected gain+58616.10req/s;paired percent median+296.601756%;selected p99 median difference-1.000ms. KEEP by the prewritten rule. Other-class median throughput difference+12645.91req/s,p99 difference-0.070ms;the individual p99 differences are-0.070/+1.330/-0.240/+0.100/-0.480ms. This is coexistence under the fixed two-class load,not an independent acceleration of arbitrary files.

All five candidate loads trusted2/verified0,publish/restore2/2,error0. Every arm keeps identical nginx PIDs through withdrawal and both files match fresh HTTP byte oracles after withdrawal;then all nginx PIDs and tracked sockets drain to0. All wrk error arrays empty and dmesg warning/BUG/Oops/panic headers0. Timed bodies were not checked individually. Existing ordinary/site findings from2157/2160 remain report-only;no complete safety proof is inferred.

Kernel queued selected replies exceed completed wrk requests by15 or16 per candidate because final unread replies remain across measurement boundaries. Keep both counts in arms.csv;the stored fast_path_share>1 is not a literal fraction. The other URI permanently delegates each connection;this does not test arbitrary request alternation after delegation,mutable-file invalidation,TLS or HTTP2. Gains follow a native kernel-server mechanism with existing eBPF counterexamples,not new caching novelty. No universal causal speedup or statistical confidence claim follows from five pairs.

Host load1 spans3.51--13.73;all per-arm runqueue and sampling endpoint limits are retained. No outlier exclusion,quiet-host gate,tuning,retry or cohort repeat. raw.tar.gz retains the full original directory;request/receipt/resources and worker log identify the actual2303 trial. Paper/design/six numbers unchanged.

Configuration provenance: `configuration.json.gz` preserves 1 original submitted command and resource snapshots from this directory. Each entry identifies its original request and retained raw-store location. These are request configurations; the receipts and analysis above provide execution outcomes. No command was rerun to package these snapshots.
