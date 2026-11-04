# Retire producer-owned memory components while two groups keep their views

The shared named interface now releases unused task-component candidates before
service shutdown. A request checks all names first, preserves candidates needed
by current selection or rollback, closes unused program descriptors, and leaves
running groups' immutable kernel leases intact. Retired handles cannot select
code again; a fresh catalogue load is verified and gets new handles.

The final observed native/compiled KVM pair passes the same writable SQLite
checks as the prior step and records **209 calls after producer retirement**,
within306 workload entries/131 real CLI calls. A separate final pair omits
probes: four retired roots remain available while the two groups hold their
views, then all six retired root IDs become ENOENT after drain, including two
fresh reloads. **Actual exports2; new linked names0; per-call cost unmeasured;
full PoCs5/6 remain unaccepted.**
[Summary](../../archive/experiments/rt-live/memory-release-20261019-01-data/summary.csv),
[calls](../../archive/experiments/rt-live/memory-release-20261019-01-data/post-retirement-calls.csv),
[lifetime readbacks](../../archive/experiments/rt-live/memory-release-20261019-01-data/lifetimes.csv).

Raw: `results/rt-memory-release-20261019-01/`. Eight scoped KVM boots comprise
four initial boots with immediate-only lifetime reads and four final boots with
bounded cold polling. Every phase runs native Linux and compiled selections in
separate guests using the same retained L1 image, SHA256
`353d4ca3cbd1408864b5ea2d4334862bf906579ec82a4960ff2138ff0789f2b2`.
The native arm selects no replacements. Linux reports7.1.8/Clang18.1.3; the
inherited verifier limits, including its previously reported2048-subprogram cap,
are unchanged. No compiler, kernel, verifier, native declaration, KOperation or
whole-image batch is added. [Boots](../../archive/experiments/rt-live/memory-release-20261019-01-data/boots.csv).

## What changes in the framework

`retire` is a task-scoped operation of the existing named service, invoked by
`python3 tools/rt.py run --plan PLAN --work BUILD --out RESULTS`. Its `functions`
list uses the same names as link/unlink. If any candidate is selected or needed
by rollback history, the whole request refuses before closing a descriptor or
probe. An unknown name also leaves valid members untouched. Pending selection
recovery blocks retirement. The reply reports each name's reason, newly retired
candidate handles/program IDs and detached observer count. Repeating retirement
is safe and creates no binding journal entry.

The service keeps handle tombstones, so an old numeric handle never silently
names a newly loaded body. Ordinary fresh loading still checks the actual image,
entry, prototype, fields and context. Global entry retirement explicitly refuses:
task-file leases do not prove arbitrary global-frame quiescence. Common
transaction readback rejects retirement of current/history candidates,
reference drops on a refusal and later selection of retired handles.
[Actual refusals](../../archive/experiments/rt-live/memory-release-20261019-01-data/refusals.csv),
[retirement replies](../../archive/experiments/rt-live/memory-release-20261019-01-data/retirements.csv).

Observers can themselves keep programs resident. Default retirement detaches
matching probes while retaining cumulative counter maps and final probe reports.
`keep_observer:true` is an explicit instrumented control: it releases candidate
FDs but keeps probes until a second retirement after join. The observed pair
records actual post-retirement calls with that extra ownership disclosed. The
probe-free pair deploys no observers and supplies no execution-count credit.
Its program-ID and workload results remain a separate ownership control.

`status` with `lifetimes:true` reports each actual root program ID, resident-FD
state and the result of a temporary kernel ID lookup. Every lookup FD closes
immediately. Optional `lifetime_wait_ms` (up to5000) polls only on the cold path.
A timeout returns the observed IDs; it never acknowledges release or forces
kernel cleanup. Numeric IDs supply diagnostics, not linking authority or a
reclamation algorithm. No lock, atomic, lookup, wrapper or counter is added to
ordinary calls by this change; the configured removable probes still instrument
the observed arm. Isolated call cost remains unmeasured.

## KVM sequence and deferred release

Each compiled guest loads original/eager mmap+munmap views, refuses retirement
while they are active, and starts two actual SQLite process groups. After a
held writer/waiter conflict, the root selects native and blocks at the existing
ready/offer boundary. The controller unlinks both exports; retirement still
refuses because rollback history owns the views. Three normal rollbacks restore
eager, original and native/history0. A mixed known/unknown retirement request
then refuses atomically, leaving all four programs resident.

