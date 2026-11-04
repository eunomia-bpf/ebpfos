# Owner rollback, RCU completion and an escaped reference

`results/px1-rollback-published-reference-20261010a/` is the native KVM run of
[probe.c](probe.c). It shows eight readers continuing to use an abandoned
replacement after owner rollback, RCU completion and the controller's release
of its replacement reference. The adjacent [measurements.csv](measurements.csv)
contains all 48 cases, the module result and separately labeled derived totals
(50 records, 14,247 bytes). [extract.py](extract.py) reads intact numeric console
rows and checks the observed generations, values, references, destruction
counts and timestamp ordering. No raw rows were repaired or synthesized.

## Setup and the deliberate failure

Each case allocates two objects with native `kzalloc`. Both have a reference
count, a generation and one retained scalar value. The old object starts at
generation 1/value 100. The controller reserves its owning reference throughout
publication and rollback. A separately allocated generation 2 replacement
copies the retained value and starts with one staging reference. The owner is
an RCU pointer initially published with the old object.

A kernel thread acquires in one of three phases: before publication (`phase=0`),
during publication (`phase=1`) or after restoration and its grace period
(`phase=2`). Completion gates establish these orders; the phase does not depend
on a scheduling race. In the saved-reference method (`method=1`), it takes
`refcount_inc_not_zero` under `rcu_read_lock`, then retains that reference after
`rcu_read_unlock`. In the reload control (`method=0`), it observes a generation
inside RCU at acquisition, retains no pointer, and takes an owning reference
from the current owner at the subsequent operation. Both are actual native
RCU/reference-count protocols, with deliberately different object selection.

The controller publishes the replacement with `rcu_assign_pointer`. Failure
is injected by restoring only the owner pointer to the old object. There is
no Linux migration API or allocator failure being claimed. After
`synchronize_rcu`, the controller records the restored generation/value and
both reference counts. It drops the replacement's staging reference before
opening the reader's use gate. The reader records its chosen generation,
increments that object's value from 100 to 101, then sleeps outside RCU using
`usleep_range` for 3 or 20 ms before dropping its reference. This tests an
owning reference that outlives the acquisition scope rather than a borrowed
RCU pointer used outside its lifetime.

The matrix is two methods × three acquisition phases × two hold durations ×
four repeats: 48 cases. Only one reader writes, and the controller observes
values after completions establish ordering. There is no simultaneous writer
or pointer rebinding after rollback. Object destruction records its value and
timestamp immediately before native `kfree`; storage is never dereferenced
after its final reference is released. The thread is joined with
`kthread_stop_put`. The controller then clears the owner, waits a final RCU
grace period and releases the old object's reserve. The final grace period is
cleanup and is excluded from the reported rollback grace interval.

## Observed state and lifetime

All 48 cases recorded owner generation 1/value 100 after rollback and before
the reader's next operation. All during-publication acquisitions observed
generation 2, for both methods. Thus restoration did not erase the reader's
earlier observation. No acquisition failed, no error counter was set, and
every old/replacement pair was ultimately destroyed exactly once.

| Method | Acquisition | Cases | Used generation | Old final value | Replacement value at destruction | Replacement freed before use |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Reload | Before publication | 8 | 1 | 101 | 100 | 8 |
| Reload | During publication | 8 | 1 | 101 | 100 | 8 |
| Reload | After rollback | 8 | 1 | 101 | 100 | 8 |
| Saved reference | Before publication | 8 | 1 | 101 | 100 | 8 |
| Saved reference | During publication | 8 | 2 | 100 | 101 | 0 |
| Saved reference | After rollback | 8 | 1 | 101 | 100 | 8 |

In the eight saved-during-publication cases, reference counts after the grace
period were old=1 and replacement=2. Dropping the staging reference left the
replacement live with count 1; its destruction count was still zero while the
reader was gated. The reader subsequently wrote generation 2 despite the
owner already naming generation 1. Its final reference release triggered
destruction with value 101. The restored object's value remained 100.

Saved references acquired in the other two phases instead left old=2 and
replacement=1 after the grace period. The reload control left both counts at
1 until it acquired at use. In those 40 cases, releasing the staging reference
completed replacement destruction before opening the use gate. All subsequent
operations used generation 1 and changed its value to 101. Every old object
returned to reference count 1 before the controller's final release.

