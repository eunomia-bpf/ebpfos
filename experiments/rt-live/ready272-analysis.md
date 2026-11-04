# Link the five newly ready guarded scheduler functions

**272 functions linked in place together (+5):230 kernel/sched plus42 across
11 other source modules.** Canonical BusyBox membership grows68→69/1,012;
these are installed members, not measured execution coverage.
[Every binding and cost columns](../../archive/experiments/rt-live/ready272-data/functions.csv),
[modules](../../archive/experiments/rt-live/ready272-data/modules.csv), [intake](../../archive/experiments/rt-live/ready272-data/ready-intake.csv).

Consume all five newly ready functions from SCH's
[guarded-consumer handoff](../../archive/experiments/sch-file-link/forward-contracts-20261016/analysis.md):
get_wchan, dequeue_task_fair, switched_to_fair, prio_changed_fair and
swake_up_all_locked. The generic merge keeps RT's267 selected resident rows
and takes only new names. It does not replace RT's optimized or reordered
resident graph with an older duplicate from the producer. Every existing
entry site and ELF/authority/final-IR path remains selected.
[Residents](../../archive/experiments/rt-live/ready272-data/retained-residents.csv),
[candidates and source files](../../archive/experiments/rt-live/ready272-data/candidates.csv).

Rebase only the five arrivals to the current RT execution image through the
frozen C++ image, field, ABI and emitted-entry tools. Each BPF text section
and source-authority table stays byte-identical to SCH's input. The source
incoming contracts remain the producer's checked guarded-object requirements;
no pointer, write, lifetime or context fact is added here. The functions use
real Linux globals and per-CPU storage, never private replacement maps.
[Rebase census](../../archive/experiments/rt-live/ready272-data/rebase-census.csv). Diagnostic section extraction
uses a distinct output ELF and leaves producer inputs untouched.
No source-function case or activation adapter is added.

Raw: `results/rt-ready272-20261016-01/`. Three fresh owned four-vCPU/2GB KVM
boots run native Linux separately, normal switching and forced failure.
Both compiled arms freshly admit/link272, preserve267 residents, keep272
active together and restore272. Load, offered-cold, selected-cold and
controller failures are all zero. The existing234-entry capacity holds the
initial residents as234+33; all five new completions share one arrival
journal at the next switch point. No enclosing module or whole-image batch
is awaited. [Arms](../../archive/experiments/rt-live/ready272-data/arms.csv),
[progress](../../archive/experiments/rt-live/ready272-data/progress.csv), [journals](../../archive/experiments/rt-live/ready272-data/journals.csv).

All5,726 entry-byte checks pass: actual five-byte direct-JMP targets, both
loaded versions, invalid-wave preservation, reverse rollback and native-byte
restoration. [Entry bytes](../../archive/experiments/rt-live/ready272-data/entry-bytes.csv). Native completes two
BusyBox blocks. Normal switching completes39, including two at272; forced
failure completes36 plus341 partial bytes. Every complete body equals
separate native Linux; the partial tail receives no complete-block credit.
[Workload](../../archive/experiments/rt-live/ready272-data/workload.csv). Scheduling objects and layouts stay
in place. Stock text patching and the following stop-machine publication
point remain the same; old graphs remain retained for suspended frames.

Use the frozen1,012-name path CSV from
[the canonical worklist](../../archive/history/wk-runs/wk-20261013T184705Z-busybox-worklist/paths-01.csv).
It reproduces every prior267-entry membership flag and all68 prior members.
dequeue_task_fair is the one new canonical member. No expanded trace source
list or new trace census is substituted. Current membership is69, while EV's
separate267-entry observations remain85 total/55 scheduler originals/55
canonical BusyBox members/4 VFS; they do not become observations of this272
cohort.

