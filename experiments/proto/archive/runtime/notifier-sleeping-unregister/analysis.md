# Chain removal and callback completion are separate events

This analysis covers all four directories
`results/px1-notifier-sleeping-unregister-20261010a/`,
`results/px1-notifier-sleeping-unregister-20261010b/`,
`results/px1-notifier-sleeping-unregister-20261010c/`, and
`results/px1-notifier-sleeping-unregister-20261010d/`.
[measurements.csv](measurements.csv) has 104 records, 40,733 bytes. Only run
`d` supplies the complete 32-case matrix. Its measurements answer the next
question from [release-work-descendant](../release-work-descendant/README.md).
The other runs retain their own actual diagnostic outcomes.

## What ran

The existing small-probe runner built this directory's native C module
against `.build/kvm-test-kernel-x86_64` with GCC 13.3.0, Ubuntu
`13.3.0-6ubuntu2~24.04.1`, and GNU ld 2.42. There is no userspace controller;
module initialization drives the test through kernel threads. QEMU 8.2.2,
Debian `1:8.2.2+ds-0ubuntu1.18`, used `-enable-kvm -cpu host -smp 4 -m 512`.
The existing image was read directly, with a small temporary initramfs.
Neither image nor canonical IR/BTF was copied. No whole-image batch ran.

All three guest runs reported Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
SMP PREEMPT_DYNAMIC, built October 3, 2026. Tool versions and guest identity
are preserved in compressed raw. This uses the native Linux notifier APIs;
it does not compile code to eBPF, run verifier admission, replace module text,
or implement a component runtime.

## Experiment

Each case initializes a blocking or SRCU notifier head, registers one block,
and starts a caller. Its callback atomically increments state from 0 to 1,
records entry and sleeps on a completion gate. A second thread calls the
corresponding native unregister API.

The test observes an actual intermediate state before starting a late caller:
blocking mode waits for `rwsem_is_contended`; SRCU mode waits for the chain
head to become NULL. The rwsem helper is a contention heuristic, not a writer
identity API. In this controlled setup the unregister writer is the only
possible waiter at that observation: the old caller already holds its reader
lock and the late caller has not started. This observation supports the
fixture's ordering; it is not a proposed general runtime test.

The late caller sends a second notification. Blocking mode observes it for
an intentional five-millisecond jiffy-based timeout; SRCU mode waits for its
completion with a one-second guard. With the original callback still asleep,
the initializer stages atomic state=100, then starts a hard hrtimer for 3 or
20 ms. The timer records state/activity and releases the callback. The old
callback increments state again, to 101. The test joins unregister and both
callers, sends a final notification, stops/puts all three threads, cancels/
joins the timer, and cleans up the SRCU domain where used. Heads, notifier
blocks, state and module text remain allocated throughout.

## Complete matrix: run d

Eight repeats cover two chain types and two intentional holds, 32 cases.
At the intermediate phase the old callback was active, entry count=1,
state=1 and unregister had not completed in every case. Blocking heads were
still linked and their writer was waiting; SRCU heads were already empty.
All SRCU late calls returned without invoking the callback while the old
callback was still held. All blocking late calls remained unfinished during
the observation and later returned without invoking it.

| Chain | Timer hold | Cases | Unregister interval, min–max | Time after callback body endpoint, min–max |
| --- | ---: | ---: | ---: | ---: |
| Blocking | 3 ms | 8 | 8.754740–10.353300 ms | 43.410–89.180 us |
| Blocking | 20 ms | 8 | 26.389800–27.176350 ms | 76.720–278.700 us |
| SRCU | 3 ms | 8 | 3.395700–7.883770 ms | 71.840–3,855.690 us |
| SRCU | 20 ms | 8 | 21.248380–28.328560 ms | 868.280–7,916.690 us |

Blocking unregister includes the late-call observation wait, measured as
5.122390–6.519980 ms for 3 ms holds and 5.337240–6.180900 ms for 20 ms holds,
plus thread scheduling, the timer hold and callback completion. It is not
an isolated unregister cost. SRCU completion includes its grace-period
processing and scheduling after the callback's read-side section finishes;
the table does not isolate these costs. The callback body endpoint is an
instrumentation marker before native return, not a quiescent point by itself.

The second call took 8.353860–9.715650 ms or 25.719030–26.659540 ms for the
blocking chain, versus 11.610–31.140 us or 13.030–57.470 us for SRCU. This
measures the fixture's head state and deliberate blocking, not normal notifier
throughput. Timer wake intervals were 3.026610–3.080290 ms or
20.027480–20.111150 ms across both kinds.

At every timer wake, state was still 100, callback active=1 and unregister
unfinished. The old callback then wrote 101 before unregister's endpoint.
SRCU therefore allowed that state change after actual unlink, even though
new dispatch already skipped the entry. Blocking performed the same change
before the writer could unlink. All unregister results were zero. The first
call returned NOTIFY_OK=1, both subsequent calls NOTIFY_DONE=0. After final
calls every case still had exactly one entry/completion, activity=0,
state=101, and an empty head. The notifier block's callback field still
equalled the native callback address. Cleaning the chain does not erase this
surviving field; the fixture resets/frees storage only after joins.

