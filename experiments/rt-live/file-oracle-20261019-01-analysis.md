# Native-output checks trigger task-view rollback after a successful exit

The shared `tools/rt.py run` interface now accepts `native_stdout` on a named
synchronous exec. It runs native Linux separately first, transfers the actual
exported bytes into the compiled guest, and gives the existing workload service
an `expected_stdout` file. After the owned process tree drains, the service
compares exact bytes. An output-only mismatch returns -EBADMSG while preserving
`workload_errno:0` and `wait_status:0`. With `rollback_on_failure:true`, the same
ordinary task-view journal restores the preceding selection. This adds work to
cold workload control, with no change to component entry dispatch or ordinary
calls. Existing task-dispatch per-call cost remains unmeasured.

Four KVM boots on three already linked file syscall entries pass **16,384 file
transactions, 340,096 invariant checks and 16 external native/compiled output
comparisons**. Sixteen in-guest comparisons report fifteen matches and one
**deliberately wrong-oracle negative control**. That control returns -74 after
successful exit, drains, and restores all three group0 bindings to version1;
group1 remains on version2. The next real workload phase records811 transaction
ownership changes with positive overlap. Observers attribute **36,864 compiled
entry calls** across both compiled guests, including the rejected trial and its
restored successor. New linked names: **0**; actual faulty compiled algorithms:
**0 observed**. This is a reusable differential-to-rollback step, not acceptance
of distinct mutable policies or usefulness over every uniform choice.

Raw: `results/rt-file-oracle-20261019-01/`. The plan generator supplies data to
one shared build/run/report interface; it implements no guest runner. Each run
uses two co-running process groups sharing one inherited memfd/open-file
alias graph. The [previous file trial](file-trial-20261019-01-analysis.md)
describes its original-source wrappers, native helper boundaries and checked
size/bytes/f_pos/sequence obligations. This step reuses those admitted objects
and freshly builds the cold controller; it claims no new source compilation,
verifier rule, kernel patch, KOperation or whole-image batch.

## Actual oracle and recovery controls

`matched` transfers the matching native phase output for every worker. All8
comparisons pass and no automatic rollback occurs; both selected groups retain
version2 until unlink. `mismatch` deliberately supplies native group0's
**before** output as its **trial** oracle. Phase and sequence fields differ,
even though both strings are68 bytes. The workload itself is unchanged and all
its state checks and exits succeed. This is an oracle-selection negative
control, not an introduced kernel defect or an observed bad compiler algorithm.
The other7 comparisons match. All16 external comparisons against the correct
native phases also match; the negative in-guest result remains explicit.

The failure reply contains `errno:-74`, `reason:stdout_differential`,
`workload_errno:0`, `wait_status:0`, `children_drained:true`, and the actual
nested rollback receipt: errno0, three version1 bindings, history depth1.
The failed PID's calls retain its version2 birth binding; the next group0
worker executes version1 while its peer uses version2. Both session journals
end native with history depth0. [Every command and actual reply](../../archive/experiments/rt-live/file-oracle-20261019-01-data/application/commands.csv),
[oracle and output bytes, including the negative reference](../../archive/experiments/rt-live/file-oracle-20261019-01-data/oracles.csv),
[rollback receipt](../../archive/experiments/rt-live/file-oracle-20261019-01-data/application/rollbacks.csv),
[matched execution readback](../../archive/experiments/rt-live/file-oracle-20261019-01-data/matched-live/readback.csv),
[mismatch execution readback](../../archive/experiments/rt-live/file-oracle-20261019-01-data/mismatch-live/readback.csv).

The host reader recomputes each comparison from exported oracle/stdout bytes;
a reported comparator flag alone receives no credit. Host process controls
cover NUL-containing output, successful exit with incorrect output, detached
descendant output after the leader exits, missing/malformed oracle input and
asynchronous refusal. Transport controls refuse failed native launches, missing
reference artifacts, ambiguous references and path escape. Actual compact KVM
receipts replay after raw retirement; changing their oracle bytes must fail.
Together with the prior failure/lifetime controls, **33 host controls pass**.
These are host diagnostics, separate from the four KVM boots.

Native-dependent plans serialize the two boots even if guest concurrency was
requested. Independent plans keep the existing concurrency behavior. Native
bytes are read before a worker starts; comparison follows descendant drain.
Malformed or unavailable oracle input cannot launch a worker. `expected_stdout`
is synchronous-only. Global exec may compare output, but automatic selection
rollback remains task-scoped. Explicit negative expectations only validate the
actual error; they do not suppress it.

## Shared-state checks and limits

