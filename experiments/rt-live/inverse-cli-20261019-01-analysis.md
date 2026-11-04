# Partial mapping inverse failure retains the journal and retries

Raw: `results/rt-inverse-cli-20261019-01/`. The existing public resource journal
now has KVM evidence for failure of an inverse itself. In each of two compiled
process-group owners,abort removes the newest alias,then Linux refuses a
middle-page unmap with `ENOMEM`. **Two remaining resources and both code leases
stay live.** Commit/new resource creation refuse with `EOWNERDEAD`,and premature
transport recovery refuses with `EBUSY`. After resource-limit repair,abort
retries successfully without unmapping a deliberately reused address or the
pre-existing neighboring aliases. The separate native boot reaches the same
Linux failure twice and completes ordinary cleanup.
[Inverse records](../../archive/experiments/rt-live/inverse-cli-20261019-01-data/inverse.csv),
[summary](../../archive/experiments/rt-live/inverse-cli-20261019-01-data/summary.csv).

This extends [the prior successful-cleanup/failed-restoration case](effect-cli-20261019-01-analysis.md).
No runtime/kernel/verifier change is needed:the landed journal's remaining
record count and aborting state handle the failure. The C workload creates a
three-page address reservation before the trial. Its outside pages become
native aliases of adjacent database offsets;the middle page is unmapped.
The trial duplicates the same open file description and maps the missing
middle offset with MAP_FIXED_NOREPLACE. `/proc/self/maps` must show one VMA
covering all three pages,and their contents must match pread. The journal then
creates an additional separate alias. Its record order is fd,middle alias,last
alias. These are real aliases of the live inode,not copied state objects.

At this serial owner boundary,the workload temporarily sets the isolated
guest's `vm.max_map_count` to1. It attempts abort and immediately restores the
previous setting through an already-open sysctl fd. There is no allocation,
logging or code restoration request during the low-limit interval. Removing
the separate last alias succeeds;unmapping the middle of the merged VMA needs
a split and returns `ENOMEM` under the VMA limit. The compiled journal retains
count2,active1,published1:the trial view is still known,its remaining alias/fd
are live,and both selected/previous graph fds stay valid. The original source's
VMA split check explains this normal Linux resource refusal;no return value is
injected,no journal record is corrupted,and no verifier limit is changed.

The refused commit and new-resource attempt leave that pending state intact.
`rt_cooperative_effect_recover` refuses before loading a manager,because
resource inverses remain. The owner maps an unrelated anonymous guard at the
already released last-alias address,then retries abort. Only the middle alias
and duplicate fd are removed;the old code view restores. The guard still has
its marker bytes,and both native neighbors match their original data. The
external owner then drains those three mappings. Native uses ordinary Linux
dup/mmap/munmap/close with the same failure and retry;it does not fabricate a
view owner. [Coverage](../../archive/experiments/rt-live/inverse-cli-20261019-01-data/inverse-check-coverage.csv).

Both compiled partial-inverse cases pass17 checks each. Native executes26
corresponding resource checks and marks8 view-only controls unexercised;the
68-row inverse table makes that distinction explicit. The retained earlier
resource controls add120 exercised compiled checks,64 native baseline checks
and56 unexercised native transport rows. Across the complete workload,the
compiled journal reverses24 mappings and12 fd duplicates in12 resource aborts;
two other trials commit and transfer resources to the caller. Together with
the10 code-only trials,there are22 compiled owner aborts. The earlier two
deliberately frozen code-restoration requests still recover after resource
cleanup without re-closing reused fd numbers. These counts are cumulative in
this new pair,not additional new entry names.

The complete two-boot KVM pair passes234 worker checks,8 SQLite journal checks
and8 lock-owner checks. Two packaged SQLite groups keep original/eager mmap
views while sharing one writable inode. All declared stdout/table-column
differentials match. Each boot still kills a spilled SQL writer and recovers
the full8MiB payload and counters `4,5,9`;surviving/replacement children query
after owner close and then drain. These are aggregate workload/data comparisons,
not per-function internal return/state differentials.
[Worker checks](../../archive/experiments/rt-live/inverse-cli-20261019-01-data/checks.csv),
[differentials](../../archive/experiments/rt-live/inverse-cli-20261019-01-data/differentials.csv).

