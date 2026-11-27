# Independent result review, P1 r4 PostgreSQL (2026-11-27)

Fresh read-only reviewer pg_result_review inspected the prewritten plan,
adapter, cohort driver, standard application runner, per-arm and paired CSVs,
and raw artifacts in pg-cohort-2017, pg-cohort-2033 and pg-cohort-2034.
It independently recomputed the reported two paired metric differences.
The reviewer did not edit files or run another experiment.

| Judgment | Result |
|---|---|
| Run status | Incomplete: ten planned cells attempted, four runner passes, one exported overlap/phase-integrity failure, five incomplete guests |
| Tested hypothesis | Inconclusive: only two complete metric pairs |
| Research value | Supporting evidence limited by missing execution outcomes |
| Paper impact | This policy/workload boundary; no direct central-thesis challenge |
| Next decision | Preserve every failed row; the original five-pair keep rule is not satisfied by the available evidence |

Independent recomputation agrees with pg-cohort-pairs.csv: scan benefit
(original minus r4) is -96.409 and +69.565ms; TPS benefit (r4 minus original)
is +68.731222 and +186.962926. Five complete guest archives record a
2,685,902,848B heap above MemTotal2,088,779,776B, with actual Parallel Seq Scan,
two workers plus leader. The four runner-pass arms have successful scan,
pgbench, workers, pg_amcheck and all actually recorded phase-integrity checks.
The two-pair prefix does not establish five-pair scan or TPS benefit.

02-r4 requires separate status fields: pg_amcheck0 and exported
publication/restoration1/1 coexist with before-withdraw.integrity-rc1 and
after-withdraw.integrity-rc1. HTTP and peer-HTTP probes report Connection
refused; the retained Redis value agrees. Its raw3971.810ms scan and
601.147663TPS remain observations, not a successful paired integrity result.
Earlier generic statements that this arm's integrity passed were too broad.

A named lifecycle gap is demonstrated by source, generated script and timing:
application_cases.py's hold_services covers build_disk/container_hook, so
this service-data-disk profile leaves nginx free to quit after its30s wrk.
Later snapshots probe that exited server. This is a lifecycle/snapshot
compatibility gap rather than evidence of allocator data corruption. A future
repair cannot change the original failed verdict or delete its evidence.

All five incomplete records establish a console-idle600s watchdog termination.
The killed guests have no retained internal client progress or final archive,
so their individual causes remain unknown. The fully exported02-r4 Redis
client completed after624.36s, demonstrating that the fixed-request client can
run that long. This does not prove that all five terminations were false
positives or caused by Redis; the evidence does not justify replaying all five
as a demonstrated single bug.

Further limits: r4 ran trusted, with normal verification rejected at the
negative inode offset. Startup uses outer database-cgroup binding and a
nested global client-window publication. A final single1/1 receipt does not
separately reconstruct both transactions. Host contention covers the client
marker window after the scan, with no direct scan-window contention record.
These observations do not support static safety, sustained installation or
statistical-significance claims. The paper remains paused.
