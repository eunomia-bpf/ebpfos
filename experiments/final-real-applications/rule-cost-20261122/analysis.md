# Real applications with0,1,16 installed rules

Question: what do the existing nginx/Redis workloads observe while0,1 or16 scoped filemap_get_entry rules are installed?

Jobs1981–1986 each run one frozen60s workload on restored04-isolation Native/AOT, four vCPUs, host affinity0–3 shared with client workers/replica, the retained filemap_get_entry package. Existing defaults are3 rounds,5s wait/hold. Host reader1999 reads completed result.json, host-results.json and timeline.csv. All6 producer workers and reader return0 with CC/LD/AR0/0/0. No image, kernel, Native, application, tool or component compiled.

All6 arms preserve HTTP connection continuity, complete Redis/replica key comparisons and report0 request errors/0 mismatched keys (4,000 checked per arm).0-rule arms have0 transactions;1-rule arms have3,16-rule arms48 each. All102 receipts link and restore1 entry, publication/restoration errors0, actual load tier trusted. The guest's phase events record1 or16 live rules per round. These are installed-rule counts, not a measurement that every request scanned16 predicates or ran the published body; the untimed body witness was disabled for this cohort.

The table uses selected-side completed requests per whole one-second bin: baseline0 uses60 before bins; nonzero rules use only stable live bins (Native1/16:12/11; AOT1/16:12/13). Transition, rollback, before and drain bins remain separate in phases.csv. Phase boundaries are host-received serial events, not exact guest publication timestamps.

|Image|Rules|HTTP completions/bin|Median of HTTP per-bin p99,ms|Redis completions/bin|Median of Redis per-bin p99,ms|
|---|---:|---:|---:|---:|---:|
|Native|0|2891.800|3.914298|3593.600|3.722093|
|Native|1|3250.167|3.4574|3986.250|3.2822|
|Native|16|3257.364|3.4581|3974.000|3.2922|
|AOT|0|2986.333|3.8369|3705.650|3.6006|
|AOT|1|3124.167|3.5862|3797.500|3.4504|
|AOT|16|3061.231|3.7337|3783.000|3.4897|

Full precision values for every application/side/phase are in phases.csv; per-bin p99 medians are not whole-window request p99. Single runs and differing observation windows on a shared host cannot isolate causal rule cost. The measured load1 maxima span8.25–11.01; host vCPU runqueue-delay deltas are unrecorded in all6 arms, preserved blank in results.csv. No lower overhead or improvement is inferred from the nonzero-rule runs' higher throughput. The probe demonstrates carrying the requested rule count with these finite real-application outcomes, leaving dynamic body/selection and broader guarantees to separate witness cohorts. All raw timelines and worker observations remain at the result paths.
