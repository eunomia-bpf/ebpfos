# Joint application completion with different active component versions

Raw: `results/rt-groups-aggregate-20261019-01/`. Before any KVM boot,
declared-workload.json.gz fixes a 2:1 request volume:2,048 complete inventory
requests and 1,024 membership requests per co-running batch. Each service
still refreshes the same 4,097-GID kernel group_info for every request. This
changes the workload from [the equal-volume case](groups-inline-20261019-01-analysis.md),
not the component algorithms. It asks whether paired inventory plus scalar
authorization improves **whole-batch completion** against separate native Linux.
It does not supply conflicting best algorithms or supersede the equal-volume
mixed-assignment regression. [Declared inputs](../../archive/experiments/rt-live/groups-aggregate-20261019-01-data/workload.csv).

The public plan-data helper now accepts --jobs-per-group INVENTORY AUTHORIZATION.
The existing --jobs default still produces a semantically identical plan and
two byte-identical command files against the retained 1024/1024 plan;this is a
host compatibility diagnostic,not execution. Native commands,compiled exec
commands and expected job counts all use the same request-count vector.
No loop is duplicated:the unchanged tools/rt.py run entry point executes each
plan and the unchanged strict reader derives counts from actual process tables.
[Control](../../archive/experiments/rt-live/groups-aggregate-20261019-01-data/controls.csv),
[public command](../../archive/experiments/rt-live/shared-groups/README.md).

The scalar original,conversion-inlined paired and incompatible writer are the
same already verified objects as 25da4486c. The source compiler/native image,
field authority,controller,source managers,poisoned-buffer application and
observer stay fixed. Runtime still verifies every offered graph on the real
image. The retained matching ed435a749 Linux image is used separately for
native and compiled guests;checkout kernel bb9c7a44d remains pinned. There is
no new native registration,KOperation,verifier semantic/budget/permission
change,per-call operation,or per-function runtime configuration.
[Executable inputs](../../archive/experiments/rt-live/groups-aggregate-20261019-01-data/identities.csv).

## Execution and compatibility checks

Four workload KVM boots pass **147,456 requests,768 compatibility checks and 48
native-equal output comparisons**. Both processes have positive overlapping
batch intervals in every native/compiled window. The observed pair attributes
**27,774 compiled calls**,with216 warmup-child calls excluded. Three resident
copies retain distinct version counters;two algorithms and both mixed directions
observe one shared nonzero group_info. The third copy remains scalar control,
not a third algorithm or another linked function.
[Summary](../../archive/experiments/rt-live/groups-aggregate-20261019-01-data/summary.csv),
[calls](../../archive/experiments/rt-live/groups-aggregate-20261019-01-data/counts.csv),
[objects](../../archive/experiments/rt-live/groups-aggregate-20261019-01-data/objects.csv),
[actual overlap](../../archive/experiments/rt-live/groups-aggregate-20261019-01-data/overlap.csv).

The unchanged compatibility obligations cover matching group/credential
layouts;no good-version kernel-field write authority;immutable shared state
retained by Linux credential references;no added locks or async callbacks;
client drain before its selection changes,with independent peer leases.
Count/negative/short/larger arrays,invalid address and255/256-GID fault prefixes
match native in every window. Every real request first poisons the destination,
then validates all IDs,count,digest and allow/deny. The actual incompatible
ngroups writer still refuses its verification and require-all offer without
changing selection/history. All rollback journals drain.
[Checks](../../archive/experiments/rt-live/groups-aggregate-20261019-01-data/checks.csv),
[commands/refusals/rollback](../../archive/experiments/rt-live/groups-aggregate-20261019-01-data/commands.csv).
These bounded obligations do not prove mutable competing writers,layout
migration,worker/IRQ routing or undo completed user copies.

## Measured joint result and its limits

Only the observer-free pair supplies costs. CLOCK_MONOTONIC_RAW covers entire
request/response work,including IPC,poison and validation. Joint makespans run
from the earlier client start to the later client end,including client fork,
logging anddrain. Outer initialization,compatibility,warmups,switch commands
and metadata export stay outside. There is no isolated kernel-call or binding
median/tail claim.

The intended mixed assignment (paired inventory,scalar authorization) finishes
both clients in **152.15/150.05ms**,versus native248.41/174.92ms:ratios
**0.61251/0.85782**. The native first window's large joint interval is retained;
it must not become a claimed39% causal policy gain. Native-sham joint ratios
0.94965/0.96676/1.00044 also show run variation. Scalar authorization remains
slower per request,but finishes before the larger paired inventory workload.
Paired inventory median ratio0.88615 andscalar peer1.32454 preserve that tradeoff.
[Every joint interval](../../archive/experiments/rt-live/groups-aggregate-20261019-01-data/batch-contrasts.csv),
[request distributions](../../archive/experiments/rt-live/groups-aggregate-20261019-01-data/distributions.csv),
[matched request ratios](../../archive/experiments/rt-live/groups-aggregate-20261019-01-data/contrasts.csv).

