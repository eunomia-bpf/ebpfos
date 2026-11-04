# An early wake notification survives in the entry flags

`results/px1-wait-transfer-pending-wake-20261010b/` ran the native module in
[probe.c](probe.c) under actual KVM. Eight transfers with cleared flags lost
a notification already recorded in the entry. Eight transfers retaining flags
and eight unchanged entries consumed the notification without sleeping.
The adjacent [measurements.csv](measurements.csv) contains all 48 cases,
the module result, separately labeled derived totals and one record for the
failed first run: 51 records, 9,688 bytes. [extract.py](extract.py) checks each
34-field row and the complete matrix. No raw rows were repaired or synthesized.

## Controlled native sequence

The module initializes old and replacement wait entries with the same
`counted_woken` callback and the same pinned kernel-thread task pointer. It
explicitly initializes their list nodes. The callback counts its calls and
records the target task state and the actual return of native
`woken_wake_function`.

The thread first adds the old entry to the old queue, announces enrollment,
and blocks on an unrelated completion. The controller waits until its actual
state is `TASK_UNINTERRUPTIBLE` (2) and it is off CPU. In notification cases
it calls `__wake_up` on the old queue with `TASK_INTERRUPTIBLE` and a
nonexclusive request. That mode does not match the thread's unrelated
completion sleep. Nevertheless, `woken_wake_function` sets `WQ_FLAG_WOKEN`
(2) before calling `default_wake_function`. This is native behavior in
[kernel/sched/wait.c](../../../../../kernel/kernel/sched/wait.c); the diagnostic
wrapper preserves its return value.

All 24 notifications invoked the old callback exactly once. All actual callback
returns were zero, and all target states were still 2 at entry. All 24 old
entries then had flags=2. The separately recorded `__wake_up` result was also
zero; it is not used as a substitute for the instrumented callback return.
No-notification cases had zero callback calls, flags=0 and sentinel values
callback_return=-1 and target_state=4294967295.

While the thread remains on the unrelated completion, the controller applies
one of three methods:

| Method | Entry and queue used next | Flags used next |
| ---: | --- | --- |
| 0 | Original entry and original queue | Original flags |
| 1 | Initialized replacement entry and new queue | Initial zero flags |
| 2 | Initialized replacement entry and new queue | Copied original flags |

For methods 1/2 it locks the old then new queue, removes the old node with
`list_del_init`, appends the initialized replacement node and publishes the
chosen queue and entry. No waker or waiter transition runs concurrently with
this transfer. Node initialization occurs outside the measured locked transfer.
The unchanged control times only the empty branch between clock reads.

Only after transfer does the controller complete the unrelated gate. The
thread loads the selected entry and queue, then calls actual `wait_woken`
in interruptible mode with a 20 or 60 ms timeout. The guest converted those to
20 or 60 jiffies. `wait_woken` checks the entry's pending bit, skips scheduling
if it is set, restores task state and clears the bit. The diagnostic supplies
no second notification, readiness predicate or timeout rescue.

The thread removes its active entry and announces completion. The controller
joins it with `kthread_stop_put`, checks both queue heads and then clears the
callback and task fields. The task reference, both entry containers and all
module code remain resident throughout. Removal/join precedes the next case.

## Measured behavior

The matrix is three methods × notification/no notification × two timeouts ×
four repeats. Every case recorded identical callback and task pointers across
the selected and old entries. Membership before entering `wait_woken` was one
old-queue entry in the 16 unchanged cases, and one new-queue entry with an empty
old queue in the 32 transfers.

| Method | Early-notification cases | Pending bit after transfer | Full timeout returned | Wait expired |
| --- | ---: | ---: | ---: | ---: |
| Unchanged entry | 8 | 8 | 8 | 0 |
| Transfer, clear flags | 8 | 0 | 0 | 8 |
| Transfer, retain flags | 8 | 8 | 8 | 0 |

All 24 no-notification controls expired, eight per method. Overall there were
16 consumed pending notifications and 32 expirations. After every wait the
active flags were zero and the thread state was `TASK_RUNNING` (0). After every
join both queue heads were empty. For methods 1/2 the old node retained the
self-links installed by `list_del_init`; the unchanged entry removed through
native `remove_wait_queue` did not have self-links. These node observations
are distinct from the authoritative queue-membership check.

The module reported `cases=48 status=pass`, removal succeeded and the guest
reported `PX1_EXIT=0` before poweroff. Passing includes the deliberately lost
notification in method 1; it is not a correct-migration claim for that method.

