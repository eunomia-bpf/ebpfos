# Accept a live generation without retaining every obsolete candidate

The shared task-scoped named interface now supports `commit` and exact-handle
`retire`. An agent can keep its accepted component selected, discard its prior
controller undo views, and retire obsolete resident candidates while older
process groups finish through their independent leases. Before this change,
retirement considered every generation of each requested function, and the
controller had no operation to accept its current generation and release saved
history. Neither operation adds work to ordinary component calls.

Two final separate-native/compiled KVM pairs pass: one observed, one without
probes. Each pair passes254 worker,60 VMA/unmap,8 lock-owner and8 hot-journal
checks. The observed compiled guest records **297 workload entries**, including
131 calls in three packaged SQLite CLI processes. **209 old-version calls occur
after producer retirement**. The workload root receives the fresh accepted
view through the existing capability channel and executes one mmap and one
munmap against the same writable inode. Worker and CLI versions stay unchanged.
[Summary](../../archive/experiments/rt-live/memory-generation-20261019-01-data/summary.csv),
[actual calls](../../archive/experiments/rt-live/memory-generation-20261019-01-data/observed/entry-attribution.csv),
[post-retirement counts](../../archive/experiments/rt-live/memory-generation-20261019-01-data/post-retirement-calls.csv).

**Two existing exports; new linked names0.** The frozen committed source
snapshot6458ea716 has3,695 linked names; this step does not change that union.
Per-call cost and current workload policy benefit are unmeasured. The preceding
mmap policy price is not a measurement of these lifecycle operations. Full
PoCs5/6 remain unaccepted: the lower VM writer, bootstrap journal and SQLite
shared-write undo remain native. These are still original/eager population
policies, not independently compiled mutable VM algorithms.
[Headline](../../archive/experiments/rt-live/memory-generation-20261019-01-data/headline.csv),
[compatibility bounds](../../archive/experiments/rt-live/memory-generation-20261019-01-data/compatibility.csv).

The raw root is `results/rt-memory-generation-20261019-01/`. All six KVM boots
are retained: two initial diagnostic boots and four accepted boots. The only
runner is `tools/rt.py run`; the existing mutable plan emits named commands.
No whole-image batch, timing study, compiler transformation, new registration,
KOperation, kernel patch or verifier change is introduced.

## Acceptance, refusal and rollback

A successful task `commit` closes the controller's saved rollback descriptors
and clears that history. It preserves the current binding and resident program
handles. Exported capabilities and task selections hold independent references;
commit makes no claim that those consumers are quiescent. A second commit is
idempotent. With no later transition, rollback returns ENOENT while the accepted
version remains selected. After a later link, rollback restores the accepted
version rather than native. Shutdown still restores native through the ordinary
owner path. Global commit returns EOPNOTSUPP because this change establishes no
global-frame retirement protocol.

Both final compiled guests accept fresh original candidates4/5, trial fresh eager
candidates6/7, and restore4/5. A real write-only restoration transport returns
EPERM and leaves the trial uncertain; commit returns EOWNERDEAD without dropping
history. Ordinary recovery first restores the pre-attempt selection; the next
rollback restores the accepted4/5 binding. The existing pending-state reader
checks those distinct operations. [Commit receipts](../../archive/experiments/rt-live/memory-generation-20261019-01-data/commits.csv).

`retire` accepts the same function-to-resident-handle map used by linking.
Without that map it retains the previous all-generations behavior. Exact maps
must contain one integer handle for each requested name. Wrong-function and
negative handles refuse; empty, boolean and extra-key maps refuse without
broadening the request. A mixed request for obsolete handle0 and active handle5
refuses atomically. Active and history-pinned candidates remain protected, and
the all-generations request still refuses while4/5 are selected. Every root's
resident/lookup snapshot is identical across the refusal sequence. Stale handles
cannot be relinked. [All refusals](../../archive/experiments/rt-live/memory-generation-20261019-01-data/refusals.csv),
[retirement receipts](../../archive/experiments/rt-live/memory-generation-20261019-01-data/retired.csv).

Six obsolete producer handles0/1,2/3,6/7 retire while4/5 stay selected. The four
worker-held roots remain findable. In the probe-free guest, unused6/7 already
return ENOENT at immediate readback; in the observed guest their removable
probes retain them until explicit detach. After both groups drain and those
probes detach, all six obsolete IDs return ENOENT while4/5 remain resident and
selected. The bounded cold read takes five polls without probes and four with
probes. Later unlink creates a rollback reference to4/5, so their retirement
still refuses until explicit commit releases that history. Final retirement
leaves all eight IDs absent in each final compiled guest.
[Complete lifetime table](../../archive/experiments/rt-live/memory-generation-20261019-01-data/lifetimes.csv).
Program-ID exhaustion observes reference release, not physical JIT-page freeing.

## Shared state and remaining scope

