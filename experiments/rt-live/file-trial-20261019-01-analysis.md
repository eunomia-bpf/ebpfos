# Failed file workloads restore the preceding task view after drain

The shared named task service now accepts `rollback_on_failure: true` on a
synchronous `exec`. A failed workload first drains its owned process tree, then
attempts one ordinary journal rollback at the existing native bpf selection
boundary. The reply preserves the workload error and includes the actual
`failure_rollback` receipt. Success keeps the selected view. Global scope refuses
this option; asynchronous spawn does not accept it. No ordinary component call
acquires a new instruction, lock, counter or lookup from this option. Existing
task-dispatch costs remain unmeasured.

The selected component comprises **three existing real syscall entries**:
`__x64_sys_ftruncate`, `__x64_sys_fallocate`, `__x64_sys_fsync`. Two process groups
use two resident copies of the same original-source wrappers on one shared
mutable memfd/open-file description. Four final KVM boots pass **10,240 file
transactions, 212,608 checks and 16 exact native/compiled stdout comparisons**.
Both compiled guests perform the requested automatic rollback after the
intentional exit7. The observed guest attributes **4,608 compiled entries**,
including calls by the failed trial and the subsequent restored-version worker.
New linked names: **0**. This advances same-source mutable-state coverage;
two different mutable policies, usefulness and full PoCs5/6 remain unaccepted.

Raw: `results/rt-file-trial-20261019-01/`. All compilation, current-image KVM
admission, named selection and guest execution use `tools/rt.py source`, `build`,
`run` and `report-task`. The plan generator supplies command data only. No
whole-image batch, kernel patch, new registration/KOperation, verifier semantic
or budget change, private verifier, interpreter or JIT is introduced.

## Source and execution identities

The original wrappers are freshly extracted from retained unmodified `fs/open.c`
and `fs/sync.c`, compiled with the retained source pipeline, and independently
checked as three complete graphs on the task-capable image. All3 admit and emit;
load drivers contain14/15/13 instructions and two global functions each. Actual
field tables and entry/native prototypes are checked normally. The wrappers
still invoke the declared native `ksys_ftruncate`, `ksys_fallocate` and `do_fsync`;
the state-changing VFS logic below those boundaries remains native. This is not
a complete compiled file/allocation subsystem or two distinct algorithms.
[Loads](../../archive/experiments/rt-live/file-trial-20261019-01-data/source-loads.csv).

Execution uses the retained task-catalog image, bzImage SHA256
`c5ec1ded983fae6dc74b500b824256fdce331130281470aa0bf5378afa99acaf`,
vmlinux SHA256 `5320f468cbedeea50395264ebe1c18f9070db6eaa93a3d8db844a0238ed83af3`.
Actual guest version is Linux7.1.8, Clang/LLD18.1.3, #6 SMP PREEMPT Oct12.
It differs from both the getgroups ed435 image and the current shared checkout's
kernel gitlink. The controller uses the retained SDK; real image admission and
entry checks run again instead of importing the old22-entry verdicts.
[Inputs](../../archive/experiments/rt-live/file-trial-20261019-01-data/identities.csv),
[clock/version readback](../../archive/experiments/rt-live/file-trial-20261019-01-data/clocks.csv).

## Mutable alias graph and compatibility obligations

A native launch prefix constructs one memfd and leaves descriptor200 inherited
by both controllers and their workers. Each worker duplicates that descriptor.
The workload changes file size, preallocates beyond EOF with KEEP_SIZE, writes
and reads through aliases, syncs, and checks the shared file position. It checks
zero-fill on growth, unchanged length after preallocation, stable inode/device,
per-owner data and a shared sequence/count invariant. Invalid-length/offset and
bad-fd calls must retain native errno behavior. A directory lock serializes the
multi-syscall application transaction; native VFS helpers retain their own
kernel synchronization and reference handling.

| Obligation | Actual check and scope |
|---|---|
| Representation | Same image BTF/native entry prototypes, unchanged wrapper and kernel object layouts; same-source code copies |
| Field invariants | Every transaction checks sequence=sum(owner counts), expected own count, i_size, alias bytes and f_pos |
| Synchronization/lock order | Application transactions use one directory lock; unchanged native VFS helpers preserve their kernel locking; arbitrary kernel-writer interleavings are not proved |
| Ownership/lifetime | One inherited memfd, duplicate aliases and native fd references; stable nonzero device/inode per boot; no reopening of a pathname |
| Callbacks/in-flight calls | Synchronous syscall wrappers; failed child tree drains before parent self-selection; the peer retains its independent view |
| Migration/rollback | Layout unchanged; code binding returns to the preceding three-entry view; completed file effects are intentionally retained |

Per-transaction sequence export reconstructs every committed operation. Each
phase's union is exactly the contiguous expected sequence, without gaps or
duplicates. The final cost guest records239–789 owner changes in selected
phases; its native guest records397–541. Some shorter observed controls have
only one owner transition and nonoverlapping request loops; those actual
intervals remain in the table and receive no request-overlap credit. The
observed compiled after-rollback phase has139 owner changes with the two
versions active together. Inode identity is scoped to one guest, not compared
as an object identity across native and compiled kernels.
[Complete histories](../../archive/experiments/rt-live/file-trial-20261019-01-data/application/jobs.csv),
[window order/overlap](../../archive/experiments/rt-live/file-trial-20261019-01-data/application/windows.csv),
[object and process records](../../archive/experiments/rt-live/file-trial-20261019-01-data/application/processes.csv).

