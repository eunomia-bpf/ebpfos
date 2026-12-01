# Independent BBR cohort review

Reviewer:bbr_result_review, fresh read-only context,2026-12-01. No guest
execution,repository edit or Git operation by the reviewer. All observations
remain; this review does not select or exclude rows.

The requested fresh-connection port selection and restoration are supported.
Causal performance benefit is inconclusive. The reviewer independently
recomputed all12rows exactly from issue-window raw samples using30s and
nearest-rank p99, and joined all48measured endpoints uniquely to accepted
guest sockets. Eight HTTP connections use BBR only in the candidate phase;
eight Redis connections stay CUBIC;both image phases use CUBIC throughout.

Transaction:1/1linked/restored,10trusted/0verified,zero entry/refusal/pipeline
errors. Inventory verified18 is not verification.11FDs include cold Source
allocation. Early reclamation and complete callback coverage are not measured.
An untimed bbr_main58 hardware hit observes an actual8080/bbr socket in
ksoftirqd/1. Restoration concerns new connections, not migration of existing
sockets;port policy is not creator/cgroup ownership.

512key checks,0mismatch,0HTTP/request/startup/probe errors,resync0. Snapshot
image has1transient process-exit ENOENT,all endpoints still covered. Candidate
and restored phase snapshot errors0. The48-row joined table supplies each
connection algorithm,count/30RPS,p99,error count and raw latency path.

Candidate/first-image ratios look favorable but candidate/restored ratios
reverse for HTTP and Redis. Redis itself remains CUBIC yet nearly doubles
its first rate. Fixed order,fresh sockets,observer work and shared host
load(max11.99;vCPU wait unknown) constrain attribution. Zero guest steal
is not evidence of a quiet host. HTTP per-worker n34-70 makes p99 the
observed maximum. There is no replication or confidence-interval claim.

Four initial selected-NIC >5s HTTP requests lie wholly within the first
window;post-window cold loading does not explain them. Candidate's last
measured response ends0.57659s late;the10.08840s drain is not a timed
response latency. WAIT/teardown durations are unavailable;all12WAITs return1.
QEMU20msperiodic batching is not fixed-delay/rate/loss netem.

Correction to the reviewer's initial bootstrap assumption:actual command,
launch.sh and final transaction show NO separate map_create bootstrap.
Only the BBR package and retained-version holder load. All arms share frozen
Native and its L1 substrate;runtime overhead is not isolated.

Next decision:retain all results,report successful selection/rollback and
bounded performance comparisons separately. No rerun is requested.
