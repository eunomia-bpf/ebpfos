# Publish while files and unlinked descriptors stay live

Three compiled guests make 36 loaded requests: 3 initial publications and
33 changes between independently loaded copies of the four unchanged filesystem
bodies. All 36 overlap at least one worker's file-creation loop and an unlinked
file held open. Interval matching is per guest's monotonic clock, using recorded
worker begin/end and descriptor lifetime; it is not inferred from successful
process exit. An open descriptor's interval contains the entire request for
35 of 36 requests, including all 24 ordinary requests. Counted loaded-switch-6
only intersects such intervals and gets no full-request lifetime credit.
Retained-file data/inode/link-count checks pass. [Every overlap](inode-overlap.csv),
[worker lifetimes](../safety/inode-workers.csv).

Ordinary true-retarget medians are 3.341/2.636 ms, with maxima 8.069/4.007 ms,
11 changes each. Initial publications take 3.936/1.488 ms. The separate counted
run has a 22.868 ms true-retarget median and 301.255 ms maximum; its initial
publication is 18.774 ms. Counts, shared-host variation and ordinary timing
must stay separate. These durations include transport, publication and grace
waits, not stopped-CPU time alone. Verification/load is separately recorded.
[Requests](inode-requests.csv), [load times](inode-loads.csv).

The ordinary heartbeat's switch-overlap maximum gaps are 4.619/6.891 ms; outside
switches they reach 16.000/634.908 ms, while native maxima are 15.999/478.279 ms.
The counted guest reaches 194.000 ms in switch-overlapping intervals and
374.099 ms outside; its native control reaches 355.814 ms. Sparse heartbeat
observations and worker-total timers do not establish an operation-level tail
bound, absence of short disruption or a causal switch penalty.
[All heartbeat observations](inode-heartbeat.csv).

After deliberate termination of a sleeping workload, native code is restored
and fresh filesystem work passes: 61,440 creations across 12 mount/unmount
cases. All 24 selected-entry byte checks match, including restoration.
Those fresh files are separate objects from the concurrent workers' held files;
this does not establish state migration, an inverse for arbitrary effects,
whole-call epochs or physical code retirement. Old graphs remain retained.
[Safety scope](../safety/inode-analysis.md).

Raw: `results/ev-eval-20261016-28/`, six real KVM guests.
[Image, source and timing method](../overhead/inode-analysis.md).
