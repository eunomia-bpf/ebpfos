# Task-owned code outlives its creator, without producer descriptors

Three final separate KVM guests pass **45 functional checks and18 graph
lifecycle checks**, with zero failures. Two independent process groups use
page-rounded and size-segregated verified `__x64_sys_mmap` versions on one
actual `mm_struct`. A fork descendant uses its inherited version after its
creator exits and every producer view descriptor has closed. The observation
arm records **four expected /four actual compiled calls** from three PIDs.
[Checks](../../../archive/experiments/rt-live/shared-mm/lease-data/checks.csv), [leases](../../../archive/experiments/rt-live/shared-mm/lease-data/leases.csv),
[routing](../../../archive/experiments/rt-live/shared-mm/lease-data/routing.csv), [summary](../../../archive/experiments/rt-live/shared-mm/lease-data/summary.csv).

The preceding fork fixture kept producer view descriptors in the controller.
It demonstrated inherited execution, but those independent references also
kept every graph alive. This follow-up separates those ownership roles. Each
CLONE_VM leader selects its own view, closes all four view descriptors and
uses close_range to drop every inherited observer/program/other-manager fd.
Only its own selection request transport and backing descriptor remain. The
controller closes its producer views and backing file too. The two unused
unchanged-source graphs disappear; the two selected policy graphs stay live.
No program-count, fd-count or successful load substitutes for these actual
program-ID lookup observations. ID disappearance does not establish the timing
of RCU-delayed physical code-page reclamation.

Group0 makes a shared file VMA and forks. The controller is a subreaper, waits
for the group0 leader to exit, then allows its descendant to call real mmap
through the inherited selected version. That child has its own forked mm and
still belongs to the original process group. It then closes its backing fd
and exits. Only after its final exit does its policy graph disappear, while
group1's different selected graph remains live. Group1 subsequently reads and
protects/restores an interior page of group0's original VMA, calls its own
compiled mmap version again and removes both original mappings from the
common mm. It restores future selection to native, exits, and its graph also
disappears. These committed mappings belong to the mm and remain usable after
the creating task/code graph retires. [Groups](../../../archive/experiments/rt-live/shared-mm/lease-data/groups.csv),
[obligations](../../../archive/experiments/rt-live/shared-mm/lease-data/compatibility.csv).

The controller never holds an object lock across ordinary mmap calls. Cold
stage rendezvous enforces this finite lifetime schedule; it does not prove
all possible mixed-version interleavings. The root controller also shares the
CLONE_VM mm, so the experiment is not claiming an mm survives without owners.
Both hint policies retain Linux's existing native allocator, synchronization,
validation, file references and VMA transitions. The two proposed algorithms
are not replacement allocators or a new scheduler policy.

## Probe ownership and honest retirement

The uninstrumented compiled arm establishes task-only retention. The observed
arm attaches only to the two selected versions. Each fentry link *and its
loaded observer object* is destroyed before the corresponding disappearance
check: observers themselves retain attachment targets. Both groups close
inherited copies of these descriptors before signaling readiness. The counts
map alone is retained to extract calls. Thus a producer/probe reference cannot
masquerade as a surviving task's lease in the final disappearance check.
No timing samples are collected. The existing task-entry table-pointer load
and indexed indirect call remain; this is not zero total call overhead.

The first three boots had the same45 successful functional rows and18 lookup
outcomes, but interpreted any failed program lookup as absence. Inspection
identified that a lookup error other than ENOENT could then receive false
retirement credit. Those boots remain diagnostic only. The final controller
returns unknown lookup errors as negative values and accepts absence only for
ENOENT, then all three arms are freshly booted. This is a readback correction,
not a kernel lifetime repair. Exact initial and final binaries, sources and
receipts remain in separate checked archives. Host archive preparation also
encountered path/section-selection diagnostics; they are not compiler
or verifier failures and create no execution credit.

## Admission, source and scope

All four versions freshly load through the actual L1 verifier in each compiled
guest. The original unmodified Linux-derived O0/O2 bodies are retained; the two
hint algorithms are recomposed by the existing generic LLVM pure-policy
checker. All eight executable sections are byte-identical to the preceding
fixed shared-mm experiment. Its MAP_FIXED_NOREPLACE correction is retained.
[Admission](../../../archive/experiments/rt-live/shared-mm/lease-data/admission.csv), [code](../../../archive/experiments/rt-live/shared-mm/lease-data/code.csv).
No kernel, verifier, JIT, budget, KOperation, ordinary-entry selector or runtime
ownership implementation changes. The runner accepts a diagnostic controller
and stimulus source, reusing the same source compilation and guest transport.
The existing shared-mm controller's default main remains unchanged.

This advances acceptance PoC6's ownership/lifetime and fork obligations on
real shared VMA state. Kernel workers, interrupt propagation, general invariant
inference, different stateful allocator/scheduler algorithms, automatic agent
evolution and complete compiled-runtime ownership remain open. No layout
changes occur; selection restoration does not undo committed mmap effects.
PoC5's joint layout/effect rollback is not enlarged. Whole-image coverage stays
2,284 at this step's start; these are versions of one already counted function.
A separate32-offer bounded arrival cut is in progress, including the corrected
mutex ready artifact; its counts are reported only after its own KVM receipts.

Raw final run: `results/rt-mm-leases-20261017-01/checked/kvm/`; first readback
diagnostics: `results/rt-mm-leases-20261017-01/kvm/`. All six boots use4 vCPUs,
2GiB and TSC selected/read back before and after. Native Linux boots separately
from the existing task-entry-substrate image. [Actual image hashes and kernel
versions](lease-data/images.csv) identify those execution images; the later
repository kernel gitlink is not execution provenance. LLVM18.1.3, inherited
2,048-subprogram ceiling and1,000,000 processed-instruction limit stay unchanged;
this is not upstream-stock whole-kernel admission.

[Replay archives](../../../archive/experiments/rt-live/shared-mm/lease-data/archives.csv) retain actual compiler include
dependencies, source/IR/obligation tables, objects, probes, controllers, commands,
build logs and all six actual guest observations. Every archive passes full
CRC readback. Shared SDK, images and preceding source archives remain retained
dependencies. Completed scratch/raw copies retire only after this analysis
and extracts are pushed; two reusable RT roots remain below3GiB.

After `770aa7d72` was pushed, [retirement](../../../archive/experiments/rt-live/shared-mm/lease-data/retirement.csv) removed 230 completed files / 15,360,000 allocated bytes across four owned build/raw paths. Raw directory citations above are now historical. All6,855 current canonical references, both manifests, both image pairs and four exact replay archives remain hash-identical. Seven functional CSVs reproduce byte-for-byte from extracted final observations. [Readback](../../../archive/experiments/rt-live/shared-mm/lease-data/retirement-checks.csv). No live reader referenced the removed paths;no foreign path was removed. Two reusable RT roots remain below3GiB,with the independent bounded arrival run still active.
