# Reactivating typed entries after current removal

The compiled runtime can now inspect an absent entry domain and publish its
prepared entries again while preserving compatible owned data. A separate
absent-domain drain counts every retained execution record, regardless of its
code version. Closed admission, complete inspection and an unchanged inventory
are still required under the publication writer. This extends min/max's measured
removal lifecycle; both code graphs and storage remain resident.

## Why the former drain prevented reactivation

Current removal unregisters both min/max exports, clears the entry's code and
registration identity, and keeps admission closed. The objects remain live.
The former drain required a nonzero retiring code version, so a scan of that
removed domain returned `EINVAL`. Publication of otherwise prepared typed
entries then refused with the same error. Run 01 reproduces this bounded
lifecycle refusal in separate native/eBPF KVM; it establishes neither corruption
nor an infinite hang.

`ebpfos_drain_begin_absent` now initializes an explicit absent-domain scan.
The ordinary begin API retains its nonzero-version requirement. In absence,
consider counts every executing, saved or pending holder. Unknown kinds/holder
bits, a holder without a code version, incomplete scans and changed inventory
snapshots retain their previous refusals. The existing publication writer
checks that the scan's retiring version matches the absent binding, that
admission is closed, and that the complete scan is still current and unblocked.
A zero scan remains an observation, not permission to publish on its own.

Publication uses the existing typed selection and effect journal. Successful
apply/commit assigns a fresh registration identity and opens the entries
atomically under that writer. A partially applied export journal restores the
absent predecessor cells before releasing exclusion, with the binding still
absent and closed. Neither removal nor reactivation restores old source data
or an earlier execution inventory.

The caller must separately supply compatible retained data and complete
object/reference inventories. Here reactivation publishes the same admitted
version-one functions over their retained original 24-byte min/max objects.
The BTF/source layouts already match; no migration or default initialization is
needed at this reactivation. The grown 56-byte version remains prepared and
resident, and its migration/rollback is checked in the separate regression.
This API does not make an incompatible layout safe or discover escaped users.

## Schedule and checks

Each repaired trial holds two real Linux calls in version one. Admission closes
and the calls block drain; after release, both complete through their original
graph. Current removal clears the exports and binding. Eight late entries refuse
without changing any source or control storage.

An explicit pending-record control then retains the already admitted version
two. An absent scan observes it and publication returns `EBUSY`, despite there
being no retiring version to compare. This is a real compiled boundary record
but not a discovered arbitrary task or an executing Linux call. The control
releases it. A completed zero scan is then invalidated by another begin/complete
pair in that slot; publication returns `ESTALE` rather than using stale zero.

The test prepares a deliberately wrong second predecessor while both cells are
absent. Publication changes the first cell, refuses the second, and reverses the
first cell's complete owner/target/registration tuple back to zero. Another eight
late entries refuse. Correct preparation plus a fresh absent scan publishes
both typed entries with a new identity. All source bytes match the state after
completed old calls; six later min/max calls per trial use that retained state.
The test resets only delay flags, never source objects or an old inventory.

## Runs and diagnostic correction

All raw paths below are untracked under `results/`. Commands, exact inputs,
compiler outputs, generated C/IR, BTF/type reports, objects, states, timings,
serial output and verifier logs are compressed and retained. Native then eBPF
boot separately in four-vCPU KVM guests on the pinned L1 image.

| Raw run | Evidence |
| --- | --- |
| `rt-reactivation-20261012-01/` | Original runtime, both guests: one removal; one prepared reactivation unavailable with `EINVAL`; five observations, four completed Linux calls and eight denied entries. |
| `rt-reactivation-20261012-02/` | Native-only diagnostic failure: all eight reactivations complete, but the controller reports eight unknown target handles from the test fault described below. Exit 10 stops the runner before a compiled guest. |
| `rt-reactivation-20261012-03/` | Both guests: eight removals/reactivations, eight all-version holder refusals, eight changed-zero refusals, eight partial entry rollbacks, 57 complete observations, 171 object rows, 80 Linux calls and 128 denied entries. |
| `rt-reactivation-20261012-04/` | Grown-layout rollback, both guests: sixteen cancellations, eight unavailable inverses, eight validation aborts, eight later publications, 97 observations, 112 calls and 256 denied entries; no unsafe reopening. |
| `rt-reactivation-20261012-05/` | Host restoration failure after the old compiler/source directory was compacted into an outer archive. No guest ran. |
| `rt-reactivation-20261012-06/` | Migration-runtime handover, both guests: eight runtime publications, twelve migration cancellations, 81 observations, 104 calls and 128 denied entries. |

