# AOT retirement boot5, failed HTTP continuity (RQ2/RQ4/RQ5)

Job1414 returns1 because all eight HTTP workers fail the existing
continuity contract,selected4/peer4. This remains a failed whole workload.
The guest itself completes11segments/10updates,10 valid libbpf builds with
ELF checks,and pgbench/build-loop/pg-check/loader return0. Redis8000keys
have0 mismatches. Kernel OOM kills,panic and invalid-opcode observations0.
No failure is promoted to a pass from successful rollback or reader1504.

|Observation|Result|
|---|---:|
|Programs trusted/verified|842/0|
|Entry/table publication and restoration|800/36,errors0/0|
|Fresh holder FD matches|842|
|Known address-reference rows covered/open|284/0|
|Paired post-loader callbacks|150|
|Write-PID/time-correlated callbacks|28|
|Observed released-text dispatches in those callbacks|0|
|Successful build/ELF checks|10|
|HTTP continuity failures|8|

HTTP errors occur3597.689–3599.880s after workload start.
The old shared failure condition does not identify status,body,close flag
or socket separately. Its raw successful prefix count is retained in the
summary/worker data,but the exception bypassed per-request timestamp
writing. Original zero HTTP segment samples therefore mean missing
fine-grained data,not no traffic. The source/timing inference concerning
nginx's default connection lifetime is recorded in aot-held-1413; it is not
a confirmed response predicate. Existing benchmark settings are unchanged.
The running host process predates the prefix-retention fix and was not
hot-patched or restarted. No numerical performance claim uses this run.

Callback code owner158 remains held;0 released-text dispatches is bounded
to the recorded150 callback triples. Complete escape IR census,
constructor/work pointer joins,physical reclamation and system-wide dispatch
history remain open. Separate memory observations: JIT24413052B,
program memlock14872576B,maps6415880B,
holder startup RSS15032320B. They are not summed
as incremental physical retention cost. All original inputs,archive/serial
and failures remain. Image CC/LD/AR0/0/0; no image/kernel/Native build.
