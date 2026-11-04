# Completion replacement must retain counts and persistent completion

`results/px1-completion-state-transfer-20261010a/` executed the native module
in [probe.c](probe.c) under KVM. Exact copying preserved four subsequent wait
outcomes in all cases. Converting the native count to a Boolean lost 36
successful waits despite matching the initial readiness predicate in every
Boolean case. Clearing state lost another 56 successful waits. The adjacent
[measurements.csv](measurements.csv) contains 512 native wait records, the
module result and separately labeled derived totals: 514 records, 102,372 bytes.
[extract.py](extract.py) checks the entire matrix and compares each wait with
its separately executed unchanged control. All 36-field raw rows were intact;
extraction repaired no raw data.

## Small native setup

One module initializer operates on two statically resident completion objects.
It initializes both using `init_completion`. Native `complete` is called zero,
one or three times on the original, or native `complete_all` once. The observed
initial `done` values are 0, 1, 3 and 4294967295 (`UINT_MAX`). No waiter has yet
entered either queue.

Half the cases then call `try_wait_for_completion` once on the original.
This succeeded in 48 of 64 attempted cases. Ordinary positive counts decreased
by one; zero stayed zero and the `complete_all` value stayed `UINT_MAX`.
These are actual native calls and field observations, not fabricated completion
state. Reading `completion_done` after this optional consumption records the
old object's Boolean readiness separately from its full count.

The controller selects the object future waits will use:

| Method | Active completion | Stored state after selection |
| ---: | --- | --- |
| 0 | Original | Unchanged |
| 1 | Initialized replacement | Original `done` copied exactly |
| 2 | Initialized replacement | `!!original.done` |
| 3 | Initialized replacement | Initial zero |

For methods 1–3 it locks the original and replacement completion wait queues
in that order, writes only the selected semantic state and selects the
replacement. Each queue's lock and list remain newly initialized; the fixture
does not copy a lock or intrusive queue. Both queues are empty, and no producer,
old user or waiter runs concurrently. The original remains resident with its
stored value. No subsequent wait or completion operation uses it in replacement
cases. Consequently this is a state-copy control under exclusive use, not
revocation of old references or a complete ownership-transfer protocol.

After selection, native `completion_done` records replacement readiness. The
module initializer then makes four sequential `wait_for_completion_timeout`
calls on the active object with 3 or 12 ms timeouts. The guest conversion was
3 or 12 jiffies. No new producer supplies an event during these calls. Each
record includes `done` and readiness before/after, actual returned timeout,
elapsed time and the active queue's emptiness after return. Calls that start
with positive state return the full timeout; calls that start with zero expire
and return zero.

After the fourth wait the fixture records both objects' final counts and queue
heads. It calls `reinit_completion` on both only when no users or waiters remain;
all recorded reset counts are zero. All code and completion storage remain
resident until module removal. The matrix is four methods × four initial
states × two consumption choices × two timeouts × two repeats: 128 cases.

## Results against the unchanged native control

The CSV's `baseline_success` and `baseline_wait_after` fields come from the
method-0 row with the same initial state, consumption choice, timeout, repeat
and wait number. `differs_success` compares actual return success with that
control, rather than inferring success solely from a copied field.

| Method | Cases | Successful waits | Expired waits | Cases with different success history | Lost successful waits |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unchanged | 32 | 56 | 72 | 0 | 0 |
| Exact count | 32 | 56 | 72 | 0 | 0 |
| Boolean count | 32 | 20 | 108 | 16 | 36 |
| Clear count | 32 | 0 | 128 | 20 | 56 |

Every Boolean selection initially agreed with the original's `completion_done`
value, including all cases that later differed. The first successful wait
exhausted Boolean state. With three tokens, the unchanged/exact versions
instead succeeded three times without prior consumption or twice after one
prior consumption. Boolean versions succeeded once in either case. This
lost 12 successful waits across eight three-token Boolean cases.

For `complete_all`, unchanged and exact-copy versions succeeded on all four
waits whether or not the earlier `try_wait_for_completion` was attempted.
Their final active count was still `UINT_MAX` in all 16 such cases. The eight
Boolean `complete_all` cases succeeded only once, losing 24 successful waits.
The sum of the counted and persistent losses is 36. These outcomes distinguish
persistent completion from a finite count of one, despite equal initial
readiness.

