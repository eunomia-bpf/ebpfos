# State copying did not redirect an admitted producer's notification

`results/px1-completion-old-producer-20261010a/` executed the native module in
[probe.c](probe.c) under actual KVM. Exact copying retained the initial completion
state, but every producer using its saved old pointer signaled the old object
while the consumer slept on the replacement. All 16 of those waits expired.
Unchanged objects and explicitly reloaded producer pointers delivered all 32
control notifications. The adjacent [measurements.csv](measurements.csv)
contains 48 case records, the module result and separately labeled derived
totals: 50 records, 11,907 bytes. [extract.py](extract.py) checks all 39-field
raw rows and extracts signal-to-return intervals. Every row was intact;
no raw data was repaired or synthesized.

## Small setup and controlled native order

The fixture initializes two statically resident completions, and optionally
supplies one initial token to the original with native `complete`. A producer
kernel thread captures the current pointer, records that it is the original,
announces readiness and blocks on a separate controller completion. That saved
pointer stays on the producer's live native stack across publication.

While the producer is gated and both studied completion queues are empty,
the controller compares three methods:

| Method | Consumer object | Producer target after release |
| ---: | --- | --- |
| 0 | Original, unchanged | Captured original |
| 1 | Initialized replacement with original `done` copied | Captured original |
| 2 | Initialized replacement with original `done` copied | Reloaded selected pointer |

Methods 1/2 lock the old then new completion queue, copy only `done`, and publish
the initialized replacement with a release store. Neither locks nor queue nodes
are copied. Method 0 times an empty branch between clock reads. All observed
selected counts equal the initial 0 or 1. The original remains resident and
its copied count is not cleared. This makes the saved-reference behavior safe
to observe; it is not an event-ownership or reclamation protocol.

A consumer kernel thread then loads the selected completion. It calls
`try_wait_for_completion` once, consuming the optional initial token in all
24 initial-token cases and failing in all 24 zero-token cases. It announces
enrollment immediately before entering actual `wait_for_completion_timeout`
on the selected object. This ensures both initial states reach the tested
later wait with active `done=0`.

The controller inspects the selected queue under its native raw spinlock and
waits until there is one entry, the consumer is actually in
`TASK_UNINTERRUPTIBLE` (2), and it is off CPU. Every case records this checkpoint.
Only then does the controller release the producer. The producer either uses
its earlier saved pointer or explicitly reloads the selected pointer. It
records target identity, target `done` and target queue length before calling
native `complete` or `complete_all`, with timestamps around that call.

The consumer records its timed-wait return, elapsed time, post-wait state and
count. It makes two further native `try_wait_for_completion` calls on the same
selected object. Those distinguish a delivered ordinary token from delivered
persistent completion. The controller waits once for each worker's completion
and joins both native threads with `kthread_stop_put` before inspecting final
counts/queues or reusing either object. Task references, completion storage and
all module code remain resident. The separate go gate is released during error
cleanup too; native studied waits have a finite timeout.

The matrix is three methods × initial token 0/1 × native ordinary/all signal ×
40/100 ms timeout × two repeats: 48 cases. The guest converted timeouts to
40 or 100 jiffies.

## Observed delivery and retained state

| Method | Cases | Producer sees a waiter on its target | Positive timed-wait returns | Timed-out returns |
| --- | ---: | ---: | ---: | ---: |
| Unchanged | 16 | 16 | 16 | 0 |
| Copy, saved producer | 16 | 0 | 0 | 16 |
| Copy, reloaded producer | 16 | 16 | 16 | 0 |

All 48 producers had captured the original before publication. In method 1
they still targeted the original afterward, while the one sleeping consumer
was on the replacement. For an ordinary signal, the producer observed the
original count at 0 or 1 and left it at 1 or 2. For `complete_all` it left the
original count at `UINT_MAX`. In both variants the replacement stayed at zero,
its timed wait returned zero, and both follow-up tries failed. The old signal
call completed before the new wait returned in every case, ruling out a
producer that merely arrived after the recorded timeout.

In method 2 the same producer had also initially captured the original, but
its explicit reload selected the replacement. It saw one actual waiter and
zero target count before signaling. All 16 waits returned positive remaining
timeout. Ordinary signals were consumed, leaving the replacement at zero and
both follow-up tries unsuccessful. `complete_all` left the replacement at
`UINT_MAX`; both follow-up tries succeeded in all eight such cases. The old
count remained its initial 0 or 1, because no operation used that object after
publication in this method.

Method 0 supplied the separately executed native unchanged control: all
16 saved pointers still designated the consumer's object, all waits succeeded,
and ordinary versus persistent follow-up behavior matched method 2. Across
the 16 delivered `complete_all` cases, 32 follow-up tries succeeded. All
ordinary-signal follow-up tries failed, as expected after consumption.

