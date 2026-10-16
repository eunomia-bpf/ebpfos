# Work between rejected admission and the next publication

The new timestamp extract establishes a concrete order in six compiled
windows: invalid admission fails, the already-open transaction commits,
16,384 further updates finish, then a healthy version is published. No switch
or rollback request overlaps the interval from failed admission through the
batch end. Both original and revised bodies are tested in every compiled
guest. Native controls run the same work with no invalid admission.
[All twelve control/work windows](refusal-work-order.csv),
[actual body calls](../coverage/refusal-survivor-calls.csv).

Three compiled guests make 36 loaded requests while the retained-process
stream, BusyBox and heartbeat run. Warm-start makes the first request 1→1:
there are 33 compiled retargets and three unchanged selections in this window.
The three initial publications occur earlier at `live-record-start`.
Ordinary retarget medians are 23.02/23.02 ms. Six further controlled publications
per guest occur during open record transactions; the new post-refusal work
finishes before the selected healthy publications.
[Summary](refusal-summary.csv), [requests](refusal-requests.csv),
[verification/loading](refusal-loads.csv), [stream overlap](refusal-overlap.csv),
[heartbeat intervals](refusal-disruption.csv).

These timings include userspace transport and control; they are not just
the entry-write cost. Every record operation completes with checked data.
All old graphs remain retained. No physical code retirement, whole-call
frame-drain bound, universally disruption-free switching or state inverse
is established.

Raw: `results/ev-eval-20261016-19/`. Six serial KVM guests use the same
retained Linux 7.1.8 #6 image, Clang/LLD 18.1.3, four vCPUs/2 GiB and actual
TSC readbacks. The controller is rebuilt from frozen EV16 runtime sources,
changing only the evaluation protocol; all 272 compiled bodies, manager,
counters and the C record worker are retained executed inputs. The original
and revised memory bodies are the complete-source EV16 outputs. The inherited
2,048-subprogram cap (upstream 256) and million-instruction limit are unchanged.
No verifier semantics, JIT, budget or authority change. This remains partial
native Linux, not a whole compiled subsystem or eBPF kernel.
