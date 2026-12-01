# Pueue labels a started job with its dependency's verdict

Measured 2026-11-15. Job 891 (network configuration rebuild) failed with rc=2.
The three jobs queued behind it -- 892, 953, 954, 956 -- all read `Dependency
failed` in `tools.jobs` status.

**892 was running at the time**, 15 minutes into `make -f tools/aot/tree.mk
T=<tree> boot` with `RUNG=04-isolation`, its `boot.log` already 270 MB. It had
started at 01:16:59, 891 failed at 01:10, and pueue re-labelled the already
running job with the dependency verdict.

953, 954 and 956 had never started: same label, same rc column, and an empty
`trials/*/worker.log` plus no process. Those genuinely never ran.

## How to read a job's state

The label is only trustworthy for a job that never started. For any job that
might be running, ask the job itself:

    d=/workspaces/store/queue/job-<N>/trials/*/
    wc -l $d/worker.log          # empty => never started
    pgrep -af "tree.mk|pipeline_run"   # the build is a make, not the job id

A started job also leaves its own raw folder
(`<tree>/raw/steps-<name>-<date>/`) with `times.txt` growing; a job that never
started leaves none.

## Why it matters

Acting on the label cost this workstream a round of resubmissions that would have
duplicated a running 68-minute build. The correct sequence after a dependency
fails is: read each dependent's `worker.log`, and only resubmit the empty ones.

Traps and toolchain facts go in `docs/lessons.md`'s index; this file is the
detail it points to.

On 2026-11-23 Native cohort2396 became Done at21:04:42.939 and dependent
host reader2412 started at21:04:43.138, before the completion callback had
written2396's receipt.json. The reader failed on that missing transport
attachment even though all twenty guest windows and ten pairs were complete.
The receipt arrived afterwards. Pair-result transport now lists missing
queue attachments explicitly and continues exporting actual experiment
records; it does not invent a receipt or infer completion from the label.
The same retained inputs can be exported again after the real receipt arrives.

## A submitted job is not a started job

Measured 2026-11-25. `tools.jobs submit` returned ids 1619 and 1620 with
receipt paths, and a minute later the workstream's own status read still showed
nothing. `pueue group --json` showed `kvm: Paused`, so the queue had accepted
both and started neither: 1619 sat in `Queued`, and 1620 did not even appear
as queued but as `Stashed`, because a submit into a paused group stashes
rather than enqueues.

The receipt path printed by `submit` is a promise of where a receipt will go,
not evidence of one. For a job that must actually run while the group is
paused, read `pueue/state.json` for the id, then start that id alone:

    pueue -c /workspaces/store/queue/pueue.yml enqueue <id>   # only if Stashed
    pueue -c /workspaces/store/queue/pueue.yml start <id>

Starting one id leaves the rest of the group stopped, which is what a workstream
wants when other workstreams' work is deliberately held. Never `start --group kvm`
to get one job moving: it also releases every job every workstream has parked there.

## `start` on a stashed dependent runs it now; `enqueue` makes it wait

Measured 2026-11-25. A job submitted with `--after` into a **paused** group is
`Stashed`. Two different commands move it, with different meanings:

    pueue -c ... start 1634    # runs it immediately, ignoring --after
    pueue -c ... enqueue 1634  # Queued; waits for its dependency and the group

`start` on a stashed task bypasses the dependency. Job 1634 was submitted with
`--after 1629` to begin only when job 1629 ended; `start` launched it at once,
during another workstream's quiet window. Killing the task left a surviving child
(`prepare.py` still running), so the kill and the child kill are both needed:

    pueue -c ... kill 1634 ; pkill -f 'component-composition/prepare.py'

The correct sequence for "queue behind a dependency without running it" is
`submit --after N`, then `enqueue <id>`, leaving the group paused. Confirm with
the state file that the status is `Queued` and the dependency is recorded, and
that no worker process exists.

## A dependency does not start a job in a paused group

Measured 2026-11-25, same day as the entry above. Jobs 1636 (heavy) and
1637/1639/1640 (kvm) were `Queued` with correct dependencies, and their
groups were `Paused`. When 1629 in kvm ended, 1628 started because the
maintainer's chain explicitly runs `pueue start <id>` for each next job; a
job that only waits on a dependency and whose group is paused never starts.

So "queued with `--after N`, group paused" is safe from running early but also
never runs on its own. Two workable shapes:

- let the owning chain start it (the item 26 chain does this), or
- keep a small waiter that reads `pueue status --json` for the previous id,
  waits for Success/Failed/Killed, then `pueue start`s the next id.

Read status from `pueue status --json` (tasks keyed by id), not from
`$HOME/pueue/state.json`, which lagged behind the daemon in every check here.