Retirement now closes the four producer-owned program roots. The roots still
exist while the groups retain their views. Old resident handles refuse a link
request. The controller offers native/history0, the root retires its offered
compiled capabilities, and both groups resume the real workload and drain.
The observed run sees209 further calls across all four function/version pairs.
After probe detachment, all four old root IDs become unavailable. Fresh loading
creates handles4/5, current-image checks pass, active retirement refuses, and
rollback followed by retirement removes those two IDs too. Old handles0/1 still
refuse. The fresh two roots test cold reload/lifetime; no new workload execution
credit is assigned to them.

The first four boots showed all four old IDs present immediately after join.
Those are actual immediate readbacks, not failed workload boots or evidence
that all references were released. The final observed and probe-free guests
each require five cold lifetime reads before all four old IDs report ENOENT.
This step does not price the delay. Source inspection suggests deferred task,
file and observer teardown; it does not identify which mechanism delayed each
ID. The initial controller binary was replaced during the follow-up build;
its command/hash and all guest outputs remain, while the final executable and
source are retained for replay. No missing initial binary is represented as a
retained execution artifact.

ID removal observes reference exhaustion; it does not directly measure physical
JIT-page reclamation. Running tasks are not remotely retargeted, and no compiled
kernel frame is deliberately suspended in this case. Linux's existing checked
view/file/program ownership handles lifetime; this change adds no private JIT,
interpreter or code cache.

## Shared-state checks and limits

Each final pair passes254 worker,60 VMA/unmap,8 lock-owner and8 hot-journal
checks. The groups share one8,409,088-byte writable inode, commit9 transactions
per guest, abort8 and recover one killed spilled writer. The observed compiled
guest retains22 owner rollbacks,24 reversed mappings/12 descriptors, two real
partial inverse retries, two failed restoration recoveries and two commit
ownership transfers. Native/compiled stdout and selected state tables agree.
The probe-free pair repeats the state and resource checks without counter
references. [State checks](../../archive/experiments/rt-live/memory-release-20261019-01-data/checks.csv),
[observed inverses](../../archive/experiments/rt-live/memory-release-20261019-01-data/observed/inverse.csv),
[compatibility obligations](../../archive/experiments/rt-live/memory-release-20261019-01-data/compatibility.csv).

Seventy-nine of80 focused host controls pass; one historical-manager layout
control skips because that old build was retired. The controller is built from
frozen `b1cdea69d86cadd2b9a58c9b4f9c95bb80fddd93` plus owned overlays; unrelated
working-tree changes are excluded. Component objects, application, native DB,
image, headers and authority objects are retained inputs of the prior
[controller-unlink step](memory-retirement-20261019-01-analysis.md); candidate
objects are freshly loaded by the named service. Both mmap versions retain
compiled original ksys; munmap still uses checked native __vm_munmap. The new
cold-read loop changes no component object or application binary.
[Host controls](../../archive/experiments/rt-live/memory-release-20261019-01-data/host-controls.csv).

The frozen whole-image count stays3695, with own gain0. No performance study
runs; the earlier policy benefits and bad tail are not remeasured here. Native
Linux still mutates VM state, SQLite performs shared-write undo, and the resource
journal is native bootstrap C. Independent compiled mutable algorithms, generic
shared-object effect inversion, migration and arbitrary-entry task routing
remain open. [Headline](../../archive/experiments/rt-live/memory-release-20261019-01-data/headline.csv).

Restore the compressed output archive, then extract without compiling or KVM:

```sh
python3 experiments/rt-live/memory-release/analyze.py \
  --raw results/rt-memory-release-20261019-01 --out READBACK
```

The input archive retains the final controller/source, candidate objects,
application, DB, image, libraries and build headers/authority/libbpf. Actual
commands, serials, replies and initial/final lifetime diagnostics remain in the
output archive.

Landed evidence: `526fc28b1`. After push, retired 3,849 own
regular files/1 symlinks (60,333,590 logical bytes).
All38 core CSVs reproduce byte-for-byte from member-SHA/CRC-checked outputs.zip
before and after deletion, with zero new compiler/KVM calls. Both input/output
archives remain. Two RT roots remain, each below3GB. The largest inactive RT
output archive, prior memory-source outputs.zip (2,928,918
bytes), was also retired after31 core CSVs reproduced exactly. Its analysis,
extract and inputs.zip remain;complete old output replay is no longer available.
[Retirement](../../archive/experiments/rt-live/memory-release-20261019-01-data/retirement.csv).
