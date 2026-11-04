# SQLite policy catalogue on the common runtime

For the writable-inode control, `mutable_plan.py --controller-unlink` uses the
same `tools/rt.py run` command. It waits for both selected groups and a held
writer/waiter conflict, unlinks both controller exports, rolls back all three
controller history entries, reads counters, then hands the workload a native
view and joins it. The groups keep their own views and finish the existing
transaction, alias, inverse-failure and hot-journal checks. A second status read
witnesses calls after the history drain. Use `--catalog-index VERSIONS.json.gz`
with `--crash-writer --effect-trials --inverse-failures --memory-unmap` for the
[recorded scoped case](../../../../experiments/rt-live/memory-retirement-20261019-01-analysis.md). This checks
independent leases, not physical code reclamation or remote task retargeting.

Add `--retire-candidates` to that command to release the controller's unused
candidate programs, test active/history and stale-handle refusals, and reload
fresh candidates. `--keep-retired-observer` counts calls after producer
retirement until join; a separate `--no-observer` run checks kernel program-ID
release without probe references. Both use the same workload binary and shared
runtime. See [the scoped lifetime result](../../../../experiments/rt-live/memory-release-20261019-01-analysis.md).

This is the active shared-interface port of the earlier policy-conflict client.
It uses source-derived mmap wrappers and the existing Linux mapping primitive;
it is not two independent compiled allocators. See [results and limits](../../../../experiments/rt-live/sqlite-named-20261019-01-analysis.md).

Compile the original configured `arch/x86/kernel/sys_x86_64.c` mmap wrapper and
the authored [eager variant](eager.c) through `tools/rt.py source --manifest ...
--through prepare`. The source receipt must admit on the chosen image. The
image's native boundary comes from the generic `tools/rt.py image --abi-catalog`
stage using the original C declaration; its existing packet exporter handles
the six-argument provider automatically. No handwritten packet adapter is used.
Actual executed arguments, source checks and component objects are retained
under `results/rt-sqlite-named-20261019-01/`.

Add `--worker-threads --blocks 1 --observer OBSERVER.o` to exercise the selected
SQLite work on one pthread in each of the two process groups. Each thread
creates its own cooperative owner. Its process leader keeps native selection
and checks eight mmap calls at every idle boundary while the worker's view is
active. This is task-local selection, not automatic process-wide selection of
siblings. The common report retains TID counters and joins their kernel-observed
TGID to the exec/ancestry receipts. See the [threaded run](../../../../experiments/rt-live/sqlite-threads-20261019-01-analysis.md).

```sh
python3 experiments/rt-live/sqlite-named/thread_analyze.py \
  --raw results/rt-sqlite-threads-20261019-01 --out THREAD_DATA
```

Add `--recover-views` for the frozen-manager recovery control. The worker retains
a mapping and SQLite connection, starts a trial, freezes its manager request
map and observes a real failed rollback. Missing/wrong-layout recovery managers
retain both leases; `rt_cooperative_recover(&views, "/task-manager.o")` restores
the pre-trial selection with a fresh manager. A second frozen close is recovered
before normal batches resume. These controls are separate from priced runs.
[Recovery evidence and remaining constructor blockers](../../../../experiments/rt-live/cooperative-recovery-20261019-01-analysis.md).

Generate command data and use the same runner as other components:

```sh
python3 experiments/rt-live/sqlite-named/plan.py --image BZIMAGE \
  --controller CONTROLLER --manager FUNCTION_MANAGER --task-manager TASK_MANAGER \
  --application SQLITE_APP --database SHARED_DB --original ORIGINAL/prepared.json.gz \
  --eager EAGER/prepared.json.gz --blocks 32 --out PLAN
python3 tools/rt.py run --plan PLAN/plan.json --work BUILD/run --out RESULTS/run --guest-jobs 1
```

For a separate functional observation use `--blocks 1 --observer OBSERVER.o`.
The observed arm receives no price credit. The worker uses only generic
cooperative view capabilities at idle boundaries. The plan loads both versions,
runs the workload, then rolls back both producer journal entries. The named
service verifies current-image admission and callable/context contracts again.

