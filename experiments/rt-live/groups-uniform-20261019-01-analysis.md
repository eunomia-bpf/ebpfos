# Equal-volume controls do not establish a per-process policy advantage

The two co-running credential services pass their native differential and shared
immutable-state checks. Mixed selection is16.8–20.8% faster than the matched
native batches, but **uniform adaptive remains a counterexample in both cost
loads**. The stronger usefulness criterion fails for this component. New names
linked in place: **0**; one existing syscall root is exercised. Per-call binding
cost remains unmeasured. This closes the getgroups usefulness experiment without
promoting its bounded compatibility result to full PoC6 acceptance.

Raw: `results/rt-groups-uniform-20261019-01/`. The shared `tools/rt.py run`
interface loads, verifies on the actual image, selects, unlinks and rolls back
the existing paired, batched and adaptive component graphs. All journals finish
with empty bindings and zero history. No kernel, compiler, verifier, native
registration, component algorithm or application binary changes in this step;
no whole-image batch runs. The reader change is `f877be059`.

The execution image remains **ed435a749**, Linux7.1.8 #6 SMP PREEMPT Oct12,
Clang/LLD18.1.3, bzImage SHA256
`fdc2a01f8a48d25aff4810d8987e2003edc977f1e6e41d0d5388905f6a269e13`.
It is distinct from the shared checkout's newer kernel gitlink. Final controller,
application, manager, prepared objects and field tables are byte-identical to
[the in-flight step](groups-inflight-20261019-01-analysis.md).
[Actual inputs](../../archive/experiments/rt-live/groups-uniform-20261019-01-data/identities.csv).

## Full workload and checks

Every observer-free window runs **8,192 requests per client**. The separate
observed pair uses512 per client/window. Inventory emits an aligned count/serial
record and authorization a packed tag record, both containing the entire4,097-ID
vector over real pipes. Each syscall writes directly into a poisoned outgoing
buffer; clients validate every ID, checksum and allow/deny result. These are
local credential-service fixtures, not third-party production applications.
Both clients inherit one real immutable group_info; ordinary syscall callers
use the selected real getgroups entry.

Uniform selection means both selected process groups use the same implementation;
it does not globally rebind every kernel caller.

Fourteen chronological windows retain native restoration three times, paired
and batch uniform selection twice each, adaptive twice, mixed and its opposite
twice each, and a separately loaded paired copy. All windows have positive
client overlap in both arms. Native Linux runs in its own guest; final guest
arms run serially after the initial clock failure. Host activity and chronological
placement remain uncontrolled, so these measurements establish observed workload
outcomes rather than causal policy or instruction costs.

The three final pairs comprise **six eligible KVM boots,946,176 validated
requests,2,856 compatibility checks and84 exact stdout comparisons**, plus
matching complete per-request result tables. The observed pair is counted once,
although both cost extractions reference it. It attributes **11,616 actual
compiled calls** to expected worker versions;264 warmup calls are excluded.
Four copies of three algorithms remain resident per session. Mixed workloads
execute two genuinely different implementations concurrently on the same
observed group_info. [Summary](../../archive/experiments/rt-live/groups-uniform-20261019-01-data/summary.csv),
[generic readback](../../archive/experiments/rt-live/groups-uniform-20261019-01-data/live/readback.csv),
[counts](../../archive/experiments/rt-live/groups-uniform-20261019-01-data/first/counts.csv),
[shared objects](../../archive/experiments/rt-live/groups-uniform-20261019-01-data/first/objects.csv),
[checks](../../archive/experiments/rt-live/groups-uniform-20261019-01-data/first/checks.csv).

The compatibility obligations are unchanged: native credential/group layout,
read-only good-version field authority, immutable shared storage held by native
credential references, checked native user-copy contracts, synchronous helper
calls, independent task-view leases and complete descendant drain before return.
The previously unadmitted ngroups writer still refuses before selection with
-ECANCELED/not_verified_current_image; this run does not claim a new verifier
failure or a newly admitted writer. All final selections restore native.
[Commands](../../archive/experiments/rt-live/groups-uniform-20261019-01-data/live/named-commands.csv),
[all refusal receipts](../../archive/experiments/rt-live/groups-uniform-20261019-01-data/refusals.csv).

This does not demonstrate competing writers, mutable graph invariants, layout
migration, joint state/effect rollback, queued worker/IRQ routing or remote
replacement of running children. Selection still uses the existing native bpf
self-quiescent boundary; ordinary component calls acquire no new lock, atomic,
selector or instrumentation in the cost guests.

## Every uniform alternative retained

Joint completion in milliseconds, for equal-volume batches:

| Load/window | Native | Mixed | Adaptive early | Adaptive late |
|---|---:|---:|---:|---:|
| First/03 |790.094|657.428|624.941|674.819|
| First/07 |830.704|658.225|624.941|674.819|
| Repeat/03 |795.337|647.487|605.345|612.958|
| Repeat/07 |776.294|645.401|605.345|612.958|