Every timed wait returned its consumer to `TASK_RUNNING` (0). Both queues
were empty after all 48 joins and every error counter was zero. The module
reported `cases=48 status=pass`, removal succeeded and the guest reported
`PX1_EXIT=0` before poweroff. Passing includes method 1's intentional delivery
failure; it is not a correct-replacement claim for that method.

Initial-token copying behaved exactly as the
[preceding state-transfer control](../completion-state-transfer/README.md)
predicted: the new consumer consumed the initial token. That agreement did not
cover the producer's future operation. In method 1 with an ordinary signal and
an initial token, the old final count was 2 despite initial consumption on the
replacement. The fixture records that retained old count but never consumes it
through an old user; it does not claim an executed duplicate-event history.

## Timings and their scope

`transfer_ns` measures only the copy and selected-pointer publication under two
locks, excluding initialization, worker creation, earlier producer admission and
consumer enrollment. `signal_ns` measures the native producer signal call,
including any task-wake work. `wait_ns` covers the consumer's timed-wait call.
The CSV's derived `signal_to_return_ns` starts at signal-call entry and ends
at the consumer's wait return; it can overlap the signal call on another CPU.
It is not calculated from signal-call exit.

| Method | Samples | Copy/publication minimum–maximum ns | Native signal minimum–maximum ns | Wait minimum–maximum ms |
| --- | ---: | ---: | ---: | ---: |
| Unchanged | 16 | 30–220 (empty branch) | 16,170–33,870 | 0.059850–0.255700 |
| Copy, saved producer | 16 | 90–490 | 80–430 | 40.319910–105.218650 |
| Copy, reloaded producer | 16 | 100–1,020 | 14,630–54,580 | 0.062220–1.927870 |

The eight saved-producer 40 ms cases waited 40.319910–41.197180 ms; the eight
100 ms cases waited 102.256270–105.218650 ms. Old signal completion preceded
wait return by 40.264320–41.089900 ms and 102.217680–105.159300 ms respectively.
Successful controls retained positive jiffy timeouts: method 0 returned
40, 99 or 100; method 2 returned 39, 40, 98 or 100. These actual values are
recorded without assuming that wake delivery preserves every timeout tick.

Signal-entry to wait-return intervals were 20,540–101,990 ns in unchanged
controls and 29,490–335,450 ns in reloaded controls. There were 32 actual locked
copy/publications, measuring 90–1,020 ns. This instrumented single-guest run
includes scheduling, clock resolution and native wake costs. Signaling an
empty old queue performs different work from waking a consumer, so the signal
ranges supply no performance ranking. None of these is an ordinary-call cost,
general migration pause bound or full switching latency.

## Raw evidence and limits

The first build and KVM run succeeded. The unchanged
[small runner](../rcu-function-switch/run.py) built only this native module
against the existing kernel build and booted its image in place with
`-enable-kvm -cpu host -smp 4 -m 512` and a tiny temporary initramfs. Temporary
build/initramfs files were removed by the runner. No canonical IR, BTF or image
was copied and no whole-image batch ran.

The guest boot banner identified Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63
SMP PREEMPT_DYNAMIC, built 2026-10-03 23:25:12 UTC. The later uname output was
interleaved with a stack-depth message; the full boot banner remains intact.
Recorded tools were GCC 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), GNU ld 2.42
and QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18). The console switched to
`kvm-clock` at 0.715341 s. No later clock-source switch, watchdog read timeout,
WARNING, Oops or kernel BUG was recorded. Loading the native out-of-tree module
tainted the guest.

Raw remains untracked and compressed under
`results/px1-completion-old-producer-20261010a/`: `build.log.gz`,
`console.log.gz`, `commands.json.gz`, `summary.txt.gz` and
`compiler-qemu.txt.gz`, totaling 17,280 bytes. Commands and summary were
compressed losslessly after the run. This analysis and its adjacent CSV are
published before raw deletion; raw is retained.

This is a controlled saved-pointer dependency, not arbitrary runtime migration.
No sleeping waiter moves between queues, no producer runs during the copy,
no old object is freed and no code is retired. Explicit reload is a diagnostic
alternative; it does not repair arbitrary old native frames or establish
payload compatibility. Concurrent publication/signal races, stale result writes,
old-reference revocation, rollback, BTF layout migration, compiled eBPF and
stock verifier admission remain untested. The
[lesson](../../../../../archive/lessons/px1-completion-old-producer.md) records the
new boundary between snapshot preservation and future notification delivery.
