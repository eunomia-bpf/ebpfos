# Trial-owned resources unwind before per-process code restoration

Raw: `results/rt-effect-cli-20261019-01/`. The public cooperative API now has
a caller-supplied resource journal for fresh fd duplicates and mappings created
at an idle switch boundary. Abort releases those resources in reverse creation
order before restoring the previous code view. Completed inverses are removed
from the journal,including when subsequent code restoration fails. Commit
transfers the resources to the caller. No ordinary component call consults
this journal,and the existing view-record layout stays unchanged.

In the accepted separate-native/compiled KVM pair,two packaged SQLite process
groups retain different mmap versions while sharing one writable inode. The
compiled arm reverses **20 mappings and10 fd duplicates** across10 resource
trials. Two deliberately frozen restoration transports return `EPERM` after
resource cleanup. Both graph leases remain pinned;commit and new resource
creation refuse while recovery is pending. Fresh-manager recovery succeeds,
and deliberately reused fd numbers remain open,showing that completed cleanup
is not replayed. Two additional trials commit and transfer their fd/two aliases
to the caller,which explicitly drains them.
[Summary](../../archive/experiments/rt-live/effect-cli-20261019-01-data/summary.csv),
[resource checks](../../archive/experiments/rt-live/effect-cli-20261019-01-data/effects.csv).

The common `tools/rt.py run` command runs both boots,links the existing admitted
original/eager objects,replaces the producer view,launches one cooperative
workload and rolls back both producer journals after descendant drain. The
application's ordinary code-only trials remain present. There are20 compiled
owner aborts in total:10 code-only and10 resource-journal trials. The retained
writer-failure workload also passes:one writer spills8MiB of uncommitted data,
the other waits,the first is killed,and native SQLite recovery restores the
complete zero payload before the waiting writer commits. Both clients see
counters `4,5,9` and `quick_check=ok`. Both owners close while the surviving and
replacement clients continue querying,then all children and aliases drain.
[Worker checks](../../archive/experiments/rt-live/effect-cli-20261019-01-data/checks.csv),
[journal checks](../../archive/experiments/rt-live/effect-cli-20261019-01-data/crashes.csv).

The pair passes230 worker checks,8 SQLite journal checks and8 lock-owner checks.
The resource tables contain240 rows:120 exercised compiled-arm controls,
64 native resource-baseline controls and56 explicitly unexercised native
transport controls. Native uses ordinary fd duplication,mmap,munmap and close;
it does not fabricate a compiled-view owner or pretend to freeze a BPF map.
All declared stdout/table-column differentials match. This is aggregate
workload/state comparison,not individual function return/state differentials.
[Control coverage](../../archive/experiments/rt-live/effect-cli-20261019-01-data/resource-check-coverage.csv),
[differentials](../../archive/experiments/rt-live/effect-cli-20261019-01-data/differentials.csv).

The compiled guest witnesses161 actual mmap-entry calls,including117 in the
three packaged CLI processes:41 in the killed child,40 in the survivor and36
in the replacement. The remaining44 are owner/workload setup calls. Five
producer calls outside the cooperative workload are excluded. Child ancestry
and version match the owner selections;whole-lifetime counts include loader
work and do not isolate the new journal's calls. **One existing real entry,
two versions,new entry names0. Per-call median/tail and benefit are unmeasured.**
The previous immutable7.05%/7.35% median policy benefit stays separate with its
recorded losing tails. [Attribution](../../archive/experiments/rt-live/effect-cli-20261019-01-data/entry-attribution.csv).

The journal reserves a caller-provided slot before each resource-creating
syscall. Capacity exhaustion refuses before creation,and MAP_FIXED refuses
because an overwritten pre-existing mapping has no inverse here. Each resource
trial creates a duplicate of the live database fd and two aliases through it;
abort unmaps both aliases before closing the duplicate. The owners' pre-existing
fd and mappings survive. A foreign forked owner refuses before cleanup. A
separate host C diagnostic uses CLONE_FILES to check the same refusal with a
shared fd table;it also checks released-fd reuse and retry tombstones. Three
host controls pass,including the existing recovery and retirement controls.
Host state construction is diagnostic only;the actual view switches and
restoration failures are the KVM evidence.