One-token state was represented correctly by Boolean selection: it succeeded
once when unconsumed and zero times after prior consumption. Zero-token
controls always expired. Cleared replacement state disagreed even with the
initial readiness in 20 of 32 cases and lost all 56 baseline successes.
There were no extra successful waits in any method.

All 512 waits left their active queues empty after return. Both object queues
were empty after all 128 cases. Final active counts agreed with each measured
sequence; original counts were retained in replacement cases because no old
reference was used afterward. All error counters and post-reset counts were
zero. Native removal succeeded after `cases=128 waits=512 status=pass`, and
the guest reported `PX1_EXIT=0` before poweroff. Passing includes the deliberately
incorrect Boolean and clearing histories; it does not endorse those migrations.

## Measured intervals

`transfer_ns` covers the two-lock selection and optional count assignment,
excluding completion initialization, token generation, prior consumption,
readiness checks and all waits. Method 0 measures the empty branch between clock
reads. One selection interval is repeated in each of its four CSV wait rows;
selection ranges below use each case once.

| Method | Selection samples | Minimum–maximum selection ns | Successful wait samples | Minimum–maximum successful wait ns |
| --- | ---: | ---: | ---: | ---: |
| Unchanged | 32 | 30–50 (empty branch) | 56 | 40–720 |
| Exact count | 32 | 80–100 | 56 | 40–800 |
| Boolean count | 32 | 70–240 | 20 | 100–810 |
| Clear count | 32 | 70–110 | 0 | — |

All 96 actual locked selections measured 70–240 ns. `wait_ns` covers only its
native timed wait call. The 46 lost-success waits with 3 ms timeouts took
3.275350–4.144190 ms; the 46 with 12 ms timeouts took
12.214800–13.188570 ms. The other 144 expected expirations per timeout took
3.086270–7.372530 ms and 12.127210–13.950360 ms respectively.

The measurements include clock resolution, instrumentation, native scheduling
and timeout granularity. Serial output is emitted only after all four waits
in a case. These short intervals establish neither an ordinary-call cost nor
a general pause bound or performance ranking. Actual return values and full
count histories supply the behavioral result independently of the timing ranges.

## Raw evidence and boundaries

The first build and KVM run succeeded. The unchanged
[small runner](../rcu-function-switch/run.py) built only this native module
against the existing kernel build and booted its image in place with
`-enable-kvm -cpu host -smp 4 -m 512`, using a tiny temporary initramfs. No
canonical IR, BTF or image was copied and no whole-image batch ran. Temporary
module/initramfs files were removed by the runner.

The guest identified Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP
PREEMPT_DYNAMIC, built 2026-10-03 23:25:12 UTC. Recorded tools were GCC 13.3.0
(Ubuntu 13.3.0-6ubuntu2~24.04.1), GNU ld 2.42 and QEMU 8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18). The console switched to `kvm-clock` at
1.598742 s. No later clock-source switch, watchdog read timeout, WARNING,
Oops or kernel BUG was recorded. Native out-of-tree module loading tainted
the guest.

Raw remains untracked and compressed under
`results/px1-completion-state-transfer-20261010a/`: `build.log.gz`,
`console.log.gz`, `commands.json.gz`, `summary.txt.gz` and
`compiler-qemu.txt.gz`, totaling 42,839 bytes. Commands and summary were
compressed losslessly after the run. This analysis and its adjacent CSV are
published before raw deletion; raw is retained.

The queue is empty when state is selected. No sleeping waiter is transferred,
no old producer signals afterward, and no concurrent count update, saved
old reference, callback lifetime or rollback is tested. Exact copying leaves
the original state resident: this test cannot establish uniqueness of events
if old users remain. It uses the same native layout, not BTF-generated
migration, and establishes no eBPF compilation, verifier admission, code
reclamation or complete replacement mechanism.

[Native completion source](../../../../../kernel/kernel/sched/completion.c) makes
ordinary successful waits decrement `done` while leaving `UINT_MAX` unchanged.
The [earlier token-consumption lesson](../../../../../archive/lessons/px1-completion-token-second-wait.md)
covered an accidental second wait. This experiment directly compares replacement
state representations across later waits. See the
[new lesson](../../../../../archive/lessons/px1-completion-state-transfer.md).
