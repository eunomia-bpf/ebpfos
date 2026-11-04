# Copied task journals no longer consume another owner's rollback lease

The per-process runtime now refuses a same-thread copy of a live task journal
before it commits, restores, initializes, begins another trial or closes the
original owner's descriptors. This fixes a real rollback failure on the existing
two-process-group SQLite workload. **New linked names0; existing exports2;
per-call median/tail unmeasured.** Full PoCs5/6 remain unaccepted. The earlier
4.88%/5.37% application benefit is a separate measurement, not remeasured here.
[Summary](../../archive/experiments/rt-live/owner-alias-20261019-01-data/summary.csv).

Raw: `results/rt-owner-alias-20261019-01/`. Four KVM boots form a failed diagnostic
native/compiled pair and an accepted repaired pair. Both pairs use the identical
fixture and retained original/eager mmap graphs; only the cold ownership headers
change. The native oracle boots separately on the same L1-capable Linux image.
No whole-image batch, new compiler admission, kernel change, verifier change,
budget change, KOperation or new ordinary-call operation occurs.

## Observed failure and repair

The existing creator-TID guard accepts a same-thread shallow copy. In the actual
worker, first select an existing version, then begin a trial of the newly
imported component view. Committing the copy returns0 and closes the original
journal's previous-view pin while the original still records an active trial.
Reuse the closed number for an unrelated memfd: the original's rollback then
attempts to select that file and returns `-EINVAL`(-22). The original retains an
uncertain journal. The workload exits99 and the shared checker rejects the run;
cleanup/drain is not execution acceptance. Actual source offers subsequently
report EPIPE and ENOTCONN; the owned process tree drains and all eight final
root IDs become absent. The host control independently reproduces the premature
close. [Actual failures and repaired controls](../../archive/experiments/rt-live/owner-alias-20261019-01-data/aliases.csv),
[host comparison](../../archive/experiments/rt-live/owner-alias-20261019-01-data/host-aliases.csv),
[all boots](../../archive/experiments/rt-live/owner-alias-20261019-01-data/boots.csv).

`rt_task_view_owner` now binds its record address at successful initialization,
in addition to the existing creator TID. All public journal operations check
that ownership before dispatch or descriptor release. `rt_cooperative_open`
publishes its private prepared temporary once and binds the final embedded owner
address; callers cannot observe the temporary. The record stays at that address
until close. Rebuilt clients initialize fresh records: the private x86-64 owner
grows20→32 bytes. This is not migration of an existing live record. Kernel task
state, request-map values and wire records are unchanged. An address check is an
accidental-copy ownership guard, not a capability against a malicious client or
a durable identity across allocation reuse.

The repaired pair checks seven operations for each of four active journals:
copied commit, rollback, begin, init and close all return EXDEV; the original
rolls back successfully and closes only its trial pin; a stale copied rollback
refuses after that pin's number is reused for an unrelated live memfd. Both graph
pins and the original journal remain intact during refused copy operations.
The 28 checks pass. Host controls run54 tests:53 pass and one historical-manager
ELF test skips because its fixed old input was retired. No skip is a pass.

## Workload, shared state and limits

The ordinary `tools/rt.py run` named pipeline loads/selects/unlinks/retires the
same graphs and delivers fresh views3/4 to both persistent process groups. The
existing command-data generator adds `--owner-alias`; there is no new guest
runner, function-specific runtime path or selection configuration.

The accepted pair passes20 CLI batches/1,080 query results,64 compatibility
checks,36 unmap/VMA checks,64 failed-open/retry checks and four exact stdout/hash
differentials. All10 native/compiled paired windows overlap. Both groups retain
one actual shared67,268,608-byte read-only inode and its aliases. The observed
guest records1,208 compiled calls, including1,136 CLI/loader calls through the
fresh versions, with both exports witnessed in both groups under both versions.
All eight candidate IDs are absent after final descendant drain and probe detach.
[Applications](../../archive/experiments/rt-live/owner-alias-20261019-01-data/applications.csv),
[checks](../../archive/experiments/rt-live/owner-alias-20261019-01-data/checks.csv),
[entry attribution](../../archive/experiments/rt-live/owner-alias-20261019-01-data/entry-attribution.csv),
[named commands](../../archive/experiments/rt-live/owner-alias-20261019-01-data/live/named-commands.csv),
[lifetimes](../../archive/experiments/rt-live/owner-alias-20261019-01-data/lifetimes.csv).

Compatibility obligations retain their bounded scope: unchanged kernel
representation; native lower-VM synchronization and lock order; native file/mm
lifetimes plus private view leases; synchronous native boundary callbacks;
cooperative idle-point selection and descendant drain; no live layout migration;
code-view rollback preserving completed effects. Original/eager population
policies still call native lower VM writers. This repair does not establish
independent compiled mutable algorithms, arbitrary in-flight kernel-frame
quiescence, worker/IRQ routing, aliased shared-write inversion or full PoCs5/6.

The retained image is Linux7.1.8/kernel28f4a530b0,
bzImage SHA256 `353d4ca3cbd1408864b5ea2d4334862bf906579ec82a4960ff2138ff0789f2b2`.
BPF graphs/tools retain9155326fe and their recorded compiler identities;
the application is rebuilt by Clang18.1.3 with the retained matching SDK/libbpf.
FILE_LOCKING=y, NET=n and the inherited2,048-subprogram cap versus upstream256
remain unchanged. No new source/header layout claim follows from the reused
programs. Before/after source snapshots and complete executable hashes are
retained in the input bundle; actual guest commands/outputs and host controls
are retained in the output bundle.

Read the evidence without new compiler or KVM calls:

```sh
python3 experiments/rt-live/owner-alias/analyze.py \
  --raw results/rt-owner-alias-20261019-01 \
  --out archive/experiments/rt-live/owner-alias-20261019-01-data
```

Landed runtime/evidence: `346d12a52`. After push, retired 7,588
own regular files/4 symlinks (226,826,454 logical bytes).
All 20 core CSVs reproduce exactly from SHA/CRC-checked outputs.zip before and
after deletion with zero new compiler/KVM calls. Input/output bundles remain;
two RT roots remain, each below 3GB. The largest inactive RT output archive,
prior named-source outputs.zip (1,727,687 bytes), was
also retired after 22 exact core CSV readbacks. Its inputs.zip,analysis and
extract remain; complete prior raw-output replay is no longer available.
[Retirement](../../archive/experiments/rt-live/owner-alias-20261019-01-data/retirement.csv).