The new image uses the published pahole 1.31 encoder and explicit landed
checked_dispatch/function_entries/function_views/task_views support units.
The builder's image path is `IMAGE/arch/x86/boot/bzImage`; resumed builds need a
fresh image-output destination. These details and the failed attempts are in
the retained command records, not extra runtime gates.
# Packaged CLI process groups

The same application/plan accept `--sqlite-cli PATH_TO_UNCHANGED_SQLITE3`
(the application receives `--sqlite-cli`). Each selected, single-threaded
process-group owner forks and executes the packaged CLI through the staged
dynamic loader. Each CLI batch reopens the shared immutable database for each
of eight scans or100 indexed lookups. Scripts are prepared before timing;
fork/exec, CLI parsing, every query, stdout validation and wait are inside the
application window. Selection uses the existing public cooperative API and
`tools/rt.py run`; no separate loader or switch runner is introduced.

Keep the observed one-block pair separate from the two fixed32-block,
probe-free pairs. Extract their complete results with
`python3 experiments/rt-live/sqlite-named/cli_analyze.py --raw RUN --out DATA`.
`--observed-only` extracts the functional pair without benefit credit. This
read-only mapping policy case does not establish two independent compiled
mutable allocation algorithms. [Evidence](../../../../experiments/rt-live/sqlite-cli-20261019-01-analysis.md).

Add `--retire-views` to the CLI plan for the cold capability-retirement control.
Each owner retires its two offered slots, rolls back the pending trial and
closes its manager while two packaged CLI children retain distinct inherited
versions. Further queries succeed before both children drain. Retired indices
refuse EBADF, including for native slots once retired; no index silently becomes
native. This is not a physical reclamation or arbitrary-stack quiescence claim.
[Public API/KVM evidence](../../../../experiments/rt-live/cli-retirement-20261019-01-analysis.md).


For the writable-inode compatibility control, use the existing checked mmap
catalogues with a matching image built with ordinary `CONFIG_FILE_LOCKING=y`.
`mutable_plan.py` emits command data for the same `tools/rt.py run` entry:

```sh
python3 experiments/rt-live/sqlite-named/mutable_plan.py --inputs INPUTS \
  --application MUTABLE_APP --database WRITABLE_DB --out PLAN
python3 tools/rt.py run --plan PLAN/plan.json --work BUILD --out RUN --guest-jobs 2
```

Add `--crash-writer` to the plan generator to extend those four rounds with
hot-journal recovery. The holding CLI changes an 8 MiB payload with a small
SQLite page cache. The workload requires a synchronized journal header and
different uncommitted database bytes before it rolls back both owners' view
trials and kills that CLI with SIGKILL. The waiting CLI recovers and commits;
a replacement child inherits its owner's original version. Both clients check
the complete restored payload, counters, quick_check and retained aliases before
the owners close and the children drain. SQLite supplies the transaction undo;
the runtime restores code views. This does not establish a generic effect
inverse, physical code reclamation or an independent compiled mutable algorithm.

Extract that extension's receipts with:

```sh
python3 experiments/rt-live/sqlite-named/crash_analyze.py \
  --raw results/rt-crash-cli-20261019-01 \
  --out archive/experiments/rt-live/crash-cli-20261019-01-data
```

The two packaged CLI children use SQLite's normal unix VFS and share one inode.
A writer holds a real reserved-byte lock while the other retries; both owners
try the other offered view and roll back before that lock releases. The reader
checks actual lock PIDs, pending sleep syscalls, committed counters, aborted
transactions, live aliases and child progress after owner close. A disabled
FILE_LOCKING configuration returns SQLite lock errors even before the workload;
using unix-none would remove the concurrency obligation and is unsuitable here.
The observed run is functional only. Existing read-only policy prices do not
price this writable workload, and native SQLite/Linux still own the writers.
[Evidence and limits](../../../../experiments/rt-live/mutable-cli-20261019-01-analysis.md).

