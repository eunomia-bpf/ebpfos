# Resident global versions through the shared command (2026-10-18)

The named interface now replaces an already linked global function from a new
catalog, rather than refusing resident refresh. It uses the existing L1
inactive-generation prepare and direct-target switch operations. The host
tracks retained logical versions independently of the two physical slots.
When rollback needs an overwritten slot, it prepares that version again from
its retained program descriptor. From native selection it uses an inactive
cold journal, without activating an older version just to prepare the new one.
All new candidates pass the same actual load, authority, native ABI, entry and
execution-context checks before any command starts changing bindings.
[Command](../rt-component-runtime/README.md).

Raw execution is `results/rt-global-refresh-20261018-01/`; `inputs.zip` retains
the candidates, authority tables, SDK, each cold binary, source, plans and
command lists. `outputs.zip` retains all eighteen KVM boot exports, including
the failed first report and initial peer-shutdown readback. Final cohorts are
`ordinary-final`, `observed-final`, `conflict-final`, and `conflict-clean`; earlier runs remain
diagnostics. Small [CSV extracts](../../archive/experiments/rt-live/global-refresh-data/arms.csv) are committed;
raw is untracked. Host controls/managers use Ubuntu Clang18.1.3 and the retained
libbpf/image headers. Source bodies are retained Linux-derived v0/v1 artifacts
from the previous catalog step, not newly invented kernel implementations.

Native runs boot separately without target publication on the retained
L1-capable Linux7.1.8#6 image, SHA256
`3d95e1249585bbca18e57c969cce8fa9687302404af4ab69c64b2ad4f2d15f2b`.
Guests use KVM, four vCPUs,2GiB and TSC before/after readbacks. No kernel,
verifier, budget, native-boundary contract, KOperation or per-call code changed.
The framework adds no interpreter, JIT or code cache; version descriptors are
rollback leases on the existing kernel-loaded programs.

## Final results

Five real native entries are linked: `pause`, `restart_syscall`, `munmap`,
`sched_get_priority_max` and `sched_get_priority_min` (x86 syscall wrappers).
The BusyBox script invokes an ordinary userspace syscall workload: valid and
invalid priority policies, restart errno, aligned/invalid unmap, and pause
woken by a bounded signal producer. No BPF test entry calls a source body.
The read-only query functions are framework fixtures, not a scheduler-policy
improvement claim.

Two members advance through logical versions1→2→3→4 while the active name set
stays at five. Unlinking one member selects native; a fresh catalog installs
its version5, then rollback restores native and the previous version4. Invalid
export and missing-catalog offers leave version4 intact. Three further
rollbacks restore3→2→1, then the initial link rolls back to native for all five.
Versions2 and1 require four acknowledged inactive-slot preparations during
rollback because newer versions displaced their physical slots. Actual entry
checks observe at least five distinct targets for the max query and four for
min. [Binding history](../../archive/experiments/rt-live/global-refresh-data/bindings.csv),
[rollback preparation](../../archive/experiments/rt-live/global-refresh-data/rollback-restages.csv), and
[entry bytes](../../archive/experiments/rt-live/global-refresh-data/entry-bytes.csv) retain this evidence.

Both the unobserved and counter-observed compiled arms pass all15 workload
windows against their native reference. Each window contains19 deterministic
checks (285 per compiled arm,19 per native arm). The final conflict pair adds
38 syscall checks per arm, and the exact no-retry conflict regression adds19 per arm, giving722 across
the eight final arms. Every claimed
owned-entry readback matches:91 checks across the two sequence arms and both
final two-client cases.

The final removable observer records238 calls:66 max,78 min,13 pause,
13 restart,68 unmap. Counts aggregate loaded versions and include selected
cold-controller calls. The13 pause/restart hits correspond to the13 enabled
workload windows; disabled/native windows are not credited. All five routed
names execute at their real Linux entries. [Per-name cost](../../archive/experiments/rt-live/global-refresh-data/per-call-cost.csv)
keeps median and tail costs unavailable: no timing study ran.