The first repaired attempt's fault used the existing XOR-one corruption on an
empty target. That produces integer 1, which the observer correctly rejects as
an unknown executable handle; its diagnostic failure count grows once per trial.
The runtime itself rolls back and reactivates in every native trial. The fixture
now uses a known export as the deliberately wrong predecessor when the real cell
is empty. The mismatch still causes a partial publication and reversal; the
observer can represent the fault using actual loaded/native handles. Nonempty
predecessor faults retain their earlier XOR-one behavior. No product protocol
or verifier check was weakened to fix this test.

Run 05 exposed the archive format change: the restore helper understood an
unpacked RT run's `compiler-record.json.gz` plus `work.tar.gz`, and WK's original
archive format, but not an RT outer archive containing both. The orchestration
helper now reads the RT metadata in place, streams its nested work archive and
restores only the required compiler libraries. The selected source is read as
one small retained member. It extracts no whole work tree, canonical IR, BTF or
image. Run 06 exercises this compacted default input and completes handover.

The successful runs have zero native/eBPF table differences and zero unexpected
failures. Run 01 expects unavailability; its zero diagnostic failures are not a
reactivation success. Run 02's source/diagnostic outputs remain separately cited
and extracted, with no compiled execution claim.

## Admission and timing

The unchanged L1 image is Linux 7.1.8:
`.build/u-cpu-image-172/fixture-free-image/arch/x86/boot/bzImage`, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
LLVM 18.1.3 and the restored 23-stage project pipeline compile only this selected
source/runtime closure. The pinned verifier includes the approved generic memory
and global-argument checks at its unchanged **1,000,000** instruction limit.
No kernel change, whole-image batch, canonical IR/BTF/image copy, private
verifier/JIT or bytecode rewrite ran.

Run 03 admits the worker at **5,760** processed instructions and manager at
**10,742**. The loaded worker has 1,569 BPF instructions, 6,940 JIT bytes and
20 functions. All four handover roots admit; the key CSV retains those counts
and their actual limits. Ordinary component calls gain no drain lookup or
reactivation counter; only cold inspection/publication changes.

| Run 03 activation invocation, eight samples, ns | Native | eBPF |
| --- | --- | --- |
| Min / median / max | 110 / 170 / 330 | 380 / 395 / 460 |

This interval includes entry/effect publication after preparation and inspection,
excluding diagnostic reads/reporting. Compiled timing includes one BPF test-run
syscall; native timing calls C inside its separate guest. It does not include
loading new code or source-state migration. Eight samples provide no worst-case
bound; ordinary-call performance was not remeasured.

The native oracle uses unmodified original Linux functions and the native-only
named-field adapter; the BPF graph contains no adapter or native fallback.
These are Linux functions in a test process, not native TCP/RxRPC services;
canonical NET=n omits those callers.

## Evidence and remaining scope

[README](README.md) gives reproduction. Committed extracts are
[key data](reactivation.csv), [drain and entry states](reactivation-scans.csv),
[timings](reactivation-timings.csv), [before objects](reactivation-before-cases.csv),
[before storage](reactivation-before-storage.csv),
[repaired objects](reactivation-fixed-cases.csv) and
[repaired storage](reactivation-fixed-storage.csv), each below 1 MB.
The extractor compares full normalized native/eBPF state, transaction, scan and
verdict tables and independently checks source-state retention, cross-version
pending blockage, changed-zero refusal, restored absent cells and later entry use.

This closes reactivation for the known three-object, three-slot private domain
with already admitted compatible entries. General layout/object/reference
integration, independent after-removal code loading/patching, source registration
idioms and queued/rearming effects, live runtime-layout migration and executable
reference retirement remain open. These finite schedules are bounded evidence
for the new lifecycle transition, not a complete switching proof.
