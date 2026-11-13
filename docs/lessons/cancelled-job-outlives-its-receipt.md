# A cancelled job outlives its receipt

`tools/jobs` starts each job with `start_new_session=True`, giving it its own
session and process group, and it killed that group in exactly one place: when
the sampled memory exceeded the budget. A queue-level stop of the runner
(`pueue kill`, SIGTERM, a lost terminal) therefore killed only the runner. The
job's `make`, its submakes, its compiler processes and every guest they started
kept running as orphans, still holding whatever lock the job had taken.

Measured 2026-11-13: CORE cancelled an export job at 06:00. The receipt said
`Killed`, and the job's root plus 51 descendants ran on, holding
`TREE/.lock` and blocking two other lanes' jobs — which had been waiting on that
lock since 05:56 and 06:00 with zero output — until KOPS enumerated the exact
PIDs and stopped them by hand at 06:09.

The fix reaps the session in the runner's signal handler for SIGTERM, SIGINT and
SIGHUP, then passes the signal on, so one stop reaches the whole job. Proved
with a stub: a job's `sleep 60` child is alive before its runner receives
SIGTERM and gone two seconds after.

Two habits follow from it. When a long job holds a shared lock, submit its
stages as separate queued jobs so the lock is released between them — CORE's
`units` then `export`, not one `export` target that re-runs the whole chain.
And when a job's receipt says `Killed`, check for its descendants before
assuming the lock is free: `fuser -v TREE/.lock` names the holder.
