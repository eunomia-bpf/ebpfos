# Independent result review: TTWU_QUEUE3056

Reviewer: fresh ttwu_result_review, read-only. Reparsed all6 timed outputs
from raw/realtime/scheduler-ttwu-20261130/run/<phase>/*-timed.txt.gz;
6/6 match results.csv exactly. The table and ratios in ttwu-analysis.md
match the retained raw values. PostgreSQL latency is mean, not p99.

Confirmed6 warm/6 timed/3 controller returncodes0, no reported nginx
HTTP/socket errors, PostgreSQL failed transactions0 and stderr ERROR/FATAL0.
Confirmed actual trusted1/verified0 in each candidate publication,
linked/restored1/1, all publication/restoration/pipeline errors0.
Inventory verified1 does not establish verification. Global entry_link
and scoped kernel_rule mechanisms, cgroup records, -enable-kvm/4vCPU/
8192MiB, affinity0-3 and contention numbers match retained records.

The scoped view follows the current PostgreSQL waker task; no all-wakee
isolation claim.64 program-count samples have candidate run_cnt0; no
body-hit witness.532 scoped queries establish query activity only.
Fixed order, cache/time and host conditions constrain causal attribution.
Global-off improves both service throughput observations, so the hoped-for
opposite-sign global tradeoff is not established. All numbers remain
reported without an unchanged rerun.

Follow-up independently confirmed warm transactions0/308856/303589 and
timed connection times1710.435/325.685/345.351ms. The first warm has no
TPS/mean/connection-time fields; exit0 is not successful transaction
warmup. Its zero-transaction cause is not established by the output.
Case-insensitive checks of root/phase stderr and database server logs found
no error/fatal/panic, connection failure or abnormal abort diagnostic. The
server log aborting-active-transactions message belongs to the expected
pg_ctl -m fast shutdown, not a measurement failure. Timed failed
transactions remain0 in all phases. These facts are preserved in
ttwu-effects-3056.json and explicitly constrain interpretation in analysis.
