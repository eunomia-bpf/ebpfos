# Sixth Native retirement boot, failed workload with retained HTTP prefixes (RQ2/RQ4/RQ5)

Job1358 runs21:48:04–23:02:04 and returns1. One valid libbpf build passes
ELF validation; the second returns2 after guest OOM kills cc1 PID9189.
pgbench/pg-check/loader return0. Host HTTP continuity fails8 workers,while
Redis8000keys have0 mismatches. The entire boot remains failed; reader1528
return0 does not erase either failure.

|Observation|Result|
|---|---:|
|Programs trusted/verified|842/0|
|Entries/tables published and restored|800/36,errors0/0|
|Segments/updates|11/10|
|Fresh holder FD matches|842|
|Known escaped-address reference rows covered/open|284/0|
|Paired callbacks/write-PID-time correlations|102/1|
|Observed released-text dispatches in that population|0|
|Valid builds/failed build|1/1|
|Guest OOM kills/HTTP continuity failures|1/8|
|Retained successful HTTP timestamp pairs|3729427|

Every failed HTTP response is status200,body4096B exactlymatching the
expected payload,and the same X-CS2-Connection value. Its will_close flag
is true,and the client socket is no longer the original socket. These
captured predicates identify closure,not changed content or connection-ID
substitution. Failures occur3598.960–3599.192s after the window start.
The one-hour server-lifetime inference remains documented in aot-held-1413;
no nginx limit,benchmark condition or failure verdict is changed.

The prefix-retention fix now keeps3729427 timestamp pairs. They match the
sum of successful-prefix requests. Full raw timestamps remain at the original
raw path; their failure flags and counts are retained here. This establishes
the data-preservation behavior on a real failing guest co-run,not just the
host fixture. No lost-prefix zero is substituted for observed traffic.

Callback ownership stays held;0 released-text dispatches is bounded to the
captured102 callback triples. Complete escape IR census,constructor pointer
join,physical reclamation and system-wide dispatch history remain open.
Separate memory observations: JIT24425202B,program memlock
14872576B,maps6415880B,
holder startup RSS15028224B. No incremental sum
is inferred. Functional contention precludes performance conclusions.
All raw failures/archives remain. Image CC/LD/AR0/0/0; no image/kernel/Native
build or benchmark setting change.

Native six-boot totals are646 paired callbacks and26 write-time
correlations,with2 whole workloads passing and4 failing. Mixed-tier1386
remains outside this all-trusted cohort.