Actual new JIT bodies, native bodies, loaded callees and static caller paths
contain2,525 decoded instructions. There is one aligned direct oracle caller
edge, proc_pid_wchan→get_wchan. The scheduler's indirect class-table call
sites are not counted as aligned direct edges. Entry-byte observations show
that original entry addresses redirect; these code dumps are not execution
counts or observed stacks. [Every instruction](../../archive/experiments/rt-live/ready272-data/instructions.csv),
[transfers](../../archive/experiments/rt-live/ready272-data/calls.csv), [caller](../../archive/experiments/rt-live/ready272-data/native-callers.csv).
The root instruction/byte counts are:

| Function | Compiled JIT | Native |
|---|---:|---:|
| get_wchan |38 /118B|34 /108B|
| dequeue_task_fair |79 /274B|35 /124B|
| prio_changed_fair |33 /99B|19 /64B|
| switched_to_fair |68 /219B|49 /153B|
| swake_up_all_locked |43 /138B|18 /51B|

[Complete extents](../../archive/experiments/rt-live/ready272-data/code-counts.csv) retain the separate shared
native callees and execution-image address resolution. Existing JIT frames,
source checks, timed-loop escape work and the native per-CPU accessor remain;
no instruction or native callee is silently removed to improve these counts.
Counts are not a latency attribution or a performance improvement. The
unchanged linking framework adds no manager call, lock, atomic, lookup,
version check, ticket, counter or argument-frame adapter to source calls.
Each installed entry retains its direct JMP; compiled local imports retain
their existing bindings.

The execution image and controller are exactly the preceding
[independent-export step's](export-symbol-analysis.md) inputs: kernel cold
patch f01585d73, an incrementally linked retained P native aggregate, frozen
SCH tools and LLVM/Clang/LLD18.1.3/BPFv4. The separate native oracle remains
Linux7.1.8 build6. No compiler rule, kernel, verifier, JIT, capacity, budget or
KOperation changes in this intake. The historical2,048-subprogram image cap
stays unchanged; this is not pristine upstream256-budget evidence.

Per-function hits, return/state differentials, failed individual differentials
and median/tail costs remain unmeasured here. Cost columns are blank and new
timing samples are zero as requested. Whole-workload equality does not prove
every bound body executed. Full scheduler-stack drain, physical retirement,
source-effect undo and layout migration remain open. Later-snapshot names
remain deduplicated; this intake adds newly ready names and does not claim a
general later-snapshot version-update protocol or whole scheduler completion.

Selected manifest: `results/rt-ready272-20261016-01/current-functions.json.gz`.
The five new triples are retained under this run's artifacts; all267 resident
triples keep their prior RT-owned paths. The actual execution image remains
`results/rt-export-symbol-20261016-01/execution-image/`; controller remains
`.build/rt-whole-scheduler-20261016-01/arrivals/controller-symbol-exports`.

After analysis and CSV publication in b9c4d8b89, retired the finished ready272
build scratch (1,724 files/252,197,018 logical bytes) and superseded prior
export-symbol verifier/transport bulk (1,615 files/9,832,188 logical bytes).
The complete per-file plan was written before deletion; the
[retirement extract](../../archive/experiments/rt-live/ready272-data/retirement.csv) totals3,339 files and
262,029,206 logical bytes, not measured filesystem reclamation. All272
selected object/IR/authority triples, operational image/controller/manager,
specific mutex control failures, code dumps and this latest complete KVM
output remain. Two RT build roots remain; no active input was removed.

After the successor [273-function intake](ready273-analysis.md) and extracts
were pushed, retired this run's superseded verifier/guest-transport bulk:
1,094 files/6,683,044 logical bytes, with the plan written before deletion
and the successor's [inventory](../../archive/experiments/rt-live/ready273-data/retirement.csv) retained.
Selected triples, source/controls, code/JIT and compact KVM receipts remain;
latest complete KVM output is `results/rt-ready273-20261016-01/kvm/`.
Retired deep guest transport replay is unavailable. No result changes.
