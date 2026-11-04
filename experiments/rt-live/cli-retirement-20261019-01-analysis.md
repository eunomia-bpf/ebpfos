# Retire offered capabilities while packaged CLI tasks retain their versions

The public cooperative API now provides
`rt_cooperative_retire(&views, index)`. It releases one offered capability
without changing the calling task's selection or its independently pinned
trial/current/previous leases. A retired index remains an invalid tombstone;
begin on that index returns EBADF rather than silently choosing native.
Repeated retirement refuses, duplicate offered slots retain their shared fd
until the last retires it, and a foreign copied owner refuses EXDEV before
closing anything. A close failure also leaves the slot invalid, avoiding a
retry against a potentially reused fd. All work is cold: no component-call
instruction, lookup, lock or counter is added.

Raw: `results/rt-cli-retirement-20261019-01/`. Two real KVM boots, separate
native and compiled, run the existing packaged SQLite workload through
`tools/rt.py run`. Both process-group owners first complete the five policy
assignments, then retain a live library connection and mapped alias. Each owner
selects the unchanged mmap view and forks/executes a held packaged CLI. After
that child completes its first query, the owner retires the selected offered
slot, starts the eager trial, retires that trial's offered slot and starts a
second held CLI. Both children execute another fresh-connection query.

Rollback still restores the independently pinned unchanged view even though
both offered slots have retired. The owner then selects native and closes its
cooperative manager and descriptor array. **Both CLI children complete further
fresh-connection queries after that close**, retaining their different inherited
task selections. Their input streams are finally closed and both successful
exits are reaped. Original live aliases/connections still pass byte/query checks.
[All64 retirement/control rows](../../archive/experiments/rt-live/cli-retirement-20261019-01-data/capability-retirement.csv).

The observed compiled boot counts **890 real mmap entries**:850 in packaged
CLI descendants,22 in worker probes and18 in root setup. The four held CLI
tasks account for146:37/36 original/eager in each process group. Their actual
PIDs join the kernel-observed parent map to the correct worker, and each records
only its offered version. Those are whole-child counts including the dynamic
loader, not per-phase counters or a count of just SQL mappings. Post-close
progress is the successful request/reply and exit sequence; this experiment
does not assign individual entry counts to those phases.
[Held child attribution](../../archive/experiments/rt-live/cli-retirement-20261019-01-data/retired-child-counts.csv),
[all attribution](../../archive/experiments/rt-live/cli-retirement-20261019-01-data/entry-attribution.csv).

The pair also passes **1,080 measured ordinary queries,64 ordinary compatibility
checks,four exact native stdout/database-hash comparisons and ten overlapping
ordinary job pairs**. Retirement adds20 held-CLI queries across both boots and
four library queries against the retained connections. Four actual offered
slots retire in the compiled boot, two rollbacks survive retirement, four
retired-index attempts refuse EBADF, and four version-selected CLI tasks remain
usable after their owners close. Native rows perform the same query/object
sequence while skipping task-view transport actions. They do not claim native
EBADF retirement behavior. The database remains the same immutable inode in
both groups and its hash is unchanged.
[Summary](../../archive/experiments/rt-live/cli-retirement-20261019-01-data/acceptance.csv),
[native comparisons](../../archive/experiments/rt-live/cli-retirement-20261019-01-data/differentials.csv),
[ordinary checks](../../archive/experiments/rt-live/cli-retirement-20261019-01-data/checks.csv).

This is retirement of offered userspace capabilities and continued task-view
ownership, not physical BPF code reclamation. The producer journals, root
capabilities and observers still retain references. The CLI processes wait for
input at switch points; no deterministic suspended compiled kernel stack or
asynchronous callback drain is established. Owner close does not alter another
task's selection. Layouts remain unchanged, Linux still owns the native mapping
state/synchronization and completed mapping effects survive code restoration.
Independent compiled mutable algorithms, joint effect undo, migration and full
PoCs5/6 remain unaccepted. **One existing real entry/two versions, new linked
names0, per-call cost unmeasured.** The earlier7.05%/7.35% packaged-workload
benefit belongs to its exact earlier binaries and probe-free runs; no new price
or speedup is inferred from this observer-attached lifecycle control.

The common source-derived objects and checked mapping boundary are unchanged
from the [packaged case](sqlite-cli-20261019-01-analysis.md). Both versions are
freshly loaded and entry-checked by the shared named interface; both producer
journals restore native after exec descendants drain. The same retained
L1-enabled Linux7.1.8#6 image (kernel28f4a530b0),LLVM18.1.3,four CPUs,4GiB and
TSC run each arm; native is a separate boot without target programs, not a fresh
upstream-stock build. The inherited2,048-subprogram cap versus upstream256 is
unchanged. No kernel, compiler, verifier, KOperation or component-body patch is
made. The CLI executable/libraries/database retain their recorded input bytes.
[Inputs](../../archive/experiments/rt-live/cli-retirement-20261019-01-data/inputs.csv),
[shared receipts](../../archive/experiments/rt-live/cli-retirement-20261019-01-data/live/named-commands.csv).

One compiled-C host control uses real fd aliases, independent current/previous
pins and a foreign CLONE_FILES task to test the public API without host BPF
dispatch. The scoped recovery/ownership/attribution suite also passes; one
historical manager-layout input is unavailable and skips. The shared CLI reader
retains all21 earlier primary CSVs byte-for-byte when replayed from their
archived outputs, with0 new compiler/KVM calls. A host CLI framing diagnostic
checks that a waiting batch process flushes replies without stdin EOF. The
first new report lookup uses the historical observed-inputs filename while the
manifest was saved as inputs.json.gz; retaining the same captured bytes at the
expected filename fixes that readback failure, without rerunning either guest.

Generate the existing plan with `--blocks 1 --observer OBSERVER.o --sqlite-cli
SQLITE3 --retire-views` and run it through the shared entry. Extract with:

```sh
python3 experiments/rt-live/sqlite-named/cli_analyze.py \
  --raw results/rt-cli-retirement-20261019-01 \
  --out archive/experiments/rt-live/cli-retirement-20261019-01-data --observed-only
```

Raw inputs/outputs stay until this analysis and its small CSV extracts are
pushed. Completed restored/staging trees then retire; exact compressed replay
inputs/outputs and member readbacks remain.

After a0a7a0b16 reached origin/main, retired115 new expanded files/3,101,809 logical bytes plus149 exact prior-file duplicates/277,802,636 logical bytes and1 own symlinks. The prior duplicate bytes match the earlier member manifest before deletion. Current input/output ZIPs pass every member CRC/SHA readback; all21 new CSVs reproduce byte-for-byte after expanded-original retirement, with0 new compiler/KVM calls. Prior replay ZIPs and the two borrowed SDK/tool roots remain unchanged,each below3GB. [Retirement/readback](../../archive/experiments/rt-live/cli-retirement-20261019-01-data/retirement.csv).

Restore `results/rt-sqlite-cli-20261019-01/inputs.zip` first,then this run's inputs.zip and outputs.zip at the repository root using `unzip` to retain executable/symlink modes. The prior source-derived catalogues are retained with the preceding SQLite/recovery replay inputs. Rebase the plan's three extra CLI library paths to the captured prior external-inputs copies if necessary,and use a fresh work/output directory. The recorded current plan and source snapshots retain the actual experiment configuration.