On the first resource trial in each compiled owner,the workload freezes the
manager's actual request map. Abort first removes its private resource graph,
then fails the real restoration request with `EPERM`. Both selected/previous
view fds stay valid. Missing-manager recovery returns `ENOENT` without losing
either lease. A fresh compatible manager restores the prior selection,and the
previously released fd number,now deliberately reused for another duplicate,
survives. This checks cleanup/recovery ordering;it is not a deliberately failed
munmap inverse. A failed inverse would retain its remaining journal and require
an abort retry before transport recovery.

There are two KVM boots and no failed guest attempt in this step. One host setup
attempt lacked the nested build parent;restore,link output and plan preparation
refused before any guest launch. The final application rebuild after source
comments settled is byte-identical to the executed binary. The extended
extractor also reproduces all21 prior crash-case core CSVs byte-for-byte with no
compiler/KVM calls. Existing component objects and image are restored from the
pushed writable case and rechecked by the live named service;no new source
admission is claimed. Image SHA:
`667a9d976698b1eb19af897e2d369a3c9451c6719552f4c0ebc98f074629844d`.
Native runs separately on this same L1-enabled image without target programs,
not on a newly built upstream-stock kernel. Its previously disclosed inherited
verifier settings,including the2,048-subprogram cap versus upstream256,are
unchanged. [Inputs](../../archive/experiments/rt-live/effect-cli-20261019-01-data/inputs.csv),
[arms](../../archive/experiments/rt-live/effect-cli-20261019-01-data/arms.csv).

The [public framework command](../rt-component-runtime/README.md) remains
`tools/rt.py run --plan PLAN --work WORK --out RUN --guest-jobs 2`. Generate this
workload's command data with `mutable_plan.py --crash-writer --effect-trials`
and the existing input/application/database/output arguments. Extract with:

```sh
python3 experiments/rt-live/sqlite-named/crash_analyze.py --effect-trials \
  --raw results/rt-effect-cli-20261019-01 \
  --out archive/experiments/rt-live/effect-cli-20261019-01-data
```

The [resource compatibility obligations](../../archive/experiments/rt-live/effect-cli-20261019-01-data/resource-compatibility.csv)
remain bounded. The new journal is native C bootstrap code using the existing
verified view manager;it is not itself a newly admitted eBPF runtime body.
It owns only explicitly created private handles/mappings. It does not reverse
writes to shared objects,shared offsets,SQL transactions,queued callbacks or
arbitrary kernel effects. SQLite supplies the hot-journal undo. Independent
compiled mutable algorithms,generic joint state/effect inversion,migration,
arbitrary in-flight kernel-frame quiescence and physical code reclamation
remain unaccepted. The whole-image headline gains zero names in this step.

Owned expanded outputs/builds retire after the analysis and CSVs are pushed;
the exact executable inputs and all raw receipts remain archived.

After evidence commit `7549e1438` reached origin/main,retired120 owned regular
files,zero symlinks and28,421,334 logical bytes from this step's build/expanded
outputs. This is not a net physical-disk saving claim. `inputs.zip` retains
exact executable inputs,objects/catalogues,plan and initial database;
`outputs.zip` retains all guest outputs,host controls,setup failure records,
build commands and source snapshots. `archives.json.gz` records member
SHA/length/type;CRC and every member hash pass. All24 core CSVs replay
byte-exact both before and after removal,with zero compiler/KVM calls.
The adjacent retirement CSV is additional. The nested step build is gone;
the two retained RT roots remain763MiB/about1.2GiB.
[Retirement](../../archive/experiments/rt-live/effect-cli-20261019-01-data/retirement.csv).

From the repository root,`unzip results/rt-effect-cli-20261019-01/inputs.zip`
restores runtime input paths and executable/link modes. Replay the saved plan
with a fresh `--work` directory. For offline extraction,unpack `outputs.zip`
into a temporary directory and pass its `results/rt-effect-cli-20261019-01`
to `crash_analyze.py --effect-trials`. This restores evidence without running
a compiler or guest.