Uniform paired completes in148.89/149.76ms;both workloads still favor paired,
and the mixed assignment does not beat that uniform choice. Reversing the
assignment slows the larger inventory client and joint ratios rise to
1.38563/1.35007. Equal-volume mixed batches previously lost jointly;changing
request volume is not evidence that their component overhead disappeared.
This first unequal-volume pair shows observed whole-batch benefit against
native while different algorithms share a kernel object,but not conflicting
best policies or a general performance guarantee. Full usefulness2 and mutable
PoC6 remain open. Complete pipe/allocation replacement is not claimed.
**New linked names: 0**; one existing getgroups entry runs three resident copies.

Re-extract with application_analyze.py --raw results/rt-groups-aggregate-20261019-01
--observed observed --cost cost --out results/rt-groups-aggregate-20261019-01/extract.
All individual requests remain compressed raw;committed CSVs retain key counts,
checks,quantiles,ratios and joint intervals below1MB each,without another large
expanded sample duplicate. Disk:two RT roots below3GiB;no new raw retired before
this analysis and extract are pushed. Previous 28 duplicate extracts/26,041,530
logical bytes retired after pushed 5e13ab40c.

## Independent repeat: whole-batch benefit is not stable

After cd8b11679 is pushed, two more native/compiled KVM boots rerun the same
2:1 plan, objects, controller and application as cost-repeat. The strict reader
passes again, reusing the first observed pair only for version/object evidence.
Six distinct workload boots total **221,184 requests, 1,152 compatibility checks
and 72 native-equal output comparisons**. The 27,774 witnessed compiled calls
are counted once, not once per extraction. [Unique runs](../../archive/experiments/rt-live/groups-aggregate-20261019-01-data/unique-runs.csv).

Repeated mixed joint completion is **139.54/277.76ms** versus native
166.23/159.94ms: ratios **0.83943/1.73663**. Thus the second mixed window
regresses73.7%, despite a faster median paired-service request. Across all four
mixed windows the median matched-native ratio is0.84862685 (15.1% lower),
with3 of4 windows below native. This does **not** pass a reliable mixed joint
benefit criterion; retain the adverse tail, rather than accepting on that median.
The request-median ratio for paired inventory remains0.89364, while scalar
peer1.45306 regresses. Uniform paired joint0.86482/0.95178 remains below native
in this repeat. [All four mixed windows](../../archive/experiments/rt-live/groups-aggregate-20261019-01-data/mixed-all-windows.csv),
[repeat request distributions](../../archive/experiments/rt-live/groups-aggregate-20261019-01-data/repeat/distributions.csv),
[repeat ratios](../../archive/experiments/rt-live/groups-aggregate-20261019-01-data/repeat/contrasts.csv),
[complete repeat joint intervals](../../archive/experiments/rt-live/groups-aggregate-20261019-01-data/repeat/batch-contrasts.csv).

The native-restored compiled sham05 is2.14978 times the separate native arm;
its paired client p95 is778.5us versus95.9us in the native arm. Other sham
ratios are0.96396/0.60954. These outliers also occur without a selected component,
but their cause is not instrumented here. They cannot be assigned to the
component or subtracted from its samples. The unfavorable mixed window keeps
its actual p95/p99/maxima. One139.54ms mixed interval also beats the neighboring
142.81ms uniform interval; that isolated chronological result does not establish
conflicting best policies or a general mixed-policy win. Equal request inputs,
all compatibility/refusal checks, positive overlap and rollback still pass.

This step closes the missing whole-batch measurement for the supplied services;
it does not close reliable joint benefit, conflicting-policy usefulness2 or
mutable shared-writer PoC6. No extra timing repeat is used to select a favorable
sample. New own-entry names0 and isolated per-call cost remain unmeasured.

Disk: after cd8b11679 publication, retire13 duplicate expanded first-pair
sample parts/12,214,402 logical bytes. Original compressed
per-arm request rows and all current component/source inputs remain; the common
reader can regenerate the extract. Repeat-derived samples remain until this
analysis is pushed. [Retirement](../../archive/experiments/rt-live/groups-aggregate-20261019-01-data/sample-retirement.csv).
Two RT roots stay below3GiB each.

After63f18b981 is pushed,retire the repeat's13 expanded request-sample
parts/12,735,165 logical bytes. Cumulative duplicate retirement
for this run is26 files/24,949,567 logical bytes. All48 compressed repeat request
tables andthe original observed/cost tables remain;the strict reader regenerates
full extracts. No new execution orbenefit credit comes from this retention step.
