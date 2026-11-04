# Cross-component admission and the set that must drain

`results/px1-drain-cross-component-20261010a/` executed the native module in
[probe.c](probe.c). The run distinguishes a progress problem from premature
quiescence: component-local permissions blocked cross-calls, while broader
permissions combined with component-local draining let an old call enter
after publication. The adjacent [measurements.csv](measurements.csv) contains
96 component records from 48 cases, the module result and separately labeled
derived totals (98 records, 23,788 bytes). [extract.py](extract.py) checks
both component records together, including the intermediate checkpoint and
publication order. All 41-field rows were intact; extraction repaired no raw data.

## Small setup and controlled order

Two gates use native Linux wait queues, a shared spinlock and separate active
counts. Each has generation tag 1, a closed flag and a publication flag. Entries
use `prepare_to_wait`, `schedule` and `finish_wait`; admission and exit update
the count under the spinlock. A native manager thread for each gate closes it
and waits on a common drain wait queue. These are generation-tag experiments;
no different compiled function bodies or layouts are loaded, and no code or
data is retired.

One parent kernel thread enters each component while both gates are open.
Each captures a permission record containing its origin and both initial
generation tags. Both stay active while awaiting a trigger. The controller
starts the managers in the selected close order and waits for both closures.
It then starts an unrelated late caller for each component and observes their
actual blocked entry completions before triggering either parent.

Every parent first makes a same-component descendant call and returns from it.
It then enters the other component, returns from that cross-call and leaves
its originating component. There is no recursive call back from the descendant;
the two parent dependencies form the tested cycle under closed gates.
Each permission is stack-resident and live until its parent returns. Late
callers receive no permission. Three policies are compared:

| Policy | Descendant admission | Manager's drain condition |
| ---: | --- | --- |
| 0 | Permission only for its originating component | Own active count zero |
| 1 | Permission for both captured old generations | Own active count zero |
| 2 | Permission for both captured old generations | Both active counts zero |

Managers in policy 2 still close and publish separately. Their drain condition
reads both counts under the shared lock; this is a known pair of dependencies,
not atomic publication of arbitrary components or discovery of a call closure.

The controller chooses a first parent. In policy 0 it waits for that parent's
cross-call to block, then records the intermediate checkpoint. In policies 1
and 2 it waits for the first parent to return. Policy 1 additionally waits for
that parent's own component manager to publish before taking the checkpoint.
Only then is the second parent triggered. Thus policy 1 deliberately exposes
the future old call after local publication without depending on a race.

After the second parent blocks (policy 0) or both parents/managers complete
(policies 1/2), the controller observes for 3 or 20 ms and snapshots counts,
queue flags, actual entry-list lengths and publication. In policy 0, a teardown
override then permits cross-component descendants and changes the managers to
wait for both counts. It keeps ordinary admission closed. The observed local
policy is not presented as having drained without that intervention.

After both publications, the controller reopens the gates, lets the late callers
finish and joins all six threads with `kthread_stop_put`. The matrix is three
policies × two close orders × two first-parent choices × two observation
durations × two repeats: 48 cases.

## Observed progress and publication

| Policy | Cases | Both drains stalled at observation | Old cross-entries after destination publication | Both managers published before observation |
| --- | ---: | ---: | ---: | ---: |
| Local permission, local drain | 16 | 16 | 0 after teardown override | 0 |
| Pair permission, local drain | 16 | 0 | 16 | 16 |
| Pair permission, pair drain | 16 | 0 | 0 | 16 |

All 32 component snapshots in the stalled cases recorded active=1, cross
waiting=1, late waiting=1, published=0, closed=1, parent returned=0 and two
actual entry waiters. Both local descendant calls had already succeeded with
tag 1. The problem was entry into the other closed component. The bounded
snapshots do not constitute an indefinitely hung execution; under the unchanged
policy, each manager waits for its parent, each parent waits for the other
gate, and ordinary reopening occurs only after publication. The source supplies
that circular dependency. The diagnostic override completed all 16 cases.

In policy 1's intermediate checkpoint, the first parent's component had active=0
and published=1. The other component still had its original parent active=1
and published=0. The second parent then entered the already published first
component using its captured tag 1. `old_after_publish=1` records this under the
admission lock. There was exactly one such entry per case, regardless of close
order or which parent went first. Local publication had observed active=0;
that count did not cover a future entry from the still-live parent elsewhere.