The failure is injected **after** the worker completes valid transactions,
releases its application lock, closes its duplicate and emits its checked
result. Workload errno remains -ECHILD with wait_status1792; the nested rollback
acknowledges version1/history depth1. The next worker actually calls version1;
the successful peer remains on version2. Counts for the failed PID are credited
to its version at birth, before applying the nested restoration to later PIDs.
All final journals end native with zero history. A failed or unacknowledged
restoration receives no success credit from the reader.
[All final commands](../../archive/experiments/rt-live/file-trial-20261019-01-data/application/commands.csv),
[rollback receipts](../../archive/experiments/rt-live/file-trial-20261019-01-data/application/rollbacks.csv),
[generic named readback](../../archive/experiments/rt-live/file-trial-20261019-01-data/live/readback.csv),
[per-entry execution](../../archive/experiments/rt-live/file-trial-20261019-01-data/live/functions.csv).

This does not undo data effects: the trial's committed sequence increments,
file changes and bytes remain and are checked by the next workers. It is not
joint state/effect rollback, recovery from a worker killed while holding the
application lock, arbitrary native-object migration, remote child replacement,
or exact physical reclamation proof. The option responds to workload startup/
exit errors; cross-guest differential checks remain the host pipeline's check,
not a new in-guest native oracle.

## Whole-workload cost and retained failures

Only the observer-free history pair supplies cost credit:512 transactions per
process/window. All four joint loop makespans are retained:

| Phase | Native ms | Compiled ms | Ratio |
|---|---:|---:|---:|
| Before |21.009|30.421|1.448|
| Trial |20.328|10.093|0.496|
| After rollback |12.627|11.781|0.933|
| Native restored |13.991|13.206|0.944|

The before regression is retained. These include application lock contention,
checks and ordinary file syscalls, and exclude cold compilation/linking,
rollback and final child exit. They establish neither binding price nor a
causal policy benefit. Full per-process median/p95/p99/maximum transaction
latencies are exported; per-call binding median/tail remain unmeasured.
[All costs](../../archive/experiments/rt-live/file-trial-20261019-01-data/cost-batches.csv),
[distributions](../../archive/experiments/rt-live/file-trial-20261019-01-data/application/distributions.csv).

Eleven KVM boots occurred:one source-admission guest and five native/compiled
pairs. The first pair fails because the fixture passed `int -1` as a variadic
64-bit length/offset: native and compiled both received positive4294967295,
producing two failed checks per transaction. Native disassembly confirms32-bit
EDX/ECX setup before and64-bit RDX/RCX setup after the correction.
[Argument setup](../../archive/experiments/rt-live/file-trial-20261019-01-data/native-argument-width.csv).
The native launcher stopped after
its first phase. That pair receives no acceptance/timing credit. Corrected
full-width signed arguments and explicit process-group creation pass two
intermediate pairs. The final two pairs add transaction-sequence export so
interleaving is observed rather than inferred; intermediate timing is not
pooled into the final numbers. All actual clocks are retained.
[All attempts](../../archive/experiments/rt-live/file-trial-20261019-01-data/attempts.csv),
[initial failed checks](../../archive/experiments/rt-live/file-trial-20261019-01-data/initial-errors.csv).

An initial host snapshot followed the SDK symlink and refused dangling non-x86
header links; preserving symlinks repaired that copy before any build/guest.
Twenty-two host controls pass, including historical354-call and16,992-call
readbacks, missing/wrong rollback, undrained trees, failed restoration, unexpected
undo after success, global refusal, and counterfactual relabeling of the failed
trial or its restored successor. These are host diagnostics, distinct from KVM.
[Controls](../../archive/experiments/rt-live/file-trial-20261019-01-data/controls.csv).

The generic command is documented in
[the framework README](../rt-component-runtime/README.md).
Generate plan data with `file_trial_plan.py --help`, then run it through
`tools/rt.py run --guest-jobs 1`. All exact source/build/plan/run commands and
before-launch hashes remain under the raw root. Re-extract with:

```sh
python3 experiments/rt-live/file_trial_analyze.py \
  --raw results/rt-file-trial-20261019-01 \
  --out archive/experiments/rt-live/file-trial-20261019-01-data/application
python3 tools/rt.py report-task \
  --run results/rt-file-trial-20261019-01/observed-history --out LIVE
python3 -m unittest runtime.tests.test_failure_rollback runtime.tests.test_task_workload
```

Strong usefulness over adaptive uniform remains failed for the closed getgroups
case. This step provides a reusable failure-to-rollback interface and bounded
same-source mutable-file evidence; it does not close that stronger requirement
or add new whole-image names. Verified caller closure beyond thin syscall
wrappers remains the next component boundary; entry-refusal classes remain
secondary with P.


After evidence `85e179646` and complete status/receipt extracts `907c56314`
were pushed, retirement removed **3,494 inactive owned files and one symlink /
23,768,553 logical path bytes across86 paths**, largest first. Source/runtime
snapshots, commands, input/build/admission receipts, the active three-entry
catalog and its real objects/fields, controller/application and matching image/SDK
remain. Both RT build roots are below3GiB. Raw guest-arm and intermediate build
paths above are now historical. Replaying the pushed named tables after cleanup
still yields3 functions/4,608 compiled calls/one observed failed workload; all
four final session histories restore native, and all10,240 transaction rows and
212,608 checks remain readable. [Inventory](../../archive/experiments/rt-live/file-trial-20261019-01-data/retirement.csv).
