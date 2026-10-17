# RCU, work and timer shutdown: producers and callback frames

Raw: `results/px1-rcu-work-timer-shutdown-20261010a/`.

The [producer analysis](../../../experiments/proto/archive/native-abi/rcu-work-timer-shutdown/analysis.md) records one native Linux #63 KVM guest with four CPUs and 512 MiB RAM, using QEMU 8.2.2 and the existing GCC 13.3/ld 2.42 image in place. A small module owns one RCU callback, ordinary work item, timer and private waitqueue. No eBPF program or runtime code replacement executes. [Commands](px1-rcu-work-timer-shutdown-20261010a.commands.csv) retain module/client construction and the focused guest invocation.

The [native results](px1-rcu-work-timer-shutdown-20261010a.native-results.csv) were regenerated from the original compressed console by the read-only producer extractor and matched against its published CSV. The matrix compares synchronous timer deletion, shutdown while actual work is parked, and shutdown before the single RCU root is queued. An idle-work cancellation precedes that queue. The RCU callback schedules work; the actual worker sleeps on a closed private gate immediately before trying to rearm the timer. RCU barriers drain the known root without closing any general future producer.

Synchronous deletion lets the released worker rearm the timer. Shutdown suppresses that rearm, including when work is queued after the earlier shutdown. `mod_timer` returns zero in both outcomes; pending state and timer-function state distinguish activation from suppression. `cancel_work_sync` returns false while still waiting for the actual running invocation to finish: its boolean reports prior pending work, not whether it waited. The worker end marker lies inside the cancellation interval, but the marker alone precedes the C return and is not frame completion.

Parked, held and stopped snapshots retain the actual worker task, private wait entry and wait function while the work remains running. The RCU callback runs in softirq context and does not sleep; ordinary work runs in task context. These separately sampled fields are not an atomic trace. After the gate opens, the synchronous work drain completes; final timer shutdown removes the deletion control's rearm. Inactive work still has its function pointer stored, illustrating why inactive objects can remain code holders. Nothing is freed or retired here.

The timer is armed far beyond this observation window and its callback never fires. Therefore the result does not exercise an actively firing timer/work cycle, arbitrary future enqueueing, or general producer closure. Timing differences include scheduling, deliberately held work and a clocksource watchdog notice; they do not rank synchronization primitives or establish a latency bound.

The exact watchdog fragment splits `stopped_task_matches` in one console record. The extractor checks that literal fragment, removes it only in the parsing copy, and retains it in the CSV. Original console bytes stay unchanged. The [serial-record lesson](../../lessons/interleaved-serial-records.md) covers this trap. The [effect-retirement lesson](../../lessons/effect-ledger-retirement.md) records the recurring distinction among producer shutdown, pending state, synchronous frame drain and retained code references. These bounded native conclusions remain valid; they establish no compiled-kernel admission or replacement proof.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
