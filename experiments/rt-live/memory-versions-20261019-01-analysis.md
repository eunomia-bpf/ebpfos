# Keep per-process component versions separate through the shared pipeline

The common source interface now publishes version catalogues directly, preserving
source instance IDs through preparation and refusals. Both the writable and
scan/lookup workloads consume the resulting `versions.json.gz` through `rt.py run`.
They select two different mmap policy versions with the same mmap/munmap exports;
no build-directory parsing or per-function catalogue copying is needed.
**Actual exports2; selected versions2; refused versions1; new linked names0;
per-call cost unmeasured. Full PoCs5/6 remain unaccepted.**

Raw: `results/rt-memory-versions-20261019-01/`. Eight real KVM boots comprise
two source checks, two initial workload boots whose outer readback lacked expected
refusal annotations, and four accepted workload boots using the shared interface.
This is five scoped source instances, not a whole-image eBPF batch. The two initial
boots and their failed outer check remain separate from accepted evidence.
[Boots](../../archive/experiments/rt-live/memory-versions-20261019-01-data/boots.csv),
[scope](../../archive/experiments/rt-live/memory-versions-20261019-01-data/scope.csv).

The accepted writable pair records302 compiled entry calls, including131 calls in
three actual SQLite CLI processes. The groups share one8,409,088-byte writable
inode, use different selected versions, and pass254 worker checks,60 VMA/unmap
checks,8 lock checks and8 hot-journal checks. Each guest commits9 transactions,
aborts8 and kills one spilled writer before recovery. The compiled guest's22
owner rollbacks include24 mapping/12 descriptor inverses, two real ENOMEM partial
inverse refusals and retries, two failed restoration transports and recoveries,
and two ownership transfers on commit. Final code rollback restores native.
Separate native Linux produces exactly equal application output.
[Actual calls](../../archive/experiments/rt-live/memory-versions-20261019-01-data/entry-attribution.csv),
[checks](../../archive/experiments/rt-live/memory-versions-20261019-01-data/checks.csv),
[inverses](../../archive/experiments/rt-live/memory-versions-20261019-01-data/inverse.csv).

The same index also drives the observed scan/lookup pair across all five declared
assignments: native, uniform original, uniform eager, scan-eager/lookup-original,
and reverse. It passes20 CLI batches,1,080 query results,64 compatibility checks,
36 VMA/unmap checks and four stdout/hash comparisons. All ten job pairs overlap.
The observer records1,204 compiled entries, including1,136 in real CLI descendants;
every export is observed in both groups and versions. These are instrumented
observation windows with **no timing credit**, not a new policy-price study.
[Acceptance](../../archive/experiments/rt-live/memory-versions-20261019-01-data/observed/acceptance.csv).

Combined accepted observations are1,506 entry calls and1,267 CLI calls. The
previous expanded-body experiment's6.59%/7.24% mixed-policy median benefit and
11.54x worst-window loss remain [separate measurements](memory-imports-20261019-01-analysis.md)
from `8353534b2`; this cold catalogue change inherits no current price or per-call
cost claim. Both current emitted mmap versions still define compiled original
`ksys_mmap_pgoff`, importing `fget`, `fput` and the checked lower VM packet rather
than the former native ksys packet.
[Actual object witnesses](../../archive/experiments/rt-live/memory-versions-20261019-01-data/body-artifacts.csv).

## Observed identity losses and generic fixes

The old preparation output discarded source IDs. Its source catalogue merger
then keyed retained entries only by function name, omitting a refused same-name
version whenever another version had prepared. The retained host diagnostic
reproduces both losses on actual previous preparation receipts plus an explicitly
refused diagnostic instance. Separately, the old compiled-provider updater turns
caller IDs `[1,2]` into `[2,2]` in a host fixture because updates use the shared
function name. That fixture fails against the prior code and passes after the
fix; it is not an old kernel-execution result.
[Before diagnostics](../../archive/experiments/rt-live/memory-versions-20261019-01-data/before-diagnostics.csv).

Preparation now returns the input ID and version on both success and refusal.
Source merging and compiled-provider updates preserve each instance by ID;
compiled-join retry fingerprints also distinguish callers. A legacy unique-name
receipt remains usable. Same-name receipts without their instance IDs refuse
instead of guessing from a directory. Dependency selection chooses the caller's
explicit version, otherwise an explicitly shared provider. A refused local
provider does not select a good shared/other-version substitute; missing and
ambiguous providers remain diagnostic refusals. Shared source providers keep
their shared dependencies. No argument, field, lifetime or ownership contract
is inferred from these labels, and the ordinary ABI comparer and complete
verifier still decide whether a joined graph admits.

`source --component-closure --export-functions-file EXPORTS --through prepare`
creates a version index and separate complete public catalogues automatically.
The export list chooses public function names; other selected functions remain
checked providers and retain their entry refusals in the full source report.
For an immediate named batch, `--runtime-version LABEL` chooses one catalogue.
Task/global plans and command streams use the same generic selection object:

```json
{"index":"source/versions.json.gz","version":"eager"}
```

The existing plan stager resolves this cold selection and passes an ordinary
catalogue path to the existing named service. Both SQLite plan producers accept
`--catalog-index`; their older explicit-path inputs remain supported. This
changes no kernel code, controller, runtime call path, KOperation, compiler
lowering, verifier rule or budget. Fifty-seven focused host controls pass,
including the old-path plan producer, version selection/staging, refused-version
retention, local-source failure, separate caller updates and failed growth.
[Controls](../../archive/experiments/rt-live/memory-versions-20261019-01-data/host-controls.csv).

