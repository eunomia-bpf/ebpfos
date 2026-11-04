# Fresh output validation for the concurrent credential services

Raw: `results/rt-groups-demo-20261019-01/observed-service-fresh/` and
`cost-service-fresh/`. These are two new complete native/compiled KVM pairs,
executed through the public plan helper and shared `tools/rt.py run` entry
point. They use the same original/paired/incompatible component objects,
source compiler, contracts, controller and matching ed435a749 native image as
[the preceding service checkpoint](groups-service-20261019-01-analysis.md).
The checkout kernel pin remains bb9c7a44d. No verifier, budget, permission,
component algorithm, native registration or ordinary-call routing is changed.
[Executable inputs](../../archive/experiments/rt-live/groups-service-fresh-20261019-01-data/identities.csv),
[run results and invocation walls](../../archive/experiments/rt-live/groups-service-fresh-20261019-01-data/attempts.csv).

Code review found a weakness in the preceding service client: its user output
buffer retained the preceding good group list. Checking every value could
therefore miss a missing or partial copy. Before **every** service getgroups
syscall the client now fills all output bytes with0xa5. Every expected odd GID
is different from that poison. A missing copy fails the existing exact-value
check, and a partial copy leaves poison in the uncopied values. This fill is
also inside the measured request work, in both native and compiled arms.
The previous source is retained as raw application-service-before-poison.c.gz;
its separately named binary and earlier checkpoint remain reproducible.
This is a validation repair, not evidence that the earlier component actually
failed to copy. Earlier timings are not a causal before/after comparison of
the fill because binaries, guest runs and loaded addresses differ.

The two co-running process groups again pass **98,304 IPC requests,768
compatibility checks and48 native-equal output comparisons**. Each server
refreshes and checks all4,097 GIDs per request; one serves inventory manifests,
the other alternates allowed/absent membership requests. The observed pair
attributes **18,558 compiled calls** to selected servers and excludes216
warmup-child calls. Versions1/2/3 have distinct counters, and both algorithms
observe one shared nonzero Linux group_info object. Every measured window in
both arms of both pairs has positive overlap. The scalar-copy control is a
third resident copy of the same function, not another algorithm or linked name.
[Summary](../../archive/experiments/rt-live/groups-service-fresh-20261019-01-data/summary.csv),
[calls](../../archive/experiments/rt-live/groups-service-fresh-20261019-01-data/counts.csv),
[shared object](../../archive/experiments/rt-live/groups-service-fresh-20261019-01-data/objects.csv),
[overlap](../../archive/experiments/rt-live/groups-service-fresh-20261019-01-data/overlap.csv).

The bounded compatibility obligations remain: identical group/credential
layouts; good versions have no kernel field-write authority; immutable shared
state held by ordinary credential references; no additional locks or async
callbacks; selected clients drain before their own selection changes while
the peer selection stays active. Count, negative/short/larger arrays, invalid
address and255/256-GID fault prefixes match native. The offered incompatible
ngroups writer still fails actual verification; the require-all selection
refuses without changing bindings/history. All final rollback histories drain.
[Checks](../../archive/experiments/rt-live/groups-service-fresh-20261019-01-data/checks.csv),
[selection/refusal/rollback commands](../../archive/experiments/rt-live/groups-service-fresh-20261019-01-data/commands.csv).
Code rollback does not undo already completed user copies. Mutable competing
kernel writers, layout migration and worker/IRQ routing remain unaccepted.

## Performance result and acceptance

The cost pair has no observer. CLOCK_MONOTONIC_RAW covers complete IPC
request/response latency, server work, output poison/validation and response
validation. Joint batch intervals include client fork, logging and drain;
outer initialization, compatibility checks, warmups, switch commands and
metadata export stay outside. These are application latency distributions,
not isolated getgroups per-call or binding costs.

Uniform paired selection has median matched-native request ratios
**1.00165/0.99794** across the two client types. Mixed selection's paired
inventory client is1.00095 and scalar authorization peer1.41419. Reversing the
assignment yields1.40412/0.99719. Uniform scalar is1.39548/1.41256. The complete
median/p95/p99/max table retains all windows and tails.
[Distributions](../../archive/experiments/rt-live/groups-service-fresh-20261019-01-data/distributions.csv),
[matched request ratios](../../archive/experiments/rt-live/groups-service-fresh-20261019-01-data/contrasts.csv).

Mixed joint completion ratios are **1.32521 and1.40011**; reversed assignment
1.33032 and1.35082. Uniform paired joint ratios disagree in direction,
0.87958/1.02699. Native-sham joint ratios are0.95866/0.99092/0.99971. These
chronological windows establish no reliable application benefit or mixed
win. The preceding checkpoint's roughly6.7% request improvement is **not
confirmed** by this stricter repeat. Both clients perform full queries; these
algorithms do not provide conflicting best policies. The scalar regression
remains visible and must not be described as plain-call or zero overhead.
[Every joint interval](../../archive/experiments/rt-live/groups-service-fresh-20261019-01-data/batch-contrasts.csv).

The simultaneous two-implementation read-only demonstration, observed shared
object, compatibility refusal and rollback pass this bounded run. **Measured
benefit, mixed-beats-uniform usefulness2 and full mutable PoC6 stay open. New
linked names0** because getgroups was already linked. Complete pipe/allocation
units and their own per-call costs are not claimed.

Extract again with:

```sh
python3 experiments/rt-live/shared-groups/application_analyze.py \
  --raw results/rt-groups-demo-20261019-01 \
  --observed observed-service-fresh --cost cost-service-fresh \
  --out results/rt-groups-demo-20261019-01/fresh-extract
```

All98,304 individual samples remain in each arm's compressed request CSV and
the untracked fresh-extract/jobs-*.csv. The committed extract keeps key counts,
checks, process windows, all request quantiles/contrasts and joint intervals;
each CSV is below1MB. Avoid a second duplicate multi-megabyte sample extract.
Disk: two RT build roots749MiB/877MiB; no raw from this repeat is retired before
its analysis and extract are pushed.

After fc1ef1fc5 is confirmed pushed,retire2230 inactive pushed raw/build files
(18505823 logical bytes): predecessor provider pipeline/run is compressed in
results/rt-provider-wave-20261019-01/retired-pipeline-run.tar.gz with every member
read back;failed initial guest initramfs is removed,keeping original diagnostic
serials. Current fresh raw,source/component/controller inputs and native images
remain. [Retirement summary](../../archive/experiments/rt-live/groups-service-fresh-20261019-01-data/build-retirement.csv);
full inventory is raw fresh-retirement.json.gz. Logical bytes are not net disk
savings;the retained archive has9168020 bytes.

After its pushed extract is retained,the duplicate fresh-extract/jobs-*.csv
files are retired. Original compressed per-arm request samples remain andthe
common reader regenerates full extracts. [Retirement record](../../archive/experiments/rt-live/groups-inline-20261019-01-data/sample-retirement.csv).
The [conversion-inline follow-up](groups-inline-20261019-01-analysis.md) now
shows a repeated per-service benefit with unchanged buffer-poison validation;
it does not establish conflicting best policies or mixed beats uniform.
