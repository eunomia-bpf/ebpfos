# Plan review

Read-only review, 2026-12-01: executable, no scientific blocker.

Use TCP loopback and SELECT-only warmup as well as measurement. Existing
PostgreSQL defaults use Unix sockets and write transactions. Enter the server
cgroup before pg_ctl so postmaster and backends inherit it; placing only the
client there would not establish server scope. Keep transaction logs and
report failures separately. Compute p50 and p99 from the same latency column.

The existing host PMU observer is cycles:Gk, not CPU-clock, and no canonical
perf binary was found during preparation. Existing QMP RIP snapshots are an
acceptable diagnostic. Report samples/transaction and shares, preserving raw
samples and actual observed window. They are not calls or execution time.
The profile includes both client and server kernel work; confirm server-side
reachability before selecting a scoped replacement. Low counts and tied ranks
remain uncertain. Keep final timings uninstrumented; no extra trace path or
baseline is required. Results apply to this workload and actual loaded tier.
