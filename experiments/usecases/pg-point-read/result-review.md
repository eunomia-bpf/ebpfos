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
