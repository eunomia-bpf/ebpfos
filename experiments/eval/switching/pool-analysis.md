# Switch the existing memory policy while pools run

Three compiled guests make 36 loaded requests: 3 initial publications and
33 changes between the original and revised full-source memory bodies.
Ordinary true-retarget medians are 1.672/3.464 ms (11 changes per run), with
maxima 4.062/8.022 ms. The separate counted run has median 2.054 ms and maximum
18.577 ms. Initial publications take 1.406–11.737 ms. These include transport,
publication and grace waits, not just stopped-CPU time; verification/loading
is recorded separately. [Every request](pool-requests.csv), [loads](pool-loads.csv).

Only 13 of the 36 requests intersect a measured concurrent pool update loop:
4/4 in the ordinary guests and 5 in the counted guest. The finite eight-case
worker can finish its timed work before later requests. Other requests must
not be credited with pool-loop overlap; some can overlap allocation, COW,
fault probes or work outside these recorded intervals. A process retains its
current pool during its loop and completes all data/COW/access checks after
these switches. No persistent pool spans the separate fixed-version jobs.
[Measured overlap](pool-overlap.csv), [all case intervals](../usefulness/pool-cases.csv).

The generic heartbeat records ordinary maximum gaps of 5.946/23.355 ms in
switch-overlapping intervals, versus 15.997/133.144 ms outside switches;
native maxima are 19.900/25.008 ms. The counted guest's switch-overlap maximum
is 86.443 ms. These sparse scheduler observations do not establish a
per-update disruption bound or assign the gaps causally to switching. The
pool records one total duration per loop, not update-level latency samples.
[Heartbeat observations](pool-heartbeat.csv).

All six compiled entry-byte observations match, including native restoration
after termination of a sleeping workload. Three fresh pool commands then pass
393,216 updates, 48 COW checks and 126 access probes. They allocate new pools;
this is code restoration followed by working normal callers, not an inverse
for old VMA layout or proof that every in-flight frame has drained. Old graphs
remain retained. Earlier persistent-allocation and after-refusal ordering
experiments remain [separate evidence](sodium-analysis.md).

Raw: `results/ev-eval-20261016-27/`, six successful real KVM guests.
[Setup](../overhead/pool-analysis.md), [safety limits](../safety/pool-analysis.md).
