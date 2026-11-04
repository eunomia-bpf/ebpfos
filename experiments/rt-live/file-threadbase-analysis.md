# Per-process thread-state syscall arrivals

The two co-running process groups now bind **31 exports each, up from28**,
and witness23 component entry names, up from20. The three arrivals are
`__x64_sys_arch_prctl`, `__x64_sys_ioperm` and `__x64_sys_iopl`, already
present in the global linked ledger. **Whole-image linked-name union stays
3,100 (+0)**; scheduler289/827, VFS186/1,684 and BusyBox158/1,012 stay
unchanged against the frozen committed ledger. This is a scoped component
step, not a whole-image batch or3,100 jointly active functions.
[Headline](../../archive/experiments/rt-live/file-threadbase-data/headline.csv),
[arrivals](../../archive/experiments/rt-live/file-threadbase-data/arrivals.csv),
[canonical cuts](../../archive/experiments/rt-live/file-threadbase-data/canonical-cuts.csv).

The generic cold loader can now offer the remainder of the manifest without
a fixture-maintained candidate count. All16 singleton tail versions are
tried at the switch point:15 bind and the existing sync_file_range2 candidate
retains `missing_native_entry` because the x86 syscall table has no entry.
A refusal publishes no view and does not hold its neighbors back. All42
candidate graphs load;41 remain in the derived views,62 bindings total.
Candidate admission tables retain the refused version; accepted-only tables
exclude it explicitly for the existing canonical reader. Native syscall
numbers and targets are resolved by the substrate, not supplied per function.
Original BTF prototypes, context and native-entry checks remain intact.
[Range](../../archive/experiments/rt-live/file-threadbase-data/tail-range.csv),
[classes](../../archive/experiments/rt-live/file-threadbase-data/intake-classes.csv),
[all loads](../../archive/experiments/rt-live/file-threadbase-data/compiled-candidate-admission.csv),
[accepted graphs](../../archive/experiments/rt-live/file-threadbase-data/compiled-admission.csv),
[bindings](../../archive/experiments/rt-live/file-threadbase-data/compiled-bindings.csv).

The three retained unchanged-source bodies use the existing LLVM/BTF image
linker. The first host field-table rebase correctly refused a whole synthetic
`__percpu_layout` mismatch. Re-running through the existing
`--percpu-symbols` option binds the exact named Linux allocation instead:
two IR coordinates and the source write declaration agree on four-byte
`__preempt_count` at offset81,964. Neighboring allocation changes grant no
neighbor authority. The tool validates all declarations before opening output;
the refused attempt has no admission or execution credit. This is metadata
rebasing between retained artifact images, not live layout migration.
Seventy-one preceding target/field/manager/observer inputs are byte-identical;
only three target objects, three field files and the manifest arrive/change.
No compiler, verifier/budget, kernel, native helper, KOperation or hot-path
change is made.
[Host refusal and repair](../../archive/experiments/rt-live/file-threadbase-data/host-preparation.csv),
[coordinates](../../archive/experiments/rt-live/file-threadbase-data/percpu-coordinates.csv),
[unchanged inputs](../../archive/experiments/rt-live/file-threadbase-data/unchanged-execution-inputs.csv),
[new inputs](../../archive/experiments/rt-live/file-threadbase-data/new-execution-inputs.csv).

Each process saves its native FS/GS before selection, then sets a distinct
GS base through the selected entry. Across64 rounds per group, FS stays
unchanged and GS keeps the selected value while the existing shared file/mm
workload runs. Invalid GET_GS output pointers return EFAULT and invalid
operation codes return EINVAL. Thirty-two fork/pthread child cases per boot
check inherited GS, a helper's distinct private GS, an unchanged sibling
main-thread GS and an unchanged original parent's GS. The prior thread-only
exit/group-exit distinction, shared inode/OFD effects and all-child-write
snapshot barrier remain. After native code restoration, native GET_GS still
sees the selected state, then the fixture restores the original GS. FS is
never modified. Absolute ASLR-dependent addresses are compared inside each
boot; differential CSVs compare the resulting equality predicates.
[Thread-state checks](../../archive/experiments/rt-live/file-threadbase-data/threadbase-checks.csv),
[96 lifecycle receipts](../../archive/experiments/rt-live/file-threadbase-data/exit-receipts.csv),
[compatibility obligations](../../archive/experiments/rt-live/file-threadbase-data/compatibility.csv).