## Late conflict, recovery and ownership scope

A second controller owns `munmap`. The primary successfully changes both query
versions, then its attempt to publish `munmap` refuses with real errno-22.
Reverse-prefix recovery restores both exact prior logical bindings, reports
no pending recovery and leaves the second owner active. After that owner
unlinks and signals release, the primary reuses the same session to link a
new `munmap` version, executes the workload, rolls that link back, and rolls
its initial query bindings back. Both controllers finish successfully and all
six declared output comparisons match native. Refused commands do not create
successful history entries. This is bounded two-client recovery, not an atomic
multi-function publication or arbitrary concurrent-owner proof.

The first conflict run restores its prefix correctly but returns1 at primary
shutdown: its never-published cold journal compares a site against a peer's
old jump after the peer legally unlinked. The failed byte row remains in
[initial readback](../../archive/experiments/rt-live/global-refresh-data/initial-conflict-readback.csv). The
controller now avoids asserting ownership of a never-published native site,
and refreshes that unowned baseline before a later first publication attempt.
The final no-retry pair checks clean shutdown after refusal; the separate
retry pair checks first publication after peer release. Baseline inspection is diagnostic and scoped to controlled ownership;
it is not a synchronization proof against every concurrent third party.
Existing L1 checks and retention still enforce publication safety.

The first batch report also stops on an unanticipated top-level errno-2:
a test-generator filter used its loop's last variable instead of the current
row, so a missing-catalog command intended for another path remained in the
batch. The guest correctly refused it. Final commands explicitly declare its
`expect_errno:-2`; the reader still requires unchanged bindings, zero recovery
error, no applied changes and no pending recovery. The batch reader additionally
tracks logical binding history: a same-name version change is a transaction
even when the active name set is unchanged. Nine host controls include a wrong
restored-version rejection; they are diagnostics, not KVM evidence.

## Remaining scope

The shared command now handles new global arrivals, resident global updates,
unlink and deep rollback; the previous per-process catalog path remains.
Publication uses independent per-function journals/visibility points. An
inactive prepare changes no active target, and the existing L1 text update
and stop-machine publication point handle a successful per-entry switch.
Old suspended frames keep their kernel leases. Exact physical retirement,
layout migration, arbitrary effect inversion, mixed worker/IRQ compatibility,
two different compatible stateful algorithms and the conflicting-policy
usefulness result remain open. PoCs5/6 remain unaccepted.

The frozen [committed WK evidence union](../../archive/experiments/rt-live/global-refresh-data/headline.csv)
is3,287 (four higher than the previous snapshot through other work); RT gain
is0. This union is not one simultaneous activation. No whole-image batch ran.

## Publication and disk retirement

The framework step landed as `526408805`. After that commit and the analysis/CSV
extracts reached `origin/main`, the owned expanded build and twelve raw-output
directories were removed:2,882 files,74,942,228 logical bytes and83,603,456
summed path-allocated bytes. The latter is an inventory, not a measurement of
physical disk space freed. No RT build tree remains; shared images and other
workstreams' files were untouched. [Retirement](../../archive/experiments/rt-live/global-refresh-data/retirement.csv)
and [remaining builds](../../archive/experiments/rt-live/global-refresh-data/remaining-builds.csv) record this.

Both ZIPs passed CRC and unchanged-SHA checks after deletion. Reading directly
from the retained output archive rechecked both logical-version sequences,
722 differential syscall checks,91 matching owned-entry byte rows,238 sampled
calls in20 unique function/version/CPU rows, and both final two-client recovery
cases. [Archive inventory](../../archive/experiments/rt-live/global-refresh-data/archives.csv) and
[post-retirement readback](../../archive/experiments/rt-live/global-refresh-data/post-retirement-readback.csv)
retain the results. This is evidence readback, not another guest run.
