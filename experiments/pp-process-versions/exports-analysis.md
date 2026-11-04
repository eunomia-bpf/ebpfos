# Resolve process-view exports before binding object operations, 2026-10-16

Process views now resolve a requested native function once during object
preparation, independently of export order. Kernel `61acb139b` is pushed first.
The consumer retains the immutable view's file lease and installs the resolved
address in the existing operations slot. Missing and duplicate exports refuse
before replacing any old binding. No lookup or reference operation is added
to policy calls. [Controls](../../archive/experiments/pp-process-versions/exports-data/export-controls.csv),
[tables](../../archive/experiments/pp-process-versions/exports-data/export-tables.csv).

The before-image KVM reproduces the positional assumption across all five
consumers: file attachment, mm update, shared-object creation, device mmap and
the diagnostic callback measurement. The after-image executes the same20
controls. Its ten refusals preserve10,240 correct old-policy calls.

| Offered table | Before | After |
|---|---|---|
| Policy first | 5 accept | 5 accept |
| Policy after another export | 5 refuse EPROTOTYPE | 5 accept |
| Policy missing | 5 refuse EPROTOTYPE | 5 refuse ENOENT |
| Conflicting policy duplicates | 5 accept first | 5 refuse ENOTUNIQ |

Raw: `results/pp-export-before-20261016-01/` and
`results/pp-export-after-20261016-01/`.

Two capability-free UID1000 BusyBox groups use three policy views containing
two exports each. Their memory-policy slots are1,0,1. All views share one
unchanged scheduler `to_ratio` graph, which verifies at14 processed instructions
with two functions. This extra export exercises composition and graph lifetime;
it is not invoked from these private views. It remains present while mappings
retain a view and disappears from the stock BPF registry after final unmap.
[Lifetime](../../archive/experiments/pp-process-versions/exports-data/export-lifetime.csv).

The separate native/compiled four-vCPU/2GiB KVM pair passes24 fork children,
216 fresh split-decision requests,48 independent mm updates,24 shared-alias
and24 private-COW checks per guest.32 updates produce distinguishable old/new
results;16 correctly remain behaviorally ambiguous. The preceding96-update,
776-request concurrent workload,64MiB alias comparison and24 field-policy
cases also pass. All272 shared RT bindings, including230 scheduler functions,
restore;2,062 entry-byte checks pass and37 complete compiled BusyBox blocks
equal native. This is the retained272 cohort, not later RT arrivals or272
observed per-function executions. Raw:
`results/pp-export-integration-20261016-01/`.
[Fork outcomes](../../archive/experiments/pp-process-versions/exports-data/fork-outcomes.csv),
[shared runtime](../../archive/experiments/pp-process-versions/exports-data/shared-runtime.csv).

The fork windows measure1,572,864 callback calls per guest. All policies'
compiled medians range2.139–3.037ns/call, versus2.734–3.340ns native. For the
VMA-field policy, private unaligned/aligned medians are2.734/2.734ns compiled
versus3.340/3.340ns native; shared medians are2.734/3.037ns versus3.037/3.037ns.
Each cell has128 windows of1,024 calls through one loaded copy, including
the loop. These are not individual-call tails, syscall costs or causal
speedups; other lanes share the host. Native/compiled maximum window averages
are34.669/39.845ns. [All windows](../../archive/experiments/pp-process-versions/exports-data/fork-samples.csv),
[costs](../../archive/experiments/pp-process-versions/exports-data/fork-costs.csv). The ordinary `__split_vma` prefix through
its callback remains60 identical bytes: zero added version-selection instructions.

The C++ memory-free source packager now permits scalar integer results up to
64 bits. It supplies no function body. The original64-byte `to_ratio` body
and the existing16-byte Linux denial body reproduce exactly after packaging;
the artificial roots are load-only callers. Actual compiler binary and relative
header inputs remain in `results/pp-export-prepare-20261016-01/`.
[Bodies](../../archive/experiments/pp-process-versions/exports-data/source-bodies.csv).

The image adds the revised diagnostic consumer and header to the retained
native aggregate, freezing RT's previously published service sources. It
excludes concurrent newer entry-service changes and uses a retained C++ type
appender instead of another lane's live edits. All74,648 old seed records stay
identical; final linking changes four old DATASEC coordinates. All272 emitted
shared objects and write tables remain byte-identical after rebasing;11 source
bitcode files and all native entry addresses differ. Native function IDs remain
equal. [Image types](../../archive/experiments/pp-process-versions/exports-data/image-types.csv), [rebase](../../archive/experiments/pp-process-versions/exports-data/rebase.csv),
[measured reuse](../../archive/experiments/pp-process-versions/exports-data/reuse.csv). Final image raw:
`results/pp-export-image-20261016-02/`; original RT image:
`results/rt-export-symbol-20261016-01/execution-image/vmlinux`.

The first image compilation stops on a stale local `view` variable in the
diagnostic mmap path; it runs no KVM. The corrected image passes all four
guests. Both preparations and all runs remain in [attempts](../../archive/experiments/pp-process-versions/exports-data/attempts.csv).
Tools are Clang/LLVM/LLD18.1.3, GCC13.3 and retained Linux7.1.8 #6 with its
inherited2,048-subprogram/million-instruction limits. No verifier/JIT/budget
change or whole-image compiler batch. `exports_report.py` reproduces32 generated
CSVs using the cited run, before/after controls, preparation and image paths;
all25 previously published fork CSVs also reproduce unchanged.

Native VMA attachment/rebinding remains an experimental owner. Automatic
mapping attachment, general task-entry/direct-call routing, larger private
components, layout migration and suspended-stack retirement remain open.

After evidence commit `68f9b2339` was pushed, all six owned build trees
were removed: 1,133,375,488 allocated bytes (1080.9MiB), with no
live process references. [Retirement](../../archive/experiments/pp-process-versions/exports-data/build-retirement.csv)
records the deletion. Raw images, source/compiler inputs and all attempts
remain; borrowed builds and concurrent source edits were untouched.
