# Task execution evidence belongs to its named session

The shared task reader now keys workload ownership by **(session, PID)** in
both collection and checked-table replay. Previously observer attachments and
parent maps were session-scoped, but workload roots were global PID keys.
A host counterexample using retained KVM receipts changed the session of
48 real getgroups calls, preserving their PID, version and total. The old
reader incorrectly accepted them; the fixed reader refuses. This is a
reporting correction, not evidence of a bad kernel selection or a new verifier
failure. [Counterexample](../../archive/experiments/rt-live/session-ownership-20261019-01-data/counterexample.csv).

Raw: `results/rt-session-ownership-20261019-01/`. Its `run/` contains one new
separate-native/compiled KVM pair, executed through the common `tools/rt.py run`
interface. This is a bounded multi-session correctness control of the existing
COW workload. The fixed 16:256-job usefulness case remains closed negative;
this smaller control does not supply a replacement timing population.

Two independent named task sessions each load the existing deferred and eager
mlock2 graphs, offer both versions plus native, and execute a cooperative root.
Each root creates two worker process groups sharing its initialized 16 MiB
anonymous snapshot. The workers select opposite versions in the mixed phases;
disposable children inherit each selected graph. Each session owns its loader,
observer maps, immutable view leases and producer rollback journal.

The app now uses a private mkdtemp rendezvous directory and an optional output
directory, preventing its fixed barrier/output names from colliding between
sessions. The data-only plan generator's `--sessions 2 --jobs 1 1` produces
independent command lists and native jobs. It introduces no alternative runner.
No algorithm, job validation or policy hint is changed.

Both boots pass **128 completed jobs**, two exact stdout comparisons and all
four job-table differentials. The compiled guest observes **56 original-entry
compiled calls: 28 per session**. Every one of the 28 selected timed jobs joins
its own session's observer PID and expected version. Four final-native timed
jobs have no compiled entry. Another 28 selected diagnostic calls are reported
separately. All count rows have one actual call, and none is excluded as an
unowned positive call. Each producer executes two rollbacks and returns to
native; all four workers also close their own selection owners.

- [Shared named receipts](../../archive/experiments/rt-live/session-ownership-20261019-01-data/live/named-commands.csv)
- [Counts and scope](../../archive/experiments/rt-live/session-ownership-20261019-01-data/live/readback.csv)
- [Per-job version joins](../../archive/experiments/rt-live/session-ownership-20261019-01-data/job-engagement.csv)
- [Diagnostic counts](../../archive/experiments/rt-live/session-ownership-20261019-01-data/diagnostic-counts.csv)
- [Native output comparisons](../../archive/experiments/rt-live/session-ownership-20261019-01-data/differentials.csv)
- [All application jobs](../../archive/experiments/rt-live/session-ownership-20261019-01-data/jobs.csv)

Every phase's two worker intervals overlap in this pair; all signed intervals
remain in [worker-overlap.csv](../../archive/experiments/rt-live/session-ownership-20261019-01-data/worker-overlap.csv).
The two independent sessions also overlap for 2.980 s native and 1.105 s compiled
within their recorded workload spans. These intervals establish bounded
co-running work, not continuous simultaneous kernel execution or a performance
comparison. [Session intervals](../../archive/experiments/rt-live/session-ownership-20261019-01-data/sessions.csv),
[cross-session overlap](../../archive/experiments/rt-live/session-ownership-20261019-01-data/session-overlap.csv).

All four worker pairs, across the two boots, witness their own common nonzero
original PFN and zero initially exclusive pages. Eager diagnostic locking makes
all 4,096 pages exclusive and changes the first PFN; deferred locking leaves
the original PFN and zero exclusive pages. SHA256 outputs, every page's checked
word, accounting, unlock and child completion agree with native policy oracles.
[Processes and page effects](../../archive/experiments/rt-live/session-ownership-20261019-01-data/processes.csv).

The compatibility scope remains unchanged: layouts stay native, selected
wrappers use their existing checked imports, native do_mlock/COW/fault machinery
owns synchronization and allocation, and completed work drains before local
selection changes. This is helper-mediated policy selection, not two independent
compiled allocator algorithms or competing compiled field writers. There is no
migration, remote stack interruption or effect undo. Existing leases retain
code across parent publication and journal rollback.

Session scoping is not durable PID identity. The actual roots in the new guest
are distinct PIDs 75 and 74; this run does not demonstrate PID recycling. Host
controls duplicate a retained single-session table to show that identical PID
numbers in independent sessions remain distinct, while repeated roots within
one session still refuse as ambiguous. Missing ancestry cannot borrow another
session's edges. Historical root-only and fork-tree tables retain their counts.
All **37 relevant host controls pass**. An initial repeated-root test was placed
after journal unwind and hit the existing invalid inherited-view-history check;
the corrected fixture repeats it before unwind. The reproduced fixture error
is retained separately from kernel outcomes.

Native and compiled use the same retained canonical rt-task-catalog image:
Linux 7.1.8 #6, Clang/LLD 18.1.3, four vCPUs and 4 GiB, TSC before and after.
Image SHA256:
`c5ec1ded983fae6dc74b500b824256fdce331130281470aa0bf5378afa99acaf`.
Component objects, fields, controller, managers and observer are restored
byte-identically from the previous pushed input ZIP; catalogs only rebase their
owned file paths. The application is rebuilt with Clang 18.1.3 and the existing
static OpenSSL 3.0.13 library. [Actual inputs](../../archive/experiments/rt-live/session-ownership-20261019-01-data/inputs.csv).
There is no kernel, verifier, JIT, budget, native registration or ordinary-call
binding change. The inherited image limits remain 1M instructions and 2,048
subprograms, versus the upstream 256-subprogram cap.

**Existing in-place entry: one; new linked names: zero.** Per-call median/tail
and useful mixed-policy superiority remain unmeasured here. Full PoCs 5/6 and
the requested useful shared-state demonstration remain unaccepted. The positive
product result is preventing cross-session execution credit while supporting
independent cooperative trees.

Replay after restoring this step's input/output ZIPs at their recorded paths:

```sh
python3 tools/rt.py run --plan .build/rt-distinct-components-image-20261018-01/session-ownership/plan/plan.json \
  --work .build/rt-distinct-components-image-20261018-01/session-ownership/replay \
  --out results/rt-session-replay --guest-jobs 1
python3 experiments/rt-live/session-ownership/analyze.py \
  --run results/rt-session-ownership-20261019-01/run \
  --out archive/experiments/rt-live/session-ownership-20261019-01-data
```

After `ffbf7384f` and its extracted tables reached origin/main, retired 122 own build/raw files (16,145,052 logical bytes), largest directories first. The input/output ZIPs passed CRC and exact member SHA256 readback before removal. Borrowed canonical inputs remain; both RT build roots stay below 3 GiB.