The observed compiled boot records **3,433 actual calls**, including490
arch_prctl calls and two each of ioperm/iopl. The32 explicit child TGIDs each
have four arch_prctl calls, covering helper inheritance/change and the main
thread's independent state. Recorded BusyBox applet PIDs attribute48 further
arch_prctl calls to startup after exec; shell calls are listed separately.
The observer keys TGIDs; lifecycle receipts also record the helper TIDs.
`CONFIG_X86_IOPL_IOPERM=n`: both I/O arrivals are configured ENOSYS bodies,
with no enabled port-I/O functionality claim.
[Per-function calls](../../archive/experiments/rt-live/file-threadbase-data/per-call.csv),
[child calls](../../archive/experiments/rt-live/file-threadbase-data/exit-entry-calls.csv),
[BusyBox calls](../../archive/experiments/rt-live/file-threadbase-data/busybox-threadbase-calls.csv),
[shell calls](../../archive/experiments/rt-live/file-threadbase-data/busybox-shell-calls.csv),
[arrival scope](../../archive/experiments/rt-live/file-threadbase-data/arrival-scope.csv).

Three separate four-CPU/2GiB KVM boots—native, observed compiled and
probe-free compiled—each pass **7,762 child and16 supervisor checks**,
errors0. Each compiled boot matches7,702 native child observations plus12
table/policy observations. Sixty common controller receipts are excluded;
six merge negatives and four supervisor dispatch controls per compiled boot
are separate. Full ordered-row comparison preserves repeated lifecycle
labels. Both compiled boots retain41 graphs through pending restoration,
then release **41→31→0**;410 graph observations pass. Existing partial
byte/length inverse, EFBIG, O_APPEND, fork-journal, descriptor reuse and
lost-reply checks pass. Ten manager loads remain56,389/1,000,000 processed
instructions. The unchanged canonical resident-view reader accepts31 exports,
3,433 hits and410 graph checks.
[Arms](../../archive/experiments/rt-live/file-threadbase-data/arms.csv),
[differential](../../archive/experiments/rt-live/file-threadbase-data/differential.csv),
[excluded controls](../../archive/experiments/rt-live/file-threadbase-data/control-scope.csv),
[lifetime](../../archive/experiments/rt-live/file-threadbase-data/compiled-lifetime-counts.csv),
[canonical readback](../../archive/experiments/rt-live/file-threadbase-data/canonical-reader.csv).

The native oracle boots the same retained L1-enabled **Linux7.1.8#6**
separately with no targets loaded, not a new upstream-stock build. Kernel
layouts, original arch/allocator/file locking and underlying native kfunc
logic remain shared. These are bounded compatibility/lifetime observations,
not two independent replacement stateful algorithms, arbitrary migration,
process-death effect recovery or generalPoC5/6 acceptance. Their closed
timebox and the earlier usefulness experiment's limits remain unchanged.
The historical stop on new timing studies remains in force: median/tail
costs are unmeasured. Static roots have115 JIT/42 native instructions for
arch_prctl and9/4 for each configured I/O stub, excluding callee execution;
these counts establish no latency or zero-overhead claim.
[Image](../../archive/experiments/rt-live/file-threadbase-data/replay-image.csv),
[actual versions](../../archive/experiments/rt-live/file-threadbase-data/versions.csv),
[disassembly](../../archive/experiments/rt-live/file-threadbase-data/instructions.csv).

Raw: `results/rt-file-threadbase-20261018-01/`. Two CRC-checked ZIPs retain
the exact final source/inputs/SDK/compiler tools/source IR and all actual
output/disassembly, including the host refusal. The execution image remains
at `results/rt-file-growth-20261018-01/execution-image/`; three current-image
component/field triples remain under this run's artifacts. Expanded owned
build/raw duplicates retire after this evidence is pushed.
[Archives](../../archive/experiments/rt-live/file-threadbase-data/archives.csv),
[triples](../../archive/experiments/rt-live/file-threadbase-data/artifacts.csv).

After execution commit `142eb92e1` was pushed, cleanup removed **2,108
owned files /38,338,560 allocated bytes summed by path** from the scoped
build, expanded final guest outputs and disassembly. This is not net
filesystem reclamation. Both ZIPs pass CRC and all13 retained archive, image
and canonical triple paths keep identical hashes. Archive readback recovers
23,286 passing child checks and96 GS/lifecycle receipts. The unchanged
canonical reader still accepts31 exports,3,433 calls and410 graph checks.
One RT input/toolkit tree remains:289 files,190,100,816 logical bytes and
191,172,608 allocated path bytes, under3GB.
[Removed](../../archive/experiments/rt-live/file-threadbase-data/cleanup.csv),
[retained](../../archive/experiments/rt-live/file-threadbase-data/retained.csv),
[readback](../../archive/experiments/rt-live/file-threadbase-data/post-retirement-readback.csv),
[remaining tree](../../archive/experiments/rt-live/file-threadbase-data/remaining-builds.csv).
