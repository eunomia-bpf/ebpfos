# A cancelled job outlives its receipt

`tools/jobs` starts each job with `start_new_session=True`, giving it its own
session and process group, and it killed that group in exactly one place: when
the sampled memory exceeded the budget. A queue-level stop of the runner
(`pueue kill`, SIGTERM, a lost terminal) therefore killed only the runner. The
job's `make`, its submakes, its compiler processes and every guest they started
kept running as orphans, still holding whatever lock the job had taken.

Measured 2026-11-13: CORE cancelled an export job at 06:00. The receipt said
`Killed`, and the job's root plus 51 descendants ran on, holding
`TREE/.lock` and blocking two other workstreams' jobs — which had been waiting on that
lock since 05:56 and 06:00 with zero output — until KOPS enumerated the exact
PIDs and stopped them by hand at 06:09.

The fix reaps the session in the runner's signal handler for SIGTERM, SIGINT and
SIGHUP, then passes the signal on, so one stop reaches the whole job. Proved
with a stub: a job's `sleep 60` child is alive before its runner receives
SIGTERM and gone two seconds after.

Two habits follow from it. When a long job holds a shared lock, submit its
stages as separate queued jobs so the lock is released between them — CORE's
`units` then `export`, not one `export` target that re-runs the whole chain.
And when a job's receipt says `Killed`, check for its descendants before
assuming the lock is free: `fuser -v TREE/.lock` names the holder.

On November 15, `pueue pause 974` reported `Paused` while its separate-session
kernel build continued. The runner handles terminating signals; SIGSTOP is
uncatchable and cannot forward a pause to that child session. Native changed
from 5,002,240 bytes at 01:22:58 to 5,010,432 bytes at 03:23:11, while the AOT
candidate had yet to replace the installed image. Application job 967 detected
that transition during its tenth pair and failed at 03:24:18, retaining nine
complete pairs. The wrapper was then resumed; no process was killed or raw
output removed. Queue pause status therefore establishes neither stopped
descendants nor a stable installed base. Candidate staging protects the AOT
installation; the Native dependency can install earlier. Completed producer
dependencies and the captured artifact identities remain the relevant evidence.

On November15, will's job705 receipt said Killed while its step_profile3381494
remained under PID1 and continued through build.py3381729 into Kbuild3385662.
The Native image changed at07:23:51 during reader706, after a first producer
receipt704 had already completed. Both producers had named the same raw steps
folder. KOPS listed and stopped its own later producer707 by sending SIGTERM
to supervisor3388145; the existing handler reaped every listed descendant.
The foreign writer exited before a fresh exact listing and received no KOPS
signal. This recurrence distinguishes a supervisor signal from a queue receipt:
the active process tree and artifact timestamps establish whether a base writer
has ended. Raw receipts and the two artifact times remain in the
[KOperation analysis](../../../experiments/verifier/2026-11-08-raise-verified/kops/analysis.md).

On November 16, phobos-vt's cancelled job 1082 supplied a delayed recurrence.
Its queue entry said Killed, but shell 2336164, parent 1, had survived since
November 15 19:27:33. The shell slept until 00:05 and then launched the old
`config boot` command at 00:04:59, even though its replacement 1101 was still
queued behind live measurement 1075. The surviving shell started profiler
2564888, tree runner 2564895 and make 2567047. Configuration completed and
Native compilation began outside the intended queue order.

The application task listed descendants by that exact parent relation, stopped the listed
tree, refreshed the exact PID list, and killed those obsolete processes only.
All raw build outputs remain. The installed Native and AOT image timestamps
read after the stop were November 15 14:54:46 and 17:52:02, both before this
orphan run; the host load and configuration did change. This observation
supplies no workload or coverage result. Raw process evidence is
`TREE/raw/steps-isolation-pair-timers-20261116/cancelled-1082-processes.json`;
the original request and worker log remain under `queue/job-1082/trials/`.
The existing terminating-signal handler does not retroactively own a shell
whose supervisor was already lost. A future-dated sleeper can therefore
restart work hours after the receipt, rather than merely continue it.

On November 18, VERIFIED's `pueue kill 948` printed "Tasks are being killed"
and the queue then showed `948 Done`; its `make` (PID 3851413, PPID 1, its own
process group since 02:11:12) ran on for twenty more minutes. Job 949 had been
submitted `--after 947` and started the moment 947 left the queue, so it ran
`verified-package` on the same tree at the same time: both makes ran
`tools.aot.tree roles`, one moved `raw/native-entry-roles.log.new` away, and
949's `mv` failed with "No such file or directory" at `tools/aot/tree.mk:156`.
The two jobs were in different queue groups (`kvm` and `heavy`), so pueue could
not serialize them. Stopping by process group (`kill -TERM -3851413`) ended it;
`ps -eo args | grep -c '[m]ake -f tools/aot'` returning 0 proves it. A queue
slot is not a lock, and a `Done`/`Killed` label says nothing about the process
group.

