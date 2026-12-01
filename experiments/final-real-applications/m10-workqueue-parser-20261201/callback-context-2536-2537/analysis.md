# Callback identities behind the original M10 completion counts

RQ4, todo 8. Host jobs 2536/2537 read the original queue and execute-start
source lines for all 5,808/5,981 completions crossing a whole policy update.
The 179/204 rows formerly described as an operation-owned subset are all
scheduler timers: 10/9 `hrtick` and 169/195 `tick_nohz_handler`. Every one of
these 383 callbacks starts in hardirq context. The existing association
means that the queue event's current PID had an open marked operation; it
does not establish application-request ownership or a callback's selected
composition. Original reports, decoder fields and counts remain unchanged.

| Observation | Native 1372, host 2536 | AOT 1374, host 2537 |
|---|---:|---:|
| Crossing completions examined | 5808 | 5981 |
| Queue/start source lines retained | 11616 | 11962 |
| Missing or disagreeing source lines | 0 | 0 |
| Queue/start callback disagreement | 0 | 0 |
| Temporal operation-associated subset | 179 | 204 |
| `hrtick` in that subset | 10 | 9 |
| `tick_nohz_handler` in that subset | 169 | 195 |
| Subset queue events already in hardirq | 169 | 195 |
| Subset callback starts in hardirq | 179 | 204 |
| Subset callback starts with a different current PID | 132 | 153 |
| Subset callback starts after the associated operation returns | 167 | 195 |
| Worker CC / LD / AR lines | 0 / 0 / 0 | 0 / 0 / 0 |

The complete callback distribution is:

| Printed callback | Native crossing completions | AOT crossing completions |
|---|---:|---:|
| tick_nohz_handler | 2506 | 2664 |
| hrtimer_wakeup | 1962 | 1892 |
| hrtick | 485 | 556 |
| it_real_fn | 854 | 868 |
| vmstat_update | 1 | 1 |

All timer expiries, 5,807/5,980, have the hardirq trace flag. The two
ordinary `vmstat_update` workqueue callbacks have flags `.....` and remain
outside the temporal operation-associated subset. Every queue/start pair
has the same CPU in these captures. Across all crossing completions,
4,784/4,819 start with a different current PID from the queue event. In a
hardirq, the printed task identifies the interrupted task; it is not an
origin-task lease or a record of the callback's composition decision.

Frozen kernel c6426300d83284b1a41d6fc039ca20944912e017 provides a concrete
object distinction. `kernel/kernel/sched/core.c:893` obtains `struct rq`
from the `hrtick_timer` member and calls the donor scheduling class's tick
function; the preceding comment says it runs from hardirq context. The
member is declared in `kernel/kernel/sched/sched.h:1296`.
`kernel/kernel/time/tick-sched.c:40` declares the per-CPU `tick_cpu_sched`;
`tick_nohz_handler` at line 306 obtains `struct tick_sched` from its
`sched_timer` member. Thus the recorded callback names correspond to
scheduler/runqueue timer paths, rather than the marked file-serving
operation's own deferred callback. This source read does not identify an
individual timer's raw address: the retained `%p` tokens stay printed IDs.

The flag meaning comes from `kernel/kernel/trace/trace_output.c:481`:
the third printed character is `h` for hardirq and `H` for hardirq with
softirq state. The retained source records preserve the full flag strings,
instead of discarding reschedule/preemption context. Timer expiry entry and
exit bracket the callback call in `kernel/kernel/time/hrtimer.c:1927`.
The operation join uses the original PID/start pair and retains its full
task/object/version record. All 383 associations find a completed operation;
the join remains a temporal association even when queueing interrupts it.

`crossing-context.csv` retains one row per completion, including queue/start
callbacks, current PIDs, CPUs, flags, operation start/return, timestamps and
source agreement fields. The compressed source JSONL retains both original
physical lines, their file/line positions, decoded record and associated
operation. Detailed callback/flag counts remain per image; `callbacks.csv`
and `results.csv` are the small tables. Original restore manifests identify
the unchanged historical archive bytes. The 23,578 retained source lines
agree on printed object ID, event kind, timestamp and PID; matching printed
IDs does not prove collision-free object identities or all generations.

Both direct commands pass CLI dry runs and finish with return code 0 in
8.349218/7.745665 seconds (queue timestamps, microsecond precision). Ended
worker logs and receipts are retained. Source 7f5c4d07b6 was rebased to
513ad564e9 with identical script content; the job records preserve both
references. No make, guest, producer, compiler, verifier or performance
measurement runs. Both ended worker logs have zero CC/LD/AR lines.

The original 816,749/656,769 complete marked operations, zero observed
mixtures and peer entries, and corrected zero selected-origin terminal
pending counts remain as previously reported. This read resolves the
meaning of the 179/204 label. It supplies no application-owned deferred
callback inheritance witness, full escape census, all-CPU quiescence or
physical reclamation proof. Paper, images and settings stay unchanged.
