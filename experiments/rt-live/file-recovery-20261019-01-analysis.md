# Recover a failed automatic task-view rollback without consuming history

The shared named runtime now carries a failed automatic rollback through its
ordinary pending-selection protocol. Task exec can apply the existing
`selection_transport` diagnostic to its nested rollback. The reader accepts
an explicitly expected nested error, keeps selection unknown and history
unchanged, requires the execution barrier, and checks later recovery separately
from the requested history undo. Ordinary requests still reject failed
restoration by default. No new component-call operation, kernel change,
verifier rule/budget, KOperation or whole-image batch is introduced.

Four KVM boots on three already linked file entries pass **16,384 shared-file
transactions, 340,096 invariant checks and 16 correct external native/compiled
output comparisons**. Two deliberately wrong-oracle controls produce real
output-only failures after exit0. Both automatic restore attempts fail with
-EPERM, retain pending recovery and block the next exec with -EOWNERDEAD and
no child PID. Healthy recovery acknowledges version2/history2; a separate
rollback restores version1/history1. The peer keeps version2. Subsequent shared
file work passes with509/319 ownership changes and positive overlap.
Observers attribute **36,864 compiled calls** to the real workload birth
versions. All final histories restore native. **36 host controls pass.**
New linked names0; per-call cost unmeasured; full mutable-policy usefulness and
PoCs5/6 remain unaccepted.

Raw: `results/rt-file-recovery-20261019-01/`. Plan generation supplies data to
`tools/rt.py build/run/report-task`; no separate guest runner is added. Original
objects and application are reused from the [file trial](file-trial-20261019-01-analysis.md),
with the [native-output comparison](file-oracle-20261019-01-analysis.md).
This step does not recompile original Linux bodies or claim new admissions.
The three roots are `__x64_sys_ftruncate`, `__x64_sys_fallocate` and
`__x64_sys_fsync`; state-changing helpers remain checked native calls.

## Two actual transport failures

Each compiled boot loads two resident same-source copies. Group0's trial uses
version2; its oracle deliberately names the separately run native **before**
output rather than the trial output. The actual worker succeeds and its correct
trial output matches native externally. The wrong reference is a negative
control, not evidence of a bad compiled algorithm. Its outer reply retains
errno-74, workload_errno0, wait_status0 and complete descendant drain.

| Transport | Kernel-enforced fault | Nested restore receipt |
|---|---|---|
| frozen | Request map is successfully frozen; update refuses before dispatch | errno-1, recovery_pending=true, selection_known=false, history2 |
| write-only | Unchanged manager uses BPF_F_WRONLY(16); program execution precedes the forbidden userspace reply lookup | errno-1, recovery_pending=true, selection_known=false, history2 |

Both temporary manager preparations return0. The normal manager remains
healthy; candidate bytes and ABI checks are unchanged. An error after dispatch
can hide a changed selection, so the logical last-acknowledged bindings are
not credited as a known physical state. No direct pending-kernel-stack or
physical-lease-count observation is claimed in this run.
[Transport preparation](../../archive/experiments/rt-live/file-recovery-20261019-01-data/transports.csv),
[full commands/replies](../../archive/experiments/rt-live/file-recovery-20261019-01-data/application/commands.csv),
[failed automatic attempts](../../archive/experiments/rt-live/file-recovery-20261019-01-data/application/rollbacks.csv).

The owner already arms its journal before selection and retains both descriptor
leases on error. Its execution barrier returns -130 before spawning another
worker. The first healthy rollback cancels that interrupted selection attempt,
returning to its pre-attempt version2 and retaining history depth2. It is not
the history undo the caller originally requested. A second healthy rollback
then consumes history and selects version1 at depth1. Both final session
histories end native at depth0. These distinct transitions are checked by the
shared reader, including actual binding identities and `recovered_pending`.
[Recovery protocol](../../archive/experiments/rt-live/file-recovery-20261019-01-data/protocol.csv),
[acknowledged recoveries](../../archive/experiments/rt-live/file-recovery-20261019-01-data/application/recoveries.csv),
[frozen execution readback](../../archive/experiments/rt-live/file-recovery-20261019-01-data/frozen-live/readback.csv),
[write-only execution readback](../../archive/experiments/rt-live/file-recovery-20261019-01-data/write-only-live/readback.csv).

`expect_failure_rollback_errno:-1` and `expect_recovery_pending:true` are host
expectations for this deliberate control, not runtime instructions to hide an
error or claim restoration. Without those declarations, the real nested
failure still fails readback. Counterfactuals reject skipping recovery, popping
history during recovery or relabeling failed restoration as success. The36 host
controls include both actual compact KVM histories, prior output-byte replay,
process-tree drain and birth-version checks. They are diagnostics distinct
from the four real KVM boots.

## Shared state and measured workload