Every mixed window loses to at least one adaptive uniform window in its own
load. In the repeat, both adaptive windows beat both mixed windows. Mixed
beats both fixed paired and batch alternatives in these equal-volume loads,
but that does not satisfy the requirement to beat any single uniform choice.
The independently loaded paired copy also varies:877.521ms first versus654.609ms
repeat. Identical source bytes cannot justify choosing the favorable copy or
attributing these outcomes to task binding.
[Joint table](../../archive/experiments/rt-live/groups-uniform-20261019-01-data/joint.csv),
[first complete distributions](../../archive/experiments/rt-live/groups-uniform-20261019-01-data/first/distributions.csv),
[repeat distributions](../../archive/experiments/rt-live/groups-uniform-20261019-01-data/repeat/distributions.csv).

The optional application reader now exports **every** mixed/opposite window
against every requested uniform window:80 comparisons across the two cost
loads, including native-restored windows and the separately loaded paired copy.
It reports raw makespan ratios and ratios normalized by each window's separate
native counterpart. These normalizations retain native variation; they are not
confidence intervals or causal correction. Whole-request distributions include
IPC, poisoning and validation; joint batch time includes client setup and drain.
Neither is an isolated syscall or per-call binding measurement.
[First comparisons](../../archive/experiments/rt-live/groups-uniform-20261019-01-data/first/uniform-comparisons.csv),
[repeat comparisons](../../archive/experiments/rt-live/groups-uniform-20261019-01-data/repeat/uniform-comparisons.csv).

Code inspection explains why this case cannot establish the intended policy
conflict: both record layouts expose their distinguishing alignment in the
syscall argument. The uniform adaptive implementation uses that information to
choose batched aligned copies or paired unaligned stores without a process
selection. This is an inference from the retained sources, not a general
performance theorem. Further alignment/copy tuning would not establish a need
for per-process policy. The next runtime component must exercise an actual
allocation/file policy and its shared-state obligations through verified caller
closure. Entry-refusal work remains secondary with P; no refusal-class gain is
claimed here.

## Failures, controls and reproduction

The initial two-guest attempt failed native clock readiness: PIT and HPET/PMTIMER
calibration could not determine TSC khz; Linux marked TSC unstable and stayed on
HPET. The native launcher skipped its workload, while the compiled arm completed.
That entire pair gets no differential or timing credit. Subsequent serial arms
all retain TSC before/after. The existing strict clock checks remain unchanged.
[All eight boot clock records](../../archive/experiments/rt-live/groups-uniform-20261019-01-data/clocks.csv),
[all attempts](../../archive/experiments/rt-live/groups-uniform-20261019-01-data/attempts.csv).

Twenty host controls pass, including six comparison checks replaying earlier
actual KVM tables. The reader retains the earlier adaptive counterexample and
rejects short controls, missing clients/policies, duplicate windows and
non-overlap. The short32-request controls of the previous16,384-request
in-flight workload cannot price that long batch. Existing reports keep their
original extraction unless uniform comparisons are explicitly requested.
[Controls](../../archive/experiments/rt-live/groups-uniform-20261019-01-data/controls.csv).

Generate ordinary `application_plan.py` plans as documented in
[the fixture README](../../archive/experiments/rt-live/shared-groups/README.md), with `--algorithms pairs bulk`,
the same adaptive catalog, `--transport wire --jobs 8192`. Add the observer and
`--jobs 512` only for the observed plan. Execute each using the sole shared
`tools/rt.py run --guest-jobs 1` command. All exact generation/run commands and
before-launch input hashes are retained under the raw root. Extract with:

```sh
python3 experiments/rt-live/shared-groups/application_analyze.py \
  --raw results/rt-groups-uniform-20261019-01 --observed observed-final \
  --cost cost --uniform-policy pairs --uniform-policy bulk \
  --uniform-policy adaptive --uniform-policy copy --uniform-policy native \
  --out EXTRACT
python3 tools/rt.py report-task \
  --run results/rt-groups-uniform-20261019-01/observed-final --out LIVE
python3 -m unittest runtime.tests.test_application_comparison runtime.tests.test_task_workload
```

Repeat extraction with `--cost cost-repeat`. Do not sum the two reader summaries:
they share the same observed pair. Compact key tables are committed.

After evidence commit `1c86da2b8` was pushed, inactive owned outputs were retired
largest first: **1,091 files /118,860,064 logical path bytes across28 paths**.
These include duplicate per-request extracts, raw arm tables/serial archives and
this step’s build staging. The raw workload paths are now historical; source
snapshots, command/input/build receipts, compact analyses/CSVs, actual component
objects and the matching image/SDK remain. Both retained RT build roots stay
below3GiB. [Retirement inventory](../../archive/experiments/rt-live/groups-uniform-20261019-01-data/retirement.csv).