Five fresh C source instances compile; four admit. The original/eager mmap roots
include compiled original ksys, and a shared munmap export remains available.
The fifth instance is a deliberately invalid mmap diagnostic that acquires a
file reference without releasing it. Its actual load rejects `Unreleased
reference id=3 alloc_insn=7`. It never executes. Its version catalogue still
contains that refusal alongside the valid shared munmap export. The separate
ksys own-entry `native_register_limit` refusal remains visible in the full report;
it is a private compiled provider here, not a new own-entry link.
[Instances](../../archive/experiments/rt-live/memory-versions-20261019-01-data/source-instances.csv),
[all version catalogues](../../archive/experiments/rt-live/memory-versions-20261019-01-data/catalogues.csv).

## Live refusals preserve the selected component

With the original and eager components active and history depth2, the common
interface first receives the unsplit same-name catalogue. It refuses mmap with
`ambiguous_candidate` (-EEXIST); require_all also leaves the valid munmap
candidate unapplied. Next, `link_all` offers the indexed leaking-reference
version. Its mmap row refuses `not_verified_current_image`, and its otherwise
valid munmap row again remains unapplied. Both whole offers return -ECANCELED.

After each refusal, status confirms exactly equal active names, candidate
identities, versions, history depth, known selection and clear recovery state.
The subsequent real workload executes the original selected views; two normal
rollbacks restore native/history0. No unverified diagnostic body is loaded by
the live service and no version is silently omitted to accept a partial component.
[Every refused member](../../archive/experiments/rt-live/memory-versions-20261019-01-data/refused-offers.csv),
[binding/history equality](../../archive/experiments/rt-live/memory-versions-20261019-01-data/binding-history.csv).

The first workload pair completed this same command stream, but its outer check
correctly rejected the two negative replies because the orchestration omitted
`expect_errno:-125`. Those original requests, replies, outputs and rc1 remain
under `unannotated-final/`. The accepted pair is a fresh run with those explicit
expectations; no raw reply or executed plan is rewritten. An earlier temporary
host-script import-path error launched no guest; its diagnostic is retained.

## Scope and replay

The frozen6d05236c6 ledger has3,695 linked names; this step adds0. The two mmap
policies differ in population work, while the mutable VM writer and SQLite's
shared-write undo remain native. The C bootstrap journal still owns only fresh
private descriptors/mappings. The existing representation, synchronization/lock
order, lifetime, callback, in-flight, migration and rollback checks retain their
bounded scope. General task-entry routing, arbitrary-frame quiescence, layout
migration, physical reclamation and joint shared-write inversion remain open.
[Compatibility](../../archive/experiments/rt-live/memory-versions-20261019-01-data/compatibility.csv),
[resource obligations](../../archive/experiments/rt-live/memory-versions-20261019-01-data/resource-compatibility.csv).

The image is the preceding FILE_LOCKING=y/kernel28f4a530b0 image353d4ca3cbd1,
with the same31 selected native registrations. Native Linux runs separately on
that L1-enabled image without the switched programs. The compiler remains
LLVM18.1.3 with its disclosed inherited2,048-subprogram cap versus upstream256;
no semantic/budget changes. The code-only control-plane snapshot starts at
d5a6b4b2c with explicit own overlays; exact tools, original source headers,
configuration and generated inputs are retained. The final absent-source-provider
and refused-provider diagnostic branches are host-checked additions after the
source snapshot; every source instance exercised here has its source provider.
`source-forms.zip` keeps the before/executed/final forms. The BPF same-name update
regression is host-fixture evidence; the KVM graphs use original-C joins.

```sh
python3 tools/rt.py source --manifest MANIFEST --component-closure \
  --export-functions-file EXPORTS --through prepare [recorded options]
python3 tools/rt.py run --plan PLAN/plan.json --work FRESH_WORK --out RUN --guest-jobs 1
python3 experiments/rt-live/memory-versions/analyze.py \
  --raw results/rt-memory-versions-20261019-01 \
  --out archive/experiments/rt-live/memory-versions-20261019-01-data
```

All58 core CSVs total68,545 bytes; each is below1MB. Output-only replay needs
no compiler or guest. Execution replay restores the scoped source/tools/image,
public catalogue/index, actual programs, applications and databases at the
recorded paths, preserving archive symlink/executable modes.

Landed evidence: `744dfba4c`. After push, retired 15,394 own
completed regular files/29 symlinks, 439,455,615 logical
bytes. All 58 core CSVs reproduce byte-for-byte from CRC/member-SHA-checked
outputs.zip before and after deletion, with zero new compiler/KVM calls.
inputs.zip retains the scoped image/source/tools, programs, applications,
databases and plans;source-forms.zip retains before/executed/final code.
Two RT roots remain, each below 3 GB.
[Retirement](../../archive/experiments/rt-live/memory-versions-20261019-01-data/retirement.csv).

Largest inactive RT output archive retired first: the preceding memory-imports
outputs.zip (36,146,634 bytes), after all 61 core CSVs reproduce exactly.
Its inputs.zip and source-versions.zip remain;complete old output replay is no
longer available. The next __vm trust/callback diagnostic receipts are retained
as explicitly older next-step inputs in this run. The earlier memory-source
archive still reproduces all 31 core CSVs exactly.

On the subsequent live-worker step `a04382c38`, retired this run's
pushed outputs.zip (2,177,255 bytes), the largest inactive
RT output archive, after58 core reader CSVs reproduced byte-for-byte. inputs.zip,
analysis and committed extracts remain;earlier full output-replay statements
describe the pre-retirement state. See the later
[retirement receipt](../../archive/experiments/rt-live/live-delegation-20261019-01-data/retirement.csv).
