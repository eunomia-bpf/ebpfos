# Plan review (2026-11-27)

Fresh read-only reviewer pg_plan_review read the plan, adapter, SQL and cohort
script through the Workspace transport. Verdict: no demonstrated scientific
or execution blocker. Five pairs, identical paths/placement, scale 200,
16 clients, four workers, 60 seconds, paired metric directions and the keep
rules agree. Trusted fallback and host contention are explicit limitations.

The reviewer notes that the ordinary preparation should show the actual
insertion of one scan and the psql dependency files. This does not add a gate
or a test. EXPLAIN ANALYZE does not output the aggregate value; the existing
pg_amcheck remains the integrity evidence. No additional run, baseline,
configuration or review round was requested.

## Follow-up 1: named setup deadline defect

The same fresh reviewer read the event-readiness repair and plan deviation.
Verdict: the comparison is preserved. Only the preparation's approximately
300-second upper bound becomes a wait for the same warm-ready event; SQL,
scale, concurrency, measured duration, placement and watchdog are unchanged,
and the repair applies equally to both arms. Job2014 has no scan/TPS/pair
result and remains a retained preparation failure. Continuing the original
five pairs with readyfix names is appropriate. No new blocker was found.
