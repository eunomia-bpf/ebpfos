# A robust notifier call can return failure with state still changed

This analysis cites `results/px1-notifier-robust-rollback-20261010a/`.
[measurements.csv](measurements.csv) has 64 case records, one native module
result and one separately labelled derived-total record: 66 records,
15,062 bytes. Compressed raw remains available. This answers the next question
from [notifier-sleeping-unregister](../notifier-sleeping-unregister/README.md).

## Setup and actual execution

The unchanged small-probe runner built this directory's native C module with
Kbuild against `.build/kvm-test-kernel-x86_64`. GCC was 13.3.0, Ubuntu
`13.3.0-6ubuntu2~24.04.1`; GNU ld 2.42; QEMU 8.2.2, Debian
`1:8.2.2+ds-0ubuntu1.18`. The guest reported Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, SMP PREEMPT_DYNAMIC, built October 3,
2026. The real KVM boot used `-enable-kvm -cpu host -smp 4 -m 512`, the
existing image read directly, and a small temporary initramfs. Builds and
that first guest run succeeded. No canonical image, IR or BTF was copied;
no whole-image batch was run.

Three callbacks own three independent initially-zero fields. Callback i
increments field i on APPLY. One chosen callback can then return
`notifier_from_errno(-EIO)` after making its change. A local-undo variant
first decrements its own field before returning that error. On UNDO,
previously successful callbacks decrement their own fields. One chosen
compensator can instead return `notifier_from_errno(-EBUSY)` before undoing.
The "none" selector is 3, outside the three actual callback positions.

Priority 30,20,10 selects callback order 0,1,2; actual registration order is
2,0,1. Both `blocking_notifier_call_chain_robust` and
`raw_notifier_call_chain_robust` are exercised. The raw setup supplies its
own mutex around registration, the whole forward/compensation call and
unregistration. Its timed interval starts after mutex acquisition. Blocking
uses the API's rwsem. There are no concurrent callers, chain mutations or
state writers. Native callback text and static storage stay resident.

The matrix is chain kind × forward failure position × local undo × undo
failure position, 2×4×2×4=64 cases. Callbacks record actual field values before
and after every invocation, the action/slot, and that invocation's result.
The failing forward callback snapshots all fields after any local undo;
a failing compensator snapshots all fields before its failed undo. Final
fields are inspected after the API returns and the registrations are removed.
The probe never repairs those fields to manufacture a clean result. Storage
is reset only for the next independent case.

## Results

| Outcome | Cases | Final state implication |
| --- | ---: | --- |
| Successful forward chain | 16 | All three applied changes retained |
| Forward failure with all fields restored | 18 | Failing callback cleaned itself; every invoked compensation succeeded |
| Forward failure with retained changes | 30 | Failing callback or earlier successful callbacks still had changed fields |

There were 48 deliberately failed forward calls. In all 24 without local
cleanup, the failing callback's own field stayed changed. Linux never sent
UNDO to that callback. Local cleanup removed its own change in all 24 cases
that enabled it. Of those, 18 then had all fields restored; six still retained
prior callbacks' changes because compensation failed. Across the 48 failures,
40 fields remained changed, in 30 cases. All fields in successful calls stayed
changed as intended; these 48 successful-case fields are excluded from the
"retained failed fields" total.

Compensation ran from the chain head in forward priority order, excluding
the callback that stopped the forward pass. Twelve cases actually invoked a
failing compensator. That compensator returned encoded -EBUSY=32785, stopped
the compensation chain and retained its field. In four of those cases it
also prevented a remaining compensator from being invoked. The outer result
was always the original encoded -EIO=32774, decoded errno=-5, in all 48
forward failures. It did not report compensation's -EBUSY or certify that
state had been restored.

Representative blocking-chain rows:

| CSV index | Forward failure | Local cleanup | Compensation failure | Observed trace | Final fields |
| ---: | ---: | --- | --- | --- | --- |
| 19 | Callback 2 | No | None | APPLY 0,1,2; UNDO 0,1 | 0,0,1 |
| 23 | Callback 2 | Yes | None | APPLY 0,1,2; UNDO 0,1 | 0,0,0 |
| 20 | Callback 2 | Yes | Callback 0 | APPLY 0,1,2; UNDO 0 | 1,1,0 |
| 21 | Callback 2 | Yes | Callback 1 | APPLY 0,1,2; UNDO 0,1 | 0,1,0 |

