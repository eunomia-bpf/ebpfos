# Shared immutable group-list component

This fixture uses the shared `tools/rt.py source` and `tools/rt.py run` commands.
The accepted baseline is unmodified `kernel/groups.c`, selected by name through
the configured Kbuild recipe; `scalar.c` is an earlier prototype. `pairs.c`
gathers two converted IDs into one native little-endian64-bit user write, with
an odd scalar tail and ordered scalar retry on pair faults. `batched.c` now keeps
each eight-ID scratch buffer inside a private helper, with a separate bounded
tail helper. `adaptive.c` is the uniform control: batched aligned copies and
paired unaligned copies. All use the unchanged verifier. The intentionally
incompatible source writes `group_info.ngroups`, violating the original read-only
capability. Its actual current-image admission refuses before selection.

The launch prefix initializes one257-element Linux group list before both
controllers fork. Each exec child becomes its own process group. The removable
observer's tags are1=group_info,2=cred,3=user_namespace. Equal nonzero tag1
identities from both selected workers establish a shared kernel object, rather
than just equal group values. Each session uses one implementation at the actual
getgroups syscall entry; applications use ordinary syscall callers.

Compatibility obligations for this cut:

| Obligation | Check | Limitation |
|---|---|---|
| Representation | Native/compiled BTF entry checks; unchanged kernel group/credential layouts;32-bit native GIDs and explicit little-endian pair encoding | No layout migration is attempted |
| Field invariants | No direct native field-write authority in either good version; incompatible count store must fail actual verification; every returned ID/count checked | Native constructors supply group-list validity; bounded execution is not a general equivalence proof |
| Synchronization/lock order | Shared group list is immutable; both versions only read it; native user-access primitives retain their original contracts | No pair of competing kernel-state writers is demonstrated |
| Ownership/lifetimes | Normal fork/credential references retain group_info; native copy primitives only write the caller's output; both identities observed | User output arrays in this fixture are separate |
| Callbacks/in-flight work | Only synchronous compiled calls/helpers; source code leases retained through drained exec children; peer version stays active | No worker/IRQ version routing is established |
| Migration/rollback | Layout unchanged; incomplete candidate is refused without changing selection; unlink and rollback re-run exact outputs | Code rollback does not undo already committed user copies |

Timing samples are whole ordinary getgroups syscall calls, include clock-read
cost, and must come from a separate observer-free native/compiled pair. They
are not the isolated cost of version binding. The observed pair establishes
routing/object sharing; its durations receive no probe-free cost credit.

The final two matched KVM pairs pass16 bytewise comparisons and352 worker checks,
with3,324 observed compiled calls on one shared group_info object. The original
pair-copy prototype failed the added odd fault-prefix test; both its raw failure
and the corrected rerun are preserved. This is a bounded immutable-state case;
full acceptance PoC6, mutable-writer compatibility and complete pipe/allocation
replacement remain open. [Analysis and CSVs](../../../../experiments/rt-live/distinct-components-20261018-01-analysis.md).

Extract the final evidence (no guest runner is duplicated here):

```sh
python3 experiments/rt-live/shared-groups/analyze.py \
  --raw results/rt-distinct-components-20261018-01 \
  --out archive/experiments/rt-live/distinct-components-20261018-01-data/groups
```

The [application demonstration](../../../../experiments/rt-live/groups-demo-20261019-01-analysis.md) extends
this case to two co-running clients of real BusyBox `id -G` jobs: a complete
numeric group inventory and membership allow/deny decisions. Both inherit one
4,097-ID group object. Uniform scalar, uniform paired, both mixed assignments,
native restoration and a separately loaded scalar control run through the same
named task service. These uniform choices cover the two selected process groups;
they do not replace the component globally for all kernel callers.

Prepare the original, paired and incompatible sources with the shared `source`
command as above, and build the ordinary task controller with `tools/rt.py build`.
The application fixture is a static userspace build of `application.c`.
Generate the workload plan, then use the framework entry point:

```sh
python3 experiments/rt-live/shared-groups/application_plan.py \
  --image BZIMAGE --controller CONTROLLER --manager FUNCTION_MANAGER \
  --task-manager TASK_MANAGER --application APPLICATION \
  --original ORIGINAL/prepared.json.gz --pairs PAIRS/prepared.json.gz \
  --incompatible INCOMPATIBLE/prepared.json.gz --out BUILD/plan
python3 tools/rt.py run --plan BUILD/plan/plan.json --work BUILD/run --out RESULTS/run
```

For the separate observed run add `--observer OBSERVER.o --jobs 8`; the ordinary
plan defaults to128 jobs per client/window and has no observer. The final
measurement checks complete fork/exec/output-validation jobs; it excludes
client initialization, switch commands and final metadata export. It does not
measure an isolated binding or per-call price. The current mixed assignment
does not establish an application benefit or conflicting best policies;
full acceptance remains open. Every result, native sham and tail is retained.

The [persistent service follow-up](../../../../experiments/rt-live/groups-service-20261019-01-analysis.md)
adds `--transport service --jobs 1024` to that same plan command. One client
requests complete identity manifests; the other alternates allowed and denied
membership requests. Their selected servers refresh the entire group array
for each request and reply through anonymous pipes. The request client checks
the count, full-array checksum and decision. Native/compiled request GIDs and
decisions are also compared. Each batch includes one client fork and drain;
per-request latency includes the request/response transport and validation.
This provided local-service workload replaces per-job BusyBox process creation;
it is not a benchmark of an isolated syscall or a third-party production server.
The [stricter repeat](../../../../experiments/rt-live/groups-service-fresh-20261019-01-analysis.md) poisons
the output before every request syscall so a missing copy cannot reuse a
previous good response. It passes the same shared-object, version, compatibility
and rollback checks, but does not confirm the earlier request speedup. Paired
request medians are near native; the scalar peer regresses and mixed assignments
lose jointly. Measured-benefit and conflicting-policy acceptance remain open.
The verifier and all compatibility obligations remain unchanged.