The observer witnesses173 compiled mmap-entry calls,including117 in the three
packaged CLI children and56 owner/workload setup calls;five producer calls
outside the cooperative workload are excluded. Child ancestry/version checks
pass,including replacement inheritance. Counts include whole-process loader
work. **One existing real entry,two versions,new names0. Per-call median/tail
and this workload's benefit remain unmeasured.** The earlier immutable policy
benefit7.05%/7.35% remains a separate result with its recorded losing tails.
[Attribution](../../archive/experiments/rt-live/inverse-cli-20261019-01-data/entry-attribution.csv).

There are exactly two KVM boots and no failed guest or host setup attempt in
this step. Inputs are restored from the pushed writable case;the live named
service rechecks both component objects before linking. There is no fresh
source admission. Image SHA:
`667a9d976698b1eb19af897e2d369a3c9451c6719552f4c0ebc98f074629844d`.
Native runs on this same L1-enabled image separately without target programs,
not a new upstream-stock image. Inherited verifier settings,including the
previously disclosed2,048-subprogram cap versus upstream256,are unchanged.
The test changes only a guest VMA resource setting and restores its prior
text;it does not change kernel source,verifier semantics or budgets.
[Inputs](../../archive/experiments/rt-live/inverse-cli-20261019-01-data/inputs.csv).

The shared entry remains `tools/rt.py run --plan PLAN --work WORK --out RUN
--guest-jobs 2`;there is no separate loader/switch runner. Generate the command
data with `mutable_plan.py --crash-writer --effect-trials --inverse-failures`
and the existing input/application/database/output arguments. Extract with:

```sh
python3 experiments/rt-live/sqlite-named/crash_analyze.py \
  --effect-trials --inverse-failures \
  --raw results/rt-inverse-cli-20261019-01 \
  --out archive/experiments/rt-live/inverse-cli-20261019-01-data
```

The extractor replays all45 prior crash/resource core CSVs byte-for-byte with
zero compiler/KVM calls. The [compatibility obligations](../../archive/experiments/rt-live/inverse-cli-20261019-01-data/resource-compatibility.csv)
retain the limits:private resource cleanup in native bootstrap code is not a
newly admitted runtime body or generic inversion of shared writes. SQLite
supplies its own transaction recovery. Independent compiled mutable algorithms,
layout migration,queued callbacks,arbitrary held kernel-frame quiescence and
physical code reclamation remain unaccepted. Whole-image headline gain0.

Completed owned build/expanded raw outputs retire after analysis/CSV push;
exact executable inputs and all raw receipts remain archived.

After evidence commit `c83781031` reached origin/main,retired122 owned regular
files,zero symlinks and28,475,309 logical bytes from this step's build and
expanded outputs. This is not a net physical-disk saving claim. `inputs.zip`
retains exact executable inputs,component objects/catalogues,plan and database;
`outputs.zip` retains every guest output,build/command records and source
snapshots,including retained native VMA-source context. Member SHA/length/type
are recorded in `archives.json.gz`;CRC and every member hash pass. All26 core
CSVs replay byte-exact before and after removal,with zero compiler/KVM calls.
The retirement CSV is additional. This nested build is gone;the two retained
RT roots remain763MiB/about1.2GiB.
[Retirement](../../archive/experiments/rt-live/inverse-cli-20261019-01-data/retirement.csv).

Restore runtime paths and executable/link modes with
`unzip results/rt-inverse-cli-20261019-01/inputs.zip` from the repository root;
replay the saved plan with a fresh `--work` directory. For offline extraction,
unpack `outputs.zip` into a temporary directory and pass its
`results/rt-inverse-cli-20261019-01` to the documented extractor with both flags.
No compiler or guest is needed for that CSV replay.