Two process groups inherit one memfd/open-file description and duplicate
aliases. The unchanged512-transaction workers check sequence=sum(owner counts),
size, zero-fill, owner bytes, file position, identity, negative argument errno
and final counters in four phases. Each guest's union is contiguous without
gaps/duplicates. An application directory lock serializes the multi-syscall
transaction; unchanged native VFS helpers retain their kernel synchronization.
Group0's failed trial executes version2; the next selected worker really
executes version1 while group1 stays on version2.
[Every transaction](../../archive/experiments/rt-live/file-recovery-20261019-01-data/application/jobs.csv),
[objects/processes](../../archive/experiments/rt-live/file-recovery-20261019-01-data/application/processes.csv),
[overlap/order](../../archive/experiments/rt-live/file-recovery-20261019-01-data/application/windows.csv).

Completed file effects remain committed through both recovery operations.
No inverse is replayed, because this experiment requests no data inverse.
It does not establish joint state/effect undo, recovery after death while
holding the application lock, changed layouts, arbitrary kernel-writer
compatibility, remote child switching or exact physical retirement. Both
versions remain same-source wrappers; distinct mutable algorithms and a
conflicting-policy performance win remain open. The getgroups adaptive-uniform
counterexample is not rerun or superseded.

All observer-attached joint loop costs remain, including regressions. These
include contention and checks and exclude cold recovery/comparison. They are
neither isolated binding prices nor causal algorithm benefits.

| Run/phase | Native ms | Compiled ms | Ratio |
|---|---:|---:|---:|
| frozen/before |23.885|24.055|1.007|
| frozen/trial |19.512|10.611|0.544|
| frozen/after |12.158|12.515|1.029|
| frozen/native restored |13.324|7.495|0.563|
| write-only/before |26.687|21.847|0.819|
| write-only/trial |20.949|18.567|0.886|
| write-only/after |13.883|10.961|0.790|
| write-only/native restored |14.826|11.417|0.770|

[Exact windows](../../archive/experiments/rt-live/file-recovery-20261019-01-data/costs.csv),
[median/p95/p99/max transaction latency](../../archive/experiments/rt-live/file-recovery-20261019-01-data/application/distributions.csv),
[all captured oracle/output bytes](../../archive/experiments/rt-live/file-recovery-20261019-01-data/oracles.csv).

## Remaining component and refusal barriers

The primary distinct mutable-policy demonstration has not passed its
acceptance criterion. Current file replacements call native state-changing
helpers; the preceding complete pipe/allocation cut remains blocked on native
entry/provider, callback, typed pointer/reference and context obligations.
Repeating these same-source tests supplies no new names or conflicting-policy
benefit. This step repairs the shared recovery reader used by those trials;
it does not count as completion of that demonstration.

Inspection of P's current saved argument-zero breakdown finds167 callbacks
whose native void pointee would need a96-byte bpf_raw_tp_link,141 without
patch sites and26 with sites. Accepting that mismatch would need actual
registration-to-invocation data/lifetime/context contracts, not erased types.
The other saved domains remain visible. No new entry-class run, generic ABI
repair or linked gain is claimed here. [Existing failure-domain extract](../../archive/experiments/rt-live/file-recovery-20261019-01-data/entry-domain-barriers.csv).

Execution uses the retained task-catalog Linux7.1.8#6 image, Clang/LLD18.1.3,
with TSC before/after: bzImage SHA256
`c5ec1ded983fae6dc74b500b824256fdce331130281470aa0bf5378afa99acaf`,
vmlinux SHA256 `5320f468cbedeea50395264ebe1c18f9070db6eaa93a3d8db844a0238ed83af3`.
It differs from the current shared kernel gitlink. Native Linux runs in a
separate boot with no selected replacement. [Input hashes](../../archive/experiments/rt-live/file-recovery-20261019-01-data/identities.csv),
[clock/version readback](../../archive/experiments/rt-live/file-recovery-20261019-01-data/clocks.csv).
Exact argv and frozen source snapshots remain raw. The common command is
[documented here](../rt-component-runtime/README.md); generate file plan data
with `--native-oracle mismatch --rollback-transport frozen` or `write-only`,
then use `tools/rt.py run`. Re-extract with:

```sh
python3 experiments/rt-live/file_trial_analyze.py \
  --raw results/rt-file-recovery-20261019-01 --runs frozen write-only \
  --out archive/experiments/rt-live/file-recovery-20261019-01-data/application
python3 -m unittest runtime.tests.test_failure_rollback runtime.tests.test_native_oracle runtime.tests.test_task_workload
```


After evidence `d91c7ac93` was pushed, retirement removed **2,333 inactive
owned files /22,519,211 logical bytes across34 paths**, largest first.
The frozen build snapshot, duplicate staging/plans, raw guest-arm directories,
serial/tar and oracle copies, and superseded file-oracle controller are retired.
Current controller, original objects/fields, application, observer, matching
image/SDK, source archives, input/build/run receipts and original plan data
remain. Both RT roots stay below3GiB. Raw arm paths above are historical;
all36 host controls and both compact named readbacks still pass after cleanup.
[Retirement inventory](../../archive/experiments/rt-live/file-recovery-20261019-01-data/retirement.csv).
