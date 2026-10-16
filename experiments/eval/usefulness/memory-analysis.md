# Live evolution of an ordinary memory-management function

An agent-proposed merge policy in `is_mergeable_anon_vma` reduces repeated
protection-change work in the first completed native/compiled KVM pair.
This is ordinary memory-management code with no existing extension hook.
The function was already in RT's linked set; the experiment loads and
switches the changed version at that same entry, through normal Linux
callers. The scheduler is excluded from this usefulness experiment.

Raw evidence: `results/ev-eval-20261016-04/` (unsuccessful equality fast path)
and `results/ev-eval-20261016-05/` (merge policy). This initial report covers
only the four completed arms in [the completion extract](memory-completions.csv).
Independent repetitions are running and are not credited before completion.

The proposed [C change](defer-merge.patch) defers merging when the two
anonymous-memory records are equal and non-NULL. Returning false retains
separate VMAs; all original checks remain on other paths. This trades VMA
count for avoiding repeated split/merge work. It is a workload-specific
policy, not a recommendation for general deployment. In particular, more
VMAs consume metadata and can reach the process mapping limit earlier.

The evaluation's [C++ LLVM revision](merge_fast.cpp) inserts that condition
in the retained lowered body and preserves its root metadata, argument
contracts, type layouts, source field permissions, original memory reads,
and original branches. It implements the supplied C diff; it does not claim
a fresh full Linux C-to-eBPF build of the modified tree. Product compiler,
kernel, verifier and JIT are unchanged. New code is verified before the
runtime publishes its address. This evaluation transformation is not a
per-function rule added to the product compiler.

[The userspace workload](memory_mappings.c) maps five pages with inaccessible
outer pages, faults the three inner pages, and performs 200,000 pairs of
`mprotect(PROT_READ)` / `mprotect(PROT_READ|PROT_WRITE)` on the middle page.
Every iteration checks all three stored values. Afterwards a fork child
repeats 1,000 pairs, writes its private page, and exits; the parent checks
copy-on-write isolation and repeats 1,000 pairs. No selected kernel entry
is invoked directly. `/proc/self/maps` counts the VMAs covering the inner
region before and after timed work.

In the first policy guest, the median of four samples per version is
2,492.50 ns per pair unchanged and 903.02 ns changed: **63.77% less time**.
The separate native guest is 2,295.26 ns. Whole benchmark commands,
including process startup and the fork/COW checks, take median
519.20 ms unchanged and 183.95 ms changed (64.57% less). The mapped region
has one VMA before either workload; afterwards it has one unchanged and
three under the new policy. [Benefit](memory-benefit.csv),
[all workload samples and VMA counts](memory-workloads.csv).

Two hundred entries are installed together. Alternating version order is
1,2,2,1,1,2,2,1. Twelve switches occur while a separate memory/BusyBox
workload and userspace heartbeat run. Initial loaded-switch median is
12.74 ms for the entire 200-entry set; this includes request update,
publication and response readback, not just instruction patching.
[Switch requests](memory-switches.csv), [heartbeat gaps](memory-disruption.csv).
The controller checks the live JIT target and the restored original bytes.
A faulty version of this same memory function, containing an immediate
scalar-address read, is rejected with `invalid mem access 'scalar'` before
publication. Stale updates reject and forced workload termination restores
native entries; the recovery BusyBox workload passes. This is binding
rollback, not reversal of completed memory-management effects.
[Safety and functional checks](memory-checks.csv).

The real verifier processes 137 instructions for the unchanged object and
175 for the policy object, both under the unchanged 1,000,000 budget. The
root JIT code grows from 380 to 435 bytes; benefit comes from the different
merge decision and less surrounding kernel work, not smaller code.
[Root code](memory-code.csv), [cold load timing](memory-loads.csv).

The earlier equality-only change preserves merge decisions and shows no
benefit: median pair time increases 2.84% in its one guest. It is retained,
not presented as a successful improvement. Its first transform refused an
ambiguous comparison; restricting the match to the common defining block
produced the intended revision. A later observation-controller build failed
before any guest because a stats dump was inserted in the wrong helper;
the corrected controller passes the policy pair. All failed build logs
remain in raw. [Attempt extract](memory-attempts.csv).

All guests use the same Linux 7.1.8 #6 image, Clang/LLD 18.1.3, four vCPUs,
2 GiB and actual TSC readbacks. [Identity extract](memory-identity.csv).
This remains partially replaced native Linux on the borrowed image with
its historical 2,048-subprogram cap (upstream 256). It is not a booted
all-eBPF kernel, a whole-subsystem result or evidence of upstream-budget
whole-image admission. The single-pair result needs repetitions,
identical-code controls and separate source observations before a robust
benefit claim. No BusyBox speedup or universal allocation-policy improvement
is inferred. No whole-image batch is run.