The raw chain produced the same state and trace for every matched combination.
For example, its corresponding rows are these indices plus 32. Compensation
trace order is an actual observation; this fixture's fields are independent,
so it does not establish what happens when inverse operations depend on one
another. The next prototype question concerns that dependency.

Derived totals across the 64 case records were 144 APPLY calls, 44 UNDO calls,
24 local undos, 12 undo failures, and four skipped compensators. Successful
UNDO calls were 32; thus 144 applied increments minus 24 local decrements
minus 32 successful compensations left 88 changed fields: 48 in successful
calls and 40 in failed calls. Every case had an empty notifier head after
unregistration and zero fixture errors. Empty chains did not mean field
changes had been reverted. The module reported `cases=64 status=pass`;
initialization/removal succeeded and guest `PX1_EXIT=0`. No WARNING, Oops or
kernel BUG appeared.

## Timings and scope

| Chain | Forward outcome | Cases | Timed native call interval, min–max |
| --- | --- | ---: | ---: |
| Blocking | Success | 8 | 0.240–0.270 us |
| Blocking | Failure | 24 | 0.220–0.880 us |
| Caller-locked raw | Success | 8 | 0.140–0.200 us |
| Caller-locked raw | Failure | 24 | 0.140–0.340 us |

Intervals include the API and instrumented callbacks but exclude registration,
unregistration, raw mutex acquisition and console reporting. There is one
sample per combination, no baseline subtraction, and several combinations
exercise different numbers of callbacks. These are small diagnostic timings,
not a comparison of production notifier throughput or compiled-kernel speed.
Raw console switched to kvm-clock at 0.997247 s and reports a remote CPU 1
watchdog read timeout at 2.133447 s. No later clock-source switch is reported.
The run's timing ranges include guest scheduling and clock behavior.

## Source explanation and what it teaches

`kernel/kernel/notifier.c::notifier_call_chain_robust` records the number of
forward callbacks visited. When the forward return has NOTIFY_STOP_MASK,
it invokes the DOWN action from the same chain head with `nr-1` visits and
returns the original forward result. The failing callback is therefore
excluded. The underlying ordinary call-chain loop stops when a DOWN callback
returns a stop result, and the robust wrapper does not propagate that second
pass's result. These source mechanisms explain the actual trace, retained
fields and return values. The two passes require stable chain membership;
this fixture supplies it through native locks.

This behavior is the native compensation protocol, not evidence of a Linux
bug. The component runtime's stronger promise to restore an old version
unchanged requires its own reasoning about partial effects and compensators;
it cannot be inferred from this API's name or return alone. Compilation must
preserve the original callback order, partial stores and error returns. This
experiment does not propose changing native notifier semantics or implement
a product fix, migration generator or effect ledger.

The test uses native code only, with no eBPF admission, code reclamation,
self-unregister, asynchronous effects or arbitrary concurrency. It establishes
these 64 concrete outcomes; it is not a generic proof of every kernel rollback
path. Atomic/SRCU notifier chains do not supply this robust API and were not
substituted for the tested wrappers.

## Evidence and reproduction

Raw contains `build.log.gz`, `console.log.gz`, `commands.json.gz`,
`summary.txt.gz` and `compiler-qemu.txt.gz`, 14,822 bytes total. Temporary
module builds and initramfs were removed by the runner. No failed run directory
was created for this prototype. All 56 observed fields per case were intact;
no serial reconstruction or raw-message filtering was required. The extractor
checks the complete matrix, replays field effects against every callback's
actual trace, checks failure snapshots and final memory, and extracts the
module result separately from totals derived from the cases. Final CSV
regeneration was compared byte for byte before publication.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/notifier-robust-rollback --out results/NEW-RUN
python3 experiments/proto/archive/runtime/notifier-robust-rollback/extract.py \
  --run results/px1-notifier-robust-rollback-20261010a \
  --out experiments/proto/archive/runtime/notifier-robust-rollback/measurements.csv
```