The result summary derives from the 32 validated case rows: 32 entries,
32 completions, 64 callback state increments, zero late/final callbacks.
Module initialization and removal succeeded; `PX1_EXIT=0`. No WARNING, Oops
or kernel BUG appeared. These finite observations establish a concrete
counterexample to treating SRCU unlink as completion, not a proof about every
notifier or arbitrary registration races.

## Source explanation and runtime implication

`kernel/kernel/notifier.c` holds the blocking chain's rwsem read lock across
the callback. Unregister takes its write lock before unlinking; a late reader
therefore waits behind that writer in this run. SRCU unregister unlinks under
a mutex and then calls `synchronize_srcu`; calling the chain holds an SRCU
read-side section across the sleepable callback. A new caller can read the
already-empty chain without waiting for the old callback. These source
mechanisms explain the observations; the run does not independently trace
lock acquisition or internal grace-period work.

A component effect ledger cannot equate removing a chain link with retiring
the callback or migrating its state. It must honor the native unregister join
and the writes the already-entered callback may still make. Both callback
frames and stored callback fields require lifetime handling. Atomic chains
were excluded because their callbacks may not sleep; raw chains require
caller-provided protection. This probe does not test self-unregister, nested
chains, re-registration races, generated migration or entry restart semantics.

## Earlier attempts and reporting corrections

Run `a` failed before QEMU: the private helper named `start_thread` collided
with the declaration in `arch/x86/include/asm/processor.h` for establishing a
new process's register state. Renaming only that helper to
`px1_start_kthread` allowed compilation. Its CSV record is a build diagnostic,
not execution.

Run `b` contains two initializer sequences, each with 16 completed blocking
rows followed by SRCU index 16 returning -ETIMEDOUT; `PX1_EXIT=110`. The stage
was not recorded. The launch script did not explicitly repeat the command;
we did not trace loading syscalls to determine why two initializer sequences
appear. These 32 partial-case records are retained with attempt numbers,
not promoted to a successful 32-case matrix.

Run `c` added a phase diagnostic without changing the protocol. It again
contains two initializer sequences and 32 completed blocking rows. Its two
SRCU diagnostics identify `stage=final-joins`: entries=1, completed=1,
active=0 and empty head=1, yet completion token counts for unregister/first/
late caller were zero. The first two successful final waits had consumed their
tokens, and the earlier successful SRCU late-call observation had already
consumed the late token. The final code then waited for that late token a
second time and timed out. Zero `completion_done` after consumption did not
mean the worker had not finished. The observed header offsets (head=440,
head size=448) are recorded in those diagnostics; they are not an admission
or identity gate.

`kernel/kernel/sched/completion.c` decrements ordinary completion counts on
a successful wait. The correction skips the second late-call wait when its
earlier wait succeeded; `kthread_stop_put` still joins that thread's actual
return. The correction produced run `d`'s complete result. The staged state
change and notifier protocol were preserved. Small pre-diagnostic/pre-fix
source copies are compressed in runs `b` and `c`; none is a canonical input.

## Raw paths and extraction

Run `a` has `build.log.gz` and `compiler-qemu.txt.gz`: 905 bytes. Runs `b` and
`c` each contain compressed build, console, command manifest, summary and tool
versions, plus the small prior probe source: 21,166 and 21,507 bytes. Run `d`
contains the five compressed logs/manifests: 18,342 bytes. All are retained
untracked, 61,920 bytes in total. The runner does not emit a command manifest
before its build-failure path reaches QEMU; the analysis and compiler log
record that phase honestly.

Run `b` switched to kvm-clock at 1.140751 s and marked TSC unstable at
2.267474–2.268194 s. Run `c` switched at 0.983925 s. Run `d` switched at
1.784517 s and reports a remote CPU 2 watchdog read timeout at 3.466517 s.
No later clock-source switches are reported. Timings include guest clock
behavior and scheduling; no fallback clock is inferred. All observed case
rows were intact, so the extractor needed no serial-field reconstruction.

The CSV preserves one build failure, 64 partial-case rows across failed runs,
four initializer failures, two phase diagnostics, 32 complete-matrix cases
and one final summary: 104 records. Every case record validates the actual
48 raw fields, state, results and time ordering before derived intervals are
written. Failed matrices retain their incomplete scope. Regeneration was
compared byte for byte before publication:

```sh
python3 experiments/proto/archive/runtime/notifier-sleeping-unregister/extract.py \
  --build-failure results/px1-notifier-sleeping-unregister-20261010a \
  --failed results/px1-notifier-sleeping-unregister-20261010b \
  --failed results/px1-notifier-sleeping-unregister-20261010c \
  --run results/px1-notifier-sleeping-unregister-20261010d \
  --out experiments/proto/archive/runtime/notifier-sleeping-unregister/measurements.csv
```
