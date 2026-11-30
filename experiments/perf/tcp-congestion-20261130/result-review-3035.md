# Independent CUBIC3035 result review

Fresh reviewer tcp_r2_result_review independently recomputed12/12 rows from
raw latency files using issue-time half-open windows and nearest-rank p99;
all counts/rates/p99 exactly match results-3035.csv. Each phase retains
8 HTTP and8 Redis requests completing across its end. Restored duration is
30.011731859s. Raw directory and exact command are in request-3035.json.

Actual receipt:6trusted/0verified; entries linked/restored6/6, operations1/1,
VAR77704/map21 populated, all transaction/publication/restoration/pipeline
errors0. Inventory verified6 is not execution tier. Bootstrap trusted1,
entry1/restored0 held to shutdown, constant before all services/phases.
No bootstrap rollback is claimed.

Program61 candidate cubictcp_cong_avoid hit inside JIT, nginx PID115, IPv4
socket8080<->58614 matches selected HTTP worker2. Failed RDI-pointee probe
is an alternate decoding attempt, not another socket. Last timed completion
10530058.957990885 < drain10530058.959174728 < witness start10530059.216713317
< hit10530059.382895380. Observation cannot delay primary-window requests.
This is one callback/socket engagement, not six-callback coverage, complete
socket ownership, Redis immunity or semantic equivalence.

All8 HTTP connections retain payload/identity/socket continuity; Redis GET
payload errors0. Four SET workers fail WAIT1/10000 after the restored window.
Of512 keys,256 writer keys fail aggregate master-or-replica comparison,
256 read keys pass. Per-end values are not retained, so replica-only mismatch
attribution is unsupported. Sync deltas0/link up do not establish final
replication correctness; passed=false and job exit1 remain.

Confirmed KVM4-vCPU4096MiB; both NICs20ms QEMU periodic buffers, not configured
netem rate/loss. Shared host CPU0-3,128 samples/load1max1.72; guest steal0
and absent vCPU wait data cannot show no contention. Fixed phase order,
cache/startup and task/softirq view also constrain causality.

Candidate vs image nginx RPS-1.692%,p99+16.634%; Redis RPS-0.286%,p99+1.887%.
No benefit observed; all numbers remain. Run: all timed cells complete with
failed end-to-end workload contract. Algorithm gain hypothesis: inconclusive.
Value: bounded RQ2/RQ3 replacement/engagement/rollback evidence plus explicit
functional failure, not verifier safety or performance superiority. No named
measurement bug or unchanged replay request; paper remains untouched.
