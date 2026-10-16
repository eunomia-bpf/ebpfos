# Packet delivery during real and unchanged-selection requests

The previous serial experiment recorded only case means. This follow-up
records every packet's start and validated completion, and the interval from
the preceding completion (the first starts at case entry). That delivery
interval includes a pause before the next write starts; round-trip timers
alone would omit it. Inter-case logging and the short tail after the last
completion remain outside the interval series. Both measures and preceding
gaps remain in [every packet](packet-events.csv).

Two repetitions each run native Linux, real retargets and an unchanged-selection
control, with the order reversed in the second repetition. Each compiled guest
loads the same four unchanged driver bodies as EV24. Its serial worker keeps
one descriptor open while 12 requests run. The retarget arm first publishes
from native and then alternates the two copies; the unchanged arm first
publishes copy2 then requests copy2 eleven times. These are genuine requests
through the same compiled manager and transport, with no target change in
the unchanged case. It is not a measurement of full publication work.
Later fixed-work versions and restoration still change bindings in both arms.

Across four compiled guests, all 48 loaded requests overlap checked packet
delivery intervals: four initial publications, 22 true retargets and 22
unchanged selections. True-retarget medians are 2.857–5.748 ms (11/run),
versus 4.351–6.330 microseconds for unchanged selection. Real-retarget maxima
are 32.743/30.857 ms; initial publications span 1.308–10.971 ms.
[All request timings](packet-requests.csv), [request summary](packet-summary.csv),
[request/packet overlap](packet-request-io.csv), [cold loads](packet-loads.csv).
Request time includes map transport, the kernel update and readback. It is
not an isolated verifier timer or stopped-CPU interval.

| Repeat | Arm | Exposure | 256-byte packets | Median delivery interval, ms | Maximum, ms |
|---|---|---|---:|---:|---:|
| repeat-00 | native | outside | 64 | 26.260 | 38.816 |
| repeat-00 | retarget | outside | 52 | 26.684 | 32.194 |
| repeat-00 | retarget | retarget | 12 | 29.589 | 33.312 |
| repeat-00 | unchanged | outside | 53 | 25.066 | 28.964 |
| repeat-00 | unchanged | unchanged | 11 | 24.133 | 27.886 |
| repeat-01 | native | outside | 64 | 33.920 | 165.541 |
| repeat-01 | retarget | outside | 48 | 24.904 | 44.380 |
| repeat-01 | retarget | retarget | 16 | 27.274 | 30.877 |
| repeat-01 | unchanged | outside | 53 | 24.808 | 29.061 |
| repeat-01 | unchanged | unchanged | 11 | 26.461 | 31.388 |

All 768 concurrent packets pass their byte/order checks.
[Every distribution, including 16-byte packets and sample counts](packet-distributions.csv).
The two native maxima are 38.816/165.541 ms; retarget-overlapping maxima are
33.312/30.877 ms. Retarget-outside maxima are 32.194/44.380 ms. Native tails
and pauses outside requests remain explicit. The unchanged controls are fast
requests with ordinary serial-delivery tails, not an equal-work substitute
for rebinding. Intervals can cover part or all of a request, and multiple
packets can overlap one request. No delay is assigned to a particular code
version inside an interval.

These are two finite sequences per arm on a shared host and emulated UART,
not a causal subtraction, physical-device result, maximum service-interruption
bound or proof of zero lost work. The second native guest is slower across
several workloads; no scheduling cause is isolated. Small exposed groups
have descriptive p99 values that often equal their maxima. Independent
[heartbeat gaps](packet-heartbeat.csv) remain separate from packet delivery.
CPU/controller placement, emulation, peer scheduling and source work can all
contribute; clocks match within each guest, not across guests.

Raw: `results/ev-eval-20261016-25/`, six real KVM guests.
Same actual TSC before/after, four vCPUs/2 GiB, and image as EV24:
`6d83e7d9698d74e344faa149337e50960726bc8917da48ee1bb6177110ce7481`.
Linux reports 7.1.8 #6 with a historical build stamp. Frozen RT source objects
are LLVM18.1.3/BPFv4. The native C++ loader uses Clang18.1.3; the compiled
manager uses BPFv3; the static C benchmark uses GCC13.3.0. The two new packet clock reads are
inside the loop in every arm; packet CSVs are written after transfers and
close. No BPF call counters or span observers attach, and console progress
is disabled. A single fixed round keeps this switching-focused run small.
[Runner](../packet_run.py), [reader](../packet_report.py),
[C workload](../overhead/serial_workload.c). Optional evaluation flags select
same-copy loaded requests, one fixed round and per-packet timestamps; defaults
preserve prior behavior. Frozen RT loader/header/authority objects and admitted
driver bodies are reused. No kernel, product runtime, verifier/JIT, authority,
native boundary or budget change and no whole-image batch. The inherited
2,048-subprogram cap and million-instruction limit remain. This is partial
native Linux; old graphs are retained, with no general state recovery or
physical retirement. Extract with
`python3 experiments/eval/packet_report.py --raw results/ev-eval-20261016-25`.
