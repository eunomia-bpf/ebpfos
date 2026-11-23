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

Acting on the label cost this lane a round of resubmissions that would have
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
