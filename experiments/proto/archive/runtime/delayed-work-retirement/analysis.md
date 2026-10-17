# Analysis of delayed work before timer expiry

This analysis covers both retained raw runs:

| Raw directory | Adjacent committed key data | Rows / columns / bytes | Outcome |
|---|---|---:|---|
| [results/px1-delayed-work-retirement-20261010a/](../../../../../results/px1-delayed-work-retirement-20261010a) | [measurements-a.csv](measurements-a.csv) | 24 / 26 / 3,101 | Passed |
| [results/px1-delayed-work-retirement-20261010b/](../../../../../results/px1-delayed-work-retirement-20261010b) | [measurements.csv](measurements.csv) | 24 / 26 / 3,105 | Passed, published source |

Each raw directory contains `console.log.gz`, `commands.json`, `summary.txt`,
`compiler-qemu.txt.gz`, `statistics.json.gz` and an empty `build.log.gz`
from successful silent Kbuild. Run a also contains
`probe-before-assertion-change.c.gz`, preserving its exact module source.
Raw remains compressed and untracked; none was deleted. Both CSVs are much
smaller than 1 MB and were extracted without changing raw console bytes.

## What ran and why it was repeated

The existing small-probe runner built the native module against the shared
kernel build tree and loaded/unloaded it in real KVM, four vCPUs, 512 MB,
`-enable-kvm -cpu host`. Both guests identified themselves as Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
built Sat Oct 3 23:25:12 UTC 2026 with GCC
`13.3.0-6ubuntu2~24.04.1` and GNU ld 2.42. The module compiler was GCC
13.3.0 and QEMU was 8.2.2 (`1:8.2.2+ds-0ubuntu1.18`). No eBPF program
was built, admitted or executed. This is native Linux API evidence only.

Run a passed all 24 cases, but inspection identified an unnecessary expectation
that `flush_delayed_work` must return true. Its boolean says whether its
underlying work flush waited; it can return false if the newly submitted body
has already finished. The published module removes that expectation while
still requiring the body to have completed exactly once with its retained tag.
Run b repeats the experiment after this one assertion change. Both runs actually
returned true for all six delayed flushes; a false return was not observed.
This source-based correction is not reported as a measured failure.

Each case initializes one tagged old callback and a new private ordered
workqueue, then queues delayed work for `msecs_to_jiffies(500)`. In both
guests this was 500 ticks. Before acting, the module verifies timer pending,
work pending and no entered callback. It records expiry and the before/after
API jiffies. All cases acted in the same tick as that initial inspection,
well before expiry. There are no external producers or self-requeues.

Policies are queue flush, embedded work-item flush, synchronous delayed-work
cancellation and delayed-work flush. After the operation, the module records
timer/work pending and callback entry/active counts. It waits for one body
completion, with a nominal 650 ms timeout for the cancellation cases. The body
records its tag and entry clock/jiffies and makes no further effects or enqueue.
Its completion is before its final return, so every case subsequently calls
`cancel_delayed_work_sync` to join any remaining execution before destroying
the queue. Code, state, timer and queue storage stay valid throughout.

## Results

Final run b, six cases per policy:

| Operation | Timer / work pending after API | Bodies entered by API return | Total callbacks | API min–max, us |
|---|---:|---:|---:|---:|
| flush_workqueue | 1 / 1 each | 0 | 6 | 0.23–0.73 |
| flush_work on embedded work | 1 / 1 each | 0 | 6 | 0.11–0.44 |
| cancel_delayed_work_sync | 0 / 0 each | 0 | 0 | 0.36–0.65 |
| flush_delayed_work | 0 / 0 each | 1 | 6 | 71.04–123.13 |

Queue flush has no return value; CSV `api_rc=-1` is its explicit sentinel.
Embedded work flush returned false in all six cases. Cancellation returned
true in all six, removing their pending timer. Delayed flush returned true in
all six and joined its newly submitted work. There were 18 callback entries
per run, 36 across both, all with the original tag `0x67890000 + index`.
No callback was active at any recorded API return in these short-body cases.

In b the ordinary-flush callbacks began 500.620–502.933 ms after enqueue,
1–3 ticks after original expiry. Delayed flush began its callback in
52.46–88.39 us, 500 ticks before expiry, and it was complete on return.
Cancellation's timeout observation lasted 692.978–702.147 ms, including
timer rounding and scheduling; no callback entered. Final cancellation
returned false in every case because no pending instance remained; timer and
work pending and active-work counts were zero before queue destruction.
Queue destruction took 15.78–52.78 us, after the item was already canceled
or joined, so this is not a destruction-under-load measurement.

Run a observed the same states and counts. Its ordinary-flush callbacks began
500.411–508.188 ms after enqueue, 1–8 ticks after expiry; forced callbacks
began in 31.84–39.51 us, 500 ticks early. Its cancellation took
0.33–0.74 us and delayed flush took 48.29–88.07 us. Its no-callback
observation was 658.333–693.324 ms. These differences do not establish an
improvement or regression. All clock reads are included, and scheduling and
timer granularity affect the figures. Both guests selected kvm-clock and later
reported TSC instability due to inter-CPU skew. The out-of-tree module taint
is visible. Both logs record `PX1_RESULT cases=24 status=pass`, `PX1_EXIT=0`
and no WARNING, Oops or kernel BUG; no serial-row repair was needed.

## What it teaches and what it does not

The inspected [workqueue source](../../../../../kernel/kernel/workqueue.c)
stores the destination queue and CPU in `delayed_work`, then arms its timer
for nonzero delay. `delayed_work_timer_fn` later submits the embedded work.
The work pending bit spans both stages. An ordinary queue flush has no
submitted work to join; an embedded work flush can find no executing worker
or queue pool for the waiting timer. `flush_delayed_work` deletes the timer,
submits the work immediately, then flushes it. Synchronous delayed cancellation
uses the delayed-work path to remove the timer and join execution.

`destroy_workqueue` explicitly documents that it does not account for delayed
items still linked only on their timers. The experiment retains the queue
until the delayed item is canceled or joined, and does not destroy a queue
with a known live delayed timer. An effect ledger must account for both stages
before retiring the destination and old callback/state. Choosing delayed flush
instead of cancellation also changes whether and when the pending effect runs;
it is not an interchangeable migration operation.

No physical old-code reclamation, function replacement, BTF migration,
self-requeue, external enqueue race, multiple outstanding items, PREEMPT_RT
or global reference proof was studied. Cancellation here does not establish
that a later producer cannot enqueue again. Native callback pointers remain
in their own initialized containers until module unload; this tests outstanding
execution and queue lifetime, not automatic address discovery or clearing.

[extract.py](extract.py) checks row fields/order, retained tags, terminal
success, callback counts and final cleanup, then writes LF CSV. Compressed
raw streams, links, CSV sizes and temporary-file removal were checked. The
existing image was read in place; canonical IR/BTF/images were not copied.
Only these small module runs executed; no whole-image batch or product change.