Add `--effect-trials` to `mutable_plan.py` to use the public
[cooperative resource journal](../../../runtime/link/include/cooperative_effects.h)
at each owner boundary. The plan still uses `tools/rt.py run`; combine it with
`--crash-writer` for the retained writer-failure workload. Each trial duplicates
the backing fd and creates two shared aliases. Abort releases those private
resources before restoring the old code view. The first trial per group freezes
the restoration transport, checks retained code leases and a reused fd number,
then recovers through a fresh manager. A committed trial transfers its resources
to the owner, which drains them explicitly. Native runs ordinary cleanup;
transport-only controls are recorded with `exercised=0`.

Use `crash_analyze.py --effect-trials` with the new raw/output paths to extract
the resource checks as well. This is a native cold-bootstrap journal for
explicitly owned resource creations. It does not journal ordinary component
calls or undo writes to the shared inode.

Add `--inverse-failures` to the plan generator and extractor to test an inverse
that itself fails. At the existing serial owner boundary, a trial mapping fills
a gap between two native aliases of the same file. The observed merged VMA
requires a split to unmap the trial's middle page. The workload temporarily
sets the guest's `vm.max_map_count` to1, attempts abort and immediately restores
the previous setting through a pre-opened fd. Linux returns `ENOMEM` after a
later-created alias has already been removed. The remaining journal and code
leases stay live; commit and premature transport recovery refuse. Retry after
repair preserves a deliberately reused address and the native neighboring
aliases. The native baseline executes the same Linux resource-limit failure
and ordinary cleanup. This changes only the isolated guest's resource limit;
no verifier limit or kernel code changes.

The writable planner and crash extractor accept `--memory-unmap`. They check
zero-length/unaligned unmap rejection and retained neighbors around a real
middle-page hole under each selected whole-component trial. Both original/eager
catalogues derive all their names through the shared catalogue reader. The
crash report attributes each selected function to each actual CLI child,so a
two-export component is not reduced to a one-function count. The
[writable two-export result](../../../../experiments/rt-live/memory-helper-20261019-01-analysis.md) uses
`--crash-writer --effect-trials --inverse-failures --memory-unmap`;normal
execution is `python3 tools/rt.py run --plan PLAN --work BUILD --out RUN
--guest-jobs 2`. Runtime views retain their documented syscall-entry scope.

Add `--commit-generation` to the existing mutable plan with
`--controller-unlink --retire-candidates` to accept a fresh producer generation
while both old process groups retain their views. The plan uses shared `commit`
and exact-handle `retire` commands, tests rollback back to the accepted generation,
and offers that generation to the workload root at its idle boundary. The root
maps/unmaps the same writable inode before closing its view. Worker/CLI versions
remain unchanged. Old roots drain while the accepted producer stays selected;
explicit unlink, commit and retirement release the final generation. Combine
`--keep-retired-observer` with a functional run; use `--no-observer` separately
for task-only ownership. This adds no component-call operation or new timing
study. [Receipts](../../../../experiments/rt-live/memory-generation-20261019-01-analysis.md).

`plan.py --live-offers --sqlite-cli PATH` loads fresh original/eager versions
through named `link` commands after both workers have started. The workload root
receives those two immutable capabilities and delegates each to both workers
through the public cooperative API. Workers trial/restore at their idle boundary
while a shared-file alias stays live, then use the fresh slots for all application
windows. Producer unlink/commit/retire precedes a final native-view release
message; ordinary CLI work starts after that message. The root closes its owner
before the concurrent batches, and task-only leases keep the code alive.

Policy labels1/2 in application tables still mean original/eager; `view_slot`
records imported slots3/4. Actual BPF observer version numbers, independently
checked against the named offer receipts, establish fresh-generation execution.
Use a separate observed one-block pair and fixed32-block probe-free pairs for
application prices. The plan continues to use `tools/rt.py run`; no new loader,
verifier or timing path is added. [Evidence and limits](../../../../experiments/rt-live/live-delegation-20261019-01-analysis.md).