Policy 2's intermediate checkpoint instead had active=0 for the first parent's
component, active=1 for the other, and neither published. After the second
parent's cross-call and return, both counts reached zero and both managers
published. Every cross-call's admission and return preceded both publications.
In all 16 controls, no old-tag entry arrived after destination publication.
Policy 0's teardown uses that paired drain too, so it introduces no such early
old entry while releasing the bounded experiment.

All 96 component records report parent/local/cross tags 1 and late tags 2.
Peak active count was 2 per component. Both managers published with own
active count zero, all final active counts were zero and entry queues were
empty after joins. All error counters were zero. Each of the 96 unrelated
callers stayed blocked during observation, including after progressing
policies had published; reopening occurred only after both publications.

Each CSV row is keyed by case `index` and `component`. Component-local queue,
count and publication fields describe that gate. `root_gen`, `local_gen`,
`cross_gen`, `cross_begin_ns`, `cross_end_ns` and `old_after_publish` describe
the parent originating there, whose cross-call destination is `1-component`.
This distinction is needed when comparing admission to destination publication.

The module reported `cases=48 status=pass`. Removal succeeded, followed by
`PX1_EXIT=0` and guest poweroff. Passing checks include the intended stalls and
old entries after local publication; they are not successful-retirement claims.

## Timing evidence and limits

`cross_wait_ns` covers the originating parent's cross-entry routine through
successful admission. `drain_ns` runs from that row's component closure to its
publication. Closure intervals include manager/caller startup, controller
handoffs and scheduling. Policy 0 also includes its imposed observation and
teardown override. Policies 1 and 2 publish before observation begins.

| Policy | Component samples | Cross admission minimum ns | Maximum ns | Closure-to-publication minimum ms | Maximum ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Local permission/local drain, then override | 32 | 3196760 | 20583010 | 4.102660 | 23.064480 |
| Pair permission/local drain | 32 | 260 | 990 | 0.340230 | 0.984790 |
| Pair permission/pair drain | 32 | 290 | 1670 | 0.398500 | 11.313500 |

The eight stalled 3 ms cases observed for 3.137920–3.181290 ms; their 16
cross-entry intervals were 3.196760–3.447080 ms. The eight stalled 20 ms cases
observed for 20.160210–20.209340 ms; cross intervals were
20.268280–20.583010 ms. These short, instrumented observations do not establish
an ordinary-call cost, universal drain bound or performance ranking. The
paired drain's 11.313500 ms closure outlier includes delays that are not isolated
from scheduling and setup.

This is one known two-component call dependency with parent-held permissions.
Detached work, arbitrary recursion, dynamic call-target discovery, layout
migration, version compatibility and actual code reclamation are untested.
In particular, allowing tag 1 after tag 2 publication is deliberately observed
while all native code/storage stays resident. The fixture does not establish
that such an entry could safely execute against a retired version or new layout.
There is no eBPF compilation or verifier admission claim.

## Raw evidence and environment

The first build and KVM run succeeded. The unchanged
[small runner](../rcu-function-switch/run.py) built only this native module
against the existing kernel build and booted its existing image in place with
`-enable-kvm -cpu host -smp 4 -m 512`. It used a small temporary initramfs.
No canonical image, IR or BTF was copied and no whole-image batch ran.
The guest identified Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP
PREEMPT_DYNAMIC, built 2026-10-03 23:25:12 UTC. Recorded tools were GCC 13.3.0
(Ubuntu 13.3.0-6ubuntu2~24.04.1), GNU ld 2.42 and QEMU 8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18).

The console switched to `kvm-clock` at 1.038920 s and reported a watchdog
remote CPU 2 read timeout at 2.605372 s. No later clock-source switch, WARNING,
Oops or kernel BUG was recorded. Loading the native out-of-tree diagnostic
module tainted the guest.

Raw remains untracked and compressed under
`results/px1-drain-cross-component-20261010a/`: `console.log.gz`,
`build.log.gz`, `commands.json.gz`, `compiler-qemu.txt.gz` and `summary.txt.gz`,
totaling 23,276 bytes. Commands and summary were compressed losslessly after
the run. The runner removed temporary build/initramfs files. This analysis
and its adjacent CSV are published before raw deletion; raw is retained.

## What it teaches

The preceding [nested-admission prototype](../drain-nested-admission/README.md)
showed that existing calls can depend on entries that closure excludes. This
experiment adds the boundary between components: permission scope determines
whether those dependencies can execute, while the drain set determines whether
publication can occur before they are finished. The native paired control
accounts for this known dependency without implementing a general switching
protocol. See the [lesson](../../../../../archive/lessons/px1-drain-cross-component.md).
