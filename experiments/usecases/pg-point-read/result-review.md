# Cohort3155 result review

Fresh independent read-only review recomputed both transaction-log
populations, percentiles and raw four-CPU CAL/RES endpoints. All cohort.csv
and analysis.md metrics match; no blocking discrepancy. Completed rows are
1299336/1368489, failed0/0, malformed0/0. TPS−0.007956%,p50+37.078652%,
p99−19.138401%,CAL+RES/transaction−60.457863%.

Run status: valid for the bounded descriptive comparison.
Hypothesis: mixed; fewer measured IPIs and lower p99, no throughput gain,
worse median latency.
Research value: supporting RQ7 evidence.
Paper impact: this workload/policy boundary, not a necessary thesis challenge.

Actual load is0verified/1trusted, published/restored1/1 and errors0/0.
Source-accounting verified labels are not actual execution; trusted compat
isolation is not verification. Six server cgroups match; selection remains
current/waker context. Receipt restoration is code selection, not a universal
safety proof or post-rollback timing result. Direct body hit counts are absent.

Retain30.06/31.68s marker spans, official pgbench TPS, warmup243004/142438
transactions and all-guest interrupt scope. Fixed order/shared guest and host
contention (load1max14.21,aggregate wait80145.639379ms over78.189722933s)
limit causality/significance. No kernel/server WARNING,BUG,Oops,panic or
PostgreSQL FATAL/PANIC found in retained logs.

Scope and growth are reasonable:7 C additions and the existing reuse
adapter; no fixture/test bloat. No repeated cohort is requested by this review.

## Cohort3161

Fresh independent read-only reparse found no blocking discrepancy.
All2096781/2419274latency rows match,failed/malformed0/0; CAL235328/81271,
RES27/31. TPS+15.559240%,p50−8.029197%,p99−21.380244%,
IPI/transaction−70.060412% versus this cohort's Native. Exact rates match
cohort.csv. Actual0verified/1trusted,published/restored1/1,errors0.
Both guest spans30.02s. Four pinned vCPUs/2048MiB/frozen Native confirmed;
six server cgroups match. No retained kernel/serial/server/controller error
headers. Trusted isolation is not verification; per-body hit counts and a
post-rollback performance window are absent.

Run: valid descriptive comparison. Hypothesis: supported for this cohort's
observed application improvement. Value: supporting evidence. Interpret
3155's original mixed result unchanged. Host contention differs sharply,
so use each matched Native baseline and do not rank policies by cross-cohort
raw TPS. Fixed order/shared guest/all-guest interrupt limitations remain.
No new experiment is requested.

## Service transfer3184/3185 and neighbour3186

Fresh independent read-only review directly reparsed all10rows: Redis CSV/
commandstats,wrk completion/latency/error output,PG transaction logs and all
four-CPU CAL/RES snapshots. Exact metrics match services.csv; all request
counts and errors agree. Redis flush OK both arms;clients root and recorded
server cgroups correct. Actual0verified/1trusted,16JIT bytes,published/
restored1/1,all loading/binding/publication/restoration errors0 in every run.
No corresponding captured kernel/serial/controller/client error headers.

3184: valid descriptive comparison; gain-transfer hypothesis contradicted
for SET/GET; supporting workload-boundary evidence. Throughput−14.107888%/
−43.048747%,both latency percentiles worsen; CAL reductions are offset by
large RES increases.
3185: valid; gain-transfer hypothesis contradicted for this HTTP load;
supporting boundary evidence. Throughput−15.474034%,p50/p99 worsen.
3186: valid;mixed neighbour hypothesis; supporting interference evidence.
PG/nginx throughput+9.724998%/+10.728106%,but unselected nginx p99+28.146417%.
Joint IPI total247864→255142 increases; per-service denominator normalization
does not supply service-origin counts or a total-reduction claim.

Host contention differs sharply from PG3161. Keep matched Native controls,
fixed-order/shared-state limits and all negative rows. Startup nginx
cgroup snapshot3versus neighbour5processes is not a complete timed worker
census. Trusted isolation is not verification; no per-body hit count or
post-rollback performance window exists. Prior PG3161 numbers stand unchanged.
No additional experiment is requested by this review.