Each worker performs512 transactions in each of four phases. Every guest's
transaction sequence is contiguous, without gaps or duplicates; both groups
retain one stable nonzero device/inode identity. All size, zero-fill, data,
alias-position, invalid-argument and owner-count checks pass. The compiled
selected phases show641–973 ownership changes with positive request-loop
overlap; mismatch's restored phase shows811. [All16,384 transaction rows](../../archive/experiments/rt-live/file-oracle-20261019-01-data/application/jobs.csv),
[object/process checks](../../archive/experiments/rt-live/file-oracle-20261019-01-data/application/processes.csv),
[overlap and ownership order](../../archive/experiments/rt-live/file-oracle-20261019-01-data/application/windows.csv).

Representation, kernel locking, ownership and lifetime obligations remain the
previous bounded same-source/native-helper case. The application directory
lock serializes each multi-syscall transaction. No general cross-version
kernel-writer compatibility proof, layout migration or arbitrary in-flight
interior-function replacement is established. Completed file effects remain
committed and are checked by later workers. This restores code selection; it
does not undo file data, allocation or external effects, recover a worker killed
while holding that application lock, or prove exact physical code retirement.

The three roots remain `__x64_sys_ftruncate`, `__x64_sys_fallocate` and
`__x64_sys_fsync`; their state-changing helpers remain native. They are two
resident copies of the same source, not two distinct mutable algorithms.
PoC5 joint state/effect rollback and full PoC6 usefulness remain unaccepted.
The earlier getgroups adaptive-uniform counterexample is unchanged.

## Measured workload cost and identities

All joint loop makespans are retained, including regressions. Entry-count
observers are attached in these runs; the values include transaction checking,
contention and observer overhead, and exclude cold link/rollback/output
comparison. They are neither per-call binding prices nor causal policy gains.

| Run/phase | Native ms | Compiled ms | Ratio |
|---|---:|---:|---:|
| matched/before |22.052|17.277|0.783|
| matched/trial |18.027|14.329|0.795|
| matched/after |12.957|13.090|1.010|
| matched/native restored |11.295|9.570|0.847|
| mismatch/before |19.680|32.377|1.645|
| mismatch/trial |20.401|13.748|0.674|
| mismatch/after |15.355|13.441|0.875|
| mismatch/native restored |13.096|9.128|0.697|

[Exact cost windows](../../archive/experiments/rt-live/file-oracle-20261019-01-data/costs.csv) and
[transaction median/p95/p99/max](../../archive/experiments/rt-live/file-oracle-20261019-01-data/application/distributions.csv).
The matching task-capable image is bzImage SHA256
`c5ec1ded983fae6dc74b500b824256fdce331130281470aa0bf5378afa99acaf`,
vmlinux SHA256 `5320f468cbedeea50395264ebe1c18f9070db6eaa93a3d8db844a0238ed83af3`.
Actual guests report Linux7.1.8, Clang/LLD18.1.3, #6 SMP PREEMPT Oct12,
TSC before/after. This is the retained task-catalog image, not the current
checkout kernel gitlink. Native is a separate boot of that image without
selected compiled entries. [Input hashes](../../archive/experiments/rt-live/file-oracle-20261019-01-data/identities.csv),
[actual clock/version readback](../../archive/experiments/rt-live/file-oracle-20261019-01-data/clocks.csv).

Exact build, plan and run argv, frozen runtime sources, raw candidate load/
entry refusals and execution outputs remain under the raw root. The final
host reader adds independent byte replay to the executed controller/transport
snapshot; both actual runs pass it. Reproduce using the command documented in
[the common framework README](../rt-component-runtime/README.md), generate file
plan data with `file_trial_plan.py --native-oracle matched` or `mismatch`, then
use the same `tools/rt.py run`. Extract with:

```sh
python3 experiments/rt-live/file_trial_analyze.py \
  --raw results/rt-file-oracle-20261019-01 --runs matched mismatch \
  --out archive/experiments/rt-live/file-oracle-20261019-01-data/application
python3 tools/rt.py report-task \
  --run results/rt-file-oracle-20261019-01/mismatch --out LIVE
python3 -m unittest runtime.tests.test_native_oracle runtime.tests.test_task_workload runtime.tests.test_failure_rollback
```


After evidence `78145d88b` was pushed, retirement removed **2,325 inactive
owned files /22,327,041 logical bytes across34 paths**, largest first. This
includes the new frozen build snapshot, duplicate staged plans, raw guest arms,
serial/tar copies and oracle copies, plus the preceding pushed file-trial
controller superseded by the new compatible controller. Active original
objects/fields, application, observer, current controller, matching image/SDK,
source archives, input/build/run receipts and original plan data remain. Both
RT build roots remain below3GiB. The raw arm paths in the reproduction commands
above are now historical; all33 host controls and both compact named execution
readbacks still pass after cleanup. The committed CSVs retain every transaction,
comparison byte and command/reply. [Retirement inventory](../../archive/experiments/rt-live/file-oracle-20261019-01-data/retirement.csv).
