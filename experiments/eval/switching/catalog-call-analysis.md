# Request latency and disruption stay separate from function spans

Four compiled boots make 48 loaded requests: four initial native publications
and 44 retargets. Only 13 requests intersect measured worker loops;
11 intersect warm-ups, 24 intersect either and 24 neither.
The function-span observations cover later fixed jobs, not these switches.
[Requests](catalog-call-requests.csv), [intersections](catalog-call-overlap.csv),
[loads](catalog-call-loads.csv).

| Compiled boot | Retarget median ms | Maximum ms |
|---|---:|---:|
| observed/repeat-00/policy-observed | 1.533 | 14.968 |
| observed/repeat-01/policy-observed | 1.502 | 6.698 |
| ordinary/repeat-00/policy-plain | 2.116 | 6.908 |
| ordinary/repeat-01/policy-plain | 3.155 | 14.982 |

Request time includes transport and kernel grace waits, not isolated verifier
or stopped-CPU time. Cold loads include ELF/BTF handling, verification and JIT.
A userspace heartbeat retains overlapping/outside intervals and endpoints.
The largest gap is 250.690 ms in
observed/repeat-00/native-observed, with no compiled publication in that native
boot. [Every distribution](catalog-call-heartbeat.csv). Finite overlap is
not causal attribution or a maximum-disruption bound. The function observer's
context-switch exclusions cannot substitute for these application-level gaps.

All 40 entry-byte checks pass. Stale updates refuse;24 active faulty-body loads
leave complete commands passing before any next publication.
[Ordering](catalog-call-refusal-work-order.csv). Fresh native-restoration
worker groups complete 655,360 measured updates; their new
allocations do not establish recovery of old state. The separate persistent-
allocation result retains that stronger finite scope. Sleeping-workload SIGTERM
is not an executing replacement fault. Old graphs remain retained; frame drain,
physical reclamation, state inverse and layout migration remain open.
Raw: `results/ev-eval-20261016-36/`. [Runner](../catalog_call_run.py), [reader](../catalog_call_report.py).