For example, CSV index 8 (reload, during publication, 3 ms) acquired generation
2, then used generation 1 after rollback. Index 32 (saved reference, same phase
and duration) acquired and used generation 2. Both recorded owner value 100
before use; only index 32 retained a live replacement after the staging drop.

The module reported `PX1_RESULT cases=48 status=pass`; successful removal was
followed by `PX1_EXIT=0` and guest poweroff. Passing means the finite outcomes
matched this fixture's expectations, including the eight updates to abandoned
state. It does not mean these eight executions provided complete rollback.

## Timing evidence

`grace_ns` is the interval around the first `synchronize_rcu`, following owner
restoration. `candidate_retention_ns` starts just before the staging-reference
drop and ends at the replacement's destruction marker immediately before
`kfree`. It includes the gate handoff, the increment and the reader's sleep
when an escaped reference holds the replacement. It does not time completion
of `kfree` itself. Counts in the snapshot after the controller's drop are
observed after that `put_object` call has returned.

| Interval/group | Samples | Minimum | Maximum |
| --- | ---: | ---: | ---: |
| Rollback RCU grace period, all cases | 48 | 3.412040 ms | 11.260220 ms |
| Replacement retained by reader, 3 ms hold | 4 | 3.135580 ms | 3.223980 ms |
| Replacement retained by reader, 20 ms hold | 4 | 20.231500 ms | 20.279290 ms |
| Replacement without escaped reference, drop to destruction marker | 40 | 80 ns | 450 ns |

These are one guest's short, instrumented samples under completion-controlled
ordering. The hold duration is deliberately imposed; neither it nor the grace
period range predicts general switch latency or an ordinary-call cost. The
concrete lifetime result is independent of those ranges: a completed RCU
grace period did not release the saved owning reference.

## Scope and raw evidence

This tests publication/rollback of one pointer and one copied scalar. It uses
the same physical native layout for both generations, with no BTF migration,
changed field offsets, code replacement, external kernel subsystem, eBPF
compilation or verifier admission. There is no automatic alias discovery or
revocation. The reload control intentionally changes which object the next
operation uses and does not establish that source Linux code can be changed
to reload without changing behavior.

The first build and first KVM run succeeded. The existing
[small runner](../rcu-function-switch/run.py) built only this module using
the existing kernel build and booted its existing image in place with
`-enable-kvm -cpu host -smp 4 -m 512`. It created a small temporary initramfs;
no canonical image, IR or BTF was copied. No whole-image batch ran.
The guest was Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
built 2026-10-03 23:25:12 UTC. Recorded tools were GCC 13.3.0
(Ubuntu 13.3.0-6ubuntu2~24.04.1), GNU ld 2.42 and QEMU 8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18).

The console switched to `kvm-clock` at 1.509002 s and reported a watchdog
remote CPU 2 read timeout at 2.803494 s; it recorded no subsequent clock-source
switch. There was no WARNING, Oops or kernel BUG. Native out-of-tree module
loading tainted the guest, as expected for this diagnostic.

Raw remains untracked and compressed under
`results/px1-rollback-published-reference-20261010a/`: `console.log.gz`,
`build.log.gz`, `commands.json.gz`, `compiler-qemu.txt.gz` and `summary.txt.gz`,
totaling 19,922 bytes. Commands and summary were compressed losslessly after
the run. The runner removed its temporary build and initramfs. The analysis
and adjacent CSV are published before any raw deletion; raw is retained.

## What it teaches

Rollback of a publication is not rollback of references that escaped while
it was visible. Linux RCU and reference counting preserve safe object lifetime;
they do not revoke that identity or reverse its users' observations and writes.
The earlier [unpublished migration rollback](../../../../../archive/experiments/proto/archive/runtime/migration-rollback/README.md)
could keep old state intact because its candidate never escaped. The earlier
[interior-pointer migration](../../../../../archive/experiments/proto/archive/runtime/migration-interior-pointers/README.md) established
that copying scalar state does not translate aliases. This experiment adds
the concurrent acquisition and actual lifetime consequence after failed
publication. See the [lesson](../../../../../archive/lessons/px1-rollback-published-reference.md).
