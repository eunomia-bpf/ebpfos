# All trial requests intersect live application work, with unchanged controls

Nine KVM guests start four persistent workers before the trial sequence and
stop them only after native restoration. Six compiled guests issue 96 retargets
and 96 selections of the already-active copy. All 192 intersect update blocks
and all four stream lifetimes; 149 intersect update blocks on every worker CPU.
Three native guests supply 96 scheduling markers, not binding requests.
[Every request and intersection](stream-requests.csv), [request summaries](stream-request-summary.csv).

| Ordinary guest | Retarget median / maximum | Unchanged median / maximum |
|---|---:|---:|
| Original copies repeat-00 | 1.558 / 80.681 ms | 22.806 / 1,075.203 us |
| Original copies repeat-01 | 1.481 / 4.933 ms | 9.860 / 49.071 us |
| Policy repeat-00 | 1.620 / 4.647 ms | 11.155 / 301.856 us |
| Policy repeat-01 | 3.952 / 29.097 ms | 11.745 / 518.102 us |

These controller durations include request map update, program test run, result
read and one journal flush. They do not isolate the instruction-publication
point. Native markers omit that transport and cannot be called zero-cost kernel
switches. The counted and locked controls retain their own times in the CSV.

All update pairs are timed, with interrupts and scheduling delays included.
The largest ordinary unchanged-copy pair is 175.087 ms, versus ordinary native
maxima up to 17.558 ms. The same long operation intersects multiple trial
requests, including both request kinds; it is not multiple independent pauses.
Retained pair records intersect all 96 retargets but only 92 of 96 unchanged
requests. The systematic last-pair sample is sparse around short requests.
[Complete-stream maxima/endpoints](stream-worker-latency.csv),
[sample counts and distributions](stream-sample-latency.csv).
This observes delay under updates, not a causal switch-only pause or future bound.

Six live native-restoration requests take 128.682–143.247 ms. All intersect
update blocks on all four CPUs; request latency is not a stopped-work duration.
After their completion, the same worker PIDs/allocations complete at least
459,200 further updates before STOP. [Restored-code work](../safety/stream-restored-work.csv).
Twelve faulty admissions occur during streaming, followed by measured work
before the next retarget. [Admission/work ordering](../safety/stream-refusals.csv),
[per-worker completions](../safety/stream-refusal-work.csv).
No forced executing-body fault, complete frame-drain, physical reclamation or
general state inverse is established.
Raw: `results/ev-eval-20261016-33/`. [Method](../overhead/stream-analysis.md).
