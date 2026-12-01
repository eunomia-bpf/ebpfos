# Keep two live memory-policy groups valid after controller unlink

Two co-running SQLite process groups keep their different checked mmap/munmap
views after the named controller unlinks both exports and empties all its
rollback history. At an explicit held-writer/waiter boundary, the root is already
native and the children remain blocked. The controller takes a counter read,
acknowledges a native capability handoff, then joins the workload. All four
function/version counters advance afterward: **209 calls after controller
unlink/history drain**, across **306 workload calls**, including131 calls in
three actual packaged SQLite CLI processes. **Actual exports2; new linked
names0; per-call cost unmeasured; full PoCs5/6 remain unaccepted.**
[Counter deltas](../../archive/experiments/rt-live/memory-retirement-20261019-01-data/post-unlink-calls.csv),
[PID attribution](../../archive/experiments/rt-live/memory-retirement-20261019-01-data/entry-attribution.csv),
[summary](../../archive/experiments/rt-live/memory-retirement-20261019-01-data/summary.csv).

Raw: `results/rt-memory-retirement-20261019-01/`. Two real KVM boots run native
Linux and the compiled selection separately on the same retained L1-enabled
image, SHA256 `353d4ca3cbd1408864b5ea2d4334862bf906579ec82a4960ff2138ff0789f2b2`.
The native arm selects no replacements. Linux reports7.1.8/Clang18.1.3; the
inherited image's verifier limits are unchanged, including its previously
reported2048-subprogram cap. No compiler rule, native declaration, kernel rule,
KOperation, verifier budget or whole-image eBPF batch is added.
[Actual KVM/image receipts](../../archive/experiments/rt-live/memory-retirement-20261019-01-data/arms.csv).

The component objects are retained outputs of the [version-separated source
step](memory-versions-20261019-01-analysis.md), freshly loaded and verified by
the common named service in this compiled guest. Both mmap versions retain
compiled original `ksys_mmap_pgoff`; munmap still uses checked native
`__vm_munmap`. This step builds the controller and workload, not new original
Linux bodies. Frozen control-plane base is `39c8e7b8403c34e77044cc455d093f748ae50ccc`
plus the five owned code overlays retained in the input archive. Other workstreams'
uncommitted files are excluded. Actual object hashes and build commands are
retained. [Bodies](../../archive/experiments/rt-live/memory-retirement-20261019-01-data/body-artifacts.csv),
[build results](../../archive/experiments/rt-live/memory-retirement-20261019-01-data/builds.csv).

## Shared interface and deterministic boundary

The framework's ordinary `status` accepts optional `counts:true` in either
scope. It reads the existing removable per-function/version counters without
resetting them, changing a binding or adding another probe. These sequential
reads are not an atomic snapshot or quiescence detector. Counter requests
before an attachment return actual `-EOPNOTSUPP`; malformed `counts` returns
`-EINVAL`; ordinary status remains available. Both refusals preserve empty
bindings/history. This guest executes the task-scoped path; the global path is
compiled but not separately executed here. Fifty-eight host controls pass;
one existing manager-layout control skips because its historical build was
retired. [Controls](../../archive/experiments/rt-live/memory-retirement-20261019-01-data/host-controls.csv).

`mutable_plan.py --controller-unlink` produces command data for the same
`python3 tools/rt.py run --plan PLAN --work BUILD --out RAW/final` interface.
`--catalog-index` consumes the automatically published original/eager catalogues.
The existing ready/offer protocol supplies the barrier; there is no new launcher
or workload-specific switch implementation. The command history is:

1. Link original, link eager, then spawn the workload with native/original/eager
   capabilities, readiness and a capability channel.
2. The groups select their different views, retain two aliases each, start real
   CLI children, and establish one held reserved-byte write lock and one
   retrying writer. The root selects native, acknowledges readiness and waits.
3. Unlink both controller exports, then roll back unlink, eager and original.
   Exact bindings return eager, original, then native/history0.
4. Read counters with empty controller bindings/history; offer native/history0.
   The root receives slot3, retires its own two compiled offers and closes its
   owner. The same writer still owns the lock and the waiter still sleeps.
5. Resume all existing transaction/trial checks, join all descendants and read
   counters again. Every function/version delta is positive, and cumulative
   counts exactly match the final independent per-CPU export.