The two process groups keep distinct original/eager views while packaged SQLite
clients contend on one8,409,088-byte writable inode. One writer holds SQLite's
reserved-byte lock while the other is observed in its retry sleep. That lock
and wait persist across controller acceptance/retirement and the root's fresh
view handoff. The root maps/unmaps the inode before closing its owner. This is
cooperative cold selection, not remote retargeting of either child.
[Root barrier](../../archive/experiments/rt-live/memory-generation-20261019-01-data/barriers.csv).

Each guest commits9 transactions, aborts8 and kills one spilled writer. The
survivor recovers the actual hot journal and checks restored payload/counters.
The observed compiled arm also repeats24 mapping and12 descriptor inverses,
two real ENOMEM partial inverses/retries, two failed code-restoration recoveries
and two ownership transfers. Complete CLI output matches native. Representation,
lock order, ownership/lifetimes, callbacks, in-flight work, migration and rollback
retain explicit bounded obligations in the compatibility table. Native VM/file
locks and SQL transaction undo are not promoted to compiled implementation or
generic shared-object rollback credit. Arbitrary kernel-stack quiescence,
layout migration and queued compiled callbacks remain open.
[Checks](../../archive/experiments/rt-live/memory-generation-20261019-01-data/checks.csv),
[resource inverses](../../archive/experiments/rt-live/memory-generation-20261019-01-data/observed/inverse.csv).

## Inputs, diagnostics and reproduction

The reused image is kernel28f4a530b0, Linux7.1.8/Clang18.1.3, FILE_LOCKING=y,
bzImage SHA256
`353d4ca3cbd1408864b5ea2d4334862bf906579ec82a4960ff2138ff0789f2b2`.
The inherited2,048-subprogram ceiling versus upstream256 is unchanged. The
control-plane code starts from committed6458ea716 with this step's explicit
owned overlays; raw source snapshots, binaries, commands, actual program and
input hashes are retained. Candidates are the previously compiled source graphs,
loaded and checked again on the current image before publication. Trial-only
version4 has no workload execution credit. [Inputs](../../archive/experiments/rt-live/memory-generation-20261019-01-data/inputs.csv).

The first application was accidentally linked dynamically without staging
libelf/libzstd. Native exits127; the compiled launcher finishes, but no paired
execution credit is assigned. The input was rebuilt during that attempt and
restored, so that whole pair is diagnostic regardless of any individual result.
Both initial and fixed binaries and commands remain. Final guests use fixed
static application inputs with recorded hashes. A reader setup first referenced
an already-retired expanded headline file; it was repaired using the actual
committed source-pin ledger, with no new guest calls.
[All boots](../../archive/experiments/rt-live/memory-generation-20261019-01-data/boots.csv).

**85 host controls pass and one historical-manager control skips**,86 total.
These cover accepted-generation rollback, exact-handle retirement, preserving
active bindings, forbidden uncertain/global commit, malformed handle receipts,
resident selection, recovery, resource inverses, workload ownership and ordinary
cooperative handoff regressions. Host tests are separate from KVM evidence.
[Controls](../../archive/experiments/rt-live/memory-generation-20261019-01-data/host-controls.csv).

```sh
python3 experiments/rt-live/sqlite-named/mutable_plan.py \
  --inputs INPUTS --catalog-index CATALOGUES/versions.json.gz \
  --application MUTABLE_APP --database WRITABLE_DB --out PLAN \
  --crash-writer --effect-trials --inverse-failures --memory-unmap \
  --controller-unlink --retire-candidates --commit-generation --no-observer
python3 tools/rt.py run --plan PLAN/plan.json --work FRESH --out RUN --guest-jobs 2
python3 experiments/rt-live/memory-generation/analyze.py \
  --raw results/rt-memory-generation-20261019-01 \
  --out archive/experiments/rt-live/memory-generation-20261019-01-data
```

For the separate observed pair replace `--no-observer` with
`--keep-retired-observer`. The41 core CSVs total110,408 bytes, each below1MB.

Landed evidence: `a804e09a5`. After push, retired 3,758 own
regular files/1 symlinks (67,018,462 logical bytes).
All41 core CSVs reproduce byte-for-byte from member-SHA/CRC-checked outputs.zip
before and after deletion, with zero new compiler/KVM calls. Both input/output
archives remain. Two RT roots remain, each below3GB. The largest inactive RT
output archive, prior unused-entry outputs.zip (2,598,454
bytes), was also retired after25 core CSVs reproduced exactly. Its analysis,
extract and inputs.zip remain;complete old output replay is no longer available.
[Retirement](../../archive/experiments/rt-live/memory-generation-20261019-01-data/retirement.csv).

On subsequent source-header repair `1f111e42f`, this run's pushed
outputs.zip (2,929,649 bytes), the largest inactive RT
output archive, was retired after 41 core CSVs reproduced byte-for-byte. The
analysis,extract and inputs.zip remain; earlier full-output replay statements
describe the pre-retirement state. See the later
[retirement receipt](../../archive/experiments/rt-live/memory-writer-20261019-01-data/retirement.csv).
