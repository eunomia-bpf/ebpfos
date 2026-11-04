# Exact-address compatibility across concurrent process versions

Three final, separately booted KVM guests pass **936 checks**, including
**18 simultaneous claim-and-transfer rounds** on one actual `mm_struct`.
Two independent process groups select unchanged-source O0/O2 and two different
mmap hint policies through the existing task-entry framework. The observation
arm records **130 expected /130 actual compiled calls** and all eight final
loaded graph instances disappear after their owners release them.
[Summary](../../../archive/experiments/rt-live/shared-mm/conflict-data/summary.csv), [routing](../../../archive/experiments/rt-live/shared-mm/conflict-data/routing.csv),
[individual checks](../../../archive/experiments/rt-live/shared-mm/conflict-data/checks.csv).

The next shared-state experiment found and repaired a real compatibility gap:
both hint algorithms preserved `MAP_FIXED` but transformed
`MAP_FIXED_NOREPLACE` addresses. Linux treats the latter as an exact address,
adds `MAP_FIXED` internally and preserves alignment and collision failures.
The old placement fixture explicitly expected NOREPLACE alignment and applied
the same transformation in its userspace oracle. It established that changed
policy behavior, not preservation of Linux's exact-address domain.

The new oracle leaves both exact-address flags untouched before calling the
separately booted original Linux. A diagnostic compiled guest with the old
objects has **11 failed rows**: five unaligned requests allocate instead of
returning `EINVAL`; six joint claim checks fail because the policies choose
different addresses for the same exact interval. Both groups exit nonzero;
the controller summary is13, including those two exits. Unexpected successful
allocations are explicitly reaped, without rollback credit.
[Retained failures](../../../archive/experiments/rt-live/shared-mm/conflict-data/before-failures.csv),
[all attempts](../../../archive/experiments/rt-live/shared-mm/conflict-data/attempts.csv). The first host attempt missed the
frozen source tree's replay-directory dependency and made no KVM call; the
corrected dependency link precedes all four boots.

The common correction in both scalar policies widens the existing flag mask
from `0x10` to `0x100010`. Exact requests retain the input address; ordinary
hints still use page rounding or next-power-of-two size alignment. Both bodies
are recomposed from the retained original `__x64_sys_mmap` IR with the existing
LLVM effect-shape checker, then loaded by the real L1 verifier. No verifier,
kernel, KOperation, budget, task selector or ordinary method code is added.
The runner now recomposes current policies instead of silently reusing the
old archived bodies. The earlier placement fixture's expectations are corrected.

For every final phase, both leaders start actual mmap calls at a shared
barrier, without a userspace lock around those calls. They request one common,
page-aligned but deliberately non-size-aligned interval. Exactly one succeeds
and the other returns `EEXIST`. Both read the winner's mapping. The loser then
removes that mapping, observes `ENOMEM` when protecting the absent interval,
remaps the same interval and publishes a new word. The original winner reads
that word and releases the new mapping. Thus committed VMAs belong to the
common mm, rather than being private to the selected version. The winner is
nondeterministic: extraction checks the joint outcome rather than comparing
which group won against another guest. Deterministic rows match the native
oracle. Across the three guests,36 unaligned refusals,36 peer collision
refusals,36 competing claims,36 cross-version removals and18 remaps pass.
[Per-round outcomes](../../../archive/experiments/rt-live/shared-mm/conflict-data/conflicts.csv).

The preceding peer read/split/restore checks, retained mappings through view
switches,36 fork inheritances and three actual pidfd descriptor transfers
remain exercised. [Groups](../../../archive/experiments/rt-live/shared-mm/conflict-data/groups.csv),
[admission](../../../archive/experiments/rt-live/shared-mm/conflict-data/admission.csv), [release](../../../archive/experiments/rt-live/shared-mm/conflict-data/released.csv).
[Compatibility obligations](../../../archive/experiments/rt-live/shared-mm/conflict-data/compatibility.csv) distinguish
representation, synchronization/lock order, ownership/lifetimes, callbacks,
in-flight calls, migration and rollback. Existing native mmap locking and
state transitions enforce this bounded result; the pure-policy checker does
not prove the native semantic domain or arbitrary interleavings.

No new timing study ran. Actual BPF bodies retain28/55 instructions; each
changes only the immediate of its existing AND instruction. Loaded root JITs
retain96/125 instructions and grow three bytes each because that immediate
needs a wider encoding. Same-source O0/O2 BPF sections are byte-identical.
[JIT instructions](../../../archive/experiments/rt-live/shared-mm/conflict-data/jit-instructions.csv),
[counts](../../../archive/experiments/rt-live/shared-mm/conflict-data/jit-counts.csv), [BPF sections](../../../archive/experiments/rt-live/shared-mm/conflict-data/code.csv).
The task-entry table load and indirect call remain; zero total call overhead
is not established. Previous workload samples are historical, not fresh costs
for these two changed bodies.

This advances acceptance PoC6 on actual shared VMA state. The algorithms are
still manually proposed hint algorithms over Linux's original allocator, not
two replacement allocators or an autonomous agent-evolution result. Scheduler
policy replacement, arbitrary worker/IRQ propagation, general invariant
inference, complete compiled runtime and automatic layout-user discovery remain
open. Layout is unchanged; restoration changes future selection and does not
undo published mmap effects. PoC5's separate joint state/effect recovery result
is not enlarged by this experiment. Whole-image in-place coverage remains2,230
at the start of this step; these versions add no unique-function coverage.

Raw: `results/rt-mm-conflicts-20261017-01/{before,after}/kvm/`.
All four boots use4 vCPUs/2GiB with TSC selected and read back.
[Actual image hashes and Linux versions](../../../archive/experiments/rt-live/shared-mm/conflict-data/images.csv) distinguish
the original native oracle and existing task-entry substrate. LLVM18.1.3 BPF,
existing L1 extensions and the inherited2,048-subprogram ceiling are unchanged;
processed-instruction limit remains1,000,000. This is not upstream-stock
whole-kernel admission. [Checked replay archives](../../../archive/experiments/rt-live/shared-mm/conflict-data/archives.csv)
retain actual objects, original/fixed source snapshots, LLVM obligations,
controllers/managers, build logs, commands and all four guest observations;
the preceding placement/task-view replay archives, SDK and execution images
remain shared inputs. Completed raw/build copies retire only after these
extracts and analysis are pushed. Two RT build roots remain under3GiB each.

After `54d3c8043` was pushed, [retirement](../../../archive/experiments/rt-live/shared-mm/conflict-data/retirement.csv) removed 1,647 completed files / 28,450,816 allocated bytes across three owned paths: both raw arms and their build/source tree. Those raw directory citations are now historical. Both exact archives and all 6,690 current canonical object/authority/final-IR references remain hash-identical; no live reader referenced the removed paths. The compact observation archive reproduces all 10 functional CSVs byte-for-byte after extraction. [Readback](../../../archive/experiments/rt-live/shared-mm/conflict-data/retirement-checks.csv). Two reusable RT roots remain; the separate bounded arrival batch is active.
