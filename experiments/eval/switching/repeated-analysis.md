# Repeated switching of the current 185-entry set

Raw: `results/ev-eval-20261016-02/`. The three ordinary compiled guests in
`repeated/` each switch the same 185 installed entries twelve times under
BusyBox load. [Every timed request](repeated-requests.csv), [periodic-task
gaps](repeated-disruption.csv). Separate counter, prefix-observer, reservoir
and identical-code control groups remain labeled.

The ordinary guest medians are **5.86, 11.55 and 11.05 ms**; their combined
range is **2.42–24.00 ms**. Valid requests succeed, stale versions refuse, and
all 185 native entry prefixes restore after the injected workload failure.
The measured interval remains request-map update, kernel publication and
response readback, excluding component loading and later byte inspection.
It does not isolate pure patch-store or quiescence time. This is a new
185-entry cohort, not a causal latency comparison with the earlier 184-entry
experiment.

The periodic task requests 1-ms deadlines but has about 4-ms median actual
gaps even in native guests. The CSV separates intervals that overlap measured
publication from intervals outside it, retaining every maximum and sampled
p99. Scheduling delay on this shared KVM host prevents turning overlap into
causal disruption or a hard latency bound. Concurrent BusyBox work completes
and every fixed-work output matches native. Application checks observe no
lost work; arbitrary sleeping frames, NMI publication, layout migration and
physical old-code retirement remain unestablished.
