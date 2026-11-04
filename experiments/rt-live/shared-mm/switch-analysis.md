# Live per-process switches of a two-export memory component

Three separately booted native/compiled KVM guests pass **972 functional
checks**, including **18 concurrent exact-address claim/transfer rounds**.
The observed guest records **248 expected/248 actual compiled calls:136 mmap
and112 munmap**. Both process groups change entire immutable two-export
views while sharing one actual mm/VMA tree. All16 graph instances loaded in
the two compiled guests disappear after their tasks,producer views and
observer objects release them. [Summary](../../../archive/experiments/rt-live/shared-mm/switch-data/summary.csv),
[routing](../../../archive/experiments/rt-live/shared-mm/switch-data/routing.csv), [checks](../../../archive/experiments/rt-live/shared-mm/switch-data/checks.csv).

The general [shared-memory controller](demo.cpp) now uses the same
[generic component loader](../task_components.h) as the preceding lifetime
experiment. Prepared export metadata replaces the remaining hardcoded mmap
load/BTF/address/observer loop. Actual symbol names and signatures resolve
at cold preparation;the existing kernel checks every root. The stimulus
still explicitly exercises memory operations;this is not automatic workload
generation for arbitrary kernel components. [Admissions](../../../archive/experiments/rt-live/shared-mm/switch-data/admission.csv).

Across six phases,the groups select native/native,unchanged-source O0/O2,
page-rounded/size-aligned hints,native/size-aligned hints,the opposite
size-aligned/page-rounded pair,and native/native. Each phase keeps the prior
committed mapping until after selecting the new version,checks its word,
and removes it through the newly selected munmap export. Each group reads
and splits/restores its peer's VMA. They race to claim one exact interval;
one wins and the other receives EEXIST. The loser removes and remaps the
winner's VMA;the original winner reads that new mapping and removes it.
The native oracle performs the same hint algorithms in userspace before
calling the original Linux. Deterministic rows match;claim winners are
nondeterministic and checked by their joint outcome.
[Transitions](../../../archive/experiments/rt-live/shared-mm/switch-data/transitions.csv), [conflicts](../../../archive/experiments/rt-live/shared-mm/switch-data/conflicts.csv).

The existing invalid-descriptor control returns EBADF for all24 actual
compiled-guest selection attempts. The new stimulus immediately calls
mmap and munmap before the next selection,so a later successful switch
cannot mask a partially changed selection. All36 post-request mapping/unmap
rows (including12 native oracle rows) pass. Metadata-derived function slots
produce exact per-PID/per-version/per-export observer totals. Eight other
controls invalidate the second export during preparation;all refuse with
EPROTOTYPE after a valid first export. This prevents partial construction;
it is distinct from restoration of a previously selected view.
[Preparation refusals](../../../archive/experiments/rt-live/shared-mm/switch-data/view-refusals.csv).

There is **no new per-call instruction,lock or selector lookup**. This change
reuses the existing cold task selector and immutable syscall table. Existing
per-task table-pointer loading and indexed indirect dispatch remain;zero
total call overhead is not established. All16 BPF executable section records
for four mmap/munmap pairs are byte-identical to the preceding component
experiment. **Zero new timing samples** were collected.
[Code comparison](../../../archive/experiments/rt-live/shared-mm/switch-data/code.csv).

A fresh single-export native/compiled triplet through this same generic
controller passes972 checks with137 actual compiled mmap calls and eight
graph instances released. The prior conflict archive also reproduces all
ten published functional tables byte-for-byte.
[Fresh single-export extracts](../../../archive/experiments/rt-live/shared-mm/switch-data/single/summary.csv),
[regressions](../../../archive/experiments/rt-live/shared-mm/switch-data/regression.csv). All six new guests have zero failures;
counts from the two-export and single-export triplets remain separate.

[Compatibility obligations](../../../archive/experiments/rt-live/shared-mm/switch-data/compatibility.csv) explicitly separate
representation,synchronization/lock order,ownership/lifetimes,callbacks,
in-flight calls,migration/rollback and algorithmic differences. The two
algorithms remain manually proposed hint policies over the same original
Linux allocator and locking,not two stateful allocators. Native shared-state
invariants and finite schedules are exercised;general compatibility inference
and arbitrary interleaving proofs remain open. Selected calls are complete
at each user-entry selection. Sleeping selected frames,kernel workers/IRQ,
arbitrary internal-function routing,scheduler policy replacement and an
entirely compiled runtime remain open. Restoration changes future calls and
preserves committed mmap effects;it does not roll those effects back or
extend PoC5's separate aliased-object layout/effect recovery result.

Whole-image linked-in-place remains **2,331 together** at this step's start.
These are versions of two already counted functions. A separate bounded
19-offer arrival cut is in progress;it is not a whole-image compiler or
admission batch and has its own execution report.

Raw: `results/rt-mm-component-switch-20261017-01/{kvm,single/kvm}/`.
All six boots use4 vCPUs/2GiB,TSC selected and read back before/after.
[Actual image hashes and Linux versions](../../../archive/experiments/rt-live/shared-mm/switch-data/images.csv),
[single-export images](../../../archive/experiments/rt-live/shared-mm/switch-data/single/images.csv) identify the existing
task-entry L1 image and separately booted original native oracle. The later
repository kernel gitlink is not the execution identity. LLVM18.1.3,
existing L1 rules,the inherited2,048-subprogram ceiling and1,000,000 processed
instruction budget stay unchanged. No kernel,verifier,JIT,KOperation or
ordinary dispatch change;this is not upstream-stock whole-kernel admission.

[Exact input and observation archives](../../../archive/experiments/rt-live/shared-mm/switch-data/archives.csv) retain the
actual frozen source tree,original/policy IR,checked scalar-policy obligations,
all eight objects,controllers/probes,prepared metadata,commands/build logs,
final extractor and six complete guest observations. Both pass full CRC
readback. Shared SDK,execution images and earlier source replay archives
remain inputs. Completed scratch and raw copies retire after this analysis
and CSVs are pushed;two RT build roots stay below3GiB.

After `1e3fad54b` was pushed,[retirement](../../../archive/experiments/rt-live/shared-mm/switch-data/retirement.csv) removed 381 completed files /9,302,016 allocated bytes across three owned build/raw paths. Raw directory citations above are historical. All7,005 baseline/repair/active-arrival canonical references,three manifests,both image pairs and both exact archives remain hash-identical. The compact observations reproduce21 functional CSVs byte-for-byte. [Readback](../../../archive/experiments/rt-live/shared-mm/switch-data/retirement-checks.csv). No live reader or foreign path was removed;two reusable RT roots remain below3GiB while the bounded arrival run continues.