[Every transition](../../archive/experiments/rt-live/memory-retirement-20261019-01-data/controller-history.csv),
[eight compiled barrier checks](../../archive/experiments/rt-live/memory-retirement-20261019-01-data/controller-barrier.csv).
The native arm runs the same database workload; controller-only actions are
explicitly marked unexercised there, rather than counted as native switches.

## Shared-state and rollback checks

The pair passes254 worker checks,60 VMA/unmap checks,8 lock-owner checks and8
hot-journal checks. Both groups use the same8,409,088-byte writable inode.
Each guest commits9 transactions, aborts8 and kills one spilled writer before
hot-journal recovery. The compiled guest performs22 owner rollbacks, reverses
24 trial mappings/12 duplicated descriptors, retries two real ENOMEM partial
inverses, recovers two failed restoration transports and checks two ownership
transfers on commit. The two native/compiled application outputs and selected
state tables agree. [Checks](../../archive/experiments/rt-live/memory-retirement-20261019-01-data/checks.csv),
[locks](../../archive/experiments/rt-live/memory-retirement-20261019-01-data/locks.csv),
[inverse failures](../../archive/experiments/rt-live/memory-retirement-20261019-01-data/inverse.csv),
[differential](../../archive/experiments/rt-live/memory-retirement-20261019-01-data/differentials.csv),
[compatibility obligations and limits](../../archive/experiments/rt-live/memory-retirement-20261019-01-data/compatibility.csv).

The initial host reader incorrectly compared all322 observed calls with the
306 workload-only PID calls. It failed readback; no guest failed or reran for
that correction. Sixteen controller setup calls belong to the excluded PID
set, before controller history drain. The corrected reader checks all counters
against the final per-CPU export and keeps excluded calls separate. The
209-call post-drain delta remains; the root is native before the barrier and
the controller never relinks after it. The failed reader and exact diagnostic
are retained. [Correction](../../archive/experiments/rt-live/memory-retirement-20261019-01-data/reader-correction.csv).

## Scope and reproduction

The frozen whole-image ledger contains3695 names before this step; both exports
were already counted, so this step adds0. No performance study is run. The
previous6.59%/7.24% policy benefit and11.54x bad tail remain
[separate evidence](memory-imports-20261019-01-analysis.md), not this step's
price or per-call distribution. [Headline](../../archive/experiments/rt-live/memory-retirement-20261019-01-data/headline.csv).

This verifies independent immutable task leases through controller unlink and
rollback. The service still retains resident program objects: physical code
reclamation, remote retargeting of running groups and arbitrary suspended
kernel-stack quiescence remain untested. Native Linux performs VM mutation;
SQLite performs shared-write undo; the resource journal is native bootstrap C.
The two policies do not establish two independent compiled mutable algorithms.
Layouts are unchanged, migration is unexercised and full PoCs5/6 remain open.

The next memory-body refusal is still `__vm_munmap`: actual prior verifier
instruction45 rejects an untrusted `current->mm` argument at the trace-lock
boundary. A trusted task read does not prove its mm field's lifetime. The
larger source cut independently stops at unresolved VMA callbacks. Neither
refusal is weakened or counted as a new admission here.

Extract the retained raw archive, then read without a guest:

```sh
python3 experiments/rt-live/memory-retirement/analyze.py \
  --raw results/rt-memory-retirement-20261019-01 --out READBACK
```

The input archive retains compiled candidates, current source overlays, image,
controller, application, native DB, dynamic libraries, build headers/authority
objects and the static libbpf archive. The output archive retains the actual
KVM commands, serials, replies, state tables and failed/corrected readback.

Landed evidence: `7ffa3113e`. After push, retired 3,562 own
regular files/1 symlinks (60,103,910 logical bytes).
All36 core CSVs reproduce byte-for-byte from member-SHA/CRC-checked outputs.zip
before and after deletion, with zero new compiler/KVM calls. Both input/output
archives remain. Two RT roots remain, each below3GB. The largest inactive RT
output archive, prior pipe-conversion outputs.zip (3,067,069
bytes), was also retired after44 core CSVs reproduced exactly. Its analysis,
extract and inputs.zip remain;complete old output replay is no longer available.
[Retirement](../../archive/experiments/rt-live/memory-retirement-20261019-01-data/retirement.csv).
