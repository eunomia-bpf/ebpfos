# Original M10 callback context read

RQ4, todo 8. The corrected original Native 1372/AOT 1374 reports contain
5,808/5,981 completions crossing a whole policy update. The reader associates
179/204 of them with an open operation in the queue event's current PID.
This association supplies timing and an origin version; it does not identify
the owner of the queued object. An initial retained Native example is
`witness.cpu2.trace.gz.gz` physical lines 147121/147256: callback `hrtick`,
queue flags `d..3.`, expiry flags `d.h3.`.

Read every crossing completion's original queue/start lines and retain the
callback symbols, printed work identifier, PID, CPU, flags and full source
text. Compare the source identifier/time/PID/event with the corrected row,
and retain missing records and disagreements as report fields. Join the
temporal operation subset to its existing completed operation. Summarize
callback/context counts separately for that subset and all crossings.
The source reports and the old counts stay unchanged.

Two independent host-only jobs, one per image, reuse the archives already
restored by 2532/2533. Each calls `callback_context.py --image IMAGE --out OUT`
directly under the existing 12 GiB address-space bound, after its CLI dry run.
No guest, image, component, benchmark, compiler or verifier is run or changed.
Record ended worker CC/LD/AR lines in the result. No acceptance or publication
decision depends on these report fields.

Frozen c6426300d8 source describes `hrtick` as hardirq work and obtains its
`struct rq` by the timer member (`kernel/kernel/sched/core.c:889–907`).
`rq.hrtick_timer` is a runqueue member (`kernel/kernel/sched/sched.h:1296`),
initialized with `hrtimer_setup` (`core.c:1008`). Trace context flags are
printed by `kernel/kernel/trace/trace_output.c:481–539`. Callback invocation
is bracketed by expire entry/exit in `kernel/kernel/time/hrtimer.c:1927–1935`.
These references describe the frozen source; the report separately records
what the original runtime lines actually print. They do not establish a new
callback lease, a callback version decision or physical reclamation.