The [conversion-inline step](../../../../experiments/rt-live/groups-inline-20261019-01-analysis.md) removes
forced private conversion calls from pairs.c while preserving sentinel handling
and ordered fault retry. Its fresh shared-pipeline KVM pair shows18–21% shorter
paired-service requests,including with a scalar peer. Mixed completion still
loses and conflicting-policy acceptance remains open;all native shams andtails
are retained. The separate original scalar version and incompatible writer
keep their earlier verified objects.

For unequal request volumes add `--jobs-per-group 2048 1024`; this overrides
`--jobs` for inventory/authorization respectively in both native andcompiled
commands andexpected output counts. The [declared2:1 run](../../../../experiments/rt-live/groups-aggregate-20261019-01-analysis.md)
checks whole-batch completion with paired inventory andscalar authorization
active together. Its first pair improves joint completion versus native,with
all native outliers retained. Both clients still prefer paired;this is not
a conflicting-policy win or isolated per-call measurement.

The independent2:1 repeat retains a mixed joint ratio1.737 despite the paired
client's faster median. Whole-batch benefit is therefore not stable. The report
keeps all four mixed windows and native-restored shams;neither a favorable
median nor changing request volume closes conflicting-policy acceptance.


The [wire-record experiment](../../../../experiments/rt-live/groups-bulk-20261019-01-analysis.md) sends the
entire refreshed vector over the request/response pipe. Inventory uses an
aligned eight-byte count/serial header; authorization uses a packed one-byte
tag. Both clients validate every returned ID and decision. The chosen
getgroups implementation writes directly into the outgoing record. This is a
local service fixture, not a third-party production workload.

For that case, generate the same shared-runner plan with:

```sh
python3 experiments/rt-live/shared-groups/application_plan.py \
  --image BZIMAGE --controller CONTROLLER --manager FUNCTION_MANAGER \
  --task-manager TASK_MANAGER --application APPLICATION \
  --first-catalog PAIRS/prepared.json.gz --second-catalog BULK/prepared.json.gz \
  --algorithms pairs bulk --adaptive-catalog ADAPTIVE/prepared.json.gz \
  --incompatible INCOMPATIBLE/prepared.json.gz --groups 4097 \
  --transport wire --jobs-per-group 1280 1024 --out BUILD/plan
python3 tools/rt.py run --plan BUILD/plan/plan.json --work BUILD/run --out RESULTS/run
```

The optional third algorithm adds two uniform adaptive windows and preserves
the separately loaded first-algorithm copy. Use a separate observed plan with
`--observer OBSERVER.o --jobs-per-group 64 64`; cost plans omit the observer.
The original options/default plan still produce identical command files.
Extract each observer-free repeat against the same observed pair with
`application_analyze.py --raw RESULTS --observed observed-adaptive --cost cost
--out EXTRACT` (use `--cost cost-repeat` for the repeat). Do not count the
shared observed pair twice. Mixed selection beats both fixed choices in this
case; the adaptive uniform control wins three of four joint windows. Benefit
over all uniform choices and mutable-writer acceptance remain open.

The [in-flight follow-up](../../../../experiments/rt-live/groups-inflight-20261019-01-analysis.md) uses the
same components with the shared task service's `spawn`, `job_status` and `join`.
Generate its plan with `inflight_plan.py` (see `--help`), then use the same
`tools/rt.py run` command. The plan preloads all three versions, starts the two
long request loops, changes and rolls back the parent selections, and explicitly
joins each old-view workload before later exec controls. This checks inherited
view ownership while the old work is alive, not remote replacement of a child.

Extract the final application data with:

```sh
python3 experiments/rt-live/shared-groups/application_analyze.py \
  --raw results/rt-groups-inflight-20261019-01 \
  --observed observed-final --cost cost-final --concurrent-phase 12-inflight \
  --out EXTRACT
python3 tools/rt.py report-task \
  --run results/rt-groups-inflight-20261019-01/observed-final --out LIVE
```

Only the long background phase has a concurrency obligation. All actual short
control intervals are exported too, including nonoverlap. Without an explicit
`--concurrent-phase`, the reader still requires every phase to overlap.

To compare mixed selection with uniform policies, generate an ordinary
`application_plan.py` wire plan with equal `--jobs` in every window, including
the adaptive catalog. Run a separate observed pair and observer-free pair.
Then add `--uniform-policy pairs --uniform-policy bulk --uniform-policy adaptive`
to `application_analyze.py`. `uniform-comparisons.csv` retains every mixed and
opposite window against every requested uniform window, with raw makespan and
matched-native ratios. Optional `--uniform-policy copy --uniform-policy native`
also retains the separately loaded first-algorithm copy and native-restored
controls. These are chronological whole-workload comparisons; neither a ratio
nor native normalization establishes a causal improvement or binding cost.

The comparison refuses unequal request volumes, missing peers or controls,
duplicate windows and non-overlap. In particular, the32-request controls from
the in-flight experiment cannot price its16,384-request workload. Existing
reports omit this optional comparison and retain their original extraction.

The [equal-volume follow-up](../../../../experiments/rt-live/groups-uniform-20261019-01-analysis.md) passes
946,176 requests across six final KVM boots. Mixed selection improves on native
but loses to an adaptive uniform control in both independent cost loads. This
closes the stronger usefulness criterion for getgroups as failed; it preserves
the bounded immutable-state and runtime lifetime evidence. New linked names0;
per-call binding cost and full mutable acceptance remain open.