**What the fix made readable, and how to read it (2026-11-19).** Because the
handler kills the group and *then* lets the signal through, and because the
memory record's closing line is written after the sampling loop, a job's
`memory-limit.jsonl` now says **which signal class** ended it:

- an `end` event with `returncode 143` means the runner got **SIGTERM**: the
  handler ran, the group was reaped, the close was written (CORE's 1537,
  2026-11-19, 60 min 29 s into a rung `boot`);
- **only a `start` event and no `end`** means the runner got **SIGKILL**: the
  handler never ran, so neither the group reap nor the close was written
  (CORE's 1576, 3 min 19 s after starting `boot`).

Neither shape is a budget breach — a breach writes its own `end` with
`aggregate_budget_exceeded: true`, and 1537's says `false` at a 2.07 GiB peak
against 40 GiB. So before blaming memory for a dead long job, read that file:
the presence or absence of its `end` line names the signal, and the budget line
rules memory in or out. It still does not name the *sender*; do not claim one
from these records alone.

Both 2026-11-19 deaths hit the first long step of a rung build (`boot`, the
relink) and neither left an image behind, so a build that is interrupted there
should be read from its `wait.json` steps (`config` present, `boot` absent)
rather than from its `Killed`/`Failed` label.

**A SIGKILL still escapes the fix, and 2026-11-19 measured it.** The handler
above runs for SIGTERM, SIGINT and SIGHUP. A **SIGKILL** runs no handler, so the
session is never reaped and the job's own `make` outlives its receipt exactly as
before the fix. Measured: job 1576 (`Killed`, start `07:03:00.747`, receipt
`ended 07:06:20.302`) left `make -f tools/aot/tree.mk ... boot` **PID 3151541,
started 07:03:11, still building at 07:47** -- 44 minutes of a build the queue
believed had ended. Its `ppid` was already gone. Because the queue showed no
running task, two more makes were put on the same tree in that window, the
interleaving `one-make-per-build-tree.md` records as corrupting `build/`.

So the POST-KILL check is not optional after a `Killed` receipt or a lone `start`
in `memory-limit.jsonl`:

```
ps -eo pid,etimes,args | grep '<tree path>' | grep make
```

Any make there whose job has already ended is an orphan: it holds the tree and
any lock, and nothing will stop it. Name the PIDs and stop them before starting
another build, or run the second build on the interleaved tree and accept the
corruption risk.

A collector-level exception exposed a different late-launch window on
November 19. `tools/aot/census_export.py` snapshotted current children,
terminated and waited for them, then cancelled queued futures. A worker
released during the wait could start another export after the snapshot.
Controlled host job 1028 reproduced that late start; it did not create a
real guest or demonstrate another queue-signal failure.

Fix `b1adb52489` cancels pending work before reaping and sets a stopping
flag under the process-creation lock, covering already-running preparation
as well. The existing census checkpoint/retry node passes 1029, and its
expanded two-case control at `1663a7b5b9` passes 1030: neither queued work
nor work paused before subprocess creation can start a late export. Saved
checkpoint behavior and normal load commands stay. This closes Python
exception cleanup ordering; it is separate from the signal-handler and
SIGKILL cases above. Raw/control details are in the
[test cleanup analysis](../../../experiments/testclean/analysis.md#collector-interruption-repair-2026-11-19).

## A stopped wait looks like a finished one in Pueue

Measured 2026-11-20. CORE stopped two waiting rung builds with
`pkill -TERM -f rung-04-isolation-...`: job 1623 (the withdrawn kernel pin) and
job 1624 (a 4-hour wait that could not cover the measurement). Both were still
in `wait-and-build --wait-only`, holding no tree writes — their attempt folders
had only `wait.json`, `config.log`, `cpu.log`, `make.log`, `memory.csv` and
`step-state.json`.

Pueue reported both as `Done`. The trial's own `receipt.json` said
`"returncode": 1` with a one-line `worker.log`, and `Done` came from the
runner's own exit, not from the job. So `pueue status` says nothing about
whether a wait, a build or a boot succeeded:

- read the trial `receipt.json`'s `returncode` and `status`, and the job's own
  artifact (`wait.json`'s `wait.state`, the stage's `result.json`), before
  treating a `Done` job as a finished step;
- an interrupted wait leaves exactly the files above and nothing in the tree,
  which is also the cheapest way to confirm the kill cost no build work.

The rule for the wait itself: `tree.mk` ships `TIMEOUT ?= 0`, meaning wait
forever. A wait queued behind a long measurement must either leave `TIMEOUT`
unset or set it above a measured projection — 1624's 14,400 s looked generous
against a 4.6 h projection and would have expired ~1.2 h early, and
`wait-and-build` then returns 3 without building.

## Removed queue entry still has a marker waiter

2026-11-22: while preparing the01-to04 handoff, an owned orphan from the
maintainer-canceled generic1904 was still alive. Session/group495439 held
the recorder495439, make495447 and marker waiter495448, all for
`raw/steps-20261121-restored-case1-legacy-pairs`. Its queue entry had already
been removed, but the04 marker would have resumed the unwanted duplicate
measurement. Its wait record still said found=false; no guest had started.
TERM to that owned process group stopped all three; their absence was
confirmed and all original trial/run files stayed. After canceling a job,
inspect its actual owned descendants as well as its receipt; queue removal
alone does not stop those descendants.

2026-11-22 08:23 UTC recurrence: cancelling marker-waiting component preparation1948 left its Python608881 reparented toPID1 with PGID608881 even though the trial receipt returned1/Killed. It had not seen04 restored or compiled anything. SentTERM to that own group, preserving raw, before independently submitting corrected1953. Replacement avoids the already-imported toolchain.path call; queued1949 loads the corrected source. The same day, cancelling marker-only disassembly1960 left Python/PGID644881 alive after its Killed receipt; TERM ended that own group before corrected1961 was submitted. No disassembly had started; wait metadata and trial logs were retained. A completed cancellation receipt alone still does not establish that its Python or make descendants ended.

On November24, will item21 jobs1439–1446 repeated the SIGSTOP boundary.
The maintainer paused the queue wrappers near20:45 during disk pressure;
the commands had their own sessions and wrote final producer results through
20:49:21. Resuming1439/1440 at20:55:54 completed their wrappers immediately.
The remaining six wrappers also finalized in pairs without rerunning Source.
Exact producer-result and queue-end times, free-space observations and all
partial/final data are retained in
[production-20261124](../../../experiments/usecases/update-stream-20261124/production-20261124/analysis.md).
A Paused label describes the wrapper; it does not establish that the separate
producer session has stopped. No image, kernel or guest setting changed.

## Durable cancellation cleanup across nested sessions (2026-11-28)

The Redis investigation found the same defect outside the original
one-session assumption. Cancelled2125/2127-associated Python/QEMU processes
were reparented and remained visible in2134's timed host snapshots;the queue
listed2running jobs while4QEMUs competed. The retained first control preceded
those descendants. Collapsed controls already occurred before the reported
21:00Windows sleep. The2134 application gain is withheld,all data retained.

The terminating-signal handler cannot handle default queue SIGKILL;killpg of
the command also misses descendants which create their own sessions. Real
queue probe2142 leaves its root,nested-session child andleaf alive after
cancellation. The repair records process PID/start-time identities in each
trial's owned-processes.json and runs descendant cleanup both in handled
signals and in the durable Killed completion callback. It freezes owned
parents while collecting children and signals via pidfd,so PID reuse cannot
target another job. No environment/credential record is needed. The callback
cleanup report is cancel-cleanup.jsonl. Historical jobs without the journal
still require explicit ownership investigation;no retroactive owner is guessed.

Equivalent probe2143 leaves0running owned descendants and an unrelated sibling
alive. Both probe sets were cleaned. Evidence and timing limits are retained
in experiments/usecases/uc1-specialized/redis-tcp-20261127/runner-cancel-audit
and r28-runner-investigation.json. This verifies cancellation of the observed
nested-session structure,not an arbitrary unrecorded process-creation proof.
Coordinator02:46UTC authorized one corrected full cohort only for this named
runner defect. The component,benchmark,images,settings and legitimate parallel
jobs remain unchanged;quiet-host reruns are not authorized.
**Procfs exit observation (2026-11-28).** A task can disappear after opening /proc/PID/stat and before reading it: nginx cohort2159 got ESRCH/ProcessLookupError in the shutdown observer, which caught only ENOENT/FileNotFoundError. The timed stock arm and response checks had completed, but final result/drain JSON was not written. Handle both disappearance errors as exited tasks. Repair6016cfcd86 and continuation2162 reused9valid arms and replaced only the failed stock arm; full original evidence remains in [the named-defect record](../../../experiments/usecases/uc1-specialized/nginx-http-20261128/drain-observer-bug.md).