## Timing scope

`wait_ns` covers the native `wait_woken` call. It excludes the earlier gate
wait, transfer and controller handoff. `migrate_ns` covers the two-lock transfer
including selection publication; it excludes initialization and later cleanup.

| Method | Early-event wait minimum–maximum ns | Transfer interval minimum–maximum ns, all 16 cases |
| --- | ---: | ---: |
| Unchanged | 150–380 | 30–40 (empty branch) |
| Clear flags | 20,582,570–60,750,350 | 90–260 |
| Retain flags | 70–80 | 70–250 |

In clear-flags event cases, 20 ms timeouts took 20.582570–20.940780 ms and
60 ms timeouts took 60.627780–60.750350 ms. Across all 24 no-event controls,
20 ms waits took 20.153860–21.000360 ms and 60 ms waits took
60.243880–61.119860 ms. All waits that retained the bit returned the full
original jiffy timeout; all others returned zero. These return values supply
the behavioral distinction independently of the short timing readings.

All 32 actual locked transfers measured 70–260 ns. These are a single small,
instrumented native guest's observations, with clock resolution, scheduling
and instrumentation effects. The different few-hundred-nanosecond ranges
are not a performance ranking, ordinary-call cost, migration pause bound or
proof of a production switching mechanism.

## Failed setup, preserved separately

`results/px1-wait-transfer-pending-wake-20261010a/` built and booted the first
probe. Its console contains two `PX1_FAIL index=0 error=-22` markers and
`PX1_EXIT=22`, with no case rows or successful module result. The first probe
required `list_empty(&old.entry.entry)` after native removal even in the
unchanged control. Source inspection identifies that assertion as wrong:
`remove_wait_queue` calls `__remove_wait_queue`, which uses `list_del`, not
`list_del_init`. Queue unlinking does not imply self-linked node contents.
The first source is preserved in `failed-probe.c.gz` under that run directory.
The failed run supplies no pending-wake comparison or timing result.

The corrected probe observes empty queue heads after joins and distinguishes
unchanged-node contents from the explicitly reinitialized transferred node.
It also prints a completed row before checking its outcomes, so a future
outcome mismatch retains its measurements. This is a recurrence of the already
recorded [detached-wait-membership trap](../../../../../archive/lessons/detached-wait-membership.md),
not a Linux removal bug or a reason to alter native list semantics.

## Evidence and limits

Both runs used the unchanged [small runner](../rcu-function-switch/run.py)
to build only this native module and boot the existing kernel image in place
with `-enable-kvm -cpu host -smp 4 -m 512` and a tiny temporary initramfs.
No canonical image, IR or BTF was copied. No whole-image batch ran. Temporary
module/initramfs build files were removed by the runner.

The guest identified Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP
PREEMPT_DYNAMIC, built 2026-10-03 23:25:12 UTC. Recorded tools were GCC 13.3.0
(Ubuntu 13.3.0-6ubuntu2~24.04.1), GNU ld 2.42 and QEMU 8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18). Run a switched to `kvm-clock` at 0.966949 s;
run b at 1.103563 s. Neither console records a later clock-source switch,
watchdog read timeout, WARNING, Oops or kernel BUG. Native out-of-tree module
loading tainted each guest.

Raw run a is 12,309 compressed bytes: `build.log.gz`, `console.log.gz`,
`commands.json.gz`, `summary.txt.gz`, `compiler-qemu.txt.gz` and
`failed-probe.c.gz`. Run b is 14,908 compressed bytes with the same five
log/metadata files and no failed source. Commands and summary were compressed
losslessly after each run; all raw remains untracked. This analysis cites both
runs and its adjacent CSV extracts both verdicts before any raw deletion.
Raw is retained.

This fixture isolates one recorded early event before `wait_woken` executes.
It does not move an entry while that function is asleep, exercise concurrent
wakers or preserve arbitrary wait-queue flags. It does not test a predicate
loop that could recover from a lost hint, indefinite hangs, multiple-event
counts, BTF-generated migration, code reclamation, eBPF compilation or stock
verifier admission. Losing this bit causes the measured timeout; it does not
establish that every Linux wait using a readiness predicate loses progress.

The [lesson](../../../../../archive/lessons/px1-wait-transfer-pending-wake.md) records the
new state-retention finding alongside earlier exclusive-flag and queue-order
controls. Callback/task retention alone does not preserve this native behavior.
