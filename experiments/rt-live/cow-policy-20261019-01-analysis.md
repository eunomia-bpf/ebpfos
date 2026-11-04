# Forked COW/hash jobs: execution passes, joint usefulness fails

The common runtime now attributes observed compiled calls in a cooperative
fork tree, rather than silently excluding every PID except the exec root.
A real COW/hash workload runs two process groups with different versions of
the already linked `__x64_sys_mlock2` component. **The fixed usefulness criterion
fails:** six probe-free mixed windows take **344.652–357.652 ms**, while the
fastest of thirty retained native/compiled uniform windows takes **330.687 ms**.
Worst mixed / best uniform is **1.081543**. No job mix, sample or threshold is
changed after this result. [Benefit](../../archive/experiments/rt-live/cow-policy-20261019-01-data/benefit.csv),
[every window](../../archive/experiments/rt-live/cow-policy-20261019-01-data/windows.csv),
[all uniform contrasts](../../archive/experiments/rt-live/cow-policy-20261019-01-data/uniform-comparisons.csv).

The four full eligible native/compiled pairs pass **17,408 complete jobs**
(2,176 per guest), every SHA256/datum check, four exact stdout comparisons
and all per-job digest comparisons. The counted pair records **1,918 compiled
calls**: every one of **1,904 timed compiled jobs** plus fourteen separate
pre-timing diagnostic calls. The 272 native-selection timed jobs have zero
compiled entries. The same entry has two real verified versions; **new linked
names0**, and individual function per-call median/tail remain unmeasured.
[Execution](../../archive/experiments/rt-live/cow-policy-20261019-01-data/live/readback.csv),
[each job's version](../../archive/experiments/rt-live/cow-policy-20261019-01-data/job-engagement.csv),
[counted jobs](../../archive/experiments/rt-live/cow-policy-20261019-01-data/jobs-observed-counted.csv),
[first priced jobs](../../archive/experiments/rt-live/cow-policy-20261019-01-data/jobs-observed-fixed.csv),
[second priced jobs](../../archive/experiments/rt-live/cow-policy-20261019-01-data/jobs-cost.csv),
[third priced jobs](../../archive/experiments/rt-live/cow-policy-20261019-01-data/jobs-default-final.csv),
[distributions](../../archive/experiments/rt-live/cow-policy-20261019-01-data/distributions.csv).

Raw is `results/rt-cow-policy-20261019-01/`. Counted `observed-counted/` and
probe-free `observed-fixed/` / `cost/` / `default-final/` are separate populations. Their actual
plans, clocks, every placement and every outlier remain retained. This is a
provided C snapshot/hash fixture using unmodified OpenSSL3.0.13 SHA256, not a
packaged production application. It is different from the closed shared-tmpfs
residency case: pages here are initialized private anonymous memory retained
across fork, and writing requires real COW.

## Common framework change

The default removable entry observer optionally records three actual parent
edges per source call using CO-RE reads of task_struct. The shared observer
loader reuses and exports that map; its hash/key/value layout is checked before
reading a fixed-size userspace value. First edges are retained; a conflicting
edge is atomically marked zero and cannot be made positive again. This is
measurement only: ordinary unobserved component calls gain no operation.

`report-task` uses these edges only for a session with one exec lifetime and
an explicit cooperative view-capability handoff. Each descendant must reach
that root; it may execute only the already checked offered versions. Missing,
zero/conflicting and cyclic paths get no credit. Multiple exec lifetimes do
not get descendant attribution from a PID-only map. Existing root-only results
are unchanged. This is leader-process measurement in the existing guest PID
namespace, not durable identity or general thread/lifetime tracking.

The COW workers use the same `link`, `exec(inherit_views)`, switch and rollback
commands as other named components. Each forked service initializes its own
fresh cooperative manager/owner; copied owner records are never reused.
Disposable job children inherit the selected immutable view and call ordinary
Linux mlock2, SHA256 and munlock; they do not dispatch through a test entry.
All jobs finish before that worker switches again. Producer journals and both
workers return to native before final release.

The original experiment observer was moved into the default observer. Its
1,656-byte fentry instructions, map/rodata bytes, 39 decoded BTF type records
and nine decoded CO-RE accesses match the original counted implementation;
raw BTF string offsets change with filenames. The final default additionally
uses a monotonic atomic conflict marker. Separate small KVM controls execute
the actual generic default and the final map-layout check; these are functional
controls, not additional priced placements. Source, metadata readbacks and
actual objects remain raw. No custom verifier/interpreter/JIT/cache, kernel
change, instruction-budget change or whole-image batch is added.

74 host controls pass, including the new real-tree readback and zero/unrelated/
cyclic parent counterfactuals. The two retained root-only cohorts still report
exactly512 calls each. The existing request-map ELF layout control also runs;
its retired input was restored from its exact prior ZIP solely for that test.
[Common ancestry code](../../runtime/process/task_cohort.py),
[controls](../../runtime/tests/test_descendant_observations.py).

## Workload and checked sharing

A parent initializes a16MiB anonymous snapshot and retains it throughout.
Two workers become separate process groups. Each job forks a disposable child
from its worker's unchanged snapshot. Group0 patches one word in each of4,096
pages and hashes the complete16MiB image; group1 hashes eight unchanged pages.
Both also validate one word in every page, compare the full32-byte hash with
precomputed expected data and release locks before exit. Complete job prices
include fork, locking, hashing, these checks, munlock, result IPC and wait;
whole worker windows also include CSV output. They are not isolated mlock or
binding costs. No process/job-duration outlier is removed.

The fixed batch contains16 writer jobs and256 query jobs. Eight chronological
phases retain uniform deferred, uniform eager, mixed, reverse, deferred,
mixed, eager and final native selection. Work volumes remain identical in all
controls. Both groups overlap in every measured phase.

Before pricing, a diagnostic child measures actual sharing and COW effects.
Both workers see the same nonzero original PFN. Every diagnostic starts with
zero exclusive snapshot pages. Eager locking creates4,096 exclusive pages
before data access and changes the first PFN; deferred locking retains zero
exclusive pages and the original PFN. Both account16MiB VmLck; munlock returns
it to zero. The original worker snapshot remains unchanged after each child.
The image has THP and KSM disabled;4,096-byte pages are checked.
[Per-process/page observations](../../archive/experiments/rt-live/cow-policy-20261019-01-data/processes.csv).

| Obligation | This execution checks | Limit |
|---|---|---|
| Representation/fields | Unchanged layouts; full SHA256, per-page word checks and expected outputs | No layout conversion or new compiled field writer |
| Synchronization/lock order | Co-running process groups share original anonymous pages; COW/locking effects agree with native policy oracles | Native do_mlock, fault/anon-vma and folio machinery owns locks |
| Ownership/lifetimes | Parent/worker snapshots stay live; disposable child locks unwind and processes are waited; PFN/exclusivity observations agree | Exact kernel physical reclamation is not proved |
| Callbacks/in-flight calls | Synchronous syscall completion and child wait precede worker switches; source leases follow fork | No remote frame interruption or asynchronous callback replacement |
| Migration/rollback | No layout change; resident views switch at batch boundaries and worker/producer selections restore native | No two-layout migration or forced failed-switch experiment here |

These are helper-mediated eager/deferred residency policies. The compiled
eager version intentionally drops MLOCK_ONFAULT; native Linux flags0/1 are the
explicit policy oracle. Resource behavior is not unchanged-argument mlock2
equivalence. The native helper implements the allocation algorithms; this
case is **not two independent compiled allocator implementations** and does
not establish the full mutable-writer compatibility acceptance criterion.
Native policy tuning is not promoted to a compiled-kernel algorithm speedup.

## Why the application criterion fails

The policies conflict at the job level. Across all three probe-free placements,
compiled writer medians are18.728–19.856ms with deferred locking versus
16.645–17.887ms eager. Query medians favor deferred:1.237–1.453ms versus
4.850–5.267ms eager. Every chronological control and job tail remains in the
tables; the101.691ms writer tail in one eager window is retained.

At the fixed16:256 volume, the query batch can dominate the joint window.
Changing the writer's policy therefore does not robustly lower total completion
time below all uniform alternatives. This is an inference from the retained
per-group windows, not a causal instruction-cost attribution. This candidate
is closed negative; increasing writer count or dropping a fast uniform window
would be a new study and is not done here. No net-profit, future-job keep or
agent-evolution decision is claimed.

## Attempts, identity and scope

The first pair fails before work: MADV_NOHUGEPAGE returns an error because this
pinned image already has THP disabled. The redundant advice is removed, the
actual configuration is retained, and the SHA256 return/worker status checks
are made explicit. The initial application and raw refusal remain.

A temporary driver matched the exact name `observed`, so `observed-fixed`
actually used the observer-free plan. That healthy fixed-volume pair is kept
as the **first** of the two declared priced placements, rather than discarded.
`observed-counted` is the actual counted pair; `cost` is the second priced pair.
A cached controller rebuild completed before a second label-selector correction,
so `default-final` also ran the full observer-free plan. That unplanned healthy
third placement is included in every comparison. Its initial execution reader
correctly refused to claim observed calls from a plan without an observer.
`default-control` and `hardened` are the actual small functional pairs;each
passes an independent native comparison and28 compiled calls. Their different
job volumes earn no price credit. Actual plans define roles;labels do not.
There are14 boots total:8 full eligible,4 small functional and2 initial failed.
No healthy full observer-free pair is excluded.

All guests use canonical rt-task-catalog-20261018-01, retained Linux7.1.8#6,
Clang/LLD18.1.3, four vCPUs/4GiB and forced TSC. Image SHA256:
`c5ec1ded983fae6dc74b500b824256fdce331130281470aa0bf5378afa99acaf`.
This is separate from WK's whole-image aa8331 and credential ed435a749 images.
The existing L1 image retains its unchanged1M instruction limit and inherited
2,048-subprogram cap versus upstream256. Every offered graph re-loads under
its original typed/native context checks. Canonical inputs are borrowed.

Full usefulness, independent compiled mutable-state algorithms, the per-process
route to the useful VMA predicate and per-call cost remain open. The positive
product result is common fork-tree execution accounting; it does not change
the whole-image linked-name headline.

Replay/extract after restoring this step's replay ZIPs from the repository root
if the expanded own build/raw have been retired:

```sh
python3 tools/rt.py run --plan .build/rt-distinct-components-image-20261018-01/cow-policy/plan-observed/plan.json \
  --work .build/rt-distinct-components-image-20261018-01/cow-policy/replay \
  --out results/rt-cow-replay --guest-jobs 1
python3 experiments/rt-live/cow-policy/analyze.py --raw results/rt-cow-policy-20261019-01 \
  --out archive/experiments/rt-live/cow-policy-20261019-01-data
```

After7d0042254 and the extracted CSVs were pushed,retired 2,508 own build/raw files (51,131,702 logical bytes),largest paths first. inputs.zip/outputs.zip passed CRC and exact member/hash readback before removal. Both RT build roots remain below3GiB;borrowed canonical kernel/candidate inputs are unchanged. Raw retirement.json.gz records each path.
