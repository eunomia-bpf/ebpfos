# Different per-process mmap policies over the same VMA tree

Two process groups now use four verified versions of `__x64_sys_mmap` over
**one actual `mm_struct`**, with separate descriptor tables. Three final KVM
boots pass **792 checked observations, zero failures**. The observation arm
records **217 expected /217 actual compiled calls**, including fork children.
All eight loaded graph instances disappear after their final owners release.
This advances acceptance [PoC #6](../../../docs/poc-review-2026-10-17.md#Gaps-and-the-next-experiments);
it does not complete its asynchronous-context requirements or PoC #5.
Whole-image coverage remains **2,155 linked in place** from the separate
[arrival measurement](../image-intake-analysis.md); these are versions of an
already counted function.

## What shares state and what changes

The existing generic task-entry service selects each leader's immutable view
at its own native `bpf` syscall boundary. Both leaders are created with
`clone(CLONE_VM | SIGCHLD)`: they have different PIDs/process-group IDs and
independent descriptor tables, but share page tables and the native VMA tree.
Each reads an address mapped by the other, then protects and restores an
interior page of that peer-created mapping. This exercises real native VMA
splitting/merging on the common tree. This differs from the previous
[placement demonstration](../placement/analysis.md), whose groups had separate
VMA trees and only shared backing pages.

Phase0 uses native/native; phase1 uses unchanged-source O0/O2; phase2 uses
page-rounded/size-segregated hints; phase3 native/segregated; phase4 swaps the
two policies; phase5 restores native/native. Both leaders synchronize after
selection and before releasing each phase's mappings. Retained mappings are
read again after the next selection. Concurrent allocation calls use separate
address ranges and separate written words; the test does not assume conflicting
writes to one word commute. Different hint algorithms actually produce different
addresses at matching low hint offsets and lengths. Their high group/phase bits
keep the ranges separate.

The four exact objects are reused from the pushed task-view and placement
replays. The O0/O2 pair derives from the original unmodified source IR; the two
changed policies are manually proposed pure scalar algorithms composed by the
existing generic LLVM checker. They do not replace the native allocator
algorithm or establish autonomous agent evolution. Original mmap validation,
locking, VMA ownership and failure behavior remain the native stateful boundary.
No new per-function configuration, kernel, verifier, instruction budget, JIT,
KOperation or call-path selector is added. The existing task-entry dispatch
still adds its table-pointer load/indexed indirect call; this is not a claim of
zero total entry cost.

## Observed ownership and compatibility

[The compatibility obligations](data/compatibility.csv) carry representation,
synchronization/lock order, ownership/lifetimes, callbacks, in-flight calls,
migration and rollback separately. The earlier compiler checks exclude policy
memory, pointers, callbacks, locks, atomics, loops and undefined operations.
The unchanged syscall boundary validates proposed address hints. Runtime checks
and the real kernel protect their stated properties; they do not constitute an
automatic proof of arbitrary mixed-version allocator invariants.

Across the three final guests, **36 peer-address reads and 36 peer-VMA
split/restore observations** pass. Every phase forks once in each group: all
**36 children** close their producer view descriptors, inherit their creator's
selected graph and call the real mmap entry successfully. The leaders' old
mappings remain valid through selection and restoration. Invalid offset calls
keep `EINVAL`; rejected view selections keep `EBADF` and the prior selection.
The exact compiled call counts include these negative mmap calls and fork
children, rather than inferring execution from a successful load.

Group1 closes its inherited backing descriptor, then acquires a new reference
to group0's actual file through `pidfd_open`/`pidfd_getfd`. All three transfers
succeed before mappings are exercised. The separately booted native oracle
executes the same stimulus, applying the proposed pure hint calculation in
userspace before original Linux. All deterministic functional rows match it.
Dynamic PIDs, graph IDs and elapsed samples are excluded from that equality.
[Checks](data/checks.csv), [groups](data/groups.csv),
[actual routing](data/routing.csv), [admission](data/admission.csv) and
[graph release](data/released.csv) retain individual outcomes.

Kernel-worker and interrupt entry selection remains outside this syscall-root
closure; no asynchronous execution or inherited worker policy is credited.
Layouts stay unchanged. Restoration changes future selection while preserving
committed mappings; it does not undo externally visible mmap effects. Joint
state/effect rollback over two layout versions, complete producer/descendant
closure, a scheduler-policy algorithm replacement and general shared-state
compatibility remain open. This is a bounded common-mm compatibility result
for pure hint policies that reuse Linux's original state transitions.

## Automatic cost sample and diagnostics

Only the native-cost and compiled-cost arms contribute
[cost samples](data/cost-samples.csv). Each interval contains16 mmap+munmap
iterations and the userspace loop. The native interval also computes the pure
policy in userspace; the compiled interval computes it inside the selected
entry. There are only one to three batches for each compiled version, with
unpaired evolving VMA state on a shared host: the maximum is reported as a
sample maximum, not a statistically supported per-call p99. The observation
arm's probe-instrumented intervals receive no cost credit.

| Version | Original-native policy oracle median /maximum, ns | Compiled median /maximum, ns |
|---|---:|---:|
| Unchanged source O0 |1851.25 /1851.25|2203.1875 /2203.1875|
| Unchanged source O2 |1836.25 /1836.25|1943.75 /1943.75|
| Page rounding |1813.5 /1833.1875|2113.5 /2248.8125|
| Size segregation |1935 /2255.6875|1742.5625 /2206.875|

These are syscall/allocation workload averages, not isolated binding overhead,
causal compiler cost or a speedup conclusion. [All scopes and counts](data/costs.csv).

The first controller build missed `sys/syscall.h` and refused before boot.
The next three boots exited during setup; the image's disabled socket syscall
returns `ENOSYS` (38), so SCM_RIGHTS transport is unavailable. The passing
fixture uses real pidfd reference transfer instead. Three subsequent boots
passed the functional workload but produced zero elapsed intervals: this image
has `CONFIG_POSIX_TIMERS=n`: its minimal `clock_gettime` syscall rejects `CLOCK_MONOTONIC_RAW`, although it supports `CLOCK_MONOTONIC`.
Those measurements are invalid and excluded. The final fixture resolves the
immutable `__vdso_clock_gettime` once before cloning, checks its result, and
uses that function from the workers. No shared libc state or errno is used
after clone. The extractor now refuses zero elapsed samples; it also refuses
a missing observed call. [Attempts](data/attempts.csv),
[actual setup refusal](data/setup.csv), [extractor controls](data/extractor-controls.csv).
No failed build/boot is relabeled success.

Final raw: `results/rt-shared-mm-20261017-01/validated/kvm/`; diagnostic raw:
`run1/kvm/` and `run2/kvm/` under that same root. Each final boot is4-vCPU/2GiB
KVM, with TSC selected and read back. [Exact images](data/images.csv) distinguish
the separate original-native oracle from the task-entry substrate. Actual
retained L1 Linux7.1.8/verifier extensions and inherited2,048-subprogram ceiling
are unchanged; the stock processed-instruction limit stays1,000,000. BPF bodies
are LLVM18.1.3 output, not upstream-stock whole-kernel admission.

The checked `replay-inputs.zip` retains the actual controller, stimulus, four
objects, authority, manager/probes, source and recipe; `diagnostic-sources.zip`
retains the pre-clock-fix source/binary. The two preceding replay archives
supply the original object/checked-policy provenance and retained images/SDK
remain dependencies. [Inputs](data/inputs.csv), [archives](data/archives.csv).
Completed owned scratch and raw copies are eligible for removal only after
this analysis and its small CSVs are pushed. Two RT build roots remain.

After `2a951eb69` and these CSVs were pushed, RT retired 313 files /22536192 allocated bytes across four owned paths: the shared-mm build leaf and all nine raw guest export trees. Those raw citations are now historical. Compact exact input/controller replays, diagnostic sources, committed extracts, both images and the active bounded arrival run remain. No process referenced a retired path. Two reusable RT build roots remain. [Removal inventory](data/retirement.csv).

A separate native KVM [interface probe](data/clock-interfaces.csv) records the exact distinction: raw `CLOCK_MONOTONIC` succeeds; raw `CLOCK_MONOTONIC_RAW` returns `EINVAL`(22) and leaves the sentinel output untouched; libc/vDSO reads succeed for both. This corrects the earlier wording that called the raw syscall unavailable: the rejection is clock-specific, not an absent syscall. Raw: `results/rt-shared-mm-20261017-01/clock-probe/native/`. The [compact probe replay](data/clock-probe-archive.csv) retains source, executable, actual commands, native image identity and outputs. This is one configuration diagnostic boot, separate from the nine workload boots and with no added performance claim.

After `43be99590` and arrival `a013cad20` were pushed, the separate clock-probe raw/build copies were retired with the [arrival cleanup](../../../archive/experiments/rt-live/image-intake-data/batch-11/retirement.csv). Its compact exact probe replay and all clock-interface CSVs remain; the clock-probe raw citation is now historical.
