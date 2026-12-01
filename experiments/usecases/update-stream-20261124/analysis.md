# Upstream update stream (RQ2)

## Question and inputs

Which ext4 and virtio-net upstream changes form the requested live update
stream from v7.1.8 to v7.2-rc1, and which retained components do they affect?
This completes the host inventory step. The online experiment remains open.
CC/LD/AR0/0/0; guest0; no source tree, image or kernel is copied or built.

The primary [tag comparison](https://github.com/gregkh/linux/compare/v7.1.8...v7.2-rc1)
is divergent: baseline25c76bea853d (August9), targetdc59e4fea9d8 (June28),
common ancestor8cd9520d35a6 (v7.1, June14). The target has14395 commits
absent by identity from the baseline and the baseline has3935 absent from
the target. Those are whole-kernel ancestry counts, not update candidates.
The API caps its displayed comparison at10000 commits/300 files; this
capped view is retained but is not used to enumerate subsystem changes.

Instead, evidence/ retains the first100 path-history records at each of
the baseline, target and common ancestor for fs/ext4 and
drivers/net/virtio_net.c. In each of the four endpoint lists, all unique
records precede a common suffix in the captured common-ancestor history;
no endpoint-only record appears after that overlap. Target ext4 has27
records (24 ordinary plus3 merges); target virtio-net has2 ordinary.
Baseline ext4 has5 and baseline virtio-net3. All37 unique commit responses
and patches are retained, including files outside the requested paths.
The three merge patches are inventories of integrated dependencies, not
three extra function updates. Path-history simplification and lexical
function parsing are explicit limits; no whole-kernel source closure is
claimed from two path filters.

## Ordered stream and baseline reconciliation

[stream.csv](stream.csv) lists all26 target ordinary commits in an
execution-plan order. Within each subsystem, it reverses the captured
path history and enforces every direct parent edge within the selected
set. Ext4 stages precede virtio-net stages. Parent revisions, selected
edges, all changed files, functions, declared component IDs and exact
remaining causes are included. Parents skipped by the path filter still
need dependency closure before an exact cumulative source stage exists.
This plan is not a chronological release chain or an executed patch stack.

| Target ordinary rows | Count | Treatment |
|---|---:|---|
|Fix already backported into v7.1.8|7|Retain source/control step; contributes no new fix coverage|
|KUnit-only/export or comment change|5|Retain provenance; no production behavior update claimed|
|New runtime change candidate|14|Produce/project and report actual code/contract/load outcome|

[backports.csv](backports.csv) joins the original commit named verbatim in
each stable commit message. Seven pairs have exactly identical added and
deleted patch lines (context/line coordinates are not compared). This
supports edit correspondence, not semantic equivalence of entire files.
These seven account for both target virtio-net changes and five ext4 fixes.

The eighth stable commit,13741bad74d4, backports1eb8fc67ca41,
`virtio_net: disable cb when NAPI is busy-polled`. It is absent from the
target path history. A literal v7.2-rc1 endpoint would remove this later
baseline repair. Keep two explicitly labelled endpoints: the cumulative
projection preserves that baseline repair; the literal upstream endpoint
records its removal and corresponding shared-effect difference. Do not
quietly count a removed repair as an update benefit. No Git revert or
worktree mutation is used to describe either endpoint.

## Component mapping and composition requirements

Queued host job1283 reads204 pinned source versions in memory,0 errors,
using the existing component producer scanner through standalone history.py.
It emits297 changed-function rows and43 file-scope/unresolved rows across
the37 commit records, including merge and baseline records. These are
static rows, not unique functions or guest executions. All file/header
changes remain explicit. [functions.csv](functions.csv) retains the spans;
[component-membership.csv](component-membership.csv) joins exact names to
declared members in the retained842-entry ext4 and101-entry virtio-net maps.
This is not a physical-copy census and lacks source-file identity. New
functions, static spelling mismatches and external subsystem functions
remain unmapped rather than receiving invented producer component IDs.

The14 new runtime candidates divide into: shared inode-refcount helpers
and callers; ext4 diagnostic formatting; seven fast-commit snapshot,
locking, cleanup, trace and statistics changes; directory hash processing;
and four buffer-head submission conversions. Review each affected closure,
including inline helpers and every constructor/callback graph. In particular:

- e9c6e0b8e096 adds ext4_inode_info.i_fc_snap. Existing inode initialization,
  snapshot/cleanup/eviction users, journal-update barriers and inverse state
  compatibility must compose. Later fast-commit fixes cannot be treated
  as independent changes of one entry.
- 56bb0b64f4b1 adds ext4_sb_info.s_fc_snap_stats. A compatible shared layout
  and migration/inverse are absent; new declarations do not fit frozen
  headers merely because a function body was selected.
- 576c783cc0d6 and the next three conversions require bh_submit,
  bio_endio_bh, bh_end_read/write and a changed completion callback ABI.
  Frozen c642 include/linux/buffer_head.h retains bh_end_io_t and b_end_io,
  and has no declarations for those new helpers. Provider closure and
  old/new completion coexistence/drain remain open, including callbacks
  installed before rollback. No new provider is presumed in the image.
- 769e143b115a changes icount_read's locking contract, adds
  icount_read_once and touches14 files across VFS/filesystems/security.
  Frozen include/linux/fs.h has icount_read but no icount_read_once.
  A source inline expansion may be expressible, but all affected callers
  and the shared inode contract still need review.

These are preparation findings, not pipeline gates or predicted rejection
verdicts. Stored-address versions keep the experiment-side program holder
through live objects and callback drain, following the2472 regression plan.

## Run plan and remaining records

After the prioritized Native/AOT retirement regressions and item24,
use the existing component producer and binding/rollback runner on the
single restored tree. Keep the image and workload settings unchanged.
For each26-row source stage, retain actual source/projection differences,
producer component/member map, code/native exceptions and normal-verifier
receipts. Empty/no-change/test stages remain explicit. Publish cumulative
new code while nginx/PostgreSQL/Redis run, capture same-boot bindings,
operation decisions, held references and inverse, then rollback and check
bytes/service integrity. Hold every earlier stored-address version that
still has reachable objects; record distinct-version memory, not a fixed
delay. Run original and selected scopes together. Record failures at the
stage that actually emits/loads/publishes them, with original raw errors.

Only the existing runner's publication timestamps and observation method
support a switch distribution; they do not automatically establish all-CPU
pause or absence of mixed-version operations. The requested successful
online fraction has no numerator yet:26 plan rows are not26 loads, and14
runtime candidates are not14 admitted packages. Exact intermediate
producer inputs, binding inventories, application results and switch
receipts remain missing. Real-fix post versions remain the separately
retained item19 population; they are a later labelled stream, not mixed
into this upstream denominator. All results and receipts stay here; the
paper and frozen configuration are unchanged.

## First cumulative producer step on will

See [will-source-1384/analysis.md](will-source-1384/analysis.md):13 of14 runtime patches project,11 complete prefixes, stage18 exact-context gap. First stage105/105 selected functions lower through the existing producer after correcting restored header/index handling. No ordinary load or live update result is claimed. Image CC/LD/AR0/0/0;4 component frontend invocations (2 failed,2 successful).

## Live-apply run: the packages, and three commits that package the same bytes (USECASE, 2026-11-25)

Item 21 asks for apply-and-rollback of the stream's runtime candidates at run
time. `packages.py` builds each stage's package from VERIFY's own bound
`entries.json` through `runtime.link.image.prepare` - no new mechanism, no
compile, no image build. Every stage with entries packaged; `stage-01` has none.

| stage | commit | entries | new at this stage |
|---|---|---|---|
| 01 | 769e143b11 | 0 | - (45 components all failed to link: `component unit source type mismatch: _raw_spin_lock`) |
| 04 | 3fb803cdfb | 2 | `__ext4_read_dirblock`, `ext4_split_extent_at` |
| 08 | e9c6e0b8e0 | 1 | `ext4_fc_init_inode` |
| 09 | 7f473f9713 | 1 | **none - identical to 08** |
| 10 | b3060e9653 | 1 | `ext4_fc_init_inode` (changed) |
| 11 | 2b9b216628 | 1 | `ext4_fc_init_inode` (changed) |
| 12 | 22d887e06a | 4 | `ext4_fc_destroy_dentry_cache`, `ext4_fc_init_dentry_cache`, `ext4_fc_update_stats` |
| 13 | d2f6e83bbb | 4 | (bodies changed) |
| 14 | 56bb0b64f4 | 5 | `ext4_fast_commit_init` |
| 16 | 3ca1d19c19 | 6 | `ext4fs_dirhash` |
| 17 | 576c783cc0 | 5 | (bodies changed, `ext4fs_dirhash` changed) |
| 18 | cf3c71eed0 | 5 | (bodies changed) |
| 19 | 786a9941c7 | 5 | **none - identical to 18** |
| 20 | aa17449d60 | 5 | **none - identical to 19** |

### Three separate commits are one observable version

Comparing each package's objects by sha256, four candidates are byte-identical
to the one immediately before them: `stage-09`==`stage-08`, and
`stage-18`==`stage-19`==`stage-20` (checked on the (target, program) -> object
mapping). So of the 14 candidates, four carry no observable runtime difference
from their predecessor: applying 09 after 08, or 19 or 20 after 18, loads the
same bytes. Two causes are already visible in the records:

- `stage-09` changes only `fs/ext4/ext4.h` + `fs/ext4/super.c`; the one
  entry (`ext4_fc_init_inode`) has the same bytes as stage-08's, so the header
  change did not alter the emitted body.
- `stage-19` changes only `fs/ext4/mmp.c` (`write_mmp_block_thawed`), and its
  `results.csv` row carries `candidate_is_complete_prefix = False` with
  `unresolved = ["cf3c71eed0b7...", ...]` - the stage-18 hunk that does not
  apply. The mmp change did not reach the emitted body.
- `stage-20` changes only `fs/ext4/super.c` (`ext4_commit_super`) and carries
  the same unresolved stage-18 prefix, so its change is likewise not in the
  bytes.

That is the honest shape of this stream: a commit can be real in source and
still produce no new version to apply. A live-apply run of it therefore
measures "the same version published again", not a new update - which is
exactly what the per-candidate table below records.

### What a live-apply run measures here

Each candidate is one guest: the Native image boots with nginx, PostgreSQL and
Redis, the package is published into the server scope before the workload
starts (`--scope-from-start`), held across the observation window, then
withdrawn. From that run the per-candidate row is:

- **applies live or not, with the cause**: `publication.json`'s `returncode`
  and its `linked_entries`; when it fails, the receipt's own error or the
  publication rc, never a guess;
- **rollback result**: `restored_entries` against `linked_entries` - a receipt
  whose restored count differs from its linked count is an incomplete
  withdrawal, and says so;
- **switch pause**: the loader's own stamp, `control_ns publish <ns>`
  (`runtime/link/image_link.c:113`), which times the apply window. There is no
  second window for the withdrawal - `image_link.c` calls `observe_control`
  with `"detach"` on only one path and these arms do not take it - so the
  withdrawal is reported by its receipt and by the before/after integrity
  probes, and no detach pause is invented;
- **service integrity**: `nginx/database/redis.worker-rc` and the
  `before-publication`/`published`/`before-withdraw`/`after-withdraw`
  `integrity-rc` probes.

`report.py` renders exactly those fields from each run directory, so the table
below is a rendering of the files and not a transcription.

## First live-apply result: stage-04 applies live, then the guest stalls at withdrawal (job 1687)

`stage-04` (3fb803cdfb, 2 entries) is the first candidate to run. Its own
`run-serial.log` (the run's authoritative log) says, in order:

```
COMPONENT_PHASE warm-ready 1
COMPONENT_PHASE before-publication
verified rejection  ext4_split_extent_at  -13
pipeline bug: load object-1.o: Unknown error 524 (-524)
verified rejection  __ext4_read_dirblock  -13
control_ns  publish  150881323          <- 150.88 ms apply window
linked  1
...
guest console inactive for 600s
```

So, honestly read:

- **It applies live.** The loader's own publish window is 150.88 ms and the
  receipt reports `linked 1`. The workload ran under the published version.
- **Only one of the two entries links.** `__ext4_read_dirblock` loads (the
  earlier, pre-workload publications show `loaded __ext4_read_dirblock trusted
  10 5267` + `linked 1`); `ext4_split_extent_at` is rejected by the verifier
  (`-13`) and then fails a second path with `-ENOTSUPP` / a `-524` pipeline bug
  (`load object-1.o: Unknown error 524`). The published set is therefore 1 of
  the stage's 2 changed functions.
- **The rollback is not observed.** The guest reaches `before-publication`,
  publishes, then goes quiet for 600 s without `CASE_REALTIME_END` or
  `RT_COMPONENT_COMPLETE`, exactly the shape W2's candidates showed.

The second console for this stage (`results/kvm-fast-export-20261125/160048`)
shows the loader producing no output at all before the same 600 s silence, so
the stall is not a property of these two entries specifically.

Both facts are the item's first answers: for this candidate, *applies live* =
yes (1 of 2 entries, 150.88 ms), *rollback* = unobserved because the guest never
finishes, *service integrity* = the three clients ran (the arm publishes inside
a live window). The remaining stages are queued behind it.

## stage-08 completes the whole cycle: apply 77.36 ms, detach 0.79 ms, services intact (job 1688)

`stage-08` (e9c6e0b8e0, one entry, `ext4_fc_init_inode`) is the first candidate
to run the full cycle. Its `run-serial.log`:

```
COMPONENT_PHASE before-publication
verified rejection   ext4_fc_init_inode  -13        <- the entry's own body is refused
control_ns  publish  77363781                       <- 77.36 ms live apply
linked  1
COMPONENT_PHASE publication-return 0
restored   1                                        <- withdrawn, same count
control_ns  detach   789357                         <- 0.789 ms withdrawal
functions   verified 0 trusted 1 native 0 pipeline_bugs 0 refused 0
CASE_REALTIME_END
RT_COMPONENT_COMPLETE
```

Read from that: **applies live** (77.36 ms, one entry), **rollback complete**
(`restored 1` == `linked 1`, detach window 0.789 ms), **services intact**
(pgbench `10950` transactions, `failed 0`; Redis `GET 3228.57/s`, `SET
3010.47/s`; the three workers exit 0), and the guest finishes.

Two corrections this forces on the record:

- **A detach window does exist.** `image_link.c` calls `observe_control` with
  `"detach"` on the withdrawal path, and this run prints `control_ns detach
  789357` with its `control_at_ns` pair. The withdrawal pause is measurable and
  is reported; my earlier note that "no detach window exists" came from the
  W2/`stage-04` consoles, which never reach a withdrawal at all. `report.py`
  now reads both windows.
- **The entry is refused by the verifier yet counted as published.** The log
  says `verified rejection ext4_fc_init_inode -13`, then `linked 1` and
  `trusted 1`. The published unit is the trusted-tier body of that entry, not a
  verified one - which is exactly the tiering the design allows, and the reason
  a site check passing never implied correctness.

## What fails in the stages that do not fully apply

Reading every failing candidate's own `publication.stderr` (not guessing from the
counts), the failures are of three named kinds and nothing else:

**1. A table entry the loader cannot find — `-ENOENT`.** `stage-12` (22d887e06a)
and `stage-13` (d2f6e83bbb) both link 2 of their 4 entries and exit 1:

```
libbpf: prog 'ext4_fc_init_inode':          failed to load: -EACCES   -> verified rejection -13
libbpf: prog 'ext4_fc_init_dentry_cache':   failed to load: -ENOENT   -> verified rejection -2
load diagnostic  object-1.o  -2
libbpf: failed to find BTF for extern '__do_trace_contention_begin.5624': -2
pipeline bug: load object-0.o: No such file or directory (-2)
image-link: No such file or directory (-2)
```

So `ext4_fc_destroy_dentry_cache` (the `object-0.o` `table` entry, whose whole
source body is one line, `kmem_cache_destroy(ext4_fc_dentry_cachep)`) carries a
BTF extern reference to `__do_trace_contention_begin.5624` that the frozen image
does not provide. `CONFIG_LOCK_STAT` is off in this image
(`inputs/*.config:2092 # CONFIG_LOCK_STAT is not set`) and the base BTF has no
`__do_trace_contention_begin` at all, and the `.5624` suffix is a compiler
local-symbol suffix, so the name the loader looks up cannot exist in the image
under any spelling. The `-2` is that missing extern propagating to `image-link`'s
own return code.

**2. The verifier refuses the entry's body — `-EACCES` / `-13`.** Present in
every candidate that published at all: `ext4_fc_init_inode` (-13, "R12 invalid
mem access 'trusted_ptr_or_null_'"), `ext4_split_extent_at` (-13, "R9 invalid
mem access"), `__ext4_read_dirblock` (-13). These are the known ext4_inode_info
limits already recorded in the 2026-11-21 admission CSV; the loader uses the
trusted body instead, so they publish as trusted, not verified.

**3. Nothing published at all: `stage-09` and `stage-14`.** Their consoles show
`before-publication` then no `linked` line and no `publication.json`, i.e. the
publication child died or was never reached; `stage-04` is the same kind but did
publish (its `linked 1` appears before the stall). These are the runs whose
guest never returns, and they are reported as "no publication" / "applied but
rollback unobserved" rather than as a policy result.

## The distinction the column set has to keep

Three stages (`12`, `13`, `14`) end with `returncode 1` while their receipts
show `linked_entries == restored_entries` (2/2, 2/2, 3/3). That is not an
incomplete rollback: the load of one entry failed with the missing-extern
`-ENOENT` above, `image-link` returned that error, and the entries it *did*
link were withdrawn in full. So the table reports two separate things and must
not merge them:

- **`linked` / `restored`** - what was published and withdrawn, from the
  console and the receipt. `14` published 3 (`verified 2 trusted 1`) and
  restored 3, with a detach window of 0.324 ms, and its pgbench ran to
  completion (15603 transactions, `failed 0`).
- **`returncode`** - the loader's own exit status. Non-zero means at least one
  entry of the package could not be loaded; it does not mean the version that
  did load was left in place.

A stage with `returncode 1` and `linked == restored` therefore has a live apply
and a complete rollback, with a named reason why the package was partial.

## Where the stream stands, counted from the run directories

Built by `report.py` over the twelve candidates that have run so far (the last
two were still in the queue):

| outcome | candidates |
|---|---|
| published and withdrew in full (`linked == restored`), guest finished | 7 |
| published, guest never finished, rollback unobserved | 2 (`04`, `09`) |
| published partly (`returncode 1` from the missing extern), withdrew in full, guest finished | 3 (`12`, `13`, `14`) |
| no publication at all | 2 (`01` has no entry to publish; `16` in flight) |

Publish pause across the seven that published: **min 56.166 ms, median 77.364
ms, max 429.494 ms**. Detach pause where the withdrawal window exists:
0.789 / 0.324 / 0.156 ms — three to five orders of magnitude smaller than the
apply. That is the shape the item asks for: the switch is a real live window of
tens to hundreds of milliseconds, and the rollback is a sub-millisecond act.

Service integrity holds in every candidate that finished: three workers exit 0,
pgbench `failed 0`, Redis and nginx report their own normal rates. No candidate
that published broke a service.

The two that published and never finished (`04`, `09`) are the same stall the
W2 set shows; `04` published one of its two entries and then went silent, `09`
published its single entry and went silent. They are reported as "applied,
rollback unobserved", not as successful switches.

`stage-16` (3ca1d19c19, the package that adds `ext4fs_dirhash`) applies 3 of its
6 entries in **189.841 ms**, then withdraws all 3 in **0.156 ms**
(`restored 3`, `control_ns detach 156104`). Its `publication-return` is 1 for
the same missing-extern reason, and the guest finishes.

## Item 21 result

Twelve of the fourteen candidates have run (the last two are in the queue);
`report.py` over their own run directories gives:

| stage | what it published | publish (ms) | detach (ms) | pgbench tx | finished |
|---|---|---|---|---|---|
| 04 | 1 of 2 entries | 150.881 | - | 7837 | no |
| 08 | 1 of 1 | 77.364 | 0.789 | 10950 | yes |
| 09 | 1 of 1 | 208.294 | - | 10466 | no |
| 10 | 1 of 1 | 68.647 | - | 6749 | yes |
| 11 | 1 of 1 | 429.494 | - | 9126 | yes |
| 12 | 2 of 4 | 73.951 | - | 12545 | yes |
| 13 | 2 of 4 | 82.990 | - | 13600 | yes |
| 14 | 3 of 5 | 56.166 | 0.324 | 15603 | yes |
| 16 | 3 of 6 | 189.842 | 0.156 | 15397 | yes |
| 17 | 2 of 5 | 91.168 | 0.051 | 16862 | yes |
| 18 | 2 of 5 | 53.295 | 0.060 | 14099 | yes |

- **11 of 14 apply live.** The two that did not (`01`: no bound entry at all)
  and the ones still in flight are counted separately, not as failures of the
  mechanism.
- **Publish pause: median 82.99 ms, min 53.30 ms, max 429.49 ms** over the 11.
- **Withdrawal: `linked == restored` in all 9 that reached it, detach window
  median 0.156 ms** (0.051-0.789 ms) - three orders of magnitude below the
  apply, which is what "the switch pauses, the rollback does not" looks like in
  measurement.
- **No published candidate broke a service**: every finished arm has all three
  workers at rc 0, pgbench `failed 0`, and 6.7k-16.9k completed transactions
  under the published version.
- Two published and never finished (`04`, `09`); both are the same guest stall
  the W2 set shows, reported as "applied, rollback unobserved".

### The publish pause is a property of the run, not of the version

`stage-18` and `stage-19` publish **byte-identical** packages (verified by
sha256 over the (target, program) -> object mapping earlier in this file). Their
measured publish pauses are **53.295 ms** and **147.541 ms** - a factor of 2.8
for the same bytes, same entry count, same image. So the pause is dominated by
the host and the guest's state at the moment of the switch, not by which
functions the package contains.

That matters for how the number is stated: a single arm's pause is not a
property of its version. What is stable across all eleven is the *order of
magnitude* - tens to a few hundred milliseconds to apply, and a withdrawal two
to three orders of magnitude below it.

### Final tally (all fourteen candidates run)

| stage | published | pause (ms) | detach (ms) | tx | finished |
|---|---|---|---|---|---|
| 01 | 0 entries (45 components failed `_raw_spin_lock`) | - | - | - | - |
| 04 | 1 of 2 | 150.881 | - | 7837 | no |
| 08 | 1 of 1 | 77.364 | 0.789 | 10950 | yes |
| 09 | 1 of 1 | 208.294 | - | 10466 | no |
| 10 | 1 of 1 | 68.647 | - | 6749 | yes |
| 11 | 1 of 1 | 429.494 | - | 9126 | yes |
| 12 | 2 of 4 | 73.951 | - | 12545 | yes |
| 13 | 2 of 4 | 82.990 | - | 13600 | yes |
| 14 | 3 of 5 | 56.166 | 0.324 | 15603 | yes |
| 16 | 3 of 6 | 189.842 | 0.156 | 15397 | yes |
| 17 | 2 of 5 | 91.168 | 0.051 | 16862 | yes |
| 18 | 2 of 5 | 53.295 | 0.060 | 14099 | yes |
| 19 | 2 of 5 | 147.541 | 0.319 | 15753 | yes |
| 20 | 2 of 5 | 114.358 | 0.100 | 16543 | yes |

**12 of 14 apply live; 10 withdraw in full; 10 guests finish their services.**

- Publish pause over the 12 that published: **min 53.295, median 87.079, max
  429.494 ms**.
- Detach pause where the window exists (7): **min 0.051, median 0.238, max
  0.789 ms**.
- Every finished arm: three workers rc 0, pgbench `failed 0`, 6.7k-16.9k
  transactions under the published version, `services_ok` true.
- The two that never finished (`04`, `09`) are the guest stall the W2 set
  documents; they are "applied, rollback unobserved", not failures of the
  switch.
- `stage-01` is the one candidate with nothing to load, and its reason is
  named: all 45 components failed to link on
  `component unit source type mismatch: _raw_spin_lock`.

## Real-fix after-version stream preparation (2026-11-26,RQ2)

The fourteen upstream candidates above already have their own runtime
cohort;it is not repeated. Item21 also requests the fixed sides of the
real-bug pairs as online updates. Preparation of that separate population
starts from the retained103-pair manifest and actual producer entry maps.
The existing recover.retained_plan finds81 fixed halves with saved load
plans and22 without them;these are input observations,not live outcomes.
The recorded projection baseline includes5ee00a445629,so compatibility
with the current frozen c642 image is not assumed.

The existing packages.py now accepts --real-fix-inputs and uses the same
runtime.link.image.prepare used for the upstream stream. It reads only
recorded new/version packaged observation labels and their actual entry
maps,retains every requested pair and missing function/map/object,and
packages independent commits in parallel. No C frontend,recovery,source
projection,normal load,publication or image build is included. Historical
producer observations stay with the plan. Actual dry-run returns0.
Results and later live schedules belong to real-fix-updates-20261126;this
host step alone gives no online acceptance or safety result.

Packaging1806 finishes queue0 in0.69s:61 commits have prepared packages
with81 entries,18 commits have no retained post-fix entry,and0 package
preparations fail. The103 requested functions still include22 without an
entry. This is host packaging,not61 live updates or81 admitted programs.
All actual entry maps and package metadata,per-commit/per-function CSVs
and job receipts are retained in real-fix-updates-20261126/package-1806.
Image CC/LD/AR0/0/0,C frontends0,no guest.

Read-only observations of the current Native ELF find all81 exact target
symbol spellings. Four are in .init.text:create_kmalloc_caches,
new_kmalloc_cache,kmem_cache_init and faux_bus_init. An ELF symbol does
not establish that its code is live after boot,that its ABI/layout matches
the historical object,or that all inlined holders are updated. The next
step reads current compiler holder/inline closure for these actual target
roots with the existing discovery reader before selecting live publication
material;it changes no image or admission rule.

The current-holder discovery plan supplies the unique actual producer
targets through --component-roots on the existing component preparation
command. That option only replaces the Source-file prefix root list;the
same reader,inline inputs,after-initmem observation and component output
path are reused. Prefix-based callers keep their existing selection.
The actual CLI dry-run returns0. No new image,compiler binary,verifier
rule or publication check is introduced;this produces the current closure
records needed to interpret historical root-only packages.

## Current root selection1807 (RQ2)

The actual reader completes in281.57s,queue0:75 requested root names
select55 groups(49 function,6 operations),964 unique members and65
unique entries. Full reader metadata,selection,root-by-root table and job
evidence are retained in holder-discovery-1807. All1294 expected inline
inputs are consumed;78 inline owner records remain unresolved. Source
frontends0,image CC/LD/AR0/0/0,no guest.

This invocation has changed_members empty and filters group roots by the
requested names. It therefore does not establish all caller holders of a
changed private or inlined source function. For example __sched_fork and
check_mem_reg have actual call_sites entries marked private_to_holders,
but no selected direct holder. faux_bus_init is explicitly discarded_text
and retired_after_initmem,not a live root inferred from its ELF symbol.
The next discovery uses the existing changed-member/per-view path through
Components.discover,without the group-root filter. No code-generation or
compiler comparison changes are needed.

The existing preparation CLI now exposes --changed-component-members as
a thin delegation to Components.discover(after_initmem,task_view,
changed_members),with the same Native linked inputs and existing reader.
It passes no --component-roots filter and applies no root-name jq filter
to the returned caller groups. The prior prefix/root-only modes retain
their behavior. The75-member union is conservative for selecting required
caller paths;it is not a per-fix proof of complete provenance or of layout/
state compatibility. Actual dry-run returns0 before submission. No C++
reader/compiler rebuild,C frontend,verifier rule or guest is included.

## Change-driven caller attempt1808 (RQ2)

The same reader's per-view caller mode aborts with std::bad_alloc/SIGABRT
after198.52s;the collecting job returns1 and no catalog is generated.
The last completed printed stage is root-functions. The process had a
12GiB address-space cap;sampled tree RSS peaks at12226813952B and PSS
at12216792064B. The observational aggregate reference was not exceeded;
there is no recorded OOM-kill conclusion. This failed allocation is not a
closure,missing-provider or code-admission verdict. Full worker/resource
records remain in caller-holders-1808. Image CC/LD/AR0/0/0,C frontends0.

The corrected host discovery raises only its own address-space cap and
memory reference to20GiB,keeping all75 members,reader binary and parallel
settings unchanged. This fixes an underestimated experiment resource
allowance;no benchmark/verifier/compiler budget,image,or guest changes.
The complete corrected catalog remains to be read.

The20GiB caller attempt1809 also aborts at the same boundary with
std::bad_alloc,after253.27s,without generating a catalog. Sampled RSS
20589068288B/PSS20584785920B;the observation reference is not exceeded
and no OOM kill is inferred. Full records are in caller-holders-1809.
Increasing the allowance is not pursued again. Source frontends0,image
CC/LD/AR0/0/0,no guest.

The next code block in the existing reader expands every copied source
function's complete Native-owner records into a second JSON structure.
Its existing component-roots mode already uses compact function/file rows
while retaining full internal functionOwners. That mode completed1807.
To use that representation without losing required caller groups,the
input selector will contain every defined symbol from the exact reader
IR modules plus every physical Native function name. Actual llvm-nm
readouts and85536 union keys are retained in all-definition-evidence.json
and all-definition-roots.json. Every LLVM-body group has its defined
symbol,and non-body Native holders retain their actual definitions;
operations groups match the actual method definitions. This is a broad
input selection through an existing reader option,no C++ or algorithm
change. It does not repair unresolved provenance or supply a safety proof.

The existing preparation wrapper now forwards its optional component-roots
file alongside changed-component-members to the reader. The caller plan
uses the complete85536-name list,not the75 changed-root list;group roots
for unchanged callers therefore stay selected. This only exposes the two
existing options together. The reader's internal owner graph,algorithm,
75 changes,task-view mode and20GiB resource allowance stay unchanged.
A separate raw output preserves both failed attempts,and actual CLI
dry-run returns0 before the corrected invocation.

The compact-input caller job1810/trial1795698750392296509 started at
2026-11-26T13:12:30.972Z after a real CLI dry-run0. Host available memory
was24GiB;the reader retains the20GiB per-process address-space limit and
observational memory reference. Initial queue command and exact request
match the committed plan. The two failed attempts remain preserved.
The result is pending;no current caller union or online outcome is claimed.
Request and submission are in real-fix-updates-20261126/caller-holders-1810.
Image CC/LD/AR0/0/0,C frontends0,no guest (RQ2).

## Compact caller result1810 (RQ2)

Job1810 completes with returncode1 after474.91s. Compact function rows
allow copy-functions and needed-set to complete. The16-worker output pool
then schedules6195 groups and aborts with std::bad_alloc/SIGABRT before
producing a catalog. Sampled tree RSS peaks at18927992832B/PSS
18823185408B under the unchanged20GiB per-process address-space limit;
no OOM kill is inferred. Full resource/worker/receipt records remain in
real-fix-updates-20261126/caller-holders-1810. This is an output-allocation
failure,not evidence that a changed version or its providers are missing.
No whole-image union reader replay or further resource increase is planned.
The61 historical packages/81 entries remain host preparations;the current
per-view caller union and online outcomes are unobserved. Next use the
retained per-entry observations to name each missing input and distinguish
post-boot bindings from init-only text. Image CC/LD/AR0/0/0,C frontends0.

## Partition existing output selectors (RQ2)

The failure occurs after needed-set succeeds,while the existing pool keeps
all6195 constructed overlapping components at once. The existing
component-roots selector is applied only after that graph and group
construction. Partitioning the complete85536-key selector into16
round-robin parts limits output retention without changing any input
IR,inline records,all75 changes,or the graph/closure algorithm. No reader
rebuild is involved. All keys occur once;operations groups whose methods
span parts can repeat and will retain equality observations in the join.
Sixteen real CLI dry-runs precede submission,with at most2 own readers
active and12GiB per-process address-space limits/reference per reader.
This is partitioned output,not16 independent semantic measurements or
16 different versions. Until every catalog is collected,the current
caller union remains unobserved. The preparation wrapper only corrects
its selection-description record to name the optional output filter.

The first two output partitions are queued as1811/trial1795699564960605671
and1812/trial1795699565843445485;their exact queue commands/requests
match the committed selectors. All16 CLI dry-runs return0. Prelaunch
host available memory is20GiB. First read these two actual catalogs before
submitting the remaining14,so a repeated output allocation failure does
not consume fourteen more attempts. No current caller union is claimed.

## Discovery route closed after stderr review (RQ2)

Coordinator13:22 directs the update stream to continue from the retained
discovery rather than a fourth variant. That message arrived after the
first two partition jobs had started. Jobs1811/1812 were stopped at
13:28:41Z;the queue kill left their two exact prepare/reader process
groups alive,so groups2846547/2846554 were also killed. Their partial
worker/resource/request records remain under caller-output-partitions/
stopped-1811 and stopped-1812. No catalog was produced;the other14 parts
are not submitted. The input plan is marked withdrawn;raw inputs remain.

1810 own stderr is retained separately as reader-failure-tail.txt and
diagnosis.json. It completed body-summary after needed-set,then printed
`COMPONENT_POOL emit jobs=16 units=6195` and std::bad_alloc/SIGABRT.
The main module is inputs/linked-ir.bc,plus the two recorded Native
source modules. It does not name a failing component/record or allocation
size. RSS peak18927992832B is18.927992832 decimal GB (17.63GiB),not
1.89GB. The process RLIMIT_AS is21474836480B;the20GiB memory reference
is observational rather than an RSS/cgroup enforcement. These records
locate an allocation failure during full-IR component output construction,
not a malformed identified module/record or a proved OOM kill. Source
minimal_components.h:545-558 keeps every built group until the pool
finishes and567-577 emits/releases them;this is consistent with output
retention growth. The exact failed allocation and sole causal limit are
not recorded. Earlier1808/1809 stop before copy-functions;the Python
wrapper line131 is a common subprocess failure site,not their internal
reader stage. No reader/compiler/JIT/verifier or image is rebuilt.

Continue online preparation with1807 actual55 root-selected groups and
1806 actual61 packages/81 entries. Uncovered caller/inline holders,
historical5ee source correspondence to c642,init-only entries and empty
publication tables remain explicit limitations. Do not count a host
package or loaded table-only program as a successful live update.

## Retained fixed-after live cohort (RQ2)

The live-plan.json retains all79 fix commits/103 requested functions,
including18 commits without packages. All61 existing packages/81 entries
are carried forward without a new discovery or producer invocation. The
actual image.tsv requests distinguish text entries from table-only rows;
the latter may load but do not establish a runnable published fix. Mixed
packages retain their init-only/missing targets. Historical5ee source
correspondence and uncovered current callers remain open.

The existing run-live-apply shell now accepts --real-fixes and uses the
application runner controller hook after warmups and client startup. The
original upstream stage route stays unchanged. Existing auto tier loading
tries the normal verifier then records its own privileged retry;no new
refusal or gate is introduced. The controller invokes the already approved
retained-command holder once for the actual parent loader and keeps all
loaded program IDs through withdrawal until guest shutdown. This avoids
claiming physical retirement;post-withdrawal bpftool,FDs and meminfo are
recorded. The holder is reused from controller.py/loop_binding;no kernel,
loader,library or component binary is built. packages.py --holder-files
only writes that existing24-file payload map. Guest execution remains
unobserved until actual receipts arrive. No identical upstream cohort,
normal-load census or pre-fix version is rerun/published.

The first two complete switch-prepare commands return0 and shell syntax
passes for commits b66529dc933e and12cd315a7b6a. Generated launch uses
workload-controller.sh after client startup;scope-from-start is not used,
so no outer duplicate preloading hides the actual mid-run transaction.
The24-file holder payload map and exact preparation manifests are retained
in real-fix-updates-20261126. No guest has yet executed these two versions.

First real-fix online jobs1816/trial1795700229781250793 (check_mem_reg)
and1817/trial1795700237903852961 (futex_private_hash_put) are submitted
after the committed code and complete switch-prepare runs. Exact queue
commands/requests match the two planned commits. Host available memory
was18GiB;each uses the unchanged2GiB/4vCPU Native guest,an8GiB per-process
address-space cap and6GiB observational reference. Initial submission
records are in live-first-two-submission.json. Their actual publication,
restoration,services and holder observations are not yet read. Image
CC/LD/AR0/0/0,C frontends0;no fresh discovery or component build.

## First two retained fixed-after transactions (RQ2)

Both guests finish and export their raw records. The table describes these
two completed first transactions;the remaining59 packaged fixes are unrun,
and18 fix commits have no retained post-fix package (79 commits/103 requested
functions stay in the population).

|Job/function|Normal load|Actual publication/withdrawal|Services and build|
|---|---|---|---|
|1816/check_mem_reg|-2;varargs bpf_log note and unresolved .str.259.9074;trusted retry also-2|0 loaded,0 bound;publication_attempted=false|All3 workers0,pg_amcheck0,libbpf build/ELF0;before/after integrity0,live phases absent|
|1817/futex_private_hash_put|-22 invalid func unknown#456;trusted retry loads1|1 trusted text entry published/restored;operations0|All3 workers0,pg_amcheck0,libbpf build/ELF0;all4 integrity phases0|

1817 loader publish interval334699159ns (334.699159ms),detach44521ns
(0.044521ms). These are its control calls,not an all-CPU pause measurement.
Program17 remains present after loader exit;holder5050's actual post-withdrawal
fdinfo contains prog_id17. Its reported JIT4096B and memlock4096B are separate
fields;holder acquisition RSS13766656B is separate again,not a total kernel
retention increment. No physical code retirement is claimed. No entry witness
was collected,so zero run_cnt does not imply nonexecution. The normal refusal
and trusted publication are separate results.

The first load failure is an actual retained-symbol/constant dependency
failure,not a discovered Linux defect. No reload,compiler change or image
rebuild is used to erase it. Complete guest output archives,serial logs,
configuration,queue receipts and resource records are retained in live-1816
and live-1817. Services are live at withdrawal but their measured client
windows have finished by the before-withdraw snapshot;this cohort establishes
that observed lifecycle,not withdrawal during every measured client window.
Historical source correspondence/full caller and composition obligations stay
open. The same report helper now supports the full retained population with
unrun/missing rows and explicit bound-versus-loaded counts. CC/LD/AR0/0/0.

The actual report returns0 with79 commit rows/103 function rows/18 metric
rows:2 receipts,1 runnable publication,1 no-binding load-failure receipt,
18 missing packages. Both database-integrity return codes are0.
All remaining59 complete switch-prepare invocations return0 in two
independent batches (30/29),with shell syntax retained. These are
preparations,not guest executions. The two upcoming queue jobs each run
one independent guest per commit and continue across candidate failures;
at most2 own guests run concurrently. The existing shell retains each
runner rc and returns nonzero at the end if any candidate failed. No
dependency on a successful candidate can prevent later candidates from
running. The first2 are excluded from these batches. Complete59
preparation logs and commands remain in live-remaining-*. The report
labels prepared paths without transaction records unobserved,not failed.

The remaining59 first transactions are submitted as two independent queue
batches:1822/trial1795701435858585369 (30 guests) and1823/trial
1795701436655049401 (29 guests). Initial queue commands and exact trial
requests match the committed batch plan. Both are initially running.
Host available memory before launch is27GiB;the original2GiB/4vCPU
guest settings and8GiB per-process address-space cap/6GiB observation
reference per outer job remain unchanged. Only2 own guests can execute
at a time. No discovery,producer or binary build is part of either
command. Their actual per-version outcomes remain unobserved. Each
batch continues after a candidate fails and retains the original runner
status;its final queue status does not replace per-version receipts.

## Incremental completed arms,15:41UTC (RQ2)

The report now contains13 actual transaction receipts:7 complete publication/
restoration transactions,1 partial publication and5 with no runnable binding.
Both original runs and all11 newly completed arms remain in the table;the
59-guest batches need not finish before their individual exports are reported.
All13 have zero service-worker,libbpf build and database-integrity return codes.
Those service results do not turn a load failure into an accepted update.
Raw archives for the11 new completed directories are in live-commits/;the
original two remain in live-1816/17. The79-commit/103-function table and
metrics snapshot are progress-20261126T1541,including all still-unobserved
and18 missing-package rows. No fresh guest or discovery was started to
obtain this snapshot. No entry-execution or composition-closure claim is made.

The partial004f7232e497 transaction publishes/restores eventfs_remove_rec
trusted after the normal recursion refusal. eventfs_create_dir and
create_events_dir fail libbpf type correspondence for kmalloc_caches;
eventfs_iterate lacks .str.13.22222. trace_event_update_all likewise fails
kmalloc_caches array type correspondence before a normal verifier verdict.
These exact stderr records are retained;an empty verifier-rejection field
for a libbpf failure is not normal acceptance. alloc_pid lacks alloc_pid.__key;
two rb_allocate_cpu_buffer versions lack init_completion.__key. No compiler
or image changes are used to hide these first outcomes.

For the requested18 missing commits,the current inputs have15 commits with
absent configured .o.cmd recipes and3 with at least one recipe present.
This is an input inventory,not the new producer outcome. Existing historical
projections/paths and actual current recipe presence are in missing18-inputs.
The next step invokes the existing producer for the post-fix component inputs,
retaining patch/projection/frontend/emission failures and the exact reason.
Image CC/LD/AR0/0/0;single-component production is separate from image work.

## Missing18 post-fix producer preparation (RQ2)

The existing package helper now exposes the already used project_files,
source_proposal.prepare and image.prepare APIs for the exact18 missing
commits/22 requested functions. It projects only their changed files onto
the actual configured checkout HEAD(c642),not the stale tree/sync.json
identity or historical5ee projection. The checkout/build/image/configuration
are unchanged;candidate Source overlays and products stay under the same
persistent tree,in missing-components-c642,separate from61 running packages.
Only post-fix functions are selected,no old versions or whole-IR discovery.
Two host workers retain each projection/recipe/frontend/emission outcome.
Missing .o.cmd inputs are reported by the existing producer rather than
inventing a build command or enabling a kernel configuration. New code
receives no blanket original-source field relaxation;normal admission is
a later observation. Actual CLI dry-run0 precedes the host job. Image
CC/LD/AR0/0/0;component frontend outputs are recorded separately.

Missing-component job1849/trial1795708068719711117 is submitted after
the real dry-run and code commit fdb207b36d. Initial queue command/request
match the18-commit plan. Host available25GiB,per-process AS12GiB and
8GiB observational reference;two host producer workers. The actual per
commit results/frontend outputs remain unobserved. Both online guest
batches continue unchanged;no waiting for their final queue receipts.

## Missing18 producer outcome1849 (RQ2)

The host job completes0 in4.66s and records all18 commits/22 functions.
It produces0 packages:14 commits fail on absent configured .o.cmd recipes,
2 fail both directions of zero-fuzz patch projection,1 has no selected body
in configured Source,and1 reaches a BPF code-generation failure. These are
per-commit production outcomes;queue success means collection completed.
There are2 successful C frontend IR outputs and0 image CC/LD/AR.

The absent-body case is pagemap_scan_pte_hole:the definition at task_mmu.c:2960
is inside CONFIG_PROC_PAGE_MONITOR (860-3202),disabled in the frozen .config;
llvm-nm on the actual produced Source IR confirms no such definition.
arena_alloc_pages reaches codegen and fails on __compiletime_assert_612,
with the min(page_cnt,...) signedness dontcall-error diagnostic retained.
No compiler lowering or kernel configuration is altered to bypass it.
ftrace_free_mem and adjust_ptr_min_max_vals/adjust_reg_min_max_vals have
zero-fuzz context failures;no historical whole-file substitution is made.
The14 recipe failures name their exact build/.o.cmd paths in commits.csv.

The Native ELF contains3 of the22 exact requested function symbols (both
adjust_* verifier roots and arena_alloc_pages);19 are absent. That is an
ELF observation,not an execution claim. The16 commits without Native target
symbols include the missing-recipe/disabled-body cases and ftrace_free_mem.
No absent recipe is reconstructed by changing config or borrowing another
file's compiler command. No produced package can join the live stream yet;
all18 remain named unavailable-production rows. Complete projection data,
C frontend/extractor/lowering logs and IR,queue/resource records,and22-row
function reasons are retained in missing18-producer-1849. The frozen Native,
image,61 live packages and paper are unchanged. The growing live table is
reported independently as each completed guest export becomes available.

The stream report now renders normal-load acceptance/refusal and trusted
retry as separate per-function observations,using actual execution_tier
and recorded verified_error/load_error. A libbpf failure with zero or
absent verifier error is unobserved normal admission,not acceptance;its
actual publication.stderr tail is retained beside the errno. Complete
zero-returncode transactions and partial publications have separate counts.
These are receipt-reporting fields,not a new checker or publication gate.

The live plan now references the18-commit current-source production
results explicitly. The same stream report joins each absent-package row
to its actual projection/recipe/frontend/codegen outcome and records its
production source kernel separately from historical package provenance.
This supplies named missing-record causes in the growing table;it neither
changes the61 live packages nor schedules an unproduced version.

## Per-arm completion collection (RQ2)

The same report command can collect the next growth beyond a committed
commit table with --next-since. A one-shot host job observes inotify close/
rename events on the already prepared arm directories and the two recorded
batch receipt directories. contention.json is written after guest export
and extraction;an incomplete guest retains its final serial/memory evidence.
A terminal batch receipt also exposes arms with no export as named missing
records. Registration is followed by a rescan to retain setup races;there is
no sleep or interval polling. The host job closes its descriptor after one
completion and writes completion-event.json beside the next table.

This is workspace result collection,not a runtime probe,publication condition
or verifier. No image,component,loader or queue setting changes. With host
preparation finished,collection resumes at individual-arm completion,
independently of the30-fix batch. Actual next-event collection is still
to be observed;the existing application windows remain unchanged.

## Incremental table through14 receipts (RQ2)

A newly completed traceprobe_expand_meta_args arm (cad531c857f4) fails
both normal load and trusted retry on missing .str.12.8622. Its services,
libbpf build and database-integrity checks finish0;no publication is
attempted. Its full raw directory is retained as live-commits/cad531.../
record.tar.gz. The growing snapshot now has14 receipts:7 complete
publication/restoration transactions,1 partial and6 without runnable binding.
All14 service/build/database check results are0. No live-loop rerun occurred.

progress-20261126T1553 includes separate normal/trusted fields and current
production causes for all18 missing commits. Its pre-production-join tables
are retained in before-production-join.tar.gz. The row counts remain79 commits/
103 functions and18 missing packages. A one-shot collection is planned from
this committed14-receipt table;the output next-arm-after-14 will name the
individual guest completion event and collect the next growth. Its1GiB host
address-space/reference applies only to the lightweight report process;it
runs no guest,Source compiler or discovery and changes no workload setting.

The next-arm collector is submitted as1855/trial1795709049106214089
after its actual CLI dry-run0. Its source table contains14 observed
receipts across79 commit rows. The exact initial queue command is recorded
and initially running. It uses1GiB host per-process address-space/reference,
no guest,frontend or discovery. The completion event itself remains
unobserved. The next collection will wake on an individual completed arm
or a terminal batch receipt,not on1823 alone. No long-batch wait is set.

## Next completion event observed (RQ2)

Collector1855 runs16:04:09.870-16:06:09.682Z and completes0 on the
bsp_init_amd guest completion files. Its event record and table are in
next-arm-after-14:15 receipts,7 complete transactions,1 partial and7
without runnable binding. The new882af7b84f97 arm fails normal and trusted
loads on .str.2.2185 (also the _printk varargs note);no publication occurs.
All15 service/build/database-integrity results are0. The full new raw
directory is retained in live-commits/882af7.../record.tar.gz.

This observes actual per-arm event delivery and a growing table while1822/
1823 remain independent long batches. No sleep polling,new guest or replay
was used by the collector. Its original request,receipt,worker and resources
are retained beside the table. The next collection is prepared against this
committed15-receipt table and will retain the next completed-arm event.

The successor collector1856/trial1795709309124524145 is submitted
after an actual dry-run0 and the committed15-receipt table. Its exact
initial queue command/request match next-arm-after15-plan.json;the
next completion record is not yet observed. This continues single-arm
result delivery without a new guest,compiler invocation or batch wait.

## Sixteenth completed arm (RQ2)

Collector1856 completes0 at16:15:22Z on ebefca49e4c6. The table in
next-arm-after-15 now has16 receipts:7 complete transactions,2 partial,
7 with no runnable binding. The new three-entry slab-cache package loads
and publishes/restores only do_kmem_cache_create,as trusted program17.
Normal loading returns-13 after options C/D reliance and reciprocal_value.m
field-width/nullable-pointer diagnostics. create_kmalloc_caches and
new_kmalloc_cache both fail normal and trusted loads on .str.169.12816,
with the panic varargs note. Their presence in the package is not counted
as two extra published entries or an initialization update.

The one actual publish interval is295648492ns (295.648492ms),detach47461ns
(0.047461ms),operations0. All4 integrity phases,all3 service workers,
libbpf build and database integrity return0. Holder7409's post-withdrawal
FD still names program17. Its JIT5456B,memlock8192B and acquisition
RSS13922304B are separate observations,not summed physical memory.
No loaded-code entry witness or complete composition proof is claimed.
Full guest raw data is live-commits/ebefca49.../record.tar.gz;the collector's
request/receipt/worker/resource records accompany the new table. No new
guest,compiler invocation or discovery was run to collect this result.

The next one-shot collection1857/trial1795709905254704472 is submitted
after the committed16-receipt table and actual dry-run0. Its initial queue
request matches next-arm-after16-plan.json. It runs only the host report
and observes the next arm completion;no new guest,compilation or discovery
is scheduled. The next event remains unobserved.

## Seventeenth completed arm (RQ2)

Collector1857 completes0 at16:27:12Z on6f9fe8087bf1,the third retained
rb_allocate_cpu_buffer fix. Its normal and trusted load attempts both
return-2 for missing init_completion.__key;the _printk varargs note is
also logged. No program loads and no publication is attempted,so no
publish/detach interval exists for this arm. Service workers,libbpf build
and database-integrity checks all return0;these baseline results do not
establish a successful update.

next-arm-after-16 contains17 receipts:7 complete transactions,2 partial,
8 without runnable binding,within the unchanged79-commit/103-function
population. The complete new raw directory is retained in live-commits/
6f9fe808.../record.tar.gz and collector request/receipt/resources beside
the new table. No guest or load was repeated. The18 production failures
and all unobserved arms retain their named causes and population rows.
Image CC/LD/AR0/0/0,no new Source frontend or discovery.

Successor collection1861/trial1795710529293121251 is submitted after
the committed17-receipt table and actual dry-run0. Its exact initial queue
request matches next-arm-after17-plan.json. It runs only the host report
on the next completion event;no new guest,Source frontend or discovery.
The next event itself remains unobserved.

## Eighteenth completed arm (RQ2)

Collector1861 completes0 at16:36:15Z on4c483644d1a7. All three freeze/thaw
callbacks fail normal load and trusted retry with-2:do_thaw_all_callback
lacks .str.29.13949;filesystems_freeze_callback and filesystems_thaw_callback
lack .str.30.13950. The _printk varargs notes are also retained. Zero programs
load and publication is not attempted;no publish/detach interval exists.
All3 service workers,libbpf build and database-integrity checks return0.
These baseline results do not establish successful callback replacement.

next-arm-after-17 now records18 receipts:7 complete transactions,2 partial,
9 with no runnable binding. Population79 commits/103 requested functions,
61 retained packages and18 named production failures remains unchanged.
The complete new raw directory is retained as live-commits/4c483644.../
record.tar.gz and the collector metadata/resources accompany the new table.
No guest,frontend,discovery or image build was started to collect these data.
Image CC/LD/AR0/0/0. Source-code execution and full composition remain open.

Successor collector1862/trial1795711126058013014 is submitted after
the committed18-receipt table and actual dry-run0. Its exact initial queue
request matches next-arm-after18-plan.json. The job only reports the next
completion event;no new guest,Source frontend or discovery is scheduled.
The next event remains unobserved.

## Completed exports without admission receipts (RQ2, November26)

The previous incremental summaries counted publication receipts but omitted
completed guests that failed before writing one. Their commit rows existed;
the headline receipt count was not the completed-guest denominator. The
report now separates completion, receipt, worker failure and integrity failure.
It uses the same export-completion condition as the event observer. A serial
file being exported does not remove an unfinished arm from subsequent events.
No admission rule or workload setting changed.

The corrected snapshot is real-fix-updates-20261126/completion-22:
22 completed guests,19 receipts=7 complete publication/restoration,
2 partial and10 without a runnable binding;3 completed guests have no
publication receipt. All3 have service and integrity failures. The79-commit/
103-function denominator still includes18 named production failures. This
supersedes any reading of the earlier18-receipt snapshot as18 total completed
guests or as evidence that every completed guest passed its service checks.

| Fix | Requested functions | Observed admission and service result |
| --- | --- | --- |
| 3cc26c8907db | walk_page_range_debug; vmap_range_noflush | guest OOM; image-link exits137; walk_page_range_debug final verdict unobserved; sibling vmap_range_noflush normal/trusted both-2,missing .str.27.13351 |
| 83c756f3f7a5 | regex_match_full | guest OOM; image-link exits137; normal verdict and trusted retry unobserved |
| b174d40adda6 | __trace_probe_log_err | guest OOM; image-link exits137; normal verdict and trusted retry unobserved |
| 4349e4dd25b2 | kmem_cache_init | normal/trusted both-2,missing .str.13716;zero loads,no publication;service/build/integrity checks0 |

Each OOM guest reaches RT_COMPONENT_COMPLETE and exports its results. This
is interrupted admission,not an unfinished boot or a final verifier refusal.
Kernel OOM records name python3.12,Redis,PostgreSQL and image-link as victims;
the allocation stacks include bpf_copy_verifier_state,push_stack and
 do_check_main. The final unreclaimable slab counts are415359,416809 and
416331 pages respectively. These snapshots show severe kernel-memory
pressure during verification;they do not attribute every allocated page to
one subsystem. nginx worker returns0,Redis/PostgreSQL workers1;initial
integrity0 becomes after-withdraw1 and pg_amcheck1. libbpf build and ELF checks
return0. There is no observed successful publication/restoration or switch
time,and no complete per-program verdict record. Subsequent allocation
attribution below separates the pending walk_page_range_debug proof from
the sibling vmap_range_noflush missing-symbol results recorded before OOM.

The guests retain the original2048MiB setting. run-memory records show
18943/20458/26968MiB host availability before launch and zero launch wait;
the separate3072MiB guest_mib field is the admission reservation,not QEMU's
configured RAM. There is no retained holder receipt or holder FD record for
these arms,so this failure is not evidence of held-version growth or of a
Linux defect being caught. Memory/budget settings stay frozen;no guest is
repeated to repair the missing conclusions.

The human-reviewed causes and exact kernel-log line references are in
completion-22/admission-interruptions.csv;all4 new complete raw directories
are retained under live-commits/<commit>/record.tar.gz. Collector1862 and
focused report jobs1866/1868 have their own request/receipt/resource records.
Both report jobs return0. record-comparison.json confirms that the prior18
receipts retain every compared binding,restoration,tier,time,service,build
and integrity value. Older snapshots remain as recorded. No guest replay,
producer,Source frontend or image build was run:CC/LD/AR0/0/0. Actual entry
execution,full current caller/ABI/layout/invariant closure and physical
retirement remain open as before.

After committing the corrected22-arm table,the successor1869/
trial1795711934406755944 is submitted with actual dry-run0 and its initial
queue command/request verified. It uses completion_observed rather than
the existence of a serial file to select the next event,so an unfinished
export remains eligible. This1GiB host-only collection creates no new
guest,Source output or discovery. Thirty-nine retained package arms remain
outside this completed snapshot;the18 named production failures stay in
the79-commit/103-function population. Image CC/LD/AR0/0/0.

## Twenty-third completed guest (RQ2)

Collector1869 completes0 at17:13:54Z on1ddf73ad334f,
trace_probe_match_command_args. Normal verification returns-13 for
mem_size48/off72/size8 with R2 outside the allowed range. The actual trusted
retry loads program17;target_binding.error0 and publication.published/restored
both true record1 runnable entry published and1 restored. The earlier
trusted verifier-log note about no resident target precedes the separate
binding result;it does not override the successful binding receipt.
Publish191.141525ms,detach0.035340ms. All3 service workers,4 integrity phases,
libbpf build/ELF and database-integrity checks return0;pgbench records3121
transactions with0 failures. These are this arm's results,not acceptance
of the3 earlier OOM arms.

Holder6828 still has program17 in its actual post-withdraw FD record.
JIT393B,memlock4096B and holder acquisition RSS13828096B describe separate
memory boundaries. No entry witness or physical retirement is established;
zero run_cnt is not a reach conclusion. The historical-source/current-image
correspondence and full caller/ABI/layout/invariant obligations stay open.

next-arm-after-22 now contains23 completed guests/20 receipts:
8 complete publication/restoration,2 partial,10 with no runnable binding,
and3 completed OOM admissions without final verdicts. The79-commit/103-function
population and18 named production failures remain unchanged. The complete
new measurement directory is retained in live-commits/1ddf73ad.../record.tar.gz;
collector request/receipt/resources accompany the table. No guest replay,
producer,frontend or image compilation:CC/LD/AR0/0/0. The committed successor
plan continues from these23 completed arms with the same host-only collector.

The23-arm snapshot and raw records are pushed. Successor1873/
trial1795713390783010169 is submitted after actual dry-run0;its exact initial
queue command/request matches next-arm-after23-plan.json. It observes the
next completed export after23 arms,no new guest or compilation. Thirty-eight
retained package arms remain outside this snapshot;18 named production
failures remain in the full population. Image CC/LD/AR0/0/0.

## Twenty-fourth completed guest (RQ2)

Collector1873 completes0 at17:21:18Z on21231d8c6ca4. proc_ns_get_link
passes normal verification as program20 (70 processed instructions).
proc_ns_readlink returns-13:its log includes optionsA/C/D,an access beyond
posix_cputimers.timers_active,and the terminal invalid stack read R1 off0
size1. Its actual trusted retry loads program18. These are the recorded
verdicts;the field-view diagnostic does not close the historical5ee/current
c642 correspondence question or establish detection of the upstream defect.

Both programs have target_binding.error0 and published/restored true:
2 entries published,2 restored,1 verified and1 trusted. Publish258.272115ms,
detach0.148113ms. All3 worker return codes,4 integrity phases,libbpf build/
ELF and database-integrity checks are0;pgbench1414 transactions,0 failures.
Holder8149 has actual post-withdraw FDs for18 and20. JIT704B,memlock8192B
and holder acquisition RSS13840384B are separate memory observations.
Entry execution and physical retirement remain unobserved;run_cnt0 gives
no reach conclusion. Current full caller/ABI/layout/invariant obligations
stay open;these are two-entry transaction results with held references.

next-arm-after-23 contains24 completed guests/21 receipts=9 complete,
2 partial,10 without runnable binding,plus3 completed OOM admissions with
unknown final verifier verdicts and service/integrity failures. Population
79 commits/103 functions,61 retained packages and18 named production failures
stays unchanged. The complete new raw directory is retained under
live-commits/21231d8c.../record.tar.gz,and the collector request/receipt/
resources accompany the table. No guest replay,producer,Source frontend
or image compilation:CC/LD/AR0/0/0. The committed successor plan continues
host-only collection from these24 completed arms.

The24-arm snapshot and full raw records are pushed. Successor1874/
trial1795713762050965085 is submitted after actual dry-run0;its initial
queue command/request matches next-arm-after24-plan.json. It observes
one next completion after24 arms with the host-only reporter,no new guest,
producer or discovery. Thirty-seven retained package arms remain outside
this snapshot. Image CC/LD/AR0/0/0.

## Twenty-fifth completed guest (RQ2)

Collector1874 completes0 on57027f360231,trace_user_fault_read. Normal
verification returns-22 at16 processed instructions:the logged value
-17179869184 moves a rdonly_mem pointer out of bounds. The actual trusted
retry loads program18,target_binding.error0,published/restored true:
1 runnable entry published,1 restored. Publish2377.037310ms,detach0.066021ms.
All3 workers,4 integrity phases,libbpf build/ELF and pg_amcheck return0;
pgbench1732 transactions,0 failures. Holder8979 retains actual program18
post-withdraw FD;JIT4096B,memlock4096B,RSS13770752B are separate observations.
This does not establish body entry,physical retirement or full historical
package/current-image caller/ABI/layout/invariant correspondence.

next-arm-after-24 records25 completed guests/22 receipts=10 complete,
2 partial,10 without runnable binding,and3 completed OOM admissions with
unknown final verifier verdicts/service and integrity failures. Population
79 commits/103 functions,61 retained packages and18 named production failures
stays unchanged. Full new raw directory and collector metadata/resources are
retained beside the incremental tables. No guest replay,producer,frontend
or image compilation:CC/LD/AR0/0/0. Following the17:42 coordination,the next
collector runs unattended;its receipt is read at turn start,not used as the
workstream's wait point. Service-side case2 work continues alongside the batches.

## Twenty-sixth completed guest (RQ2)

Collector1887 returns0 and records02d6f022c7ff,__set_print_fmt. Both normal
and trusted attempts return-2 for missing .str.139.8649;the snprintf varargs
note is also retained. No program loads or publication attempt occurs,so
no publish/detach interval exists. Three workers,build/ELF,initial and
after-withdraw integrity,and database-integrity checks return0;these
baseline completions do not establish a successful update.

next-arm-after-25 records26 completed guests/23 receipts=10 complete,
2 partial,11 without runnable binding,plus3 completed OOM admissions with
unknown final verifier verdicts and service/integrity failures. The full raw
new guest directory and collector metadata/resources are retained. One
preceding host collector1886 failed before reading guest inputs because its
live-plan argument had an incorrect path;its exact failed request/log are
retained in collector-1886-wrong-plan. The corrected1887 command matches the
committed plan;neither job runs or repeats a guest. No settings,image or
producer changes:CC/LD/AR0/0/0. Further collection remains unattended while
VERIFY's original nginx entry witness runs for the service candidate.

Unattended successor1890/trial1795716025793807603 is submitted after actual
dry-run0 and exact request verification from the committed26-arm table.
It observes one next completion and is not a workstream wait point. Primary service
candidate work continues;no new guest,producer or image work is started by
the collector. Image CC/LD/AR0/0/0.

## Twenty-eighth completed guest snapshot (RQ2)

At the next turn,collector1890's completed receipt returns0 and its table
next-arm-after-26 adds43a23dfe0024,__ftrace_set_clr_event_nolock. Both attempts
return-22:libbpf reports kmalloc_caches array type incompatibility between
the retained object and current kernel. Zero loads and no publication mean
there is no publish/detach interval. Three workers,build/ELF,initial and
after-withdraw integrity,and database-integrity checks all return0.

The immediate nonwaiting snapshot1901 also returns0 and retains a further
completed version4169d9fb92f3,rhashtable_walk_start_check. Normal verification
returns-13 after5 instructions,R9 invalid mem access ptr_or_null_;the trusted
retry loads program17 and publishes/restores1 entry. Publish681.875942ms,
detach0.348798ms;three workers,four integrity phases,build/ELF and pg_amcheck
all return0. Holder program17 remains held after withdrawal;JIT4096B,
memlock4096B and acquisition RSS13762560B remain separate observations.
Neither this FD nor publication establishes code entry or physical retirement.

progress-20261126T1930 has28 completed guests/25 receipts:11 complete
transactions,2 partial,12 without runnable binding,and3 OOM completions
with unknown final admission and service/integrity failures. The79 commits,
103 requested functions,61 retained packages and18 named production failures
remain the same population. Full raw directories for both new versions,
collector1890 and snapshot1901 requests,receipts and resources are retained.
No guest replay,producer,frontend or image compilation:CC/LD/AR0/0/0.
The next event collector continues unattended from this committed table;
the service candidate remains primary and collectors are no workstream wait point.

After result publication099b8e9853,successor1904/trial1795721530849958038
is submitted after actual dry-run0 and exact queued-request verification.
It observes the next completion beyond the committed28-arm snapshot,
unattended with1GiB reference/address limit. Service cohort1903 is running;
neither collector nor either real-fix batch is a workstream wait point.

## Thirtieth completed guest snapshot (RQ2)

Collector1904 immediately observes two more already-completed directories,
returns0,and records30 completed guests/27 receipts in next-arm-after-28:
12 complete transactions,2 partial,13 without runnable binding,and the
same3 OOM completions with unknown final admission and service/integrity
failures. The79-commit/103-function population and18 production failures
stay unchanged. Full new raw directories and1904 resources are retained.

159fdc3e01dc publishes/restores both enable_trigger_private_data_free and
event_enable_trigger_free,ordinary verified programs16/19,without trusted
fallback. Publish732.792248ms,detach0.288146ms. Three workers,four named
integrity phases,build/ELF and pg_amcheck all return0;pgbench349 transactions,
zero failures. Both program FDs remain held after withdrawal,JIT153B and
memlock8192B separate. This proves this finite transaction,not code entry,
full composition or physical retirement.

314bd592085c has no runnable publication:__check_buffer_access,
check_buffer_access and check_tp_buffer_access each fail normal and trusted
loads-2 for missing .str.305.9072,.str.329.9070 and .str.51.11391 respectively.
No publish/detach interval exists. Three workers,build/ELF,initial and
after-withdraw integrity and pg_amcheck return0. No guest replay,producer,
frontend or image compilation is involved:CC/LD/AR0/0/0. Next collection
continues unattended from the committed30-guest table while1903 measures.

The30-guest snapshot and service submission are published in3b6c5f315b.
Successor1906/trial1795721713054469416 is submitted after actual dry-run0
and exact request verification,1GiB reference/address limit,unattended.
Its next result is consumed at the next turn start alongside service1903;
no collector becomes the workstream's wait point.

## Thirty-first completed guest: runtime fault (RQ2)

Collector1906 returns0 and next-arm-after-30 addsad1cafa1bdaa,the
release_task/lock_task_sighand package. This guest ended without the final
publication.json,export or service/integrity records. Its retained serial
does record verified1/trusted1,release_task trusted program19,linked2 and
restored2,publish700.851329ms and detach0.075802ms. These console facts are
separate from the12 complete transactions with retained receipts.

After publication,three NULL-pointer Oops records name the generated
release_task body+0x5f/0x1000,CR2=0x68. The first occurs in gcc PID9832,
with RDI0 and wait_consider_task on the stack. The console build result
is2;final service outcomes are absent. This is a runtime fault and failed
build,not another successful update or another inferred OOM. Its RIP is
evidence of execution at the faulting instruction;the generic CSV's
unobserved code_execution field means no dedicated entry witness was
recorded. No root cause or complete historical/current layout compatibility
is inferred from this trace. Full raw and observations.json are retained.

The final snapshot has31 ended guests/27 publication receipts:12 complete,
2 partial,13 without runnable binding,3 OOM completions with unknown final
admission/service failures,and this additional incomplete guest with the
observed runtime fault. The automatic summary's3 service/integrity failures
cover the earlier recorded statuses;they exclude this missing final status
and must not be read as its success. No next collector is needed in this
turn;1903 is the active primary cohort and new real-fix completions will
be consumed at the next turn start. No replay or image compilation occurs.

## release_task fault attribution from retained data (RQ2,RQ5)

Question: isad1cafa1bdaa's fault in the upstream fix,or in the object/image
correspondence? No new guest or compilation is used. diagnosis/ beside the
retained live record holds the full object/native disassemblies,ELF
relocations,field-layout.csv,the decoded serial machine-code window and
conclusion.json. The package producer records5ee00a445629 as its source
kernel;the actual guest boots the retained Native image. Saved size/mtime
for native.bzImage and native.vmlinux still match those files. The latter's
own BTF and native release_task instructions independently agree.

At JIT+0x58,the captured bytes48 8b bb 90 05 00 00 mean
movq0x590(%rbx),%rdi. At+0x5f,4c 8b 6f 68 mean
movq0x68(%rdi),%r13. RBX holds the task;RDI is0 at the fault,so the
second instruction accesses0x68 exactly. Retained BPF PCs9/10 contain
the same two displacements and map to kernel/exit.c:261:
dec_rlimit_ucounts(task_ucounts(p),UCOUNT_RLIMIT_NPROC,1).
task_ucounts expands via task_cred_xxx/__task_cred to p->real_cred->ucounts.
Thus0x68 is the retained struct cred.ucounts field,not sighand or a
new field introduced by the fix. Both duplicate object type records agree.

| Access | Retained object | Actual Native image |
|---|---:|---:|
|task_struct size|2368B|2560B|
|task_struct.real_cred|0x590|0x610|
|cred size|136B|144B|
|cred.ucounts|0x68|0x70|

In the actual image,task+0x590 is instead
posix_cputimers.bases[0].tqhead.rb_root.rb_root.rb_node. The observed zero
is therefore read from timer-queue storage,not evidence of a NULL real_cred.
Even a correct first access would leave the second offset wrong:actual
cred+0x68 is user_ns,not ucounts. Native release_task reads+0x610 then+0x70.
The retained .BTF.ext header has core_relo_len0;neither BPF load has an
ELF relocation. The captured JIT faithfully keeps the old offsets.

Named cause:retained historical-layout object published into the current
image without field relocation. This is our package/current-image
correspondence failure,not a JIT displacement-encoding error or the
post-fix credential expression. The source patch changes the later
sighand release/acquire protocol;the crashing read precedes that change
and is unchanged in the retained post-fix source. This result does not
establish whether that complete upstream fix is safe in a matching image.

For RQ5,the normal load rejects-13 after9 instructions on R6
trusted_ptr_or_null;that refusal does not itself diagnose the layout gap.
The subsequent trusted program19 skips the safety proof and executes
the incompatible offsets. Trusted publication is therefore no layout,
pointer or composition proof,and this fault is not a verified admission
of the upstream bug. No admission policy,pipeline,source,image or setting
is changed;image CC/LD/AR0/0/0. The captured JIT window is sufficient for
this instruction mapping;no complete resident JIT dump was exported.

## Three guest memory exhaustions attributed (RQ2,RQ5)

Question:what consumed memory before these guests could report a verdict?
Only their retained serial,meminfo,run-memory/export records and the same
Native vmlinux are read. memory-exhaustion-20261126/ holds exact decompressed
serial/meminfo extracts,Native verifier-state-copy disassembly,versions.csv
and conclusion.json. The original raw archives remain unchanged.

All three fail during ordinary verification,not during execution of a
trusted body. Their allocation chain includes bpf_prog_load,bpf_check,
do_check_main,do_check_common and bpf_copy_verifier_state. The exact return
offset in the saved Native executable identifies the failed object:

| Version / pending function | Allocation in the recorded verifier stack | Before / maximum / after slab KiB |
|---|---|---:|
|3cc26c8907db / walk_page_range_debug|copy_stack_state: bpf_func_state.stack array|14280 / 1661436 / 11412|
|83c756f3f7a5 / regex_match_full|new bpf_func_state frame|12392 / 1667236 / 11392|
|b174d40adda6 / __trace_probe_log_err|copy_stack_state: bpf_func_state.stack array|14496 / 1665324 / 11652|

For3cc26c8907db,the first image-link OOM stack(serial222--259) passes
through bpf_is_state_visited;later attempts(308--346,393--431,481--519)
pass through push_stack. b174d40adda6's image-link stack(405--440) also
passes through push_stack. Their bpf_copy_verifier_state+0x1ae is the
return from call0xffffffff813583e9 to copy_array;the retained debug line
is verifier.c:1391,inlined copy_stack_state. It copies src->allocated_stack/8
elements of struct bpf_stack_state(each128B) into dst->stack,via krealloc
and new_slab. These are verifier representations of BPF stack slots,
not the guest's live kernel call stack.

For83c756f3f7a5,the image-link OOM stack(serial465--497) passes through
push_stack and bpf_copy_verifier_state+0x15f. Native call0xffffffff8135839a
returns to0xffffffff8135839f at that offset;it allocates0x740=1856B for
dst_state->frame[i](verifier.c:1674,kzalloc of bpf_func_state). Its earlier
busybox page-fault/exec allocations and later stat allocations also hit
global OOM,but those trigger sites are not evidence that busybox caused
the dominant kernel-memory growth.

Named cause:ordinary verifier state cloning exhausts unreclaimable guest
kernel slab before verdict. The three maximum slab_unreclaimable values
are415359/416809/416331 pages,or1661436/1667236/1665324KiB:about81.4--81.7%
of guest MemTotal2039824KiB. Slab starts at12--14MiB and returns near11MiB
after the loader is killed. OOM victims include python3.12,Redis,PostgreSQL
and image-link;the latter's anonymous RSS at death is only2124/1360/1380KiB.
The growth is in guest kernel memory during proof-state cloning,not the
loader's userspace heap,held JIT versions or an observed application build
OOM. The records show no swap and QEMU-m2048. The3072MiB run-memory field
is a host reservation;it does not enlarge the frozen2GiB guest. Host free
memory before launch is18943/20458/26968MiB;this is not a claim about host
availability at the later fault.

The absent final decisions remain absent.3cc26c8907db's sibling
vmap_range_noflush is a separate observed normal/trusted-2 for missing
.str.27.13351(serial80--104);walk_page_range_debug's proof is unfinished.
regex_match_full and __trace_probe_log_err also have no final verdict or
trusted execution. All three image-link controllers end137 and service
failures remain recorded. An exported completed guest is not a completed
admission. There is no per-cache slab census or per-state population log,
so this does not attribute every slab byte,establish a persistent leak,
or name the exact branch/loop responsible for the number of cloned states.
For RQ5,the observed consequence is loss of service availability during
verification itself,before a decision. No new guest,resource adjustment,
budget,compiler,verifier rule or pipeline change is made;CC/LD/AR0/0/0.

## Companion ordinary acceptance and layout correspondence (RQ2,RQ5)

The samead1cafa1bdaa package records lock_task_sighand as verified program16
before release_task is retried as trusted19. The retained object-1.o has
task_struct.sighand at0x5d8. Its PCs6,11 and16 load that offset;line info
maps to kernel/signal.c:1364/1388,the original and repeated tsk->sighand
reads. In the actual Native BTF,sighand is at0x670,and native
lock_task_sighand uses0x670 at all three reads. Actual task+0x5d8 is
posix_cputimers_work.work.next,a callback_head pointer,not sighand.
Object BTF gives task size2368B versus2560B in the image;its .BTF.ext
again has core_relo_len0. diagnosis/companion-layout.csv,full object/native
disassemblies and companion-conclusion.json retain this correspondence.

This separates two different observations:ordinary acceptance is recorded
for the companion,and its supplied object representation differs from
the image's representation. That acceptance does not discharge the
shared_layout obligation or the component/environment representation
contract;it is separate from the verified-policy condition. No complete
current binding snapshot,type inventory,migration or inverse is supplied.
The report-only loader's existing layout obligation remains applicable;
no new check or gate is introduced.

Only release_task has the captured runtime fault and JIT instruction
window. For lock_task_sighand there is no complete resident JIT dump,
entry witness or full normal-verifier trace. Therefore these observations
do not identify why the verifier accepted,establish what offsets that
resident companion executed,or demonstrate another fault or an unsound
normal proof. No new guest or compilation is needed for this finite
object/image comparison;the existing31-ended-guest results stay as recorded.

## Thirty-second ended guest: bus_add_device dependency failure (RQ2,RQ5)

At turn start,the existing completion reader observesfcb813b12e5b beyond
the committed31-guest table. Nonwaiting report1911/trial1795724181379188923
is submitted after actual dry-run0 and exact queued-request verification;
it returns0. progress-20261126T2016 retains its tables,request,receipt and
resources. The complete new guest raw directory is retained in
live-commits/fcb813b12e5ba8d17d71fd560f724434a7dd85f5/record.tar.gz.

bus_add_device normal load returns-2 for missing.str.21709,processed0;
the trusted retry also returns-2 for the same literal,processed0. Both
logs additionally retain the unsupported _printk varargs note. No program
loads and no publication is attempted,so no publish/detach interval exists.
The controller returns1 with package load_error-2. This is a dependency/load
failure before a body safety decision,not a verifier finding at the fix,
trusted execution,or a failed runtime rollback.

Three workers,before-publication and after-withdraw integrity,libbpf
build/ELF and pg_amcheck all return0;build87.913263520s,pgbench1102
transactions with0 failures. These baseline service completions do not
establish a successful update. No image/kernel/Native/component is compiled
or guest replayed:CC/LD/AR0/0/0.

The snapshot is32 ended guests/28 publication receipts:12 complete
transactions,2 partial,14 without runnable binding,plus3 earlier OOM
interruptions and the separately diagnosed release_task fault without final
export/status. The automatic3 service/integrity failures still omit that
additional unknown final status. Population79 commits/103 requested
functions,61 retained packages and18 production failures is unchanged.
Existing1903 service cohort remains in progress;no second cohort or new
guest is submitted,and this result is consumed without waiting for either
real-fix batch or any collector.

## Source entry contract versus image representation (RQ2,RQ5)

Following the companion comparison,the existing source path explains what
the entry contract describes. No new load or trace is requested. In the
retained object,lock_task_sighand is global BTF FUNC410/FUNC_PROTO408.
Its arguments are tsk(type1 pointing to task_struct2,size2368B) and
flags(type407 pointing to unsigned long6,size8B). DECL_TAG411/412 mark
each arg:nonnull;tag416 is bpf:stack-args:0:0:0:8. The extracted facts and
symbol references are in diagnosis/companion-entry-contract.json and
entry-contract-source-map.csv. The reviewed kernel source is the pinned,
unmodifiedc6426300d832 tree,not a new build.

check_native_frames consumes that program-BTF stack tag. For the resulting
native component entry,check_attach_btf_id uses func_info[0] in the
program's own BTF as the C entry prototype. btf_prepare_func_arg_info also
starts from prog->aux->btf. These two generic data pointers,with nonnull
tags but no trusted/untrusted data-pointer tags,receive ARG_PTR_TO_MEM
descriptors sized by btf_resolve_size in that BTF. do_check_common
initializes the ordinary argument registers from these descriptors. This
identifies the source-object precondition;it does not compare the source
task fields with the image's task fields.

The supplied sighand read is offset1496 plus8 bytes,end1504,inside the
2368B source extent. A bounded access at that offset is therefore not a
field-correspondence fact about the current image,whose sighand is1648.
This observation does not reconstruct every field/pointer operation in
the successful proof. The full normal-verifier trace is still absent.

The examined publication helpers are also address selection,not this
missing shared-layout proof:entry_program_address initializes the program
address and calls entry_export without propagating its boolean;
cell_callable_proto selects the matching exported program address without
invoking a structural layout comparison. These are descriptions of the
current source,not permission to add or restore a check. No pipeline or
admission rule is changed. The independent shared_layout obligation still
needs actual representation compatibility or migration/inverse evidence.

This narrows the explanation to contract construction under the retained
object and pinned source. It remains distinct from a resident companion
JIT dump,execution witness,full verifier trace or verifier-soundness result.
The real release_task fault remains the only captured fault in this pair;
no new guest,compilation or benchmark setting is used.

## Thirty-third ended guest: configured external storage mismatch (RQ2,RQ5)

At turn start,aac98ec816b0 completes beyond the committed32-guest table.
Existing report1915/trial1795724796018256091 runs once after actual dry-run0
and exact request verification,and returns0. progress-20261126T2026 keeps
the tables and job resources;live-commits/aac98ec816b080cc49c4dd55e8e61ffdfae73aee/
keeps the complete raw guest directory and import-type.json.

parse_probe_arg requests one table-only body,no text entry. libbpf fails
to resolve the external kmalloc_caches variable's BTF type and returns-22.
The controller returns1,publication_attempted is false,and loaded verified/
trusted,linked/restored entries and operations are all0. There is no
verifier rejection log,body verdict,publication or switch interval. This
is a dependency/provider type mismatch,not a body safety finding or a
successful table binding.

The retained object's BTF and actual Native vmlinux identify the cause:

| kmalloc_caches representation | Object | Native image |
|---|---:|---:|
|outer ARRAY count|1|3|
|inner kmem_buckets ARRAY count|14|14|
|pointer slots / bytes|14 / 112|42 / 336|

The diagnostic's expected[206] and kernel[9018] numbers are BTF type IDs,
not dimensions. libbpf's warning explicitly prints local_type_id and
targ_type_id. Native BTF's kmalloc_cache_type enum has NORMAL0,CGROUP1,
NO_OBJ_EXT2 and NR_KMALLOC_TYPES3;the recorded image config has MEMCG and
SLAB_OBJ_EXT enabled. slab.h defines the outer dimension by NR_KMALLOC_TYPES.
This proves a configured provider-storage mismatch,not simply an array
flattening difference. It does not reconstruct the original producer's
complete macro configuration. The existing native-array storage comparator
also requires equal total elements/size;no loader rule is relaxed.

Three worker statuses,initial/after-withdraw integrity,build/ELF and
pg_amcheck are0. Build97.198991489s;pgbench1102 transactions,0 failures.
The serial nevertheless records32 nginx request timeouts,which worker0
does not erase. No changed body is published,so these are baseline service
observations,not an update gain or a full request-success claim.

The snapshot is33 ended guests/29 publication receipts:12 complete,
2 partial,15 without runnable binding,plus3 prior OOM interruptions and
the separately diagnosed release_task fault without final export/status.
The automatic service/integrity failure count3 refers to recorded return
statuses;it omits that unknown final status and request-level timeouts.
79 commits/103 requested functions,61 retained packages and18 named
production failures remain the denominator. No guest,producer,frontend or
image build is repeated or started;CC/LD/AR0/0/0.1903 remains the original
single service cohort and supplied no completed arm at turn start.

## Published entry layouts and emitted field coordinates (RQ2,RQ5)

The retained-data followthrough covers the publication receipts in
progress-20261126T2026:14 versions with16 actually bound entry records,
4 recorded verified and12 trusted. The separate release_task fault has no
publication.json and remains in its own diagnosis. At this turn's start,
33 guests were ended with no newly completed guest;1903 had1/10 completed
arms and0/5 pairs. No new guest or compilation is used for this analysis.

Existing tools.aot.elf.btf_dump reads each supplied object and the retained
Native vmlinux. Parallel object inspection compares18 direct complete
struct-pointer argument instances by declared size and ordered top-level
member name/bit offset/bitfield size. Three instances differ;15 have no
difference in those examined coordinates. This is a limited observation,
not15 layout discharges:opaque/forward/scalar arguments,alignment,nested
types,provider returns and shared-type closure are outside that slice.
All14 saved inputs.json records give the same Native bzImage/vmlinux
size and mtime as the retained files. All16 selected objects have zero
BTF.ext CO-RE length. Full entry/prototype/root-member metadata,selection,
per-entry CSV,input excerpts and three object/Native disassemblies are in
real-fix-updates-20261126/published-entry-layout-20261126/.

| Published entry | Tier/program | Direct argument size,object→Native | Emitted-field finding |
|---|---|---|---|
|futex_pivot_pending,19b4be0717fa|verified16|mm_struct1216→1280B|PC5/7 read futex_phash_new/futex_phash at0xe8/0xe0,matching Native;size difference alone does not establish a changed used offset|
|do_kmem_cache_create,ebefca49e4c6|trusted17|kmem_cache192→200B|PC294 stores s->per_node[0].node at0xb8;Native81465014 stores at0xc0|
|proc_ns_get_link,21231d8c6ca4|verified20|inode512→536B|inode-relative ns_ops/pid reads remain-0x8/-0x48,but returned task/signal accesses differ|

For do_kmem_cache_create,the source line is slub.c7667,inlined
init_kmem_cache_nodes. Both BTFs give per_node one16B element,with barn
at0 and node at8. The array starts at0xb0 in the object and0xb8 in
Native;the object's node store therefore addresses Native's barn slot.
The actual receipt records a partial version:only this entry published
and restored;the other two roots had missing imports. This statement is
about the supplied object's store,not an observed execution of that store.

For proc_ns_get_link,source namespaces.c58/72 takes
&task->signal->exec_update_lock after get_pid_task returns the task.
Object PCs11/34 load task+0x5d0 and PCs12/35 add0x2b0;Native uses
task+0x668 and adds0x3d0. The object BTF declares task size2368B and
signal at0x5d0,but signal_struct itself is FWD763;the0x2b0 expression
comes from emitted instructions/source,not a complete object signal BTF.
Native BTF independently places that lock at0x3d0. The conditional
put_task_struct path also forms task->rcu at0x7a8 versus Native0x890.
Thus direct argument inspection alone would miss a returned provider
object's representation;the ordinary accepted receipt does not discharge
that separate shared_layout premise.

Neither entry has a retained full resident JIT dump,dedicated entry
witness or full verifier trace here. These static mismatches do not
establish a second runtime fault,executed incorrect access or failure of
the ordinary proof. The existing release_task serial fault remains the
captured execution evidence. No checker,loader,admission policy,settings,
pipeline or image changes;the original1903 service cohort continues once.

## Thirty-fifth ended guest: signal publications and faux imports (RQ2,RQ5)

At turn start,two completed guests extend progress-20261126T2026 without
waiting for batches1822/1823. Existing report1920/trial1795728099834662398
passes its actual dry-run and exact submitted-request inspection,then
returns0 under1GiB host address-space limit/reference. Its tables,request,
receipt and resources are retained in progress-20261126T2121;every field
of the previous33 completed rows is unchanged. Both complete raw guest
directories and concise observations.json are in live-commits/<commit>/.

| Commit/functions | Admission/publication | Service observations |
|---|---|---|
|a7b01a2dfc6d,faux_bus_init;faux_device_create_with_groups|0 loaded,0 bound;publication not attempted,controller1/package-2|three worker statuses0;initial/final byte checks0;build111.951926144s,ELF/validation/pg_amcheck0;631 pgbench transactions,0 failed;nginx28 timeouts|
|bfcc8e8d8a49,send_sigio;send_sigurg|both normal-13 then trusted20/17;2 entries published/restored,controller0|three worker statuses0;five named byte phases0;build200.591714774s,ELF/validation/pg_amcheck0;700 pgbench transactions,0 failed;nginx45 timeouts|

The faux version requests one text entry and one table-only body.
faux_bus_init fails both ordinary and trusted loads with missing kernel
symbol.str.2.22174,processed0 instructions;the retained copy metadata
reason also records retired_init_text. faux_device_create_with_groups
fails in libbpf before a body verdict with kmalloc_caches external-array
type mismatch,expected BTF359 versus Native9018,and load_error-22.
Those are type IDs,not array dimensions. verified_error0 in that failed
preload record is not normal acceptance. Neither failure is an upstream
bug finding or a successful table binding;there is no switch interval.

Both signal roots reject ordinary verification with R1 invalid memory
access untrusted_ptr_or_null_ (32/30 processed instructions respectively).
Trusted retries skip the safety proof and load send_sigio20/send_sigurg17.
The actual receipt records publication/restoration2/2,operations0,with
publish529.542565ms and detach0.395309ms. At before-publication and
published snapshots only Redis remains active;nginx/database are already
false,and all three are false before withdrawal. Successful worker
statuses therefore do not establish three simultaneously active service
clients at publication. Request-level nginx errors remain in the table.

Holder12811 still has FDs for programs17/20 after withdrawal;reported
JIT12372B,memlock8192B and holder RSS13860864B remain separate. The
acquisition precedes retirement,but FD retention does not witness entry
execution,callback closure or physical retirement. The early trusted
log's no-entry-binding message precedes the later successful rule-binding
receipt;the latter supplies the observed publication result. Neither
guest has a dedicated changed-entry execution witness in this cohort.

The snapshot is35 ended guests/31 publication receipts:13 complete
transactions,2 partial and16 with no runnable binding,plus3 prior OOM
interruptions and the release_task fault without final export/status.
The automatic3 service/integrity failures still count recorded statuses,
not all request errors or the unknown fault guest final status. Population
79 commits/103 requested functions,61 retained packages and18 production
failures is unchanged. No new guest,producer,frontend,image build,settings
or admission changes;CC/LD/AR0/0/0. Original1903 remains one service cohort;
at turn start it still had1/10 completed arms and0/5 pairs.

## Thirty-sixth ended guest: rt-mutex import failure (RQ2,RQ5)

55363fa0a045 completes beyond the35-guest snapshot. Existing report1928/
trial1795730688560360396 passes its actual dry-run and exact request
inspection and returns0 under1GiB host reference/address-space limit.
progress-20261126T2204 retains the updated tables and job resources;
every field of the prior35 completed rows is unchanged. The complete
162-file raw directory and observations.json are retained under
live-commits/55363fa0a04524d11efeaadee734d2db1756ed27/;archive bytes and
file count agree with the source directory.

The package requests one text entry,rt_mutex_start_proxy_lock. Ordinary
and trusted attempts both end-2 on missing kernel symbol.str.2.5370,
processed0 instructions. Both logs also contain the unsupported _printk
varargs note;the trusted attempt records missing legacy compiler stack
metadata for remove_waiter with kernel BTF frame handling. These notes
are retained alongside the terminal missing-symbol error,not silently
substituted for it. No program loads,no publication is attempted,and
linked/restored entries and operations are0;controller/launch1,package-2.
There is no switch interval,body safety verdict,trusted execution or
successful update/rollback from this guest.

All six client/worker statuses,initial/final byte-integrity checks,
build/ELF/validation/controller and pg_amcheck return0. The libbpf build
takes103.359873354s;pgbench processes1165 transactions with0 failed.
nginx records6 timeouts despite its successful exit;connect/read/write/
HTTP errors are0. The export ends0 with the guest completion marker.
These are retained baseline service measurements,not a changed-body gain.

The snapshot is36 ended guests/32 publication receipts:13 complete
transactions,2 partial,17 without runnable binding,plus3 prior OOM
interruptions and the release_task fault without final export/status.
Automatic3 service/integrity failures describe recorded statuses and do
not include all request errors or that unknown final status. Population
79 commits/103 functions,61 packages and18 production failures is fixed.
1903 remains the one original service cohort,2/10 arms and1/5 pairs at
turn start;first-pair keep-condition failures remain. No new guest,
producer,compilation,setting,checker or admission change;CC/LD/AR0/0/0.

## Thirty-eighth ended guest: dentry publication and zap fault (RQ2,RQ5)

Two newly ended guests extend the36-guest snapshot. Existing report1930/
trial1795731591807127245 passes its actual dry-run and exact request
inspection and returns0 under1GiB host reference/address-space limit.
progress-20261126T2219 retains the tables and job resources;every field
of the previous36 completed rows is unchanged. Both full raw directories
and observations.json are retained under live-commits/<commit>/.

ee1f40759a50,dentry_create,rejects ordinary verification-13 on R1
ptr_or_null_ after5 instructions,then loads trusted18. Actual publication/
restoration is1/1,errors0,operations0,with publish345.734166ms and
detach0.256457ms. All six client/worker statuses,five named-byte phases,
build/ELF/validation/controller and pg_amcheck return0;build109.820498698s,
pgbench1143 transactions/0 failed,and nginx request errors0. At the
publication snapshot only Redis remains active;before publication nginx
and Redis are active,database is false. Holder10740 still holds program18
after withdrawal,JIT4096B/memlock4096B/RSS13770752B separately recorded.
This receipt is not a dedicated entry witness or complete retirement proof.

dfcd0ba14769,zap_other_threads,has no publication.json,final export or
final service status. Its serial records normal-13,R8 rcu_ptr_or_null_
after20 instructions,then trusted17 loaded249B and linked1. The measured
publication pause is429.774280ms;no restoration/detach is observed.
After publication there are two distinct NULL-write Oops records at
generated zap_other_threads+0x29/0xf9,CR2=0x70,RDI=0:cc1 PID12708 and
bpftool PID12855,both through do_group_exit. Repeated post-Oops RIP dumps
are not additional faults. The captured preceding load is task+0x5d0;
the faulting instruction stores zero at pointer+0x70. Object/source/Native
field attribution is a separate retained-data followthrough.

This is a trusted execution fault,not a verifier OOM or a successful
complete update. The automatic receipt-derived load/binding defaults0
are not absence evidence:the serial explicitly records trusted17/linked1.
Its generic code_execution unobserved field describes a missing dedicated
entry witness;the actual fault RIP itself proves this body ran. Missing
final returncodes remain unknown,not service success or a fourth known
worker failure. Full serial and memory record are preserved.

The snapshot is38 ended guests/33 publication receipts:14 complete,
2 partial,17 without runnable binding,plus3 prior OOM interruptions and
TWO execution-fault guests without final export/status (release_task and
zap_other_threads). Automatic3 service/integrity failure totals count
recorded statuses,not those unknown final statuses or all request errors.
79 commits/103 functions,61 packages and18 production failures remain
fixed. No new guest,producer,compilation,settings,checker or admission
change;CC/LD/AR0/0/0.1903 still has2/10 arms,1/5 pairs at turn start;
its original cohort and failed first-pair keep conditions remain unchanged.

## Fortieth ended guest: IRQ and unmap versions (RQ2,RQ5)

Two newly ended guests extend the38-guest snapshot. The existing report
passes its dry-run;job1931/trial1795735342690824778 returns0 after exact
request inspection,with1GiB host reference and1073741824B address-space
limit. progress-20261126T2340 retains its tables,request,receipt,worker and
memory records. This directory is an output label;the actual job runs at
23:22 UTC on2026-11-26. Every field of the previous38 completed rows stays
unchanged. Both full raw directories and observations.json are retained
under live-commits/<commit>/.

| Changed version | Ordinary result | Loaded program | Entry publication/restoration | Publish/detach ms | nginx timeouts | Background build seconds |
|---|---|---|---|---|---:|---:|
|dd3dba6c2270 serial8250_handle_irq|verified,87 instructions|verified16|1/1,errors0|238.911603 /0.365629|32|178.383243429|
|f611db9b771b try_to_unmap_one|rejected-22,6 instructions|trusted18|1/1,errors0|602.524896 /0.630913|48|177.228323570|

The serial8250_handle_irq ordinary verdict records62924us,stack depth0,
and9 total/peak states. Its actual target binding reports error0 and
kernel_rule publication/restoration true. The try_to_unmap_one ordinary
diagnostic is arithmetic between a trusted_ptr_or_null_ pointer and a
register with unbounded minimum;the subsequent trusted log explicitly
skips the safety proof. That log's earlier no-entry-binding message is a
load-stage observation;the later actual kernel_rule receipt records the
successful binding. Neither version has a dedicated entry execution
witness or complete composition/retirement proof in this cohort.

Both versions have operations0,pipeline_bugs0,all six client/worker
statuses0,five named byte-integrity phases0,build/ELF/validation/controller/
launch0 and pg_amcheck0. pgbench processes313/596 transactions,each with0
failed. nginx has32/48 timeouts,with connect/read/write/HTTP errors0;
successful worker exits do not remove these request errors. At both
before-publication and published snapshots only Redis remains active;
before and after withdrawal all clients have finished. These observations
do not establish simultaneous three-service execution at publication.

Holder12753 still holds program16 after withdrawal;its reported JIT293B,
memlock4096B and acquisition RSS13766656B remain separate. Holder12900
still holds program18,reported JIT4286B,memlock8192B and RSS13918208B.
Held program FDs do not prove physical retirement or callback draining;
run_cnt0 is not an absence-of-execution proof. Both exports return0 with
guest completion markers,elapsed3786.00869544968/3747.095455110073s.
These are retained service observations,not paired performance gains.

The snapshot is40 ended guests/35 publication receipts:16 complete,
2 partial,17 without runnable binding,plus3 prior OOM interruptions and
2 execution-fault guests lacking final status. Automatic3 service and3
integrity failures count recorded statuses,not all request errors or
those unknown final statuses. The population remains79 commits/103
functions,61 packages and18 production failures.1903 remains3/10 arms,
1/5 pairs at turn start;its single original cohort continues. No new
guest,producer,compilation,settings,checker or admission change occurs
in this collection step;image CC/LD/AR0/0/0.

## Forty-first ended guest: vm-area import (RQ2,RQ5)

ad7eff07b625 requests one text entry for __get_vm_area_node. The actual
loader fails-22 while libbpf resolves the kmalloc_caches external array
type,expected BTF340 versus Native BTF9018. These diagnostic numbers are
type identifiers,not array lengths. No ordinary verifier log or body
verdict exists;verified_error0 in this preload-failure receipt is not
acceptance. The receipt records pipeline_bugs1,loaded verified/trusted0,
publication_attempted false,linked/restored entries0 and operations0.
Publication controller and launch return1;the package result is-22.
There is no changed-version publication,restoration or switch pause.

| Observation | Result |
|---|---:|
|Loaded programs / bound entries|0 /0|
|Background libbpf build seconds|113.519491633|
|Build /ELF /validation /build-controller returncodes|0 /0 /0 /0|
|Six service client/worker returncodes|all0|
|Before-publication /after-withdraw byte checks|0 /0|
|pg_amcheck /pgbench failed transactions|0 /0|
|pgbench processed transactions|634|
|nginx request timeouts|51|

nginx connect/read/write/HTTP errors are0. Successful client/worker exits
do not remove its51 timeouts. Published,midrun and before-withdraw byte
records are absent,not successful empty phases;the observations JSON
retains null values. Only Redis is active at both observed before-
publication and after-withdraw snapshots. These phase names do not imply
that the failed loader published a version. No holder record exists.
The export returns0 with a guest completion marker after3135.665563257411s;
this is a retained baseline workload observation,not changed-code execution
or a paired performance gain. The complete raw directory and load record
are retained under live-commits/ad7eff07b625f53c3fb513b30d7a8c5a79fbc7ce/.

Existing report1932/trial1795738419836444176 passes dry-run and exact
queued-request inspection and returns0 under1GiB reference/address-space
limit. progress-20261127T0013 retains its tables and job resources. Every
field in the previous40 completed rows is unchanged. The snapshot is41
ended guests/36 publication receipts:16 complete,2 partial,18 without
runnable binding,plus3 prior OOM interruptions and2 execution-fault guests
with unknown final status. Automatic3 service/3 integrity failures still
describe recorded statuses,not all request errors or unknown final states.
Population79 commits/103 functions,61 packages and18 production failures
remains fixed.1903 still has4/10 arms,2/5 pairs at turn start,with its
original cohort and keep rule unchanged. No new guest,producer,compile,
settings,checker or admission change;image CC/LD/AR0/0/0.

## Forty-second ended guest: memfd version (RQ2,RQ5)

555702282d45 requests one text entry for memfd_add_seals. Ordinary
verification rejects-13 after3 instructions,R8 invalid access through
trusted_ptr_or_null_,stack depth80+0. The trusted retry loads program17
and explicitly skips the safety proof. The retained no-legacy-stack-size
note concerns memfd_folio_has_extra_refs and states that the kernel checks
BTF frames;it does not change the ordinary rejection. The earlier trusted
load log's no-entry-binding message precedes the actual kernel_rule
receipt,whose target_binding error is0 and published/restored are true.

| Observation | Result |
|---|---:|
|Loaded verified /trusted programs|0 /1|
|Published /restored entries|1 /1|
|Publication /restoration errors|0 /0|
|Publish /detach pause ms|366.613449 /0.624884|
|Background libbpf build seconds|124.840399280|
|Build /ELF /validation /controller /launch returncodes|all0|
|Six service client/worker returncodes|all0|
|Five named byte-integrity phase returncodes|all0|
|pg_amcheck /pgbench failed transactions|0 /0|
|pgbench processed transactions|668|
|nginx request timeouts|30|

Operations and pipeline_bugs are0. nginx connect/read/write/HTTP errors
are0;its30 timeouts remain errors despite successful client/worker exits.
Only Redis is active before publication and in the published snapshot;
all clients have finished before withdrawal. These snapshots do not prove
that all services ran concurrently in the changed version's scope.

Holder13126 FD3 still identifies program17 after withdrawal. Its reported
JIT4259B,memlock4096B and acquisition RSS13860864B remain separate
observations. The log's4096B JIT-address span is not a complete resident
JIT capture. No dedicated entry witness,full composition proof,callback
drain or physical retirement is established;run_cnt0 does not prove the
body was unexecuted. The guest export returns0 with a completion marker
after3737.713778415695s. This is a retained workload result,not a paired
performance gain or a verified-safe execution claim. Full raw data and
observations.json are saved in live-commits/555702282d4536a865dfffb1cd4f6028f196e7e8/.

Existing report1933/trial1795739281277220027 passes dry-run and exact
request inspection,then returns0 under1GiB reference/address-space limit.
progress-20261127T0027 retains the tables and job resources. Every field
of the previous41 completed rows stays unchanged. The snapshot is42 ended
guests/37 publication receipts:17 complete,2 partial,18 without runnable
binding,plus3 prior OOM interruptions and2 execution-fault guests lacking
final status. Automatic3 service/3 integrity failures count statuses,not
all request errors or unknown final outcomes. Population79 commits/103
functions,61 packages and18 production failures remains fixed.1903 is
still4/10 arms,2/5 pairs at turn start. No new guest,producer,compile,
settings,checker or admission change;image CC/LD/AR0/0/0.

## Forty-third ended guest: DMA resource version (RQ2,RQ5)

004a777879ff,dma_map_resource,has one requested text entry. Its ordinary
verifier log accepts3 instructions,stack0,in1745us,and program16 loads
as verified. The kernel_rule receipt records target_binding error0,
publication/restoration1/1,errors0,operations0 and pipeline_bugs0.
The loaded JIT length is26B. This is the verdict for that retained body;
the cohort has no dedicated DMA entry execution witness or full
composition/retirement proof.

| Observation | Result |
|---|---:|
|Publish /detach pause ms|216.666994 /6.388001|
|Background libbpf build seconds|234.862469304|
|Build /ELF /validation /controller /launch returncodes|all0|
|Six service client/worker /five byte-phase returncodes|all0|
|pg_amcheck /pgbench failed transactions|0 /0|
|pgbench processed transactions|476|
|nginx request timeouts|32|

nginx connect/read/write/HTTP errors are0. Worker exits0 do not erase32
timeouts. Before publication and at the published snapshot only Redis
remains active;all clients have finished before withdrawal. Holder12767
FD3 still holds program16 after withdrawal,reported JIT26B,memlock4096B,
acquisition RSS13819904B. These observations do not establish physical
retirement,callback draining or entry execution;run_cnt0 is not an absence
proof. The export returns0 with a guest completion marker after
2832.3945081513375s. No paired performance gain is claimed.

Existing report1934/trial1795740983303831272 passes dry-run and exact
request inspection and returns0 with1GiB reference/address-space limit.
progress-20261127T0056 retains tables and job resources;all fields of the
previous42 completed rows are unchanged. Full raw and observations.json
are saved under live-commits/004a777879ff629f6e0ca3d09ad09fa3452bcc4d/.
The snapshot is43 ended guests/38 publication receipts:18 complete,
2 partial,18 without runnable binding,plus3 prior OOM interruptions and
2 execution-fault guests with unknown final status. Automatic3 service/
3 integrity failures count recorded statuses,not all request errors or
unknown final outcomes. Population79 commits/103 functions,61 packages
and18 production failures remains fixed.1903 remains5/10 arms,2/5 pairs
at turn start. No new guest,producer,compile,settings,checker or admission
change;image CC/LD/AR0/0/0.

## Forty-fourth ended guest: SRCU versions (RQ2,RQ5)

a4153538fcd2 contains process_srcu and srcu_gp_start_if_needed. Their
ordinary loads reject-13 after3/6 instructions respectively:process_srcu
accesses R6 trusted_ptr_or_null_,and srcu_gp_start_if_needed accesses R1
ptr_or_null_. Trusted retries skip both safety proofs and load17/21.
Both actual kernel_rule bindings report error0 and publication/restoration
true;the final receipt records2/2 entries,verified0/trusted2,operations0,
publication/restoration errors0 and pipeline_bugs0. The intermediate
stdout record after the first load says pipeline_bugs1;it is retained
alongside the final0,not substituted for the final receipt. Legacy stack
metadata notes for try_check_zero and raw_spin_lock_irqsave_check_contention
remain in stderr,where the loader states the kernel checks BTF frames.

| Observation | Result |
|---|---:|
|Publish /detach pause ms|201.613346 /0.217185|
|Background libbpf build seconds|106.541925667|
|Build /ELF /validation /controller /launch returncodes|all0|
|Six client/worker /five byte-phase returncodes|all0|
|pg_amcheck /pgbench failed transactions|0 /0|
|pgbench processed transactions|807|
|nginx request timeouts|36|

nginx connect/read/write/HTTP errors are0;worker exits0 do not remove36
timeouts. Before publication and in the published snapshot only Redis
remains active;all clients have finished before withdrawal. Holder13055
FD3/4 still holds programs17/21 after withdrawal,reported JIT12527B and
memlock20480B,with acquisition RSS13844480B separately. The logged JIT
address spans2894/8192B are not complete resident JIT captures. There are
no dedicated entry witnesses or full composition,callback-drain or physical
retirement proofs;run_cnt0 is not an absence-of-execution proof. The export
returns0 with a guest completion marker after2545.9344797953963s. No paired
performance gain or verified-safe execution is claimed.

Existing report1935/trial1795741834571731720 passes dry-run and exact
request inspection and returns0 with1GiB reference/address-space limit.
progress-20261127T0110 retains its tables and job resources;every field
of the previous43 completed rows stays unchanged. Full raw and both load
records are saved in live-commits/a4153538fcd2361c4e0039eb103265492d26044e/.
The snapshot is44 ended guests/39 publication receipts:19 complete,
2 partial,18 without runnable binding,plus3 prior OOM interruptions and
2 execution-fault guests with unknown final status. Automatic3 service/
3 integrity failures count statuses,not all request errors or unknown
final outcomes. Population79 commits/103 functions,61 packages and18
production failures remains fixed.1903 remains5/10 arms,2/5 pairs at
turn start. No new guest,producer,compile,settings,checker or admission
change;image CC/LD/AR0/0/0.

## Forty-fifth ended guest: namespace ioctl version (RQ2,RQ5)

cefc3d1c1d82,ns_ioctl,requests one text entry. Ordinary verification
rejects-13 after51 instructions,R1 untrusted_ptr_or_null_,stack48+0;
the optionA note remains recorded. The trusted retry skips the safety
proof and loads program18. The actual kernel_rule receipt reports
target_binding error0,publication/restoration1/1,errors0,operations0 and
pipeline_bugs0. The earlier load-stage no-entry-binding log does not
replace that later binding receipt. The legacy stack metadata note for
class_fd_prepare_destructor remains in stderr;the kernel checks BTF frames.

| Observation | Result |
|---|---:|
|Publish /detach pause ms|454.322000 /0.335718|
|Background libbpf build seconds|109.757912842|
|Build /ELF /validation /controller /launch returncodes|all0|
|Six client/worker /five byte-phase returncodes|all0|
|pg_amcheck /pgbench failed transactions|0 /0|
|pgbench processed transactions|883|
|nginx request timeouts|16|

nginx connect/read/write/HTTP errors are0;worker exits0 do not remove16
timeouts. Only Redis is active before publication and at the published
snapshot;all clients finish before withdrawal. Holder10732 FD3 still holds
program18 after withdrawal,reported JIT4163B,memlock4096B and acquisition
RSS13844480B separately. Its4096B logged address span is not a complete
resident JIT capture. No dedicated entry witness,complete composition,
callback-drain or physical-retirement proof is supplied;run_cnt0 is not
an absence-of-execution proof. The export returns0 with a completion
marker after2904.0999158341438s. No paired performance gain is claimed.

Existing report1936/trial1795743885989109248 passes dry-run and exact
request inspection and returns0 with1GiB reference/address-space limit.
progress-20261127T0144 retains tables and job resources;all fields of the
previous44 completed rows stay unchanged. Full raw and observations.json
are saved under live-commits/cefc3d1c1d828355e8d4f265a3cd902f39a3f610/.
The snapshot is45 ended guests/40 publication receipts:20 complete,
2 partial,18 without runnable binding,plus3 prior OOM interruptions and
2 execution-fault guests with unknown final status. Automatic3 service/
3 integrity failures count statuses,not all request errors or unknown
final outcomes. Population79 commits/103 functions,61 packages and18
production failures remains fixed.1903 remains6/10 arms,3/5 pairs at
turn start and uses the corrected median paired-p99-difference rule.
No new guest,producer,compile,settings,checker or admission change;
image CC/LD/AR0/0/0.

## Forty-sixth ended guest: IRQ work version (RQ2,RQ5)

81b582784518,irq_work_sync,requests one text entry. Ordinary verification
accepts43 instructions,stack0,in1244247us;the log records total states5,
peak7. Program16 loads verified and the actual kernel_rule receipt has
target_binding error0,publication/restoration1/1,errors0,operations0 and
pipeline_bugs0. The loader reports publish control_ns9971552809 and
detach32351ns. The long publication interval is retained without exclusion;
this record does not identify its cause or establish guest stop time.

| Observation | Result |
|---|---:|
|Loader publish /detach interval ms|9971.552809 /0.032351|
|Background libbpf build seconds|120.597929369|
|Build /ELF /validation /controller /launch returncodes|all0|
|Six client/worker /five byte-phase returncodes|all0|
|pg_amcheck /pgbench failed transactions|0 /0|
|pgbench processed transactions|1226|
|nginx request timeouts|30|

nginx connect/read/write/HTTP errors are0;worker exits0 do not remove30
timeouts. Only Redis is active before publication and in the published
snapshot;all clients have finished before withdrawal. Holder10666 FD3
still holds program16 after withdrawal,with reported JIT4096B,memlock4096B
and acquisition RSS13844480B separately. No dedicated entry witness,full
resident JIT capture,complete composition,callback draining or physical
retirement is established;run_cnt0 is not an absence proof. Export0 ends
with a completion marker after2842.4079563878477s. This is a retained
workload observation,not a paired performance gain.

Existing report1939/trial1795744756786574886 passes dry-run and exact
request inspection and returns0 with1GiB reference/address-space limit.
progress-20261127T0159 retains its tables and job resources;every field
of the previous45 completed rows stays unchanged. Full raw and observations
are saved under live-commits/81b582784518196eff1050212a046bc29d3a05dd/.
The snapshot is46 ended guests/41 publication receipts:21 complete,
2 partial,18 without runnable binding,plus3 prior OOM interruptions and
2 execution-fault guests lacking final status. Automatic3 service/
3 integrity failures count statuses,not all request errors or unknown
final outcomes. Population79 commits/103 functions,61 packages and18
production failures remains fixed.1903 remains6/10 arms,3/5 pairs at
turn start and uses the corrected median paired-p99-difference rule.
No new guest,producer,compile,settings,checker or admission change;
image CC/LD/AR0/0/0.

## Forty-eighth ended guest: mount and sheaf versions (RQ2,RQ5)

Two newly ended guests extend the46-guest snapshot. Existing report1946/
trial1795747195365945830 passes dry-run and exact queued-request inspection,
then returns0 with1GiB reference/address-space limit. progress-20261127T0239
retains the tables and job resources;every field of the previous46
completed rows stays unchanged. Both complete raw directories and
observations.json are saved under live-commits/<commit>/.

| Changed version | Ordinary /trusted result | Published /restored entries | Loader publish /detach ms | nginx timeouts | Background build seconds |
|---|---|---|---|---:|---:|
|93614949dc86 statmount_mnt_idmap|-2 /-2,missing.str.15097|0 /0,not attempted|unobserved|55|85.668819826|
|fd5d03cab3ee flush_rcu_sheaves_on_cache|-13 /trusted18 loaded|1 /1,errors0|255.645954 /1.051324|47|101.129333683|

statmount_mnt_idmap fails both load attempts with processed0 and a missing
kernel symbol.str.15097. The seq_printf variable-arguments note remains
beside the terminal-2 diagnosis. This is not a body-safety verdict or a
trusted execution. The final receipt has verified/trusted0,publication
attempted false,operations0,pipeline_bugs1 and package return-2;controller
and launch return1. No switch pause,rollback or holder record exists.
Published,midrun and before-withdraw integrity records remain null.

flush_rcu_sheaves_on_cache rejects ordinary verification-13,R1 ptr_or_null_
after25 instructions,with optionC/D notes. Its trusted retry skips the
safety proof. The actual kernel_rule target binding reports error0 and
publication/restoration true;the final receipt has operations0 and
pipeline_bugs0. The earlier no-entry-binding load log precedes this
actual binding. Holder10578 FD3 still holds18 after withdrawal,reported
JIT689B,memlock4096B and acquisition RSS13824000B separately. The log's409B
JIT address span is not a complete resident capture. There is no dedicated
entry witness,full composition,callback-drain or physical-retirement proof;
run_cnt0 is not an absence-of-execution proof.

Both guests have all six client/worker statuses0,build/ELF/validation/
build-controller0 and pg_amcheck0. statmount has before/after byte checks0;
the sheaf version has all five byte phases0 and launch/controller0.
pgbench processes839/73 transactions with0 failed. nginx has55/47 timeouts,
connect/read/write/HTTP errors0. Worker exits0 do not remove these errors.
The observed publication-time active client for the sheaf version is Redis
only;all clients finish before withdrawal. Both exports return0 with guest
completion markers,elapsed2522.5233444422483/2945.4310738034546s. No paired
performance gain is claimed.

The snapshot is48 ended guests/43 publication receipts:22 complete,
2 partial,19 without runnable binding,plus3 prior OOM interruptions and
2 execution-fault guests with unknown final status. Automatic3 service/
3 integrity failures count statuses,not all request errors or unknown
final outcomes. Population79 commits/103 functions,61 packages and18
production failures remains fixed.1903 remains7/10 arms,3/5 pairs at
turn start,under the corrected median paired-p99-difference rule.
No new guest,producer,compile,settings,checker or admission change;
image CC/LD/AR0/0/0.

## Fiftieth ended guest: page allocation and ring-buffer versions (RQ2,RQ5)

Two newly ended guests extend the48-guest snapshot. Existing report1948/
trial1795749727712210389 passes dry-run and exact queued-request inspection,
then returns0 with1GiB reference/address-space limit. progress-20261127T0321
retains its tables and job resources;every field of the previous48 completed
rows stays unchanged. Each complete raw directory and observations.json is
retained under live-commits/<commit>/.

| Changed version | Ordinary result /loaded tier | Published /restored entries | Loader publish /detach ms | nginx timeouts | Background build seconds |
|---|---|---|---|---:|---:|
|2f2aec5120b9 post_alloc_hook/prep_new_page|both-22 /trusted21,18|2 /2,errors0|345.213403 /0.484551|32|141.567060708|
|fbbc72db89a5 rb_iter_reset/ring_buffer_iter_advance/ring_buffer_iter_dropped|-13/-13/verified /trusted22,17+verified19|3 /3,errors0|249.733661 /0.440569|52|121.689136993|

post_alloc_hook and prep_new_page reject ordinary verification-22 for math
between a trusted pointer and a register with unbounded minimum,after31/54
instructions and stack0/16. Their trusted retries skip safety proof.
rb_iter_reset rejects-13 for R2 ptr_or_null_ after2 instructions,stack0;
ring_buffer_iter_advance rejects-13 for R4 ptr_or_null_ after15 instructions,
stack24,with optionC/D notes retained. Their trusted retries skip safety proof.
ring_buffer_iter_dropped verifies10 instructions,stack0,638us,program19.
The mixed package is not a fully verified version. Every actual kernel_rule
binding reports error0 and publication/restoration true. The final receipts
have operations0 and pipeline_bugs0. Earlier no-entry-binding load logs
precede actual binding;they do not override the publication receipts.

Both guests have all six client/worker statuses0,five byte-integrity phases0,
build/ELF/validation/launch/controllers0 and pg_amcheck0. pgbench processes
104/357 transactions with0 failed. nginx connect/read/write/HTTP errors0
accompany32/52 timeouts. Successful worker exits do not remove these request
errors. Before and after publication,only Redis remains active;all clients
finish before withdrawal. Exports return0 with guest completion markers,
elapsed2602.6271244324744/2587.2706833817065s and no debugger. These retained
workload observations are not paired performance gains.

Holder10058 FD3/4 still holds programs18/21 after withdrawal,with reported
JIT532B,memlock8192B and acquisition RSS13770752B separately. Holder10458
FD3/4/5 still holds17/19/22,with reported JIT4580B,memlock12288B and the same
acquisition RSS13770752B separately. Neither record supplies a dedicated
entry witness,full resident JIT capture,complete composition,callback drain
or physical retirement;run_cnt0 is not an absence-of-execution proof.

The snapshot is50 ended guests/45 publication receipts:24 complete,
2 partial,19 without runnable binding,plus3 prior OOM interruptions and
2 execution-fault guests with unknown final status. Automatic3 service/
3 integrity failures count statuses,not all request errors or unknown
final outcomes. Population79 commits/103 functions,61 packages and18
production failures stays fixed.1903 remains8/10 arms,4/5 pairs,with observed
median paired p99 difference-228.9ms descriptive only and final verdict
pending under9b2312e512. No new guest,producer,compile,settings,checker or
admission change;image CC/LD/AR0/0/0. Data-only update,no new code tests.

## Fifty-first ended guest: group creation version (RQ2,RQ5)

The newly ended708f6926f61f internal_create_group guest adds a fourth
verifier-time guest OOM interruption. The retained plan requests one text
entry. publication.stdout stops at loading object-0.o;the controller returns137
and launch returns1. No publication.json,final ordinary verdict,trusted retry
verdict,timing or holder record is retained. Missing records remain null in
observations.json;no successful load,publication,restoration or code execution
is inferred from the guest completion marker.

The guest kernel records image-link8852 invoking the OOM killer with
bpf_copy_verifier_state,push_stack,do_check_insn and do_check_common on the
stack. OOM records name python3.12,redis-server,postgres and finally image-link
among the victims. publication.stderr ends with Killed. This is a resource
interruption during verification,not a code-safety rejection. Full kernel
and serial output remains in the complete raw archive;no memory setting or
verifier budget changes and no guest replay are made.

| Observation | Result |
|---|---|
|Final publication/controller|No receipt /137|
|Client returncodes nginx,Redis,PostgreSQL|0,1,0|
|Worker returncodes nginx,Redis,PostgreSQL|0,1,1|
|Byte integrity before publication /after withdrawal|0 /1|
|Byte integrity published,midrun,before withdrawal|Unobserved|
|pg_amcheck|1,server connection refused|
|nginx requests/s /p99 ms /timeouts|1593.11 /708.62 /59|
|nginx connect/read/write/HTTP errors|0 /0 /0 /0|
|Background libbpf build seconds /build,ELF,validation|121.309602348 /0,0,0|
|pgbench transactions /failed transactions|798 /0|
|Export returncode /elapsed seconds|0 /524.6547480989248|

Redis reports Server closed the connection. pgbench's0 failed transactions
precedes and does not override the later database-worker/pg_amcheck failures.
Only Redis is active before publication;the published and before-withdraw
scope snapshots are absent. All clients have finished in the after-withdraw
snapshot. No dedicated entry witness,composition,callback-drain or physical
retirement evidence is obtained. These service observations are not a paired
performance gain.

Existing report1949/trial1795749981764579332 passes dry-run and exact queued
request inspection and returns0 with1GiB reference/address-space limit.
progress-20261127T0326 retains its tables and job resources;every field of
the previous50 completed rows stays unchanged. Full raw156 files and
observations.json are retained under live-commits/708f6926f61f71e09b5e9fd668b9882ccd46e69f/.
The snapshot is51 ended guests/45 publication receipts:24 complete,
2 partial,19 without runnable binding,plus4 guest OOM interruptions and
2 execution-fault guests with unknown final status. Automatic4 service/
4 integrity failures count statuses,not all request errors or unknown final
outcomes. Population79 commits/103 functions,61 packages and18 production
failures stays fixed.1903 remains8/10 arms,4/5 pairs,descriptive median p99
difference-228.9ms and final verdict pending under9b2312e512. No new guest,
producer,compile,settings,checker or admission change;image CC/LD/AR0/0/0.
Data-only update,no new code tests.

## Fifty-second ended guest: normal page version (RQ2,RQ5)

The newly ended9052ea2ee223 vm_normal_page guest requests one text entry.
Both ordinary and trusted loads return-2 for the missing kernel symbol
.str.10.13042,with processed0 and stack0+24. The _printk variable-arguments
note remains beside the terminal missing-symbol diagnosis. The trusted
retry's raw diagnostic and legacy compiler stack note are retained in
publication.stderr;the exported load.verifier_log is null. No body-safety
verdict or successful trusted execution is inferred from these attempts.

The final receipt records verified/trusted0,linked/restored0,publication
attempted false,operations0,pipeline_bugs1 and package return-2. The launch
and publication controller return1. No switch pause,rollback or holder
record exists. Published,midrun and before-withdraw integrity records and
published/before-withdraw scope snapshots remain null in observations.json.

| Observation | Result |
|---|---|
|Ordinary /final load returncode|-2 /-2,missing.str.10.13042|
|Publication attempt /loaded programs|false /0|
|Six client/worker returncodes|All0|
|Before-publication /after-withdraw byte integrity|0 /0|
|pg_amcheck /pgbench transactions /failed transactions|0 /816 /0|
|nginx requests/s /p99 ms /timeouts|1467.93 /1060 /45|
|nginx connect/read/write/HTTP errors|0 /0 /0 /0|
|Background libbpf build seconds /build,ELF,validation|93.261367797 /0,0,0|
|Export returncode /elapsed seconds|0 /1866.8901041075587|

Redis is the only active client in the before-publication and after-withdraw
snapshots. The final client/worker statuses0 do not imply it finished before
those snapshots,and do not remove nginx45 request timeouts. The export has
a guest completion marker and no debugger. No dedicated entry witness,
complete composition,callback-drain or physical-retirement evidence is
obtained;these service observations are not a paired performance gain.

Existing report1952/trial1795751701667333624 passes dry-run and exact queued
request inspection and returns0 with1GiB reference/address-space limit.
progress-20261127T0354 retains its tables and job resources;every field of
the previous51 completed rows stays unchanged. Complete raw162 files and
observations.json are retained under live-commits/9052ea2ee2233be5d4786b8909151ca2bfbedf99/.
The snapshot is52 ended guests/46 publication receipts:24 complete,
2 partial,20 without runnable binding,plus4 guest OOM interruptions and
2 execution-fault guests with unknown final status. Automatic4 service/
4 integrity failures count statuses,not all request errors or unknown final
outcomes. Population79 commits/103 functions,61 packages and18 production
failures stays fixed.1903 remains9/10 arms,4/5 pairs,descriptive median p99
difference-228.9ms and final verdict pending under9b2312e512. No new guest,
producer,compile,settings,checker or admission change;image CC/LD/AR0/0/0.
Data-only update,no new code tests.

## Fifty-third ended guest: event directory version (RQ2,RQ5)

The newly ended286d151c45ef eventfs_create_dir guest requests one text entry.
libbpf rejects the kmalloc_caches extern variable's BTF array type before
code verification:expected object type167,array;kernel type9018,array.
The final load returns-22,program ID0 and context fields0. Exported
verified_error0 with rejection/verifier_log null is not a verified verdict.
No successful load,trusted execution or instruction-level safety verdict
is claimed. Full publication.stderr retains the exact type diagnostic.

The receipt records verified/trusted0,linked/restored0,publication attempted
false,operations0,pipeline_bugs1 and package return-22;launch and publication
controller return1. No switch pause,rollback or holder record exists.
Published,midrun and before-withdraw byte phases and published/before-withdraw
scope snapshots remain null in observations.json.

| Observation | Result |
|---|---|
|Final load /publication attempt|-22 /false|
|Six client/worker returncodes|All0|
|Before-publication /after-withdraw byte integrity|0 /0|
|pg_amcheck /pgbench transactions /failed transactions|0 /932 /0|
|nginx requests/s /p99 ms /timeouts|1925.42 /513.76 /91|
|nginx connect/read/write/HTTP errors|0 /0 /0 /0|
|Background libbpf build seconds /build,ELF,validation|106.087707485 /0,0,0|
|Export returncode /elapsed seconds|0 /1963.3620269559324|

Only Redis is active in the before-publication and after-withdraw snapshots.
Final client/worker statuses0 do not imply it finished before those snapshots,
and do not remove nginx91 request timeouts. The export has a guest completion
marker and no debugger. No dedicated entry witness,complete composition,
callback drain or physical-retirement evidence is obtained. These service
observations are not a paired performance gain.

Existing report1953/trial1795751948737647568 passes dry-run and exact queued
request inspection and returns0 with1GiB reference/address-space limit.
progress-20261127T0358 retains its tables and job resources;every field of
the previous52 completed rows stays unchanged. Complete raw162 files and
observations.json are retained under live-commits/286d151c45ef2ed40e9e017628d3cb828ba26622/.
The snapshot is53 ended guests/47 publication receipts:24 complete,
2 partial,21 without runnable binding,plus4 guest OOM interruptions and
2 execution-fault guests with unknown final status. Automatic4 service/
4 integrity failures count statuses,not all request errors or unknown final
outcomes. Population79 commits/103 functions,61 packages and18 production
failures stays fixed.1903 remains9/10 arms,4/5 pairs,descriptive median p99
difference-228.9ms and final verdict pending under9b2312e512. No new guest,
producer,compile,settings,checker or admission change;image CC/LD/AR0/0/0.
Data-only update,no new code tests.

## Fifty-fourth ended guest: event iteration version (RQ2,RQ5)

The newly ended661b296ac50b eventfs_iterate guest requests one text entry.
Both ordinary and trusted loads return-2 for missing kernel symbol
.str.13.22222,with processed0 and stack64. Ordinary/trusted raw verification
times are21938/18828us. The exported load.verifier_log remains null;the
trusted retry diagnostic stays in publication.stderr. No body-safety
verdict or successful trusted execution is inferred from these attempts.

The final receipt records verified/trusted0,linked/restored0,publication
attempted false,operations0,pipeline_bugs1 and package return-2. Launch and
publication controller return1. No switch pause,rollback or holder record
exists. Published,midrun and before-withdraw byte phases and published/
before-withdraw scope snapshots remain null in observations.json.

| Observation | Result |
|---|---|
|Ordinary /final load returncode|-2 /-2,missing.str.13.22222|
|Six client/worker returncodes|All0|
|Before-publication /after-withdraw byte integrity|0 /0|
|pg_amcheck /pgbench transactions /failed transactions|0 /468 /0|
|nginx requests/s /p99 ms /timeouts|1412.41 /732.11 /56|
|nginx connect/read/write/HTTP errors|0 /0 /0 /0|
|Background libbpf build seconds /build,ELF,validation|127.316469796 /0,0,0|
|Export returncode /elapsed seconds|0 /1851.192444080487|

Only Redis is active before publication and after withdrawal. Final statuses0
do not imply it finished before those snapshots or remove nginx56 timeouts.
The export has a guest completion marker and no debugger. No dedicated
entry witness,complete composition,callback drain or physical-retirement
evidence is obtained. No paired performance gain is claimed.

Existing report1961/trial1795753463446543323 passes dry-run and exact queued
request inspection and returns0 with1GiB reference/address-space limit.
progress-20261127T0424 retains its tables and job resources;every field of
the previous53 completed rows stays unchanged. Complete raw162 files and
observations.json are retained under live-commits/661b296ac50b45e8828423208b711f5bdae78570/.
The snapshot is54 ended guests/48 publication receipts:24 complete,
2 partial,22 without runnable binding,plus4 guest OOM interruptions and
2 execution-fault guests with unknown final status. Automatic4 service/
4 integrity failures count statuses,not all request errors or unknown final
outcomes. Population79 commits/103 functions,61 packages and18 production
failures stays fixed. The original1903 service cohort has completed10 arms/
5 pairs with parent returncode0;its final service decision is recorded
separately after checking all returned arms. No new guest,producer,compile,
settings,checker or admission change;image CC/LD/AR0/0/0. Data-only update,
no new code tests.

## Fifty-fifth ended guest: private scheduler body (RQ2,RQ5)

The newly ended8f4a16200785 __sched_fork guest verifies and loads program16:
29 instructions,stack0,verification6930us. Its package contains one private
table-only entry,zero text-entry requests and no selected holders. The
retained discovery marks private_to_holders true. The load record has no
target binding or publication. This successful code verdict and loaded body
do not establish a runnable binding update or execution of the changed body.

The receipt records verified1/trusted0,linked/restored entries0/0,operations0,
publication attempted true,returncode0,errors0 and pipeline_bugs0. The
loader's publish125.771640ms/detach0.342238ms intervals describe this
zero-binding transaction,not a text-switch pause. It remains in the
without-runnable-binding category rather than complete binding transactions.

| Observation | Result |
|---|---|
|Ordinary verdict /program|verified /16|
|Requested text entries /actual bound entries|0 /0|
|Six client/worker returncodes|All0|
|Five named byte-integrity phases|All0|
|pg_amcheck /pgbench transactions /failed transactions|0 /530 /0|
|nginx requests/s /p99 ms /timeouts|1594.07 /424.08 /70|
|nginx connect/read/write/HTTP errors|0 /0 /0 /0|
|Background libbpf build seconds /build,ELF,validation|111.344984574 /0,0,0|
|Export returncode /elapsed seconds|0 /1702.9636615626514|

Launch,publication/build controllers and all listed status checks return0;
nginx70 timeouts remain request errors. All three clients are active before
publication;only Redis is active in the published snapshot and all have
finished before withdrawal. Holder9119 FD3 still holds16 after withdrawal,
with JIT237B,memlock4096B and acquisition RSS13762560B reported separately.
No dedicated entry witness,full resident JIT capture,complete composition,
callback draining or physical retirement is established;run_cnt0 is not an
absence-of-execution proof. The export has a guest completion marker and no
debugger. These observations are not a paired performance gain.

Existing report1962/trial1795754023456300131 passes dry-run and exact queued
request inspection and returns0 with1GiB reference/address-space limit.
progress-20261127T0433 retains its tables and job resources;every field of
the previous54 completed rows stays unchanged. Complete raw218 files and
observations.json are retained under live-commits/8f4a16200785f49cf02c5b71bdfe7a9dab63f23a/.
The snapshot is55 ended guests/49 publication receipts:24 complete,
2 partial,23 without runnable binding,plus4 guest OOM interruptions and
2 execution-fault guests with unknown final status. Automatic4 service/
4 integrity failures count statuses,not all request errors or unknown final
outcomes. Population79 commits/103 functions,61 packages and18 production
failures stays fixed. Service1903 is complete and kept under the corrected
median rule;its trusted/unverified result is recorded separately and is not
rejudged here. No new guest,producer,compile,settings,checker or admission
change;image CC/LD/AR0/0/0. Data-only update,no new code tests.

## Fifty-sixth ended guest: process copy version (RQ2,RQ5)

The newly ended974ac49a9a06 copy_process guest requests one text entry.
Ordinary and trusted loads both return-2 for missing kernel symbol
copy_signal.__key,with processed0 and stack144+0+0+0. Ordinary/trusted raw
verification times are278998/9856us. Exported load.verifier_log remains
null;publication.stderr keeps the actual trusted diagnostic and legacy
compiler stack note for dup_task_struct. No body-safety verdict or successful
trusted execution is inferred from these attempts.

The final receipt records verified/trusted0,linked/restored0,publication
attempted false,operations0,pipeline_bugs1 and package return-2. Launch and
publication controller return1. No switch pause,rollback or holder record
exists. Published,midrun and before-withdraw byte phases and published/
before-withdraw scope snapshots remain null in observations.json.

| Observation | Result |
|---|---|
|Ordinary /final load returncode|-2 /-2,missing copy_signal.__key|
|Six client/worker returncodes|All0|
|Before-publication /after-withdraw byte integrity|0 /0|
|pg_amcheck /pgbench transactions /failed transactions|0 /2606 /0|
|nginx requests/s /p99 ms|4299.75 /386.12|
|nginx connect/read/write/timeout/HTTP errors|0 /0 /0 /0 /0|
|Background libbpf build seconds /build,ELF,validation|48.477017089 /0,0,0|
|Export returncode /elapsed seconds|0 /1298.7969719674438|

All three clients are active in both the before-publication and after-withdraw
snapshots. Their final statuses0 do not imply they ended before the snapshots.
The existing application parser records zero nginx request errors;this does
not establish changed-version execution or a paired performance gain. The
export has a guest completion marker and no debugger. No dedicated entry
witness,complete composition,callback drain or physical-retirement evidence
is obtained.

Existing report1968/trial1795754880431457529 passes dry-run and exact queued
request inspection and returns0 with1GiB reference/address-space limit.
progress-20261127T0447 retains its tables and job resources;every field of
the previous55 completed rows stays unchanged. Complete raw162 files and
observations.json are retained under live-commits/974ac49a9a068b0591a59f65c63eb06579a13091/.
The snapshot is56 ended guests/50 publication receipts:24 complete,
2 partial,24 without runnable binding,plus4 guest OOM interruptions and
2 execution-fault guests with unknown final status. Automatic4 service/
4 integrity failures count statuses,not all request errors or unknown final
outcomes. Population79 commits/103 functions,61 packages and18 production
failures stays fixed. Service1903 is already complete and kept under the
corrected median rule;its trusted result is not rejudged here. No new guest,
producer,compile,settings,checker or admission change;image CC/LD/AR0/0/0.
Data-only update,no new code tests.

## Fifty-ninth ended guest: data and named-memory versions (RQ2,RQ5)

Three newly ended guests extend the56-guest snapshot. The initial read saw
58;map_kptr_match_type completed during the existing report's collection,
so its59-guest output includes all three. report1972/trial1795755727354553993
passes dry-run and exact queued-request inspection,then returns0 with1GiB
reference/address-space limit. progress-20261127T0501 retains its tables and
job resources;every field of the previous56 completed rows stays unchanged.
Complete raw218/162/162 files and observations.json are retained under
live-commits/<commit>/.

| Changed version | Ordinary /final load | Bound /restored entries | Loader publish /detach ms | Background build seconds | pgbench transactions /failed |
|---|---|---|---|---:|---|
|9f32cd529c7b get_data|verified17,114insns|1 /1,errors0|250.341749 /0.095593|53.311089967|2938 /0|
|b1f267b2ea79 reserve_mem_release_by_name|-2 /-2,missing.str.11.13654|0 /0,not attempted|unobserved|56.648261564|3379 /0|
|da1d615ce49a map_kptr_match_type|-2 /-2,missing.str.271.8989|0 /0,not attempted|unobserved|54.292513243|3197 /0|

get_data verifies with stack0,1303us,total/peak states9 and program17.
Actual kernel_rule binding error0,published/restored true,final verified1/
trusted0,operations0,pipeline_bugs0. All three clients are active before
publication;only Redis is active in the published snapshot,and all finish
before withdrawal. Holder7507 FD3 still holds17 after withdrawal,with
JIT335B,memlock4096B and acquisition RSS13824000B separately. Program map7
is recorded separately;these per-program fields do not include its memory
or establish total residency. No dedicated entry witness,full resident JIT
capture,complete composition,callback drain or physical retirement is
established;run_cnt0 is not an absence-of-execution proof.

reserve_mem_release_by_name ordinary/trusted attempts fail-2,processed0,
stack48,14114/15690us. The snprintf variable-arguments note remains beside
the terminal missing-symbol diagnosis. map_kptr_match_type ordinary/trusted
attempts fail-2,processed0,stack152,1406/648us. Both exported verifier_log
fields remain null while their actual trusted diagnostics stay in stderr.
These are missing-input load failures,not body-safety verdicts or trusted
execution. Both final receipts have loaded0,publication attempted false,
operations0,pipeline_bugs1 and package return-2;launch/controllers return1.
No pause,holder or restoration exists;published,midrun and before-withdraw
byte phases and published/before-withdraw scope snapshots remain null.
Both have all three clients active initially;only Redis remains active in
the after-withdraw snapshot.

All three guests have six client/worker statuses,build/ELF/validation,
build-controller and pg_amcheck0. get_data has all five byte phases0 and
launch/controller0;the two failed loads have initial/final byte checks0.
The existing application parser records connect/read/write/timeout/HTTP
errors0 for all three nginx runs. Their requests/s and p99ms are
4392.74/305.85,4395.59/488.62 and3964.48/318.10. Exports return0 with guest
completion markers and no debugger,elapsed1208.5205803010613,
1295.8266637735069 and797.1769073456526s. Zero errors do not establish
changed-version execution or a paired performance gain.

The snapshot is59 ended guests/53 publication receipts:25 complete,
2 partial,26 without runnable binding,plus4 guest OOM interruptions and
2 execution-fault guests with unknown final status. Automatic4 service/
4 integrity failures count statuses,not all request errors or unknown final
outcomes. Population79 commits/103 functions,61 packages and18 production
failures stays fixed. Service1903 is already complete and kept under the
corrected median rule;its trusted result is not rejudged here. No new guest,
producer,compile,settings,checker or admission change;image CC/LD/AR0/0/0.
Data-only update,no new code tests.

## Final retained real-fix batch collection (RQ2,RQ5)

Question: for every retained changed version,what code verdict,binding,
restoration and workload result actually remains? The original61 retained
packages run with the unchanged Native image,2GiB/4vCPU guests and existing
nginx/Redis/PostgreSQL plus libbpf workload. No image or package is rebuilt
for this collection. The79 requested commits/103 function pairs include18
production failures without a retained package;they are not guest successes.

Both remaining parent jobs have ended:1822/trial1795701435858585369 at
05:01:55.732217858Z and1823/trial1795701436655049401 at05:02:49.591210588Z,
2026-11-27. Both actual receipts return1. Their full worker logs and memory
records are retained under final-20261127T0506/batches/. Return1 and the
per-arm failures remain visible;no job or guest is replayed.

| Final category | Versions | Meaning |
|---|---:|---|
|Complete binding publication/restoration|25|Observed runnable bindings and complete transaction|
|Partial publication|2|Incomplete retained transaction|
|No runnable binding,with publication receipt|27|Includes failed loads and loaded table-only bodies|
|No final publication receipt|7|4 guest OOM,2 execution faults without final status,1 pre-load clock failure|
|No retained package|18|Production failure;no guest success inferred|
|Pending retained versions|0|Both batches ended;no next guest or collector is needed|

The final61 ended guest count includes60 previously recognized transaction
completion/failure records plus one early clock-precheck exit. Version
1e7abfeb23c1 (__perf_event_disable/__perf_remove_from_context) has an
extracted clock-not-ready record:controller skipped because clocksource
stays hpet after60seconds. Its actual export returns0 with a guest completion
marker after69.04755266569555s. It has no application,load,verifier,
publication,restoration or service result. All such fields stay null;this is
not a verifier rejection. Complete raw26 files and observations.json are
retained under live-commits/1e7abfeb23c12bf46f6457e4a3e1a1a300d50619/.

The existing reader previously required a contention record or incomplete
export to mark this guest ended,leaving its complete early exit unaccounted.
Source61f56d0906 now recognizes the extracted clock failure together with
its successful completion export and states that it exited before load.
This is a report-only completion classification correction. Historical
snapshots remain unchanged;no timing setting,clock policy,admission or
six-number measurement definition changes.

The last newly ended transaction guest,a9a532d35ebb bpf_bprintf_prepare,
fails ordinary/trusted load-2 for missing.str.9291,processed0,stack112,
1219/24271us. The snprintf variable-arguments note and actual trusted
stderr remain beside the terminal missing-symbol diagnosis;exported
verifier_log stays null. Final loaded0,publication attempted false,
operations0,pipeline_bugs1,package return-2,launch/controller1;no pause,
holder or restoration. Initial/final byte checks,six client/worker statuses,
build/ELF/validation/build-controller and pg_amcheck return0. Published,
midrun and before-withdraw byte phases and middle scope snapshots stay null.
All three clients are active initially and in the after-withdraw snapshot.
nginx6532.2requests/s,p9989.4ms,connect/read/write/timeout/HTTP errors0;
libbpf build39.405584395s,pgbench6004 transactions/0 failed. Export0 has a
completion marker,elapsed220.00860632956028s and no debugger. This is not
body-safety admission,changed-version execution or a paired gain. Complete
raw162 files and observations.json are retained under live-commits/a9a532d35ebbdd5e6f604019c48fa007f098df04/.

Committed reader source61f56d0906 is checked by report1973/trial
1795756103773782157 after dry-run0 and exact request inspection;actual
returncode0,1GiB reference/address-space limit. Its final tables,per-version
categories,clock correction and parent receipts are in final-20261127T0506/,
with batch-completion.json as the final index. Every field of the previous59
completed rows is unchanged. The existing clock exit and the last new guest
account for the change from59 to61;there is no rerun. Image CC/LD/AR0/0/0.

There are54 publication receipts:25 complete,2 partial and27 without runnable
binding. Automatic4 service/4 integrity failures count captured statuses;
they do not count every nginx request error or turn unknown fault outcomes
into successes. Per-version reasons,code tiers,bindings and missing evidence
stay explicit. A restored binding is separate from actual entry execution,
composition,queued callbacks and physical retirement. Those obligations
remain open wherever their evidence is missing. The retained batch collection
is complete despite its failures;no pending measurement result remains.
The separate service1903 result stays keep under the maintainer median rule,
trusted unverified,timeouts195/106 retained,and is not rejudged here.
