# Fourth AOT retirement boot, failed whole workload (RQ2/RQ4/RQ5)

Job1413 runs20:13:19–21:27:32 and returns1. It remains a failed workload.
All11 segments and10 updates complete;842trusted programs publish/restore
800entries and36tables with zero transaction errors. Reader1490 returns0,
which does not replace the application or guest failure.

|Observation|Result|
|---|---:|
|Fresh held-program FD matches|842|
|Known escaped-address reference rows covered/open|284/0|
|Paired post-loader callbacks|103|
|Write-PID/time-correlated callbacks|12|
|Observed released-text dispatches in that population|0|
|Successful libbpf builds/ELF checks|4|
|Failed build/guest OOM kill|1/1|
|HTTP continuity failures,selected/peer|4/4|
|Successful HTTP prefix requests before failure|2,501,713|
|Redis keys/mismatches|8000/0|
|pgbench/pg-check returns|0/0|

Guest kernel.log names cc1 PID29134 as the OOM victim. The fifth build
returns2 and lacks ELF validation; segment-build-loop.rc is2. The host
independently reports eight HTTP continuity failures and its passed flag is
false. Neither failure is hidden by successful rollback or reader status.

The HTTP errors occur3599.745–3603.476s after the recorded workload start.
The frozen nginx config sets keepalive_timeout3600 and keepalive_requests
100000000 but leaves keepalive_time unspecified. The [nginx documentation](https://nginx.org/en/docs/http/ngx_http_core_module.html#keepalive_time)
gives its default as1h and describes closing after the next request. The
failure timing is consistent with that lifetime limit; this is an inference,
not a captured response predicate. Status/body/close/socket reasons were
combined in the old exception and remain unrecorded. No setting is changed.

The old worker wrote per-request timestamp files only on normal exit.
Its failures retain bucket durations and request counts but lose timestamp
prefixes,so original segments.csv reports zero HTTP samples. This is missing
fine-grained data,not zero actual traffic. The host-only fix retains completed
timestamps even on failure and records which existing HTTP condition failed.
Existing failure verdicts,request flow and benchmark definitions/settings
are unchanged. Control1494 was stopped after an incompletely configured mock
caused abnormal memory use; the raw failed control remains. Corrected control
1496 uses a2GiB address-space bound and passes the existing node in3.845s,
including one completed request retained before a response-close failure.
The already-running1414/1415 host processes keep their original code.

Callback owner158 remains held. JIT24,413,052B,program memlock14,872,576B,
map memlock6,415,880B and holder startup RSS15,130,624B are separate fields.
Zero released-text dispatches is scoped to103 observed callback triples;
constructor-pointer joins,complete escape census,physical reclamation and
system-wide dispatch history remain open. Functional contention,including
control1494,precludes timing claims. Full guest/raw failure data is retained.
Image CC/LD/AR0/0/0; no kernel/image/Native rebuild or guest setting change.

Four AOT retirement boots now total415 paired callbacks and18 correlations,
with3 whole workloads passing and1 failing. Native failures remain separate.
