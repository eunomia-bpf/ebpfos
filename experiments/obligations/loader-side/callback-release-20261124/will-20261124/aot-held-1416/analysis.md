# Seventh AOT retirement boot, guest build OOM (RQ2/RQ4/RQ5)

Job1416 runs21:48:05–22:46:52,returns2 and remains a failed whole workload.
The host HTTP continuity/Redis workload passes with0 continuity failures,
8000keys and0 mismatches. Six libbpf builds pass ELF validation; the seventh
returns2 after kernel OOM kills cc1 PID17835. pgbench/pg-check/loader return0,
build-loop returns2. Host success does not override the guest failure.

|Observation|Result|
|---|---:|
|Programs trusted/verified|842/0|
|Entries/tables published and restored|800/36,errors0/0|
|Completed segments/updates|11/10|
|Fresh held-program FD matches|842|
|Known address-reference rows covered/open|284/0|
|Paired post-loader callbacks|100|
|Write-PID/time-correlated callbacks|3|
|Observed released-text dispatches in that population|0|
|Valid builds/failed build|6/1|
|Guest OOM kills/HTTP continuity failures|1/0|

Holder11124 keeps all842 programs,including callback owner158. Reader1519
returns0 independently of workload failure. JIT24,413,052B,program memlock
14,872,576B,referenced maps6,415,880B and holder startup RSS15,032,320B
remain separate observations. The same complete-IR census,pointer-join,
physical reclamation and system-wide trace limits apply. Zero dispatches
is bounded to the100 observed callback triples,not a system-wide guarantee.
All archive/serial/kernel/build data and per-request streams are retained.

This is the first completed retirement run using the host prefix-retention
fix; it changes retained failure data only. The host passes,so no response
failure predicate is inferred from this run. The original2GiB/4vCPU and
11x30s/10update settings remain unchanged. Functional contention precludes
performance conclusions. Image CC/LD/AR0/0/0; no image/kernel/Native build.

Seven AOT retirement boots now total765paired callbacks and72 correlations,
with3 whole workloads passing and4 failing. The two OOM failures and the
three HTTP-failed runs overlap at1413; they are not five distinct failed
boots. Native boots and mixed-tier publications remain separate cohorts.
